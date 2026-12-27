import io
import json
import pathlib
import tarfile
import tempfile
import unittest

import agent_vm_config as config
import agent_vm_state as state
from agent_vm_show import StepError

from tests.marks import parallel_safe

suite_mark = parallel_safe


class ToolFolder:
    """The tool's folder and a person's home."""

    def __init__(self, test):
        scratch = tempfile.TemporaryDirectory()
        test.addCleanup(scratch.cleanup)
        self.root = pathlib.Path(scratch.name).resolve()
        self.claude = self.root / ".claude"
        self.claude.mkdir()
        self.said = []

    def personal(self, *, copy_hooks=False):
        return state.personal_files(
            self.root, copy_hooks=copy_hooks, say=self.said.append
        )


class PersonalSettings(unittest.TestCase):
    def setUp(self):
        self.at = ToolFolder(self)

    def settings(self, **options):
        return json.loads(self.at.personal(**options)[state.CHOSEN_SETTINGS][0])

    def write_settings(self):
        held = {
            "model": "opus",
            "theme": "dark",
            "env": {"TOKEN": "x"},
            "permissions": {"allow": ["Bash"]},
            "sandbox": {"enabled": False},
            "apiKeyHelper": "x",
            "hooks": {"Stop": [{"command": f"{self.at.root}/.claude/hooks/x.sh"}]},
        }
        (self.at.claude / "settings.json").write_text(json.dumps(held))

    def test_only_the_model_and_the_theme_travel(self):
        self.write_settings()
        self.assertEqual(self.settings(), {"model": "opus", "theme": "dark"})

    def test_hooks_travel_when_the_policy_says_so_with_the_vms_paths(self):
        self.write_settings()
        hooks = self.settings(copy_hooks=True)["hooks"]
        self.assertEqual(hooks["Stop"][0]["command"], "/home/dev/.claude/hooks/x.sh")

    def test_a_login_and_unnamed_files_stay(self):
        for name in (".credentials.json", "history.jsonl", "projects/a.jsonl"):
            path = self.at.claude / name
            path.parent.mkdir(exist_ok=True)
            path.write_text("private")
        self.assertEqual(set(self.at.personal()), {state.CHOSEN_SETTINGS})

    def test_a_link_out_of_the_settings_is_not_followed(self):
        secret = self.at.root / ".ssh"
        secret.mkdir()
        (secret / "id").write_text("key")
        skills = self.at.claude / "skills"
        skills.mkdir()
        (skills / "folder").symlink_to(secret)
        (skills / "file").symlink_to(secret / "id")
        (self.at.claude / "CLAUDE.md").symlink_to(secret / "id")
        self.assertEqual(set(self.at.personal()), {state.CHOSEN_SETTINGS})
        self.assertEqual(len(self.at.said), 3)

    def test_a_skill_linked_from_the_shared_folder_travels_as_a_file(self):
        shared = self.at.root / ".agents/skills/tidy"
        shared.mkdir(parents=True)
        (shared / "SKILL.md").write_text("tidy")
        (self.at.claude / "skills").mkdir()
        (self.at.claude / "skills/tidy").symlink_to(shared)
        (shared / "again").symlink_to(shared)
        self.assertEqual(self.at.personal()["skills/tidy/SKILL.md"][0], b"tidy")


class SshFiles(unittest.TestCase):
    def setUp(self):
        self.at = ToolFolder(self)

    def written(self, home, **machine):
        paths = state.Paths(home, home / "lib")
        entry = config.Machine("box", **machine)
        record = state.Record(paths.machine("box"), "id", "ssh-ed25519 AAAA")
        record.write()
        state.write_ssh_files(paths, config.Machines("box", {"box": entry}))
        return paths, paths.ssh_config.read_text()

    def test_a_connection_uses_its_own_key_and_a_known_host_only(self):
        _, text = self.written(self.at.root / "tool", kind="parallels", vm="My VM")
        for line in (
            "StrictHostKeyChecking yes",
            "IdentityAgent none",
            "IdentitiesOnly yes",
            "ForwardAgent no",
            "connect.py 'My VM'",
        ):
            with self.subTest(line=line):
                self.assertIn(line, text)

    def test_a_folder_with_a_space_or_a_percent_sign_stays_one_path(self):
        _, text = self.written(
            self.at.root / "a b%h", kind="ssh", address="box.example.com"
        )
        self.assertIn('a b%%h/machines/box/dev"', text)
        self.assertIn("HostName box.example.com", text)

    def test_the_host_key_is_known_under_the_name_gateway_uses(self):
        paths, _ = self.written(self.at.root / "tool", kind="parallels", vm="x")
        known = (paths.machine("box") / "known_hosts").read_text().splitlines()
        self.assertEqual([k.split()[0] for k in known], ["box", "[box]:0"])

    def test_a_changed_address_replaces_the_old_one(self):
        self.written(self.at.root / "tool", kind="ssh", address="old.example.com")
        paths, text = self.written(
            self.at.root / "tool", kind="ssh", address="new.example.com"
        )
        self.assertNotIn("old.example.com", text)
        self.assertEqual(paths.ssh_config.stat().st_mode & 0o077, 0)

    def test_a_record_that_lacks_a_field_is_named(self):
        folder = self.at.root / "box"
        folder.mkdir()
        for text in ('{"vm_id": "id"}', "[]"):
            with self.subTest(text=text):
                (folder / "machine.json").write_text(text)
                with self.assertRaisesRegex(StepError, "machine.json"):
                    state.Record.read(folder)

    def test_the_records_folder_is_closed_to_others(self):
        paths, _ = self.written(self.at.root / "tool", kind="parallels", vm="x")
        self.assertEqual(paths.machine("box").stat().st_mode & 0o077, 0)


class Archive(unittest.TestCase):
    def test_it_names_no_person_of_the_mac(self):
        out = io.BytesIO()
        state.write_tar({"b": b"2", "a": b"1"}, out)
        with tarfile.open(fileobj=out) as archive:
            entries = archive.getmembers()
        self.assertEqual([e.name for e in entries], ["a", "b"])
        self.assertEqual({(e.uid, e.uname, e.mtime) for e in entries}, {(0, "", 0)})
