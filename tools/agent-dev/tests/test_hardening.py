#!/usr/bin/env python3
"""Tests for the runtime hardening of a launch: the networks, the dropped privileges and the read-only mounts."""

import os
import pathlib
import re
import unittest

from agent_dev_profiles import PROFILES, Profile

from tests.support import a_command_world, write_executable

GIT_CONFIG_NAMES = ("config", "ignore", "attributes")
DROPPED_CAPABILITIES = "--cap-drop=ALL"
NO_NEW_PRIVILEGES = "--security-opt no-new-privileges:true"
PROXY_USER = "--user proxy"
INHIBIT_OPTION = "inhibit_ipv4"
INHIBIT_WARNING = "does not apply the inhibit_ipv4 network option"
REPORTS_AN_OLD_ENGINE = "echo 25.0.5"
REPORTS_NO_VERSION = "exit 1"


def engine_without_inhibit_stub() -> str:
    """Refuse the bridge option an older engine lacks; answer the subnet read."""
    return (
        "#!/usr/bin/env bash\n"
        'printf \'%s\\n\' "$*" >> "$DOCKER_LOG"\n'
        '[ "$1" = context ] && exit 1\n'
        f'case "$*" in *{INHIBIT_OPTION}*) exit 1;; esac\n'
        'if [ "$1" = network ] && [ "$2" = inspect ] && [ "$3" = -f ] && [[ "$4" == *Subnet* ]]; then\n'
        "  echo 172.30.0.0/16\n"
        "fi\n"
        "exit 0\n"
    )


def engine_stub_whose_version(answer: str) -> str:
    """Accept every call, the bridge option included, and answer `version` with the given shell line."""
    return (
        "#!/usr/bin/env bash\n"
        'printf \'%s\\n\' "$*" >> "$DOCKER_LOG"\n'
        '[ "$1" = context ] && exit 1\n'
        f'[ "$1" = version ] && {answer}\n'
        'if [ "$1" = network ] && [ "$2" = inspect ] && [ "$3" = -f ] && [[ "$4" == *Subnet* ]]; then\n'
        "  echo 172.30.0.0/16\n"
        "fi\n"
        "exit 0\n"
    )


ENGINE_VERBS = ("context", "exec", "image", "logs", "network", "ps", "rm", "run")


def engine_call(calls: list[str], prefix: str) -> str:
    """Return the logged call that starts with the prefix, with the lines a multi-line value added."""
    # A settings document delivered by environment variable may span lines.
    start = next(i for i, line in enumerate(calls) if line.startswith(prefix))
    tail = []
    for line in calls[start + 1 :]:
        if line.split(" ", 1)[0] in ENGINE_VERBS:
            break
        tail.append(line)
    return " ".join([calls[start], *tail])


def mount_specs(call: str) -> list[str]:
    """List the bind-mount specs of one logged engine call."""
    return re.findall(r"(?<= -v )\S+", call)


class Hardening(unittest.TestCase):
    """Every tool's session and proxy start confined, and every read-only share is mounted so."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)
        self.world.put_engine_on_path()

    def host_shares(self, profile: Profile) -> list[pathlib.Path]:
        """Create every read-only share the profile names, the git files and one operator mount."""
        git_files = [self.world.home / ".gitconfig"]
        git_files += [
            self.world.home / ".config" / "git" / name for name in GIT_CONFIG_NAMES
        ]
        shares = [self.world.tmp / "operator-assets"]
        for root in profile.roots:
            shares += [self.world.home / root.path / name for name in root.share_ro]
        for share in (*git_files, *shares):
            share.parent.mkdir(parents=True, exist_ok=True)
            if share in git_files or "." in share.name:
                share.write_text("")
            else:
                share.mkdir()
        return [*git_files, *shares]

    def assert_launches_hardened(self, profile: Profile) -> None:
        shares = self.host_shares(profile)
        result, calls = self.commands.launch(
            profile.command, "--ro", str(self.world.tmp / "operator-assets")
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        session_run = engine_call(calls, "run --rm ")
        proxy_run = engine_call(calls, "run -d ")
        session = re.search(r" --name (\S+) ", session_run)[1]

        internal = [c for c in calls if c.endswith(f" {session}-internal")]
        self.assertTrue(internal[0].startswith("network create --internal "), internal)
        self.assertEqual(
            re.findall(r"--network (\S+)", session_run), [f"{session}-internal"]
        )
        connected = [c for c in calls if c.startswith("network connect ")]
        self.assertEqual([c.split()[-1] for c in connected], [f"{session}-proxy"])

        self.assertIn(f" --user {os.getuid()}:{os.getgid()} ", session_run)
        self.assertIn(f" {PROXY_USER} ", proxy_run)
        for run in (session_run, proxy_run):
            self.assertIn(f" {DROPPED_CAPABILITIES} ", run)
            self.assertIn(f" {NO_NEW_PRIVILEGES} ", run)
            self.assertNotIn("--privileged", run)
            self.assertNotIn("--cap-add", run)
            self.assertNotIn("unconfined", run)

        session_mounts = mount_specs(session_run)
        for share in shares:
            self.assertIn(f"{share}:{share}:ro", session_mounts)
        proxy_mounts = mount_specs(proxy_run)
        self.assertEqual(len(proxy_mounts), 2, proxy_mounts)
        for name in ("squid.conf", "allowlist.txt"):
            self.assertTrue(
                any(
                    m.endswith(f"/etc/{profile.command}/{name}:ro")
                    for m in proxy_mounts
                ),
                proxy_mounts,
            )

    def test_a_claude_dev_launch_is_hardened(self):
        self.assert_launches_hardened(PROFILES["claude"])

    def test_an_opencode_dev_launch_is_hardened(self):
        self.assert_launches_hardened(PROFILES["opencode"])

    def test_a_vibe_dev_launch_is_hardened(self):
        self.assert_launches_hardened(PROFILES["vibe"])

    def test_a_codex_dev_launch_is_hardened(self):
        self.assert_launches_hardened(PROFILES["codex"])

    def test_an_engine_without_the_bridge_option_still_gets_an_internal_network(self):
        write_executable(self.world.stubs / "docker", engine_without_inhibit_stub())
        result, calls = self.commands.launch("claude-dev")
        self.assertEqual(result.returncode, 0, result.stderr)
        created = [
            c
            for c in calls
            if c.startswith("network create ") and c.endswith("-internal")
        ]
        self.assertEqual(len(created), 2, created)
        for call in created:
            self.assertIn(" --internal ", call)
        self.assertNotIn(INHIBIT_OPTION, created[1])
        self.assertIn(INHIBIT_WARNING, result.stderr)

    def test_an_older_engine_that_accepts_the_bridge_option_is_still_warned_about(self):
        write_executable(
            self.world.stubs / "docker",
            engine_stub_whose_version(REPORTS_AN_OLD_ENGINE),
        )
        result, _ = self.commands.launch("claude-dev")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(INHIBIT_WARNING, result.stderr)

    def test_an_engine_that_reports_no_version_and_takes_the_option_is_not_warned_about(
        self,
    ):
        write_executable(
            self.world.stubs / "docker", engine_stub_whose_version(REPORTS_NO_VERSION)
        )
        result, _ = self.commands.launch("claude-dev")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(INHIBIT_WARNING, result.stderr)


if __name__ == "__main__":
    unittest.main()
