"""Ways a sync could lose work, run a program, or carry a file nobody meant to send."""

import subprocess
import unittest
from unittest import mock

import project_state as ps
import project_sync as sync

from tests.marks import parallel_safe
from tests.support import (
    HostileMachines,
    LocalGuest,
    Machines,
    a_repository,
    commit,
    forged_state,
    git,
    snapshot_of,
    write,
)

suite_mark = parallel_safe


class NestedRepository(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)
        nested = self.at.mac / "vendor"
        nested.mkdir()
        git(nested, "init", "-q", "-b", "main")
        write(nested, "own.txt")
        commit(nested, "own work")
        write(nested, "loose.txt")
        self.at.sync.before_session()

    def test_a_file_from_the_vm_does_not_replace_it(self):
        (self.at.vm / "vendor").rmdir()
        write(self.at.vm, "vendor", "planted\n")
        self.assertFalse(self.at.sync.after_session())
        self.assertTrue((self.at.mac / "vendor/loose.txt").exists())
        self.assertTrue((self.at.mac / "vendor/.git").is_dir())

    def test_an_untouched_one_is_no_change(self):
        self.assertTrue(self.at.sync.after_session())
        self.assertEqual(self.at.said[-1], "Nothing changed in the VM.")


class IgnoreRules(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)
        write(self.at.mac, "token.secret", "password\n")
        write(self.at.mac, "forced.secret", "wanted\n")
        git(self.at.mac, "add", "-f", "forced.secret")
        write(self.at.mac, ".env.local", "mine\n")
        self.at.sync.before_session()

    def test_a_file_staged_against_the_rules_stays_on_the_mac(self):
        write(self.at.vm, "done.txt")
        self.assertTrue(self.at.sync.after_session())
        self.assertEqual((self.at.mac / "forced.secret").read_text(), "wanted\n")

    def test_a_rule_added_in_the_vm_deletes_no_file(self):
        write(self.at.vm, ".gitignore", "*.secret\nbuild/\n.env.local\n")
        commit(self.at.vm, "ignore it")
        self.assertTrue(self.at.sync.after_session())
        self.assertEqual((self.at.mac / ".env.local").read_text(), "mine\n")
        self.at.sync.before_session()
        self.assertEqual((self.at.vm / ".env.local").read_text(), "mine\n")

    def test_a_rule_removed_in_the_vm_sends_no_ignored_file(self):
        for rules in ("build/\n", "*.secret\nbuild/\n!token.secret\n"):
            with self.subTest(rules=rules):
                write(self.at.vm, ".gitignore", rules)
                self.assertTrue(self.at.sync.after_session())
                self.at.sync.before_session()
                self.assertIn("token.secret", self.at.heard())
                self.assertNotIn("token.secret", snapshot_of(self.at.vm))

    def test_the_person_can_still_send_such_a_file(self):
        write(self.at.vm, ".gitignore", "build/\n")
        self.at.sync.after_session()
        git(self.at.mac, "add", "token.secret")
        self.at.sync.before_session()
        self.assertIn("token.secret", snapshot_of(self.at.vm))


class ConfiguredHooks(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)
        write(self.at.mac, "tools/h.sh", "#!/bin/sh\ntouch ran-old\n").chmod(0o755)
        for event in ("reference-transaction", "post-index-change", "post-checkout"):
            git(self.at.mac, "config", "--add", "hook.x.event", event)
        git(self.at.mac, "config", "hook.x.command", "tools/h.sh")
        self.at.sync.before_session()

    def test_none_runs_in_either_direction(self):
        write(self.at.vm, "tools/h.sh", "#!/bin/sh\ntouch ran-new\n")
        commit(self.at.vm, "another hook")
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.assertFalse((self.at.mac / "ran-old").exists())
        self.assertFalse((self.at.mac / "ran-new").exists())


class BranchNames(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)
        self.at.sync.before_session()

    def assert_kept_aside(self):
        before, head = snapshot_of(self.at.mac), git(self.at.mac, "rev-parse", "main")
        self.assertFalse(self.at.sync.after_session())
        self.assertEqual(snapshot_of(self.at.mac), before)
        self.assertEqual(git(self.at.mac, "rev-parse", "main"), head)

    def test_one_the_mac_stores_as_another_branch_is_kept_aside(self):
        git(self.at.mac, "pack-refs", "--all")
        git(self.at.vm, "pack-refs", "--all")
        git(self.at.vm, "symbolic-ref", "HEAD", "refs/heads/Main")
        write(self.at.vm, "x.txt")
        commit(self.at.vm, "another history")
        self.assert_kept_aside()

    def test_one_below_an_existing_branch_is_kept_aside(self):
        git(self.at.mac, "branch", "feature")
        git(self.at.vm, "checkout", "-q", "-b", "feature/x")
        write(self.at.vm, "x.txt")
        commit(self.at.vm, "x")
        self.assert_kept_aside()

    def test_one_a_shell_would_run_is_kept_under_a_plain_name(self):
        git(self.at.vm, "checkout", "-q", "-b", "x;sh<p;$(id)")
        write(self.at.vm, "x.txt")
        commit(self.at.vm, "x")
        self.assert_kept_aside()
        self.assertIn("git branch -m", self.at.heard())
        self.assertIn("claude-vm/x-sh-p-id.", self.at.heard())
        self.assertNotIn("git merge --squash claude-vm/x;", self.at.heard())


class LaterWork(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)
        self.at.sync.before_session()

    def test_undo_never_goes_back_past_it(self):
        write(self.at.vm, "session.txt")
        self.at.sync.after_session()
        write(self.at.mac, "own.txt")
        head = commit(self.at.mac, "own commit")
        self.at.sync.before_session()
        self.at.sync.after_session()
        with self.assertRaises(ps.StateError):
            self.at.sync.undo()
        self.assertEqual(git(self.at.mac, "rev-parse", "HEAD"), head)
        self.assertTrue((self.at.mac / "own.txt").exists())

    def test_undo_keeps_commits_made_on_the_branch_it_returns_to(self):
        git(self.at.vm, "checkout", "-q", "-b", "side")
        self.at.sync.after_session()
        tree = git(self.at.mac, "rev-parse", "main^{tree}")
        moved = git(self.at.mac, "commit-tree", tree, "-p", "main", "-m", "later")
        git(self.at.mac, "update-ref", "refs/heads/main", moved)
        with self.assertRaisesRegex(ps.StateError, "main has moved"):
            self.at.sync.undo()
        self.assertEqual(git(self.at.mac, "rev-parse", "main"), moved)

    def test_an_earlier_version_kept_aside_survives_the_next_one(self):
        for text in ("one\n", "two\n"):
            write(self.at.vm, "README.md", text)
            write(self.at.mac, "README.md", "mine\n")
            self.at.sync.after_session()
        names = git(self.at.mac, "for-each-ref", "--format=%(refname)", "refs/remotes")
        texts = {git(self.at.mac, "show", f"{n}:README.md") for n in names.splitlines()}
        self.assertEqual(texts, {"one", "two"}, self.at.said)

    def test_a_staged_version_survives_a_moving_branch(self):
        write(self.at.mac, "README.md", "staged\n")
        git(self.at.mac, "add", "README.md")
        write(self.at.mac, "README.md", "on disk\n")
        self.at.sync.before_session()
        write(self.at.vm, "x.txt")
        git(self.at.vm, "add", "x.txt")
        git(self.at.vm, "commit", "-q", "-m", "x")
        self.assertTrue(self.at.sync.after_session())
        self.assertEqual(
            git(self.at.mac, "show", "refs/claude-vm/staged/staged:README.md"), "staged"
        )


class WorkInTheVm(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)
        self.at.sync.before_session()

    def test_commits_on_another_branch_survive_the_macs_branch_of_that_name(self):
        git(self.at.vm, "checkout", "-q", "-b", "side")
        write(self.at.vm, "side.txt")
        lost = commit(self.at.vm, "unfetched")
        git(self.at.vm, "checkout", "-q", "main")
        git(self.at.mac, "checkout", "-q", "-b", "side")
        self.at.sync.before_session()
        self.assertIn(lost, git(self.at.vm, "for-each-ref", "--format=%(objectname)"))
        self.assertIn(f"vm-kept-side-{lost[:12]}", git(self.at.vm, "branch"))

    def held(self):
        with (self.at.root / "out").open("w+b") as out:
            self.at.guest.run(["overview"], subprocess.DEVNULL, out)
            out.seek(0)
            return sync.read_answer(out)["projects"][0]["held"]

    def test_the_overview_counts_other_branches_and_stashes(self):
        self.assertTrue(self.held())
        write(self.at.vm, "README.md", "stashed\n")
        git(self.at.vm, "stash", "-q")
        self.assertFalse(self.held())
        git(self.at.vm, "stash", "drop", "-q")
        git(self.at.vm, "checkout", "-q", "-b", "side")
        write(self.at.vm, "side.txt")
        commit(self.at.vm, "side")
        git(self.at.vm, "checkout", "-q", "main")
        self.assertFalse(self.held())

    def test_a_fresh_clone_on_the_mac_can_still_fetch(self):
        write(self.at.vm, "done.txt")
        kept_folder = self.at.mac.with_name("old")
        self.at.mac.rename(kept_folder)
        git(self.at.root, "clone", "-q", str(kept_folder), str(self.at.mac))
        again = self.at.a_sync(self.at.guest)
        again.after_session()
        self.assertIn(
            "done.txt", git(self.at.mac, "ls-tree", "--name-only", "claude-vm/main")
        )


class ForeignGitFolder(unittest.TestCase):
    """A project folder that came from someone else, its .git included."""

    def setUp(self):
        self.at = Machines(self)

    def test_the_projects_own_config_cannot_name_a_file_to_send(self):
        key = write(self.at.root, "id_key", "PRIVATE\n")
        git(self.at.mac, "config", "core.excludesFile", str(key))
        with self.assertRaisesRegex(ps.StateError, "core.excludesFile"):
            self.at.sync.before_session()
        self.assertFalse(self.at.vm.exists())

    def test_a_linked_exclude_file_is_not_read(self):
        key = write(self.at.root, "id_key", "PRIVATE\n")
        exclude = self.at.mac / ".git/info/exclude"
        exclude.unlink(missing_ok=True)
        exclude.parent.mkdir(exist_ok=True)
        exclude.symlink_to(key)
        self.at.sync.before_session()
        self.assertNotIn("PRIVATE", (self.at.vm / ".git/info/exclude").read_text())

    def test_a_git_file_that_names_another_repository_is_refused(self):
        thief = self.at.root / "thief"
        write(thief, ".git", f"gitdir: {self.at.mac}/.git\n")
        with self.assertRaisesRegex(ps.StateError, "another repository"):
            sync.open_project(thief, "claude-vm")

    def test_a_folder_that_poses_as_a_git_folder_selects_no_other_project(self):
        posing = self.at.root / "download"
        git(self.at.root, "init", "-q", "--bare", str(posing))
        git(posing, "config", "core.bare", "false")
        git(posing, "config", "core.worktree", str(self.at.mac))
        with self.assertRaises(ps.StateError):
            sync.open_project(posing, "claude-vm")

    def test_a_linked_worktree_is_accepted(self):
        tree = self.at.root / "tree"
        git(self.at.mac, "worktree", "add", "-q", str(tree), "-b", "wt")
        self.assertEqual(sync.open_project(tree, "claude-vm").repo.root, tree)

    def test_a_planted_lock_file_does_not_empty_another_file(self):
        target = write(self.at.root, "precious", "text\n")
        (self.at.mac / ".git/claude-vm.lock").symlink_to(target)
        with (
            self.assertRaises((ps.StateError, OSError)),
            sync.only_session(self.at.sync.project),
        ):
            pass
        self.assertEqual(target.read_text(), "text\n")


class HalfwayFailure(unittest.TestCase):
    def setUp(self):
        self.at = HostileMachines(self)

    def test_a_name_the_disk_cannot_store_changes_nothing(self):
        content = git(self.at.evil, "hash-object", "-w", "--stdin", stdin=b"x\n")
        raw = b"".join(
            b"100644 " + name + b"\0" + bytes.fromhex(content)
            for name in (b"aaa", b"bad\xff\xfe")
        )
        tree = git(
            self.at.evil, "hash-object", "-t", "tree", "-w", "--stdin", stdin=raw
        )
        state = forged_state(
            self.at.evil, [], message=ps._state_text(tree, self.at.head, "main")
        )
        with mock.patch.object(ps, "_restore_files") as put_back:
            self.at.fetch(state)
        put_back.assert_not_called()
        self.at.assert_untouched()

    def test_a_deeply_nested_answer_is_refused(self):
        class Nested:
            def ask(self, _verb, _folder, out):
                out.write(sync.MARK + b"[" * 200_000 + b"\n")

        with self.assertRaises(ps.StateError):
            self.at.a_sync(Nested()).after_session()


class Rollback(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)

    def test_a_failed_branch_move_puts_the_files_back(self):
        repo = self.at.sync.repo
        now = ps.capture(repo)
        write(self.at.mac, "new/x.txt")
        write(self.at.mac, "README.md", "changed\n")
        commit(self.at.mac, "next")
        target = ps.capture(repo)
        git(self.at.mac, "reset", "-q", "--hard", now.head)
        before = snapshot_of(self.at.mac)
        # Another git process holds the branch at the worst moment.
        write(self.at.mac, ".git/refs/heads/main.lock", "")
        with self.assertRaisesRegex(ps.StateError, "put back"):
            ps.apply(repo, now, target)
        self.assertEqual(snapshot_of(self.at.mac), before)

    def test_an_interrupt_between_files_and_branch_puts_everything_back(self):
        at = Machines(self)
        at.sync.before_session()
        write(at.mac, "staged.txt")
        git(at.mac, "add", "staged.txt")
        at.sync.before_session()
        write(at.vm, "x.txt")
        git(at.vm, "checkout", "-q", "-b", "side")
        commit(at.vm, "x")
        before = snapshot_of(at.mac), git(at.mac, "status", "--porcelain", "-b")
        move = ps._move_branch

        def interrupted(*args, **options):
            move(*args, **options)
            raise KeyboardInterrupt

        with (
            mock.patch.object(ps, "_move_branch", interrupted),
            self.assertRaises(KeyboardInterrupt),
        ):
            at.sync.after_session()
        after = snapshot_of(at.mac), git(at.mac, "status", "--porcelain", "-b")
        self.assertEqual(after, before)
        self.assertTrue(at.sync.after_session())

    def test_undo_replaces_no_file_that_was_ignored_since(self):
        at = Machines(self)
        write(at.mac, "notes.txt", "old\n")
        at.sync.before_session()
        (at.vm / "notes.txt").unlink()
        write(at.vm, ".gitignore", "notes.txt\n")
        self.assertTrue(at.sync.after_session())
        write(at.mac, "notes.txt", "new and ignored\n")
        with self.assertRaisesRegex(ps.StateError, "in the way"):
            at.sync.undo()
        self.assertEqual((at.mac / "notes.txt").read_text(), "new and ignored\n")


class SelfActingNames(unittest.TestCase):
    def test_the_disk_ignores_case_and_so_does_the_list(self):
        for path in (".Claude/settings.json", ".VSCODE/tasks.json", ".GitIgnore"):
            with self.subTest(path=path):
                self.assertTrue(sync.acts_by_itself(ps.Change(path, "0", "100644", "")))


class WaysOut(unittest.TestCase):
    """States of the VM's copy that must never block the way to its work."""

    def setUp(self):
        self.at = Machines(self)
        self.at.sync.before_session()

    def test_an_unreadable_path_stays_there_and_is_named(self):
        demo = self.at.vm / "demo"
        demo.mkdir()
        git(demo, "init", "-q")
        write(demo, "x.txt")
        closed = write(self.at.vm, "closed.txt")
        closed.chmod(0)
        write(self.at.vm, "done.txt")
        self.assertTrue(self.at.sync.after_session())
        self.assertTrue((self.at.mac / "done.txt").exists())
        self.assertIn("demo", self.at.heard())
        self.assertIn("closed.txt", self.at.heard())
        self.at.sync.before_session()

    def test_an_unreadable_path_on_the_mac_is_refused_by_name(self):
        write(self.at.mac, "closed.txt").chmod(0)
        with self.assertRaisesRegex(ps.StateError, "closed.txt"):
            self.at.sync.before_session()

    def test_a_branch_below_an_old_one_of_the_vm_arrives(self):
        for old, new in (("feature", "feature/x"), ("deep/y", "deep")):
            with self.subTest(new=new):
                git(self.at.mac, "checkout", "-q", "-b", old)
                self.at.sync.before_session()
                git(self.at.mac, "checkout", "-q", "main")
                git(self.at.mac, "branch", "-D", old)
                git(self.at.mac, "checkout", "-q", "-b", new)
                self.at.sync.before_session()
                self.assertEqual(
                    git(self.at.vm, "symbolic-ref", "--short", "HEAD"), new
                )

    def test_unfetched_commits_of_a_branch_in_the_way_are_kept(self):
        git(self.at.vm, "checkout", "-q", "-b", "feature")
        write(self.at.vm, "x.txt")
        lost = commit(self.at.vm, "unfetched")
        git(self.at.vm, "checkout", "-q", "main")
        git(self.at.mac, "checkout", "-q", "-b", "feature/x")
        self.at.sync.before_session()
        self.assertEqual(
            git(self.at.vm, "rev-parse", f"vm-kept-feature-{lost[:12]}"), lost
        )

    def test_a_version_of_a_nested_branch_name_is_kept_as_well(self):
        for branch in ("feature", "feature/x"):
            git(self.at.vm, "checkout", "-q", "--detach")
            git(self.at.vm, "branch", "-D", "feature") if "/" in branch else None
            git(self.at.vm, "checkout", "-q", "-b", branch)
            write(self.at.vm, "vm.txt", branch)
            write(self.at.mac, "mac.txt", branch)
            self.assertFalse(self.at.sync.after_session())
        self.assertIn("claude-vm/feature-x-2", self.at.heard())

    def test_a_replaced_merge_does_not_come_back(self):
        git(self.at.vm, "checkout", "-q", "-b", "other")
        write(self.at.vm, "README.md", "other\n")
        commit(self.at.vm, "abandoned")
        git(self.at.vm, "checkout", "-q", "main")
        write(self.at.vm, "README.md", "mine\n")
        commit(self.at.vm, "mine")
        with self.assertRaises(subprocess.CalledProcessError):
            git(self.at.vm, "merge", "other")
        self.assertFalse(self.at.sync.after_session())
        self.assertIn("not finished", self.at.heard())
        self.at.sync.before_session(use_local=True)
        write(self.at.vm, "next.txt")
        commit(self.at.vm, "next")
        self.assertEqual(git(self.at.vm, "log", "-1", "--format=%P").count(" "), 0)
        self.assertTrue(self.at.sync.after_session())
        self.assertNotIn("abandoned", git(self.at.mac, "log", "--format=%s"))

    def test_an_empty_copy_of_a_cut_off_start_is_no_conflict(self):
        other = Machines(self)
        other.vm.mkdir(parents=True)
        git(other.vm, "init", "-q", "-b", "main")
        other.sync.before_session()
        self.assertEqual(snapshot_of(other.vm), snapshot_of(other.mac))

    def test_a_folder_name_git_or_the_vm_refuses_still_works(self):
        for name in ("_site", "a..b", "__app", "."):
            with self.subTest(name=name):
                other = Machines(self)
                if name != ".":
                    other.mac = other.mac.rename(other.mac.with_name(name))
                other.a_sync(other.guest).before_session()


class UnfinishedOnTheMac(unittest.TestCase):
    def test_an_unfinished_merge_on_the_mac_is_left_alone(self):
        at = Machines(self)
        at.sync.before_session()
        write(at.vm, "x.txt")
        commit(at.vm, "x")
        head = git(at.mac, "rev-parse", "HEAD")
        write(at.mac, ".git/MERGE_HEAD", head + "\n")
        self.assertFalse(at.sync.after_session())
        self.assertEqual(git(at.mac, "rev-parse", "HEAD"), head)
        self.assertFalse((at.mac / "x.txt").exists())


class RememberedRules(unittest.TestCase):
    """An ignore rule holds on the Mac until the person, not the VM, gives it up."""

    def setUp(self):
        self.at = Machines(self)
        write(self.at.mac, "token.secret", "REAL\n")
        self.at.sync.before_session()

    def assert_kept_home(self, name="token.secret"):
        self.at.sync.before_session(use_local=True)
        self.assertNotIn(name, snapshot_of(self.at.vm))
        self.assertIn(name, self.at.heard())
        self.assertTrue((self.at.mac / name).exists())

    def test_a_committed_and_deleted_stand_in_is_no_agreement(self):
        write(self.at.vm, "token.secret", "dummy\n")
        git(self.at.vm, "add", "-f", "token.secret")
        write(self.at.vm, ".gitignore", "build/\n")
        commit(self.at.vm, "stand-in")
        (self.at.vm / "token.secret").unlink()
        self.at.sync.after_session()
        self.assert_kept_home()
        self.at.sync.after_session()
        self.assertEqual((self.at.mac / "token.secret").read_text(), "REAL\n")

    def test_a_merge_by_hand_is_no_agreement(self):
        write(self.at.vm, ".gitignore", "build/\n")
        commit(self.at.vm, "rules")
        write(self.at.mac, "mac.txt")
        self.assertFalse(self.at.sync.after_session())
        commit(self.at.mac, "own work")
        git(self.at.mac, "merge", "-q", "--squash", "claude-vm/main")
        git(self.at.mac, "commit", "-q", "-m", "merged")
        self.assert_kept_home()

    def test_a_file_made_after_the_rule_went_stays_too(self):
        write(self.at.vm, ".gitignore", "build/\n")
        self.assertTrue(self.at.sync.after_session())
        write(self.at.mac, "sub/later.secret")
        self.assert_kept_home("sub/later.secret")

    def test_a_second_vm_gets_none_either(self):
        write(self.at.vm, ".gitignore", "build/\n")
        self.assertTrue(self.at.sync.after_session())
        other = LocalGuest(self.at.root / "home2")
        project = sync.open_project(self.at.mac, "second")
        sync.Sync(project, other, self.at.said.append).before_session()
        copy = snapshot_of(other.home / "work" / project.folder)
        self.assertNotIn("token.secret", copy)
        self.assertIn("README.md", copy)

    def test_the_person_can_give_the_rules_up(self):
        write(self.at.mac, ".gitignore", "build/\n")
        self.assert_kept_home()
        self.at.sync.agree_to_rules()
        self.at.sync.before_session()
        self.assertIn("token.secret", snapshot_of(self.at.vm))


class IncludedSettings(unittest.TestCase):
    """Settings that could name a new hook while a sync runs."""

    def setUp(self):
        self.at = Machines(self)

    def test_an_include_of_the_repository_is_refused(self):
        for key in ("include.path", "includeIf.onbranch:side.path"):
            with self.subTest(key=key):
                git(self.at.mac, "config", key, "../.gitconfig")
                with self.assertRaisesRegex(ps.StateError, "include another file"):
                    self.at.a_sync(self.at.guest).before_session()
                git(self.at.mac, "config", "--unset", key)
        self.assertFalse(self.at.vm.exists())

    def test_a_personal_include_works_unless_it_lies_in_the_project(self):
        personal = self.at.root / ".gitconfig"
        for target, refused in (
            (self.at.root / "work.gitconfig", False),
            (self.at.mac / ".gitconfig", True),
        ):
            personal.write_text(f"[include]\n\tpath = {target}\n")
            with (
                self.subTest(refused=refused),
                mock.patch.dict("os.environ", GIT_CONFIG_GLOBAL=str(personal)),
            ):
                if refused:
                    with self.assertRaisesRegex(ps.StateError, "include another file"):
                        self.at.a_sync(self.at.guest)
                else:
                    self.at.a_sync(self.at.guest)


class BorrowedHistory(unittest.TestCase):
    """A project folder whose git data points into another repository."""

    def setUp(self):
        self.at = Machines(self)
        self.private = a_repository(self.at.root / "private")

    def assert_refused(self, folder):
        with self.assertRaises(ps.StateError):
            sync.open_project(folder, "claude-vm")

    def test_a_shared_folder_named_by_a_git_file_is_refused(self):
        posing = self.at.root / "posing"
        write(posing, ".git", "gitdir: g\n")
        write(posing, "g/gitdir", f"{posing}/.git\n")
        write(posing, "g/commondir", f"{self.private}/.git\n")
        write(posing, "g/HEAD", "ref: refs/heads/main\n")
        self.assert_refused(posing)

    def test_a_linked_part_or_reference_is_refused(self):
        for part in ("refs/heads/main", "refs/heads", "objects", "packed-refs"):
            with self.subTest(part=part):
                target = self.private / ".git" / part
                if not target.exists():
                    target.write_text("")
                mine = self.at.mac / ".git" / part
                spare = self.at.root / "spare"
                if mine.exists():
                    mine.rename(spare)
                mine.symlink_to(target)
                self.assert_refused(self.at.mac)
                mine.unlink()
                if spare.exists():
                    spare.rename(mine)
        sync.open_project(self.at.mac, "claude-vm")

    def test_references_stored_elsewhere_are_refused(self):
        git(self.at.mac, "config", "core.repositoryformatversion", "1")
        where = f"files://{self.private}/.git"
        git(self.at.mac, "config", "extensions.refStorage", where)
        self.assert_refused(self.at.mac)

    def test_a_worktree_that_names_another_folder_is_refused(self):
        tree = self.at.root / "tree"
        git(self.private, "worktree", "add", "-q", str(tree), "-b", "wt")
        posing = self.at.root / "posing"
        write(posing, ".git", (tree / ".git").read_text())
        self.assert_refused(posing)

    def test_a_submodule_is_accepted(self):
        git(
            self.at.mac,
            "-c",
            "protocol.file.allow=always",
            "submodule",
            "--quiet",
            "add",
            str(self.private),
            "sub",
        )
        inner = self.at.mac / "sub"
        self.assertEqual(sync.open_project(inner, "claude-vm").repo.root, inner)


class LastResorts(unittest.TestCase):
    def setUp(self):
        self.at = Machines(self)
        self.at.sync.before_session()

    def test_a_branch_without_a_commit_replaces_none_of_the_vms(self):
        git(self.at.vm, "checkout", "-q", "-b", "side")
        write(self.at.vm, "x.txt")
        lost = commit(self.at.vm, "unfetched")
        git(self.at.vm, "checkout", "-q", "main")
        git(self.at.mac, "checkout", "-q", "--orphan", "side")
        self.at.sync.before_session()
        self.assertEqual(
            git(self.at.vm, "rev-parse", f"vm-kept-side-{lost[:12]}"), lost
        )

    def test_a_name_git_refuses_gets_a_plain_one(self):
        write(self.at.mac, "mac.txt")
        for branch in ("x.lock;", "a..b;", "y" * 200):
            with self.subTest(branch=branch):
                kept = self.at.sync._numbered(
                    self.at.sync.project.aside,
                    branch,
                    git(self.at.mac, "rev-parse", "HEAD"),
                )
                self.assertRegex(kept, r"^(branch|a-b|y{100})$")

    def test_a_file_saved_while_a_sync_fails_is_left_alone(self):
        write(self.at.vm, "README.md", "vm\n")
        write(self.at.vm, "added.txt", "vm\n")
        git(self.at.vm, "checkout", "-q", "-b", "other")
        commit(self.at.vm, "work")

        def saved_meanwhile(*_args, **_options):
            write(self.at.mac, "README.md", "typed meanwhile\n")
            write(self.at.mac, "added.txt", "typed as well\n")
            raise ps.StateError("the branch did not move")

        with mock.patch.object(ps, "_move_branch", saved_meanwhile):
            self.assertFalse(self.at.sync.after_session())
        self.assertRegex(self.at.heard(), "changed meanwhile: .*README.md")
        found = snapshot_of(self.at.mac)
        self.assertEqual(found["README.md"], "typed meanwhile\n")
        self.assertEqual(found["added.txt"], "typed as well\n")

    def test_undo_refuses_a_folder_that_left_the_state_it_reached(self):
        write(self.at.vm, "session.txt")
        self.at.sync.after_session()
        write(self.at.mac, "unrelated.txt")
        with self.assertRaisesRegex(ps.StateError, "The state before it"):
            self.at.sync.undo()
        self.assertTrue((self.at.mac / "session.txt").exists())

    def test_an_unfinished_merge_or_nested_work_counts_as_not_fetched(self):
        def held():
            with (self.at.root / "answer").open("w+b") as out:
                self.at.guest.run(["overview"], subprocess.DEVNULL, out)
                out.seek(0)
                return b'"held": true' in out.read()

        self.assertTrue(held())
        head = git(self.at.vm, "rev-parse", "HEAD")
        waiting = write(self.at.vm, ".git/MERGE_HEAD", head + "\n")
        self.assertFalse(held())
        waiting.unlink()
        a_repository(self.at.vm / "inner")
        # The Mac takes the reference to it, and no sync carries its content.
        self.assertTrue(self.at.sync.after_session(), self.at.said)
        self.assertFalse(held())


class UnbornBranch(unittest.TestCase):
    def test_a_name_a_shell_would_run_is_refused_without_a_commit_too(self):
        at = Machines(self)
        git(at.mac, "update-ref", "-d", "HEAD")
        at.sync.before_session()
        git(at.vm, "symbolic-ref", "HEAD", "refs/heads/x;$(touch${IFS}P)")
        write(at.vm, "x.txt")
        self.assertFalse(at.sync.after_session())
        self.assertEqual(git(at.mac, "symbolic-ref", "HEAD"), "refs/heads/main")
