#!/usr/bin/env python3
"""Tests for the launcher's mount fence and cleanup verb, driven through the shipped script."""

import http.server
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import threading
import unittest

from agent_dev_config import project_shadow_key

from tests.marks import parallel_safe

# Every test here writes only under its own temporary folder and reads the
# source checkout, so the battery runs this file's classes side by side.
suite_mark = parallel_safe

TOOLS_DIR = pathlib.Path(__file__).resolve().parent.parent
LAUNCHER = TOOLS_DIR / "claude-dev"
LAUNCH_TIMEOUT_S = 60

SOME_HOST_ID = "testhost"
LIVE_PID = 4242
DEAD_PID = 99999
LIVE_CONTAINER = "claude-dev-live"
STALE_CONTAINER = "claude-dev-stale"
GIT_CONFIG_NAMES = ("config", "ignore", "attributes")
GIT_CREDENTIAL_STORE = "credentials"
SOME_HOST_CONTENT = "the operator's own"
# Every python file a --ow launch of Claude Code runs on the host.
HOST_HELPERS = ("agent_dev.py", "claude_dev_scrub.py", "open_weight_preflight.py")
NEUTRAL_DIRECTORY = "/"
IMAGE_LABEL = "label=claude-dev.image"
LAUNCHER_LABEL = "label=claude-dev.launcher"
V4_SUBNET = "172.30.0.0/16"
V6_SUBNET = "fd00:1::/64"


def operator_tmpfs(path: pathlib.Path) -> str:
    """Return a pattern for a tmpfs at the path with the operator as its owner."""
    owner = f"uid={os.getuid()},gid={os.getgid()}"
    return rf"--tmpfs {re.escape(str(path))}:\S*mode=700,{owner}( |$)"


def write_executable(path: pathlib.Path, script: str) -> None:
    path.write_text(script)
    path.chmod(0o755)


def docker_stub(*, unlabeled: tuple[str, ...] = ()) -> str:
    """Log every call; answer ps with one dead and one live launcher container."""
    # `image inspect -f <template> <tag>` prints the shared label's value: empty
    # for a tag named as unlabeled.
    return (
        "#!/usr/bin/env bash\n"
        'printf \'%s\\n\' "$*" >> "$DOCKER_LOG"\n'
        '[ "$1" = context ] && exit 1\n'
        'if [ "$1" = ps ]; then\n'
        f"  printf '{STALE_CONTAINER}\\t{SOME_HOST_ID}:{DEAD_PID}\\n'\n"
        f"  printf '{LIVE_CONTAINER}\\t{SOME_HOST_ID}:{LIVE_PID}\\n'\n"
        "fi\n"
        'if [ "$1" = image ] && [ "$2" = inspect ]; then\n'
        f'  case " {" ".join(unlabeled)} " in *" $5 "*) echo;; *) echo 1;; esac\n'
        "fi\n"
        "exit 0\n"
    )


def ps_stub(*, usable: bool = True) -> str:
    """Report every PID but one as alive, independent of the sandbox's process view."""
    if not usable:
        return "#!/usr/bin/env bash\nexit 127\n"
    return (
        "#!/usr/bin/env bash\n"
        f'[ "$1" = -p ] && [ "$2" = {DEAD_PID} ] && exit 1\n'
        "exit 0\n"
    )


class MountFence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name).resolve()
        self.home = self.tmp / "home"
        self.data = self.tmp / "data"
        self.project = self.tmp / "project"
        for d in (self.home, self.data, self.project):
            d.mkdir(parents=True)

    def access(self, *flags: str, data: pathlib.Path | None = None):
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(self.home),
            "CLAUDE_DEV_HOME": str(data if data is not None else self.data),
            # The sibling tool's data dir is fenced too; keep it outside any
            # path a test mounts.
            "OPENCODE_DEV_HOME": str(self.tmp / "opencode-data"),
        }
        return subprocess.run(
            [str(LAUNCHER), "access", *flags],
            cwd=str(self.project),
            env=env,
            capture_output=True,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
        )

    def assert_refused(self, result, *needles: str):
        self.assertNotEqual(result.returncode, 0)
        for needle in ("may not mount", *needles):
            self.assertIn(needle, result.stderr)

    def test_a_rw_source_inside_the_data_dir_is_refused(self):
        inside = self.data / "auth"
        inside.mkdir()
        self.assert_refused(self.access("--rw", str(inside)))

    def test_a_rw_source_containing_the_data_dir_is_refused(self):
        outer = self.tmp / "outer"
        nested = outer / "claude-dev-home"
        nested.mkdir(parents=True)
        result = self.access("--rw", str(outer), data=nested)
        self.assert_refused(result, "it contains", str(nested))

    def test_a_ro_source_containing_the_data_dir_is_refused(self):
        outer = self.tmp / "outer"
        nested = outer / "claude-dev-home"
        nested.mkdir(parents=True)
        result = self.access("--ro", str(outer), data=nested)
        self.assert_refused(result, "it contains", str(nested))

    def test_a_rw_source_containing_home_claude_is_refused(self):
        # The data dir stays outside the nest, so only the ~/.claude rule fires.
        nest = self.tmp / "nest"
        self.home = nest / "home"
        self.home.mkdir(parents=True)
        result = self.access("--rw", str(nest))
        self.assert_refused(result, "it contains", str(self.home / ".claude"))

    def test_a_ro_source_containing_home_claude_is_shareable(self):
        # The ~/.claude fence is write-only: read-only sharing of behavior
        # config is the documented mechanism.
        nest = self.tmp / "nest"
        self.home = nest / "home"
        self.home.mkdir(parents=True)
        result = self.access("--ro", str(nest))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(nest.name, result.stdout)

    def test_a_policy_mount_whose_name_ends_in_an_equals_sign_keeps_it(self):
        extra = self.tmp / "data="
        extra.mkdir()
        (self.data / "claude-dev.toml").write_text(
            f'[mounts]\nro = ["{extra}"]\n[egress]\nallow = ["api.anthropic.com"]\n'
        )
        result = self.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(
            result.stdout, rf"ro  {re.escape(str(extra))} +operator policy"
        )

    def test_open_egress_is_one_flag_for_this_run(self):
        result = self.access("--open-egress")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("egress: open", result.stdout)

    def test_the_allowlist_flag_overrides_a_policy_of_open_egress(self):
        (self.data / "claude-dev.toml").write_text(
            '[egress]\nmode = "open"\nallow = ["api.anthropic.com"]\n'
        )
        self.assertIn("egress: open", self.access().stdout)
        result = self.access("--allowlist-egress")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("egress: allow-list", result.stdout)

    def test_a_symlink_planted_as_a_shadow_parent_is_unlinked_not_followed(self):
        # The session writes its shadow. A link it leaves where the launcher
        # creates <shadow>/projects/<key> would aim that at a host directory.
        shadow = (
            self.data / "state" / "claude-state" / project_shadow_key(str(self.project))
        )
        shadow.mkdir(parents=True)
        outside = self.tmp / "outside"
        outside.mkdir()
        project_key = re.sub(r"[^a-zA-Z0-9]", "-", str(self.project))
        (outside / project_key).write_text("a host file")
        (shadow / "projects").symlink_to(outside)
        result = self.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((outside / project_key).read_text(), "a host file")
        self.assertFalse((shadow / "projects").is_symlink())

    def test_a_regular_file_planted_as_a_shadow_parent_is_replaced_by_a_directory(
        self,
    ):
        # Left in place, the file would stop every later launch of the project.
        shadow = (
            self.data / "state" / "claude-state" / project_shadow_key(str(self.project))
        )
        shadow.mkdir(parents=True)
        (shadow / "projects").write_text("not a directory")
        result = self.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((shadow / "projects").is_dir())

    def test_the_filesystem_root_is_refused_as_a_rw_source(self):
        self.assert_refused(self.access("--rw", "/"), "filesystem root")

    def test_a_plain_extra_ro_source_is_listed(self):
        extra = self.tmp / "shared-assets"
        extra.mkdir()
        result = self.access("--ro", str(extra))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(extra.name, result.stdout)

    def test_the_plugins_data_overlay_is_rw_and_private(self):
        # Plugin hooks need Claude Code's plugins/data mkdir to succeed, so the
        # overlay is writable and shadow-backed, never a host share.
        (self.home / ".claude" / "plugins").mkdir(parents=True)
        result = self.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        row = next(
            line for line in result.stdout.splitlines() if "plugins/data" in line
        )
        self.assertTrue(row.startswith("rw"), row)
        self.assertIn("private plugin state", row)

    def test_no_plugins_dir_means_no_overlay(self):
        result = self.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("plugins/data", result.stdout)

    def test_a_missing_host_plugins_data_dir_is_planned_and_not_created(self):
        (self.home / ".claude" / "plugins").mkdir(parents=True)
        result = self.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("plugins/data", result.stdout)
        self.assertFalse((self.home / ".claude" / "plugins" / "data").exists())


class OwFlag(unittest.TestCase):
    """--ow through the access verb: the plan it prints and the refusal without a table."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name).resolve()
        self.home = self.tmp / "home"
        self.data = self.tmp / "data"
        self.project = self.tmp / "project"
        for d in (self.home, self.data, self.project):
            d.mkdir(parents=True)

    def write_config(self, ow_table: str) -> None:
        (self.data / "claude-dev.toml").write_text(
            '[egress]\nallow = ["api.anthropic.com"]\n' + ow_table
        )

    def access(self, *flags: str):
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(self.home),
            "CLAUDE_DEV_HOME": str(self.data),
        }
        return subprocess.run(
            [str(LAUNCHER), "access", *flags],
            cwd=str(self.project),
            env=env,
            capture_output=True,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
        )

    def test_without_a_table_the_flag_refuses_by_name(self):
        self.write_config("")
        result = self.access("--ow")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("[open-weight] table", result.stderr)

    def test_the_plan_names_the_reverse_port_the_shape_and_the_map(self):
        self.write_config(
            '[open-weight]\n[open-weight.models]\n"claude-opus-5-6" = "glm-5.3:cloud"\n'
        )
        result = self.access("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        out = result.stdout
        self.assertIn("proxy:3129 -> host.docker.internal:11434", out)
        self.assertIn("allow  POST /v1/messages", out)
        self.assertIn("model  glm-5.3:cloud <- claude-opus-5-6 (session)", out)
        self.assertIn("the stored login is not mounted", out)
        # The credential directory is not in the mount table under --ow.
        self.assertNotIn("credentials (private", out)

    def test_a_lan_peer_is_named_and_flagged_as_leaving_the_machine(self):
        self.write_config(
            '[open-weight]\npeer = "192.168.1.123"\n'
            '[open-weight.models]\n"claude-opus-5-6" = "glm-5.3:cloud"\n'
        )
        result = self.access("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("-> 192.168.1.123:11434", result.stdout)
        self.assertIn("leave it in plain HTTP", result.stdout)

    def test_without_the_flag_a_valid_table_changes_nothing(self):
        self.write_config(
            '[open-weight]\n[open-weight.models]\n"claude-opus-5-6" = "glm-5.3:cloud"\n'
        )
        result = self.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("open_weight:", result.stdout)
        self.assertIn("credentials (private", result.stdout)

    def test_without_the_flag_an_invalid_table_still_refuses_by_name(self):
        # The file is read whole on every launch: a defect is never left
        # looking like policy, flag or not.
        self.write_config("[open-weight]\n")
        result = self.access()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("open-weight.models", result.stderr)


class _Listing(http.server.BaseHTTPRequestHandler):
    body = json.dumps({"models": [{"name": "glm-5.3:cloud"}]}).encode()

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(self.body)

    def log_message(self, *_):
        pass


def engine_stub() -> str:
    """Accept every call; answer the subnet read so the launch reaches the session."""
    return (
        "#!/usr/bin/env bash\n"
        'printf \'%s\\n\' "$*" >> "$DOCKER_LOG"\n'
        '[ "$1" = context ] && exit 1\n'
        # The replica is discarded with the run directory, so keep a copy.
        'for a in "$@"; do case "$a" in */replica.json:*) cp "${a%%:*}" "$DOCKER_LOG.replica";; esac; done\n'
        'if [ "$1" = network ] && [ "$2" = inspect ] && [ "$3" = -f ] && [[ "$4" == *Subnet* ]]; then\n'
        "  echo 172.30.0.0/16\n"
        "fi\n"
        "exit 0\n"
    )


class OwLaunch(unittest.TestCase):
    """A --ow launch driven to the session exec against a stub engine and a local listing."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name).resolve()
        self.home = self.tmp / "home"
        self.data = self.tmp / "data"
        self.project = self.tmp / "project"
        self.bin_dir = self.tmp / "bin"
        for d in (self.home, self.data, self.project, self.bin_dir):
            d.mkdir()
        (self.data / "host-id").write_text(f"{SOME_HOST_ID}\n")
        self.log = self.tmp / "docker.log"
        write_executable(self.bin_dir / "ps", ps_stub())
        write_executable(self.bin_dir / "docker", engine_stub())
        server = http.server.HTTPServer(("127.0.0.1", 0), _Listing)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.peer_port = server.server_address[1]

    def launch(self, *flags: str, cwd: pathlib.Path | None = None, **env_extra: str):
        (self.data / "claude-dev.toml").write_text(
            '[egress]\nallow = ["api.anthropic.com"]\n'
            f'[open-weight]\npeer = "127.0.0.1"\nport = {self.peer_port}\n'
            '[open-weight.models]\n"claude-opus-5-6" = "glm-5.3:cloud"\n'
        )
        env = {
            "PATH": f"{self.bin_dir}:{os.environ.get('PATH', '/usr/bin:/bin')}",
            "HOME": str(self.home),
            "CLAUDE_DEV_HOME": str(self.data),
            "DOCKER_LOG": str(self.log),
            **env_extra,
        }
        # One launch, one record: a second launch in the same test starts clean.
        self.log.unlink(missing_ok=True)
        result = subprocess.run(
            [str(LAUNCHER), *flags],
            cwd=str(cwd or self.project),
            env=env,
            capture_output=True,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
            stdin=subprocess.DEVNULL,
        )
        calls = self.log.read_text().splitlines() if self.log.exists() else []
        return result, calls

    def test_the_session_gets_the_settings_document_and_no_credential(self):
        result, calls = self.launch("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        session_exec = next(
            c for c in calls if c.startswith("exec -i ") and " claude " in c
        )
        self.assertIn('"ANTHROPIC_BASE_URL":"http://proxy:3129"', session_exec)
        self.assertIn(
            '"modelOverrides":{"claude-opus-5-6":"glm-5.3:cloud"}', session_exec
        )
        session_run = next(c for c in calls if c.startswith("run --rm"))
        self.assertNotIn(str(self.data / "auth"), session_run)
        self.assertIn("CLAUDE_SECURESTORAGE_CONFIG_DIR=", session_run)
        self.assertIn("NO_PROXY=localhost,127.0.0.1,proxy", session_run)
        self.assertIn(f"model server: 127.0.0.1:{self.peer_port};", result.stderr)
        self.assertIn("--ow glm-5.3:cloud <- claude-opus-5-6 (session)", result.stderr)
        self.assertIn('"model":"claude-opus-5-6"', session_exec)

    def test_without_the_flag_the_credential_mount_and_proxy_bypass_are_as_before(self):
        result, calls = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        session_run = next(c for c in calls if c.startswith("run --rm"))
        self.assertIn(f"{self.data}/auth:{self.data}/auth", session_run)
        self.assertIn("NO_PROXY=localhost,127.0.0.1 ", session_run)
        session_exec = next(
            c for c in calls if c.startswith("exec -i ") and " claude " in c
        )
        self.assertNotIn("modelOverrides", session_exec)


def lingering_engine_stub() -> str:
    """The engine stub, with a session container that survives its removal."""
    listed = (
        'if [ "$1" = ps ] && [ "$2" = -aq ] && [[ "$*" != *-proxy* ]]; then\n'
        "  echo 0123456789ab\n"
        "fi\n"
    )
    return engine_stub().replace("exit 0\n", listed + "exit 0\n")


def silent_engine_stub() -> str:
    """The engine stub, with an engine that fails when asked for the session container."""
    failing = 'if [ "$1" = ps ] && [ "$2" = -aq ] && [[ "$*" != *-proxy* ]]; then exit 1; fi\n'
    return engine_stub().replace("exit 0\n", failing + "exit 0\n")


def logging_engine_stub() -> str:
    """Print two access records for the proxy's log, one with an escape character."""
    records = (
        'if [ "$1" = logs ]; then\n'
        "  printf '%s\\n' \"T1 TCP_TUNNEL/200 CONNECT api.anthropic.com:443\"\n"
        "  printf 'T2 TCP_DENIED/403 CONNECT bad\\033[2J.example:443\\n'\n"
        "fi\n"
    )
    return engine_stub().replace("exit 0\n", records + "exit 0\n")


class SessionAccessRecords(OwLaunch):
    """The exit path saves the proxy's access records, and also to a file the caller names."""

    RECORDS = (
        "T1 TCP_TUNNEL/200 CONNECT api.anthropic.com:443\n"
        "T2 TCP_DENIED/403 CONNECT bad[2J.example:443\n"
    )

    def setUp(self):
        super().setUp()
        write_executable(self.bin_dir / "docker", logging_engine_stub())

    def test_the_records_land_in_the_file_the_caller_names_and_in_the_fixed_one(self):
        own = self.home / "session-egress.log"
        result, _ = self.launch(AGENT_DEV_EGRESS_FILE=str(own))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(own.read_text(encoding="ascii"), self.RECORDS)
        fixed = self.data / "last-egress.log"
        self.assertEqual(fixed.read_text(encoding="ascii"), self.RECORDS)

    def test_no_named_file_leaves_the_fixed_one_alone_to_hold_the_records(self):
        result, _ = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        fixed = self.data / "last-egress.log"
        self.assertEqual(fixed.read_text(encoding="ascii"), self.RECORDS)

    def test_a_named_file_that_cannot_be_written_keeps_the_fixed_one_and_the_exit(self):
        own = self.home / "no-such-folder" / "session-egress.log"
        result, _ = self.launch(AGENT_DEV_EGRESS_FILE=str(own))
        self.assertEqual(result.returncode, 0, result.stderr)
        fixed = self.data / "last-egress.log"
        self.assertEqual(fixed.read_text(encoding="ascii"), self.RECORDS)


class SessionContainerLeft(OwLaunch):
    """The exit path states the fate of the session container: to a person on stderr, to a caller in the file it names."""

    NOTICE = "was not removed, so it may still run and write to the project"

    def launch_reporting(self):
        report = self.home / "launcher-exit"
        result, calls = self.launch(AGENT_DEV_EXIT_FILE=str(report))
        word = report.read_text(encoding="ascii") if report.exists() else None
        return result, calls, word

    def test_a_removed_session_container_is_reported_as_removed(self):
        result, _, word = self.launch_reporting()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(self.NOTICE, result.stderr)
        self.assertEqual(word, "removed\n")

    def test_a_session_container_still_listed_after_removal_is_reported_as_left(self):
        write_executable(self.bin_dir / "docker", lingering_engine_stub())

        result, calls, word = self.launch_reporting()

        self.assertIn(self.NOTICE, result.stderr)
        self.assertIn("claude-dev cleanup", result.stderr)
        self.assertEqual(word, "left\n")
        listed = [c for c in calls if c.startswith("ps -aq --filter name=^/")]
        self.assertTrue(listed and all(c.endswith("$") for c in listed), calls)

    def test_an_engine_that_does_not_answer_counts_as_left(self):
        write_executable(self.bin_dir / "docker", silent_engine_stub())

        result, _, word = self.launch_reporting()

        self.assertIn(self.NOTICE, result.stderr)
        self.assertEqual(word, "left\n")

    def test_no_file_is_written_unless_a_caller_names_one(self):
        result, _ = self.launch()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(self.home.glob("launcher-exit")), [])


class PermissionPosture(OwLaunch):
    """The launcher injects auto mode unless a passed-through flag names the posture."""

    def session_exec(self, *flags: str) -> str:
        result, calls = self.launch(*flags)
        self.assertEqual(result.returncode, 0, result.stderr)
        return next(c for c in calls if c.startswith("exec -i ") and " claude " in c)

    def test_auto_mode_is_injected_by_default(self):
        self.assertIn(" claude --permission-mode auto --settings ", self.session_exec())

    def test_either_spelling_of_the_mode_flag_replaces_the_default(self):
        for flags in (("--permission-mode", "plan"), ("--permission-mode=plan",)):
            with self.subTest(flags=flags):
                call = self.session_exec(*flags)
                self.assertNotIn("--permission-mode auto", call)
                self.assertTrue(call.endswith(" ".join(flags)), call)

    def test_the_skip_flag_replaces_the_default(self):
        call = self.session_exec("--dangerously-skip-permissions")
        self.assertNotIn("--permission-mode auto", call)

    def test_a_flag_that_only_starts_like_one_keeps_the_default(self):
        # The skip flag is boolean, so an `=` form is not that flag; neither is
        # a longer name that begins with the mode flag's.
        for flag in ("--dangerously-skip-permissions=1", "--permission-modes"):
            with self.subTest(flag=flag):
                self.assertIn("--permission-mode auto", self.session_exec(flag))

    def test_a_flag_after_the_end_of_options_keeps_the_default(self):
        # After the tool's own `--` the argument is a prompt, not an option.
        call = self.session_exec("--", "-p", "--", "--dangerously-skip-permissions")
        self.assertIn(" claude --permission-mode auto --settings ", call)

    def test_a_separator_after_a_tool_argument_reaches_the_tool(self):
        # `-p -- <prompt>`: the `--` is Claude Code's, so the prompt stays a prompt.
        call = self.session_exec("-p", "--", "--dangerously-skip-permissions")
        self.assertIn(" claude --permission-mode auto --settings ", call)
        self.assertTrue(call.endswith(" -p -- --dangerously-skip-permissions"), call)

    def test_a_launcher_flag_after_a_passed_separator_is_the_tools(self):
        call = self.session_exec("-p", "--", "--open-egress")
        self.assertTrue(call.endswith(" -p -- --open-egress"), call)

    def test_a_leading_separator_is_the_launchers_and_is_not_passed(self):
        call = self.session_exec("--", "--ide", "x")
        self.assertTrue(call.endswith(" --ide x"), call)
        self.assertNotIn(" -- ", call)

    def test_the_settings_travel_on_the_command_line_and_no_file_is_mounted(self):
        # Only a profile that names a mount path gets the settings file.
        result, calls = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        session_run = next(c for c in calls if c.startswith("run --rm"))
        self.assertNotIn("session-settings", session_run)

    def test_an_unrelated_flag_passes_through_beside_the_default(self):
        call = self.session_exec("--model", "x")
        self.assertIn("--permission-mode auto", call)
        self.assertTrue(call.endswith("--model x"), call)


class SessionEnvironment(OwLaunch):
    def session_run(self, *flags: str) -> str:
        result, calls = self.launch(*flags)
        self.assertEqual(result.returncode, 0, result.stderr)
        return next(c for c in calls if c.startswith("run --rm"))

    def test_claude_code_gets_both_proxy_variables_in_both_cases(self):
        run = self.session_run()
        for name in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
            with self.subTest(name=name):
                self.assertIn(f"-e {name}=http://proxy:3128", run)

    def test_no_nested_tmpfs_is_added_when_every_root_sits_at_home_level(self):
        self.assertEqual(self.session_run().count("--tmpfs "), 1)

    def test_a_launch_on_a_cloud_tag_says_prompts_leave_through_the_peer(self):
        result, _ = self.launch("--ow")
        self.assertIn("--ow note: a cloud tag", result.stderr)


DUAL_STACK_ENGINE = r'''#!/usr/bin/env python3
"""Stand in for an engine whose internal network has one subnet per address family."""
import os
import re
import shutil
import sys

SUBNETS = %(subnets)r
ACTION = re.compile(r"\{\{(.*?)\}\}")
# What each action a subnet template may hold prints for one subnet.
PRINTS = {
    ".Subnet": lambda subnet: subnet,
    "println .Subnet": lambda subnet: subnet + "\n",
    r'"\n"': lambda subnet: "\n",
}


def rendered(template):
    """Evaluate the template as the engine does: the range body once per subnet."""
    body = re.fullmatch(r"\{\{range \.IPAM\.Config\}\}(.*)\{\{end\}\}", template, re.S)
    if body is None:
        sys.exit(f"stub engine: no range over the subnets in {template!r}")
    out = []
    for subnet in SUBNETS:
        def one(action):
            name = action.group(1).strip()
            if name not in PRINTS:
                sys.exit(f"stub engine: unknown template action {name!r}")
            return PRINTS[name](subnet)
        out.append(ACTION.sub(one, body.group(1)))
    return "".join(out)


args = sys.argv[1:]
with open(os.environ["DOCKER_LOG"], "a", encoding="utf-8") as log:
    log.write(" ".join(args) + "\n")
if args[:1] == ["context"]:
    sys.exit(1)
for arg in args:
    if "/squid.conf:" in arg:
        shutil.copy(arg.split(":", 1)[0], os.environ["DOCKER_LOG"] + ".squid")
if args[:3] == ["network", "inspect", "-f"] and "Subnet" in args[3]:
    # The engine ends its output with one newline.
    sys.stdout.write(rendered(args[3]).rstrip("\n") + "\n")
'''


def dual_stack_engine_stub() -> str:
    """Answer the subnet read as an engine does for a network with both address families."""
    # The stub evaluates the template it is given, so it prints what an
    # engine would for any spelling: two subnets as one word when the
    # template puts nothing between them.
    return DUAL_STACK_ENGINE % {"subnets": (V4_SUBNET, V6_SUBNET)}


class DualStackNetwork(OwLaunch):
    """An engine with IPv6 enabled gives the internal network two subnets."""

    def setUp(self):
        super().setUp()
        write_executable(self.bin_dir / "docker", dual_stack_engine_stub())

    def test_both_subnets_reach_the_proxys_client_acl(self):
        result, _ = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        conf = pathlib.Path(f"{self.log}.squid").read_text()
        self.assertIn(f"acl session src {V4_SUBNET} {V6_SUBNET}\n", conf)


class ProjectShadow(OwLaunch):
    """The private ~/.claude is one shadow per project, and another under --ow."""

    def shadow(self, *flags: str, cwd: pathlib.Path | None = None) -> str:
        result, calls = self.launch(*flags, cwd=cwd)
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        return re.search(rf"-v (\S+):{re.escape(str(self.home))}/\.claude ", run)[1]

    def test_two_projects_get_two_shadows_under_the_state_directory(self):
        other = self.tmp / "other-project"
        other.mkdir()
        first, second = self.shadow(), self.shadow(cwd=other)
        self.assertNotEqual(first, second)
        for shadow in (first, second):
            self.assertTrue(
                shadow.startswith(f"{self.data}/state/claude-state/"), shadow
            )

    def test_one_project_keeps_its_shadow_across_launches(self):
        self.assertEqual(self.shadow(), self.shadow())

    def test_a_session_on_a_peer_gets_a_shadow_of_its_own(self):
        plain, on_peer = self.shadow(), self.shadow("--ow")
        self.assertEqual(on_peer, plain + ".ow")

    def test_a_new_project_is_not_announced_as_a_first_login(self):
        # The login lives in the relocated store, one for every project.
        (self.data / "auth").mkdir()
        (self.data / "auth" / ".credentials.json").write_text("{}")
        result, _ = self.launch()
        self.assertNotIn("first run", result.stderr)


class SessionTerminal(OwLaunch):
    """The session exec gets a terminal only when the launcher has one at both ends."""

    def exec_flags(
        self, *, stdout_is_a_terminal: bool, stdin_is_a_terminal: bool = True
    ) -> str:
        """Launch on the given ends and return the session exec's flags."""
        (self.data / "claude-dev.toml").write_text(
            '[egress]\nallow = ["api.anthropic.com"]\n'
        )
        try:
            controller, terminal = os.openpty()
        except OSError as exc:
            self.skipTest(f"no pseudo-terminal can be opened here: {exc}")
        self.addCleanup(os.close, controller)
        self.addCleanup(os.close, terminal)
        env = {
            "PATH": f"{self.bin_dir}:{os.environ.get('PATH', '/usr/bin:/bin')}",
            "HOME": str(self.home),
            "CLAUDE_DEV_HOME": str(self.data),
            "DOCKER_LOG": str(self.log),
        }
        result = subprocess.run(
            [str(LAUNCHER), "-p", "say ok"],
            cwd=str(self.project),
            env=env,
            stdin=terminal if stdin_is_a_terminal else subprocess.DEVNULL,
            stdout=terminal if stdout_is_a_terminal else subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.log.read_text().splitlines()
        call = next(c for c in calls if c.startswith("exec ") and " claude " in c)
        return call.split(" claude-dev-", 1)[0]

    def test_a_terminal_on_stdin_and_a_pipe_on_stdout_passes_no_stdin(self):
        # A pseudo-terminal would end each captured line in CR LF and merge
        # the tool's stderr into the captured stdout. An open stdin with no
        # terminal would keep a tool that reads it to the end waiting.
        self.assertEqual(self.exec_flags(stdout_is_a_terminal=False), "exec")

    def test_a_stdin_that_is_no_terminal_is_passed_on(self):
        for stdout_is_a_terminal in (False, True):
            with self.subTest(stdout_is_a_terminal=stdout_is_a_terminal):
                flags = self.exec_flags(
                    stdout_is_a_terminal=stdout_is_a_terminal,
                    stdin_is_a_terminal=False,
                )
                self.assertEqual(flags, "exec -i")

    def test_a_terminal_on_stdin_and_stdout_allocates_one(self):
        self.assertEqual(self.exec_flags(stdout_is_a_terminal=True), "exec -it")


class SharedProjectDirectory(OwLaunch):
    """The host directory Claude Code keeps for this project is the one the session writes."""

    def test_a_two_byte_letter_keys_as_one_dash_in_a_single_byte_locale(self):
        # A locale-decoded path would read the letter's two bytes as two
        # characters. macOS decodes a path as UTF-8 under every locale, so
        # this holds there with or without the interpreter's UTF-8 mode.
        project = self.tmp / "M\u00fcller"
        project.mkdir()
        single_byte = "en_US.ISO8859-1"
        result, calls = self.launch(cwd=project, LANG=single_byte, LC_ALL=single_byte)
        self.assertEqual(result.returncode, 0, result.stderr)
        key = re.sub(r"[^a-zA-Z0-9]", "-", str(project), flags=re.ASCII)
        session_run = next(c for c in calls if c.startswith("run --rm"))
        self.assertIn(f"{self.home}/.claude/projects/{key}:", session_run)

    def test_a_two_byte_letter_in_the_path_keys_as_one_dash_in_the_c_locale(self):
        project = self.tmp / "M\u00fcller"
        project.mkdir()
        result, calls = self.launch(cwd=project, LANG="C", LC_ALL="C")
        self.assertEqual(result.returncode, 0, result.stderr)
        key = re.sub(r"[^a-zA-Z0-9]", "-", str(project), flags=re.ASCII)
        shared = f"{self.home}/.claude/projects/{key}"
        session_run = next(c for c in calls if c.startswith("run --rm"))
        self.assertIn(f" -v {shared}:{shared} ", session_run)


class Replica(OwLaunch):
    """The ~/.claude.json replica a session receives, with and without --ow."""

    def replica(self, *flags: str) -> dict:
        (self.home / ".claude.json").write_text(
            json.dumps(
                {
                    "theme": "dark",
                    "primaryApiKey": "a-stored-key",
                    "mcpServers": {
                        "x": {"headers": {"Authorization": "a-token"}},
                        "ide": {"type": "sse", "url": "http://127.0.0.1:64342/sse"},
                    },
                    "projects": {
                        str(self.project): {
                            "hasTrustDialogAccepted": True,
                            "mcpServers": {"y": {"env": {"TOKEN": "another"}}},
                        }
                    },
                }
            )
        )
        result, _ = self.launch(*flags)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(pathlib.Path(f"{self.log}.replica").read_text())

    def test_a_session_on_a_peer_receives_no_stored_key_and_no_mcp_table(self):
        replica = self.replica("--ow")
        self.assertNotIn("a-stored-key", json.dumps(replica))
        self.assertNotIn("a-token", json.dumps(replica))
        self.assertNotIn("another", json.dumps(replica))
        self.assertEqual(list(replica["mcpServers"]), ["ide"])
        self.assertEqual(replica["theme"], "dark")
        self.assertTrue(
            replica["projects"][str(self.project)]["hasTrustDialogAccepted"]
        )

    def test_a_credentialed_session_receives_the_file_scrubbed_to_the_project_only(
        self,
    ):
        replica = self.replica()
        self.assertEqual(replica["primaryApiKey"], "a-stored-key")
        self.assertIn("mcpServers", replica["projects"][str(self.project)])


class GitConfiguration(OwLaunch):
    """Git's own configuration crosses read-only; a credential store beside it never does."""

    def test_the_three_named_files_cross_and_a_credential_store_stays_on_the_host(
        self,
    ):
        git_dir = self.home / ".config" / "git"
        git_dir.mkdir(parents=True)
        for name in (*GIT_CONFIG_NAMES, GIT_CREDENTIAL_STORE):
            (git_dir / name).write_text("")
        result, calls = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        for name in GIT_CONFIG_NAMES:
            with self.subTest(name=name):
                self.assertIn(f"-v {git_dir / name}:{git_dir / name}:ro ", run)
        self.assertNotIn(str(git_dir / GIT_CREDENTIAL_STORE), run)
        self.assertNotIn(f"-v {git_dir}:", run)

    def test_a_host_without_the_directory_gets_no_such_mount(self):
        result, calls = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        self.assertNotIn(".config/git", run)

    def test_the_parents_of_a_crossing_file_are_operator_owned_tmpfs(self):
        # The engine would create ~/.config owned by root inside the home
        # tmpfs, and no tool in the session could then write beside git's files.
        git_dir = self.home / ".config" / "git"
        git_dir.mkdir(parents=True)
        (git_dir / "ignore").write_text("")
        result, calls = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        for parent in (".config", ".config/git"):
            with self.subTest(parent=parent):
                self.assertRegex(run, operator_tmpfs(self.home / parent))

    def test_a_parent_inside_an_operator_mount_gets_no_tmpfs(self):
        # The directory then comes from the host, with the host's owner.
        git_dir = self.home / ".config" / "git"
        git_dir.mkdir(parents=True)
        (git_dir / "ignore").write_text("")
        result, calls = self.launch("--ro", str(self.home / ".config"))
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        self.assertEqual(run.count("--tmpfs "), 1)


class DefaultDataDirectory(OwLaunch):
    """An unrelocated data dir sits under ~/.config, and the login is mounted from inside it."""

    def setUp(self):
        super().setUp()
        self.data = self.home / ".config" / "claude-dev"
        self.data.mkdir(parents=True)
        (self.data / "host-id").write_text(f"{SOME_HOST_ID}\n")

    def test_the_parents_of_the_login_directory_are_operator_owned_tmpfs(self):
        result, calls = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        self.assertIn(f"-v {self.data}/auth:{self.data}/auth ", run)
        for parent in (".config", ".config/claude-dev"):
            with self.subTest(parent=parent):
                self.assertRegex(run, operator_tmpfs(self.home / parent))

    def test_a_session_on_a_peer_mounts_no_login_and_gets_no_such_tmpfs(self):
        result, calls = self.launch("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        self.assertEqual(run.count("--tmpfs "), 1)


class OperatorHome(OwLaunch):
    """The host home is the operator's: a shared path is created when absent and never replaced."""

    def setUp(self):
        super().setUp()
        self.claude = self.home / ".claude"
        self.claude.mkdir()
        self.elsewhere = self.tmp / "dotfiles"
        self.elsewhere.mkdir()

    def access(self):
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(self.home),
            "CLAUDE_DEV_HOME": str(self.data),
        }
        return subprocess.run(
            [str(LAUNCHER), "access"],
            cwd=str(self.project),
            env=env,
            capture_output=True,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
        )

    def test_a_linked_shared_file_stays_a_link_to_its_content(self):
        target = self.elsewhere / "history.jsonl"
        target.write_text(SOME_HOST_CONTENT)
        link = self.claude / "history.jsonl"
        link.symlink_to(target)
        for result in (self.access(), self.launch()[0]):
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(link.is_symlink())
            self.assertEqual(target.read_text(), SOME_HOST_CONTENT)

    def test_a_linked_shared_directory_stays_a_link_to_its_content(self):
        target = self.elsewhere / "todos"
        target.mkdir()
        (target / "kept").write_text(SOME_HOST_CONTENT)
        link = self.claude / "todos"
        link.symlink_to(target)
        for result in (self.access(), self.launch()[0]):
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(link.is_symlink())
            self.assertEqual((target / "kept").read_text(), SOME_HOST_CONTENT)

    def test_a_link_that_leads_nowhere_is_kept_and_named(self):
        link = self.claude / "todos"
        link.symlink_to(self.elsewhere / "absent")
        for result in (self.access(), self.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(str(link), result.stderr)
            self.assertTrue(link.is_symlink())
            self.assertFalse((self.elsewhere / "absent").exists())

    def test_a_file_where_a_directory_is_shared_is_kept_and_named(self):
        plans = self.claude / "plans"
        plans.write_text(SOME_HOST_CONTENT)
        for result in (self.access(), self.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(str(plans), result.stderr)
            self.assertEqual(plans.read_text(), SOME_HOST_CONTENT)

    def test_a_directory_where_a_file_is_shared_is_kept_and_named(self):
        history = self.claude / "history.jsonl"
        history.mkdir()
        (history / "kept").write_text(SOME_HOST_CONTENT)
        for result in (self.access(), self.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(str(history), result.stderr)
            self.assertEqual((history / "kept").read_text(), SOME_HOST_CONTENT)

    def test_a_root_that_is_a_link_leading_nowhere_is_kept_and_named(self):
        self.claude.rmdir()
        self.claude.symlink_to(self.elsewhere / "absent")
        for result in (self.access(), self.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"{self.claude} is not a directory", result.stderr)
            self.assertTrue(self.claude.is_symlink())
            self.assertFalse((self.elsewhere / "absent").exists())

    def test_a_root_that_is_a_file_is_kept_and_named(self):
        self.claude.rmdir()
        self.claude.write_text(SOME_HOST_CONTENT)
        for result in (self.access(), self.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"{self.claude} is not a directory", result.stderr)
            self.assertEqual(self.claude.read_text(), SOME_HOST_CONTENT)

    @unittest.skipIf(os.geteuid() == 0, "root writes through a read-only mode")
    def test_an_absent_root_under_a_read_only_home_is_named(self):
        self.claude.rmdir()
        self.home.chmod(0o555)
        self.addCleanup(self.home.chmod, 0o755)
        for result in (self.access(), self.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"{self.home} is not writable", result.stderr)
            self.assertEqual(list(self.home.iterdir()), [])

    @unittest.skipIf(os.geteuid() == 0, "root writes through a read-only mode")
    def test_an_absent_shared_path_under_a_read_only_root_is_named(self):
        self.claude.chmod(0o555)
        self.addCleanup(self.claude.chmod, 0o755)
        for result in (self.access(), self.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"{self.claude} is not writable", result.stderr)

    def test_a_refused_launch_starts_no_container(self):
        (self.claude / "plans").write_text(SOME_HOST_CONTENT)
        _, calls = self.launch()
        self.assertEqual([c for c in calls if c.startswith("run ")], [])

    def test_access_creates_nothing_in_the_home_directory(self):
        self.claude.rmdir()
        result = self.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_a_launch_creates_the_shared_paths_the_host_lacks(self):
        (self.claude / "plugins").mkdir()
        result, _ = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.claude / "todos").is_dir())
        self.assertTrue((self.claude / "history.jsonl").is_file())
        # The overlay's mountpoint lives beneath the read-only plugins share,
        # where the engine cannot create it.
        self.assertTrue((self.claude / "plugins" / "data").is_dir())


def python_recorder(real_python: str) -> str:
    """Record the working directory of every host helper, then run it."""
    return (
        "#!/usr/bin/env bash\n"
        'printf \'%s\\t%s\\n\' "$(/bin/pwd -P)" "$*" >> "$PYTHON_LOG"\n'
        f'exec "{real_python}" "$@"\n'
    )


class HostHelpers(OwLaunch):
    """The host-side helpers run with the hostile project out of reach."""

    def test_every_helper_runs_from_the_filesystem_root(self):
        python_log = self.tmp / "python.log"
        write_executable(
            self.bin_dir / "python3", python_recorder(shutil.which("python3"))
        )
        (self.home / ".claude.json").write_text("{}")
        result, _ = self.launch("--ow", PYTHON_LOG=str(python_log))
        self.assertEqual(result.returncode, 0, result.stderr)
        runs = [line.split("\t", 1) for line in python_log.read_text().splitlines()]
        for helper in HOST_HELPERS:
            with self.subTest(helper=helper):
                self.assertTrue(any(f"/{helper} " in argv for _, argv in runs), runs)
        self.assertEqual({cwd for cwd, _ in runs}, {NEUTRAL_DIRECTORY})


class LinkedPaths(OwLaunch):
    """What a launch mounts when a path is reached through a link."""

    def test_a_linked_file_mounts_its_target_at_the_links_own_path(self):
        real = self.tmp / "dotfiles" / "statusline-real.sh"
        real.parent.mkdir()
        real.write_text("#!/bin/sh\n")
        link = self.tmp / "statusline.sh"
        link.symlink_to(real)
        result, calls = self.launch("--ro", str(link))
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        self.assertIn(f"-v {real}:{link}:ro", run)

    def test_a_project_reached_through_a_link_is_named_at_launch(self):
        link = self.tmp / "project-link"
        link.symlink_to(self.project)
        result, calls = self.launch(cwd=link, PWD=str(link))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            f"the project directory is {self.project} (reached as {link})",
            result.stderr,
        )
        run = next(c for c in calls if c.startswith("run --rm"))
        self.assertIn(f"-v {self.project}:{self.project} ", run)

    def test_a_project_entered_directly_gets_no_such_line(self):
        result, _ = self.launch(PWD=str(self.project))
        self.assertNotIn("the project directory is", result.stderr)


class RunDirectories(OwLaunch):
    """A killed launcher leaves its run directory; the next launch of this install reaps it."""

    def leftover(self, pid: int) -> pathlib.Path:
        path = self.data / "run" / f"{SOME_HOST_ID}.{pid}.abc123"
        (path / "state" / "x").mkdir(parents=True)
        (path / "state" / "x" / "file").write_text("left behind")
        return path

    def test_a_dead_launchers_run_directory_is_removed(self):
        dead = self.leftover(DEAD_PID)
        self.launch()
        self.assertFalse(dead.exists())

    def test_a_read_only_leftover_is_still_removed(self):
        dead = self.leftover(DEAD_PID)
        (dead / "state" / "x").chmod(0o555)
        self.launch()
        self.assertFalse(dead.exists())

    def test_a_ps_that_cannot_run_keeps_every_run_directory(self):
        # A probe that cannot see this launcher cannot call another one dead.
        write_executable(self.bin_dir / "ps", ps_stub(usable=False))
        dead = self.leftover(DEAD_PID)
        self.launch()
        self.assertTrue(dead.exists())

    def test_a_live_launchers_run_directory_is_kept(self):
        live = self.leftover(LIVE_PID)
        self.launch()
        self.assertTrue(live.exists())

    def test_another_installs_run_directory_is_kept(self):
        foreign = self.data / "run" / f"otherhost.{DEAD_PID}.abc123"
        foreign.mkdir(parents=True)
        self.launch()
        self.assertTrue(foreign.exists())

    def test_this_launch_leaves_no_run_directory_behind(self):
        self.launch()
        self.assertEqual(list((self.data / "run").iterdir()), [])


class CleanupVerb(unittest.TestCase):
    """The cleanup verb against a stub docker and a stub ps, run from $HOME."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name).resolve()
        self.home = self.tmp / "home"
        self.data = self.tmp / "data"
        self.bin_dir = self.tmp / "bin"
        for d in (self.home, self.data, self.bin_dir):
            d.mkdir()
        (self.data / "host-id").write_text(f"{SOME_HOST_ID}\n")
        self.log = self.tmp / "docker.log"
        write_executable(self.bin_dir / "ps", ps_stub())

    def _run_cleanup(
        self, *flags: str, unlabeled: tuple[str, ...] = ()
    ) -> tuple["subprocess.CompletedProcess[str]", list[str]]:
        write_executable(self.bin_dir / "docker", docker_stub(unlabeled=unlabeled))
        env = {
            "PATH": f"{self.bin_dir}:{os.environ.get('PATH', '/usr/bin:/bin')}",
            "HOME": str(self.home),
            "CLAUDE_DEV_HOME": str(self.data),
            "DOCKER_LOG": str(self.log),
        }
        result = subprocess.run(
            [str(LAUNCHER), "cleanup", *flags],
            cwd=str(self.home),
            env=env,
            capture_output=True,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
        )
        calls = self.log.read_text().splitlines() if self.log.exists() else []
        return result, calls

    def test_cleanup_reaps_dead_launchers_and_prunes_by_label_only(self):
        result, calls = self._run_cleanup()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("cleanup done", result.stderr)
        self.assertIn(f"image prune -f --filter {IMAGE_LABEL}", calls)
        self.assertTrue(
            any(c.startswith(f"ps -a --filter {LAUNCHER_LABEL}") for c in calls),
            calls,
        )
        self.assertIn(f"rm -f {STALE_CONTAINER}", calls)
        self.assertNotIn(f"rm -f {LIVE_CONTAINER}", calls)
        unscoped = [c for c in calls if "prune" in c and IMAGE_LABEL not in c]
        self.assertEqual(unscoped, [])

    def test_cleanup_all_adds_one_engine_wide_prune_sparing_the_image(self):
        result, calls = self._run_cleanup("--all")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("cleanup --all done", result.stderr)
        self.assertIn(f"image prune -f --filter {IMAGE_LABEL}", calls)
        system_prunes = [c for c in calls if c.startswith("system prune")]
        self.assertEqual(
            system_prunes,
            ["system prune -a -f --volumes --filter label!=agent-dev.image"],
            calls,
        )

    def test_cleanup_all_names_exactly_one_spare_filter(self):
        # Docker spares an image only when it carries every label the label!=
        # filters name, so a filter per tool would spare no image at all.
        result, calls = self._run_cleanup("--all")
        self.assertEqual(result.returncode, 0, result.stderr)
        prune = next(c for c in calls if c.startswith("system prune"))
        self.assertEqual(prune.count("label!="), 1, prune)

    def test_cleanup_all_refuses_while_any_tool_image_is_unlabeled(self):
        # An image without the shared label is not spared by label!=, so the
        # verb refuses rather than prune a tool's current image: its own, or
        # the other tool's, which the same engine-wide prune would take.
        for tool in ("claude-dev", "opencode-dev", "vibe-dev"):
            with self.subTest(tool=tool):
                self.log.unlink(missing_ok=True)
                result, calls = self._run_cleanup(
                    "--all", unlabeled=(f"{tool}:latest",)
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(
                    f"{tool}:latest lacks the agent-dev.image label", result.stderr
                )
                self.assertIn(f"Run '{tool} update'", result.stderr)
                self.assertEqual([c for c in calls if c.startswith("system prune")], [])

    def test_a_ps_that_cannot_run_reaps_no_container(self):
        write_executable(self.bin_dir / "ps", ps_stub(usable=False))
        result, calls = self._run_cleanup()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([c for c in calls if c.startswith("rm -f")], [])


if __name__ == "__main__":
    unittest.main()
