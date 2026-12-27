"""What `delete` and a failing Parallels may do to a machine's keys."""

import contextlib
import io
import os
import pathlib
import signal
import tempfile
import unittest
from unittest import mock

import agent_vm
import agent_vm_config as config
import agent_vm_parallels as parallels
import agent_vm_ssh as ssh
import agent_vm_state as state
from agent_vm_show import Narrator, StepError

from tests.marks import parallel_safe

suite_mark = parallel_safe

VM_ID = "11111111-2222-3333-4444-555555555555"


class Terminal(io.StringIO):
    """An input a person types on."""

    def isatty(self):
        return True


class MacWithParallels:
    """The tool's folder with one built machine, and a stand-in for prlctl on PATH."""

    def __init__(self, test):
        scratch = tempfile.TemporaryDirectory()
        test.addCleanup(scratch.cleanup)
        self.root = pathlib.Path(scratch.name).resolve()
        self.program = self.root / "prlctl"
        path = f"{self.root}:{os.environ['PATH']}"
        patched = mock.patch.dict(os.environ, {"PATH": path})
        patched.start()
        test.addCleanup(patched.stop)
        paths = state.Paths(self.root / "tool", self.root / "lib")
        self.keys = paths.machine("box")
        state.Record(self.keys, VM_ID, "ssh-ed25519 AAAA", ["ready"]).write()
        machine = config.Machine("box", kind="parallels", vm="box")
        show = Narrator(self.root / "logs/x.log", self.root / "durations.json")
        test.addCleanup(show.close)
        machines = config.Machines("box", {"box": machine})
        self.tool = agent_vm.Tool(paths, machines, machine, show)

    def parallels_answers(self, script):
        self.program.write_text(f"#!/bin/sh\n{script}\n")
        self.program.chmod(0o755)

    def parallels_holds(self, vm_id, state_now="stopped"):
        """Let Parallels hold one VM named box, and note every call."""
        calls = self.root / "calls"
        calls.write_text("")
        held = f'"uuid": "{{{vm_id}}}", "ID": "{vm_id}", "name": "box"'
        held = f'[{{{held}, "Name": "box", "State": "{state_now}"}}]'
        self.parallels_answers(
            f'echo "$*" >> {calls}; [ $1 = list ] || exit 0; '
            f"if grep -q ^delete {calls}; then echo '[]'; "
            f"elif grep -q ^suspend {calls}; then echo '{held.replace(state_now, 'suspended')}'; "
            f"else echo '{held}'; fi"
        )
        return calls

    def half_built(self):
        state.Record(self.keys, VM_ID, "", []).write()

    def cleanup(self, typed):
        with (
            mock.patch("sys.stdin", Terminal(typed)),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            agent_vm.cleanup(self.tool, None)

    def delete(self, typed=None):
        source = io.StringIO() if typed is None else Terminal(typed)
        with (
            mock.patch("sys.stdin", source),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            agent_vm.delete(self.tool, None)


class Deletion(unittest.TestCase):
    def setUp(self):
        self.at = MacWithParallels(self)

    def test_a_failing_parallels_costs_no_key(self):
        self.at.parallels_answers("echo 'service is not running' >&2; exit 1")
        with self.assertRaisesRegex(StepError, "service is not running"):
            self.at.delete("y\n")
        self.assertTrue(self.at.keys.exists())

    def test_the_keys_of_a_vm_that_is_gone_stay_until_a_yes(self):
        self.at.parallels_answers("echo '[]'")
        self.at.delete("\n")
        self.assertTrue(self.at.keys.exists())
        self.at.delete("y\n")
        self.assertFalse(self.at.keys.exists())

    def test_no_terminal_means_no_deletion(self):
        self.at.parallels_answers("echo '[]'")
        with self.assertRaisesRegex(StepError, "terminal"):
            self.at.delete()
        self.assertTrue(self.at.keys.exists())

    def test_a_vm_of_the_same_name_with_another_id_is_left_alone(self):
        # Everything a deletion by name would need is there, the typed name too.
        self.at.half_built()
        calls = self.at.parallels_holds("99999999-2222-3333-4444-555555555555")
        self.at.delete("box\n")
        self.at.cleanup("y\n")
        self.assertNotRegex(calls.read_text(), "delete|stop")

    def test_the_vm_create_built_goes_after_its_name_was_typed(self):
        for act, typed in ((self.at.delete, "box\n"), (self.at.cleanup, "y\n")):
            with self.subTest(act=act.__name__):
                self.at.half_built()
                calls = self.at.parallels_holds(VM_ID)
                act(typed)
                self.assertRegex(calls.read_text(), f"(?m)^delete .*{VM_ID}")
                self.assertFalse(self.at.keys.exists())


class Foreign(unittest.TestCase):
    def test_a_vm_of_another_id_is_not_resized(self):
        at = MacWithParallels(self)
        other = '[{"ID": "{9}", "uuid": "{9}", "name": "box", "State": "stopped"}]'
        at.parallels_answers(
            f"echo \"$*\" >> {at.root}/calls; case $1 in list) echo '{other}';; esac"
        )
        with self.assertRaisesRegex(StepError, "not the one create built"):
            agent_vm.update(at.tool, None)
        self.assertNotIn("set", (at.root / "calls").read_text())

    def test_cleanup_keeps_the_keys_of_a_machine_reached_over_ssh(self):
        at = MacWithParallels(self)
        # Its entry in hosts.toml may be gone already.
        folder = at.tool.paths.machine("far")
        state.Record(folder, "", "", ["installed"]).write()
        self.assertEqual(agent_vm._half_built(at.tool), [])

    def test_a_changed_address_reaches_the_ssh_file_with_the_next_command(self):
        at = MacWithParallels(self)
        at.parallels_holds(VM_ID)
        at.tool.own_record()
        self.assertIn("Host box", at.tool.paths.ssh_config.read_text())


class Creation(unittest.TestCase):
    def owned_after(self, ending):
        """End `prlctl create` in some way, with a VM of the name there afterwards."""
        owned = []
        vm = parallels.Vm("box", lambda _text: None)
        with (
            mock.patch.object(
                parallels.Vm, "described", side_effect=[None, *[{"ID": VM_ID}] * 3]
            ),
            mock.patch.object(parallels.Vm, "_prlctl", side_effect=ending),
            self.assertRaises(type(ending)),
        ):
            vm.create(parallels.Size(4, 8, 64), owned.append)
        return owned

    def test_a_stop_while_parallels_creates_leaves_a_vm_cleanup_knows(self):
        self.assertEqual(self.owned_after(KeyboardInterrupt()), [VM_ID])

    def test_a_refused_creation_claims_no_vm_of_the_person(self):
        self.assertEqual(self.owned_after(StepError("the name is taken")), [])


class RestartingCheck(unittest.TestCase):
    def test_the_machine_keeps_running_without_a_yes(self):
        at = MacWithParallels(self)
        calls = at.parallels_holds(VM_ID)
        args = agent_vm.parser().parse_args(["check-protections", "--all"])
        with (
            mock.patch("sys.stdin", Terminal("n\n")),
            contextlib.redirect_stdout(io.StringIO()),
            self.assertRaisesRegex(StepError, "nothing was checked"),
        ):
            agent_vm.check_protections(at.tool, args)
        self.assertEqual(calls.read_text(), "")


class Stopping(unittest.TestCase):
    def setUp(self):
        self.at = MacWithParallels(self)

    def stopped(self, state_now, *options, claude=""):
        """Stop a VM in some state and return what Parallels was told."""
        calls = self.at.parallels_holds(VM_ID, state_now)
        args = agent_vm.parser().parse_args(["stop", *options])
        with (
            mock.patch.object(ssh.Admin, "plain", return_value=claude),
            mock.patch.object(parallels.Vm, "start"),
            mock.patch.object(parallels.Vm, "shut_down") as self.shut_down,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            agent_vm.stop(self.at.tool, args)
        return [x for x in calls.read_text().splitlines() if not x.startswith("list")]

    def test_it_suspends_a_running_vm(self):
        self.assertEqual(self.stopped("running"), ["suspend box"])

    def test_off_shuts_ubuntu_down(self):
        self.assertEqual(self.stopped("running", "--off"), [])
        self.shut_down.assert_called_once()

    def test_a_session_is_not_cut_off(self):
        # A suspended VM can hold one as well.
        cases = (("running", ()), ("running", ("--off",)), ("suspended", ("--off",)))
        for state_now, options in cases:
            with (
                self.subTest(state=state_now),
                self.assertRaisesRegex(StepError, "Claude is running"),
            ):
                self.stopped(state_now, *options, claude="4711")
            self.shut_down.assert_not_called()
            self.assertNotIn("suspend ", (self.at.root / "calls").read_text())

    def test_one_that_is_off_already_stays_so(self):
        for state_now in ("stopped", "suspended"):
            with self.subTest(state=state_now):
                self.assertEqual(self.stopped(state_now), [])


class Updating(unittest.TestCase):
    """What happens to the VM is replaced by a list of the steps taken."""

    def setUp(self):
        self.at, self.steps = MacWithParallels(self), []
        self.failing, self.tools_changed = False, True

    def _checks(self, _tool, verb):
        self.steps.append(f"checks {verb}")
        if self.failing:
            raise StepError("1 checks failed.")

    def run_it(self, act, typed="", installed="old", claude=""):
        def provision(_tool, *groups):
            self.steps += [name for group in groups for name in group]

        def plain(_admin, command, _source=None):
            return claude if "pgrep" in command else ""

        with (
            mock.patch("sys.stdin", Terminal(typed)),
            mock.patch.object(agent_vm, "_installed_id", return_value=installed),
            mock.patch.object(agent_vm, "_wanted_id", return_value="new"),
            mock.patch.object(agent_vm, "_show_policy_changes", return_value=False),
            mock.patch.object(agent_vm, "provision", provision),
            mock.patch.object(agent_vm, "personal"),
            mock.patch.object(
                agent_vm, "_tools_changed", return_value=self.tools_changed
            ),
            mock.patch.object(agent_vm, "checks", self._checks),
            mock.patch.object(agent_vm, "_snapshot"),
            mock.patch.object(agent_vm, "_resize"),
            mock.patch.object(
                agent_vm, "boot_test", lambda _tool: self.steps.append("boot test")
            ),
            mock.patch.object(agent_vm.Tool, "reach"),
            mock.patch.object(ssh.Admin, "plain", plain),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            act(self.at.tool)

    def update(self, *options, **about):
        self.at.parallels_holds(VM_ID, "running")
        args = agent_vm.parser().parse_args(["update", *options])
        self.run_it(lambda tool: agent_vm.update(tool, args), **about)

    def test_changed_settings_come_over_only_after_a_yes(self):
        self.run_it(agent_vm.offer_update, "n\n")
        self.run_it(agent_vm.offer_update, installed="new")
        self.assertEqual(self.steps, [])
        self.run_it(agent_vm.offer_update, "y\n")
        # A new version of a build tool is among the changes the offer names.
        self.assertIn("toolchains", self.steps)

    def test_a_changed_policy_alone_downloads_no_tool(self):
        self.tools_changed = False
        self.run_it(agent_vm.offer_update, "y\n")
        self.assertIn("proxy", self.steps)
        self.assertIn("rules", self.steps)
        self.assertNotIn("toolchains", self.steps)
        self.assertNotIn("claude", self.steps)

    def test_after_an_unfinished_update_a_session_needs_the_protections(self):
        self.run_it(agent_vm.offer_update, "n\n", installed="")
        self.assertEqual(self.steps, ["checks protections"])
        self.failing = True
        with self.assertRaisesRegex(StepError, "checks failed"):
            self.run_it(agent_vm.offer_update, "n\n", installed="")

    def test_the_last_snapshot_goes_only_after_an_update_that_passed(self):
        held = {"{1}": agent_vm.SNAPSHOT_UPDATE, "{2}": agent_vm.SNAPSHOT_BASE}
        with (
            mock.patch.object(parallels.Vm, "snapshots", return_value=held),
            mock.patch.object(parallels.Vm, "drop_snapshot") as drop,
        ):
            self.failing = True
            with self.assertRaises(StepError):
                self.update("--all")
            drop.assert_not_called()
            self.failing = False
            self.update("--all")
            drop.assert_called_once_with("{1}")

    def test_a_failed_check_leaves_the_update_unfinished(self):
        self.failing = True
        with self.assertRaisesRegex(StepError, "checks failed"):
            self.update()
        self.assertNotIn("record", self.steps)
        self.failing = False
        self.update()
        self.assertEqual(self.steps[-2:], ["checks all", "record"])

    def test_a_new_ubuntu_is_started_with_a_broken_firewall(self):
        self.update()
        self.assertNotIn("boot test", self.steps)
        self.update("--all")
        self.assertIn("boot test", self.steps)

    def test_a_new_ubuntu_waits_for_the_end_of_a_session(self):
        with self.assertRaisesRegex(StepError, "Claude is running"):
            self.update("--all", claude="4711")
        self.assertEqual(self.steps, [])


class Ending(unittest.TestCase):
    def setUp(self):
        for name in agent_vm.ENDINGS:
            self.addCleanup(signal.signal, name, signal.getsignal(name))
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            agent_vm.main(["--help"])

    def test_a_closed_terminal_stops_once_and_never_the_restoring(self):
        with self.assertRaises(KeyboardInterrupt):
            signal.raise_signal(signal.SIGHUP)
        signal.raise_signal(signal.SIGHUP)
        signal.raise_signal(signal.SIGTERM)

    def test_project_files_keep_the_persons_permissions(self):
        mask = os.umask(0o022)
        self.addCleanup(os.umask, mask)
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            agent_vm.main(["--help"])
        self.assertEqual(os.umask(0o022), 0o022)


class Description(unittest.TestCase):
    def setUp(self):
        self.at = MacWithParallels(self)

    def test_only_a_list_without_the_vm_means_there_is_none(self):
        vm = parallels.Vm("box", lambda _text: None)
        self.at.parallels_answers("echo '[]'")
        self.assertIsNone(vm.described())
        self.at.parallels_answers("exit 1")
        with self.assertRaises(StepError):
            vm.described()

    def test_a_vm_is_found_by_its_id_in_any_spelling(self):
        listed = f'[{{"uuid": "{{{VM_ID.upper()}}}", "name": "renamed"}}]'
        self.at.parallels_answers(f"echo '{listed}'")
        vm = parallels.Vm(VM_ID, lambda _text: None)
        self.assertEqual((vm.described() or {}).get("name"), "renamed")


if __name__ == "__main__":
    unittest.main()
