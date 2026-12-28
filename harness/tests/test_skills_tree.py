"""Where an installed project's skills sit, per tool set, and what an install does when the tool list or the layout changes."""

import contextlib
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from _loader import ROOT, load
from folders import a_folder

materialize = load("materialize", "materialize.py")

HOME = ".agents/skills"
CLAUDE_COPY = ".claude/skills"
SKILLS_FOLDERS = (HOME, CLAUDE_COPY)
# A tool's own skills folder, which no install creates.
TOOL_SKILL_FOLDERS = (
    ".codex/skills",
    ".vibe/skills",
    ".github/skills",
    ".opencode/skills",
)
LAYOUT = "scripts/layout.toml"
ALL_FIVE = "claude, copilot, opencode, vibe, codex"
A_HARNESS_SKILL = "handoff-routing/SKILL.md"
AN_OWN_SKILL = "pricing-refresh"
AN_OWN_SKILL_FILE = f"{AN_OWN_SKILL}/SKILL.md"
SOME_OWN_TEXT = (
    "---\nname: pricing-refresh\ndescription: Refresh the price list.\n---\n"
)
A_SECOND_OWN_SKILL_FILE = "stock-count/SKILL.md"
A_RETIRED_SKILL_FILE = "ship/SKILL.md"
STAGING = ".agents/.skills-incoming"
COPY_INCOMING = ".claude/.skills-incoming"
COPY_OUTGOING = ".claude/.skills-outgoing"
SCRATCH_FOLDERS = (STAGING, COPY_INCOMING, COPY_OUTGOING)
AN_OLDER_RELEASE_TEXT = "# as an older release shipped it\n"
# The file an install leaves in the copy: the digest of each file it wrote.
RECORD = ".copy-of-agents-skills"
# Two file times, one before and one after every file an install writes.
LONG_AGO = 1_000_000_000
LATER = 4_000_000_000
AN_OLDER_VIBE_ENTRY = 'skill_paths = [".claude/skills"]\n'
# A path into either skills folder, as shipped text names one. A placeholder
# such as <name> ends the match, and leaves an empty path that is skipped.
SKILL_PATH = re.compile(r"(?<![\w./-])(\.(?:agents|claude)/skills)/([A-Za-z0-9_./-]*)")
# A relative link into a skills folder, as an agent definition links a skill.
RELATIVE_LINK = re.compile(r"\]\(((?:\.\./)+(?:[^)#\s/]+/)*skills/[^)#\s]+)")
AGENT_FOLDERS = (
    ".claude/agents",
    ".github/agents",
    ".opencode/agents",
    ".vibe/agents",
    ".codex/agents",
)


def run_script(script, *argv, cwd=None):
    return subprocess.run(
        [sys.executable, str(ROOT / script), *argv],
        capture_output=True,
        text=True,
        cwd=cwd,
        check=False,
    )


def ended_with(code, done):
    """Return a finished script that ended with the code; any other ending raises."""
    if done.returncode != code:
        raise AssertionError(f"exit {done.returncode}: {done.stdout}{done.stderr}")
    return done


class ScratchProject:
    """A project folder that init scaffolds and materialize installs into."""

    def __init__(self, top: Path) -> None:
        self.root = top / "project"
        self.root.mkdir()

    def scaffold(self, tools):
        ended_with(
            0,
            run_script(
                "init.py", "generic", str(self.root), "Widget", "A demo", "", tools
            ),
        )

    def materialize(self):
        return ended_with(
            0, run_script("materialize.py", "generic", str(self.root), "--no-verify")
        ).stdout

    def install(self, tools):
        self.scaffold(tools)
        return self.materialize()

    def previewed(self):
        return ended_with(
            0, run_script("materialize.py", "generic", str(self.root), "--dry-run")
        ).stdout

    def stopped(self, *flags):
        """Run an install that must stop, and return what it printed for the person."""
        return ended_with(
            1,
            run_script(
                "materialize.py", "generic", str(self.root), "--no-verify", *flags
            ),
        ).stderr

    def tree(self):
        """Return every file of the project outside .git, with its bytes."""
        return {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for path in sorted(self.root.rglob("*"))
            if path.is_file() and ".git" not in path.relative_to(self.root).parts
        }

    def declare_tools(self, tools):
        """Rewrite the tools list of the layout, or drop the key when tools is None."""
        layout = self.root / LAYOUT
        text = layout.read_text(encoding="utf-8")
        line = (
            ""
            if tools is None
            else "tools = [" + ", ".join(f'"{t}"' for t in tools) + "]\n"
        )
        changed, count = re.subn(r"^tools = \[.*\]\n", line, text, flags=re.MULTILINE)
        assert count == 1, "the layout declares no tools"
        layout.write_text(changed, encoding="utf-8")

    def plant(self, rel, text=SOME_OWN_TEXT):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def files_of(self, folder):
        root = self.root / folder
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file() and path.name != RECORD
        }

    def set_every_time(self, folder, at):
        """Give every file of a folder one time, as a checkout or a restore does."""
        for path in (self.root / folder).rglob("*"):
            os.utime(path, (at, at))

    def doctor_rows(self):
        done = run_script("core/scripts/agent-team/doctor.py", "check", cwd=self.root)
        return done.returncode, done.stdout

    def installed_text_files(self):
        folders = [
            *AGENT_FOLDERS,
            *SKILLS_FOLDERS,
            "schemas/scratch",
            ".claude/templates",
        ]
        for folder in folders:
            for path in sorted((self.root / folder).rglob("*")):
                # A brief template is written for the place init scaffolds
                # it to, and names a fragment only some stacks ship.
                if "doctor/templates" in path.as_posix():
                    continue
                if path.is_file() and path.suffix in {".md", ".toml", ".json"}:
                    yield path
        yield self.root / "AGENTS.md"


def a_scratch_project(test: unittest.TestCase) -> ScratchProject:
    git = shutil.which("git")
    if git is None:
        raise unittest.SkipTest("git is needed: the doctor reads the repository")
    project = ScratchProject(a_folder(test))
    subprocess.run([git, "init", "-q"], cwd=project.root, check=True)
    return project


def assert_doctor_passes(test, project):
    code, report = project.doctor_rows()
    failures = [line for line in report.splitlines() if line.startswith("FAIL")]
    test.assertEqual((code, failures), (0, []), report)


def assert_folders(test, project, *, claude):
    """Hold the two folders to the rule: the home always, the copy with Claude Code, real files, no link."""
    for folder in (*SKILLS_FOLDERS, *TOOL_SKILL_FOLDERS, ".agents", ".claude"):
        test.assertFalse((project.root / folder).is_symlink(), folder)
    for folder in TOOL_SKILL_FOLDERS:
        test.assertFalse((project.root / folder).exists(), folder)
    home = project.files_of(HOME)
    test.assertIn(A_HARNESS_SKILL, home)
    test.assertFalse([p for p in (project.root / HOME).rglob("*") if p.is_symlink()])
    if claude:
        test.assertEqual(project.files_of(CLAUDE_COPY), home)
        test.assertTrue((project.root / CLAUDE_COPY / RECORD).is_file())
    else:
        test.assertFalse((project.root / CLAUDE_COPY).exists())


def assert_skill_references_resolve(test, project):
    """Hold every path into a skills folder, and every relative link of an agent or a skill, to a file that exists."""
    named = 0
    for path in project.installed_text_files():
        text = path.read_text(encoding="utf-8")
        shown = path.relative_to(project.root).as_posix()
        for folder, rest in SKILL_PATH.findall(text):
            if not rest.strip("./"):
                continue
            target = project.root / folder / rest.rstrip("./")
            named += 1
            test.assertTrue(target.exists(), f"{shown} names {folder}/{rest}")
        if path.suffix == ".json":
            continue
        for link in RELATIVE_LINK.findall(text.replace("\\n", "\n")):
            target = (path.parent / link).resolve()
            named += 1
            test.assertTrue(target.exists(), f"{shown} links {link}")
    # A scan that matched nothing would pass a broken install.
    test.assertGreater(named, 10)


class ToolSets(unittest.TestCase):
    """One install per tool set: which folders exist, and that every reference resolves."""

    def setUp(self):
        self.project = a_scratch_project(self)

    def assert_installed(self, tools, *, claude):
        self.project.install(tools)
        assert_folders(self, self.project, claude=claude)
        assert_skill_references_resolve(self, self.project)
        assert_doctor_passes(self, self.project)

    # The rule itself is tabulated over every tool set in test_project.py;
    # these are the three installs that differ.
    def test_tools_without_claude_hold_the_home_alone(self):
        self.assert_installed("vibe, codex", claude=False)

    def test_all_five_tools_hold_the_home_and_its_copy(self):
        self.assert_installed(ALL_FIVE, claude=True)

    def test_a_project_without_a_tools_list_holds_both_folders(self):
        self.project.scaffold("claude")
        self.project.declare_tools(None)
        self.project.materialize()
        assert_folders(self, self.project, claude=True)
        assert_skill_references_resolve(self, self.project)
        assert_doctor_passes(self, self.project)

    def test_no_installed_text_of_a_project_without_claude_names_the_claude_folder(
        self,
    ):
        self.project.install("vibe, codex")
        for path in self.project.installed_text_files():
            named = [
                rest
                for folder, rest in SKILL_PATH.findall(path.read_text(encoding="utf-8"))
                if folder == CLAUDE_COPY and rest
            ]
            self.assertEqual(named, [], path.relative_to(self.project.root).as_posix())

    def test_the_shared_hooks_are_installed_without_claude(self):
        # Vibe and Codex run two scripts in .claude/hooks/, which an install
        # without Claude Code left out: every such hook command failed.
        self.project.install("codex")
        for hook in ("handoff-log-guard.py", "intake-stop-guard.py"):
            self.assertTrue(
                (self.project.root / ".claude/hooks" / hook).is_file(), hook
            )
        self.assertFalse((self.project.root / ".claude/agents").exists())

    def test_every_tool_set_gets_the_hooks_its_settings_file_registers(self):
        # The scaffolded .claude/settings.json registers the hook scripts
        # whatever the tools; without them the doctor fails each registration.
        self.project.install("copilot, opencode")
        self.assertTrue(
            (self.project.root / ".claude/hooks/handoff-allow.py").is_file()
        )
        assert_folders(self, self.project, claude=False)
        assert_doctor_passes(self, self.project)


class ClaudeCopy(unittest.TestCase):
    """Claude Code's copy is rewritten from the home on every install."""

    def setUp(self):
        self.project = a_scratch_project(self)

    def test_an_own_skill_in_the_home_reaches_the_copy(self):
        self.project.install("claude, codex")
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}")
        self.project.materialize()
        self.assertEqual(
            self.project.files_of(CLAUDE_COPY), self.project.files_of(HOME)
        )
        self.assertIn(AN_OWN_SKILL_FILE, self.project.files_of(CLAUDE_COPY))

    def test_a_file_browsers_file_in_either_folder_does_not_stop_an_install(self):
        # A file a file browser left in the copy read as written by a person.
        self.project.install("claude")
        self.project.plant(f"{CLAUDE_COPY}/.DS_Store", "")
        self.project.plant(f"{HOME}/handoff-routing/.DS_Store", "")
        self.project.materialize()
        assert_doctor_passes(self, self.project)

    def test_a_harness_skill_edited_in_the_copy_fails_the_doctor_and_stops_the_install(
        self,
    ):
        # The rewrite of the copy replaced the edit without a line.
        self.project.install("claude")
        edited = self.project.root / CLAUDE_COPY / A_HARNESS_SKILL
        edited.write_text("# edited in the copy\n", encoding="utf-8")
        code, report = self.project.doctor_rows()
        self.assertEqual(code, 1, report)
        self.assertIn(
            f"{CLAUDE_COPY} was edited: the skill(s) handoff-routing.", report
        )
        before = self.project.tree()
        for flags in ((), ("--dry-run",)):
            with self.subTest(flags=flags):
                said = self.project.stopped(*flags)
                self.assertIn(f"  {CLAUDE_COPY}/{A_HARNESS_SKILL}\n", said)
                self.assertIn("so nothing was installed", said)
                self.assertEqual(self.project.tree(), before)

    def test_a_skill_written_in_the_copy_alone_stops_the_install_and_is_named(self):
        # Claude Code writes a new skill into its own folder; the rewrite of
        # the copy deleted it without a line.
        self.project.install("claude")
        self.project.plant(f"{CLAUDE_COPY}/{AN_OWN_SKILL_FILE}")
        before = self.project.tree()
        for flags in ((), ("--dry-run",)):
            with self.subTest(flags=flags):
                said = self.project.stopped(*flags)
                self.assertIn(f"  {CLAUDE_COPY}/{AN_OWN_SKILL_FILE}\n", said)
                self.assertIn(f"Move each file into {HOME}, or delete it", said)
                self.assertEqual(self.project.tree(), before)

    def own_skill_in_both_folders(self):
        self.project.install("claude")
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}")
        self.project.materialize()

    def test_a_skill_edited_in_the_home_refreshes_the_copy_without_a_stop(self):
        # A stop here would stop every edit made where skills are edited.
        self.own_skill_in_both_folders()
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}", "# edited\n")
        code, report = self.project.doctor_rows()
        self.assertEqual(code, 1, report)
        self.assertIn(f"{CLAUDE_COPY} is stale: {HOME} changed in", report)
        stdout = self.project.materialize()
        self.assertIn(
            f"skills: 1 file(s) of {CLAUDE_COPY} were behind {HOME} and are "
            "rewritten from it",
            stdout,
        )
        self.assertEqual(
            self.project.files_of(CLAUDE_COPY)[AN_OWN_SKILL_FILE], b"# edited\n"
        )
        assert_doctor_passes(self, self.project)

    def test_a_skill_deleted_from_the_home_is_removed_from_the_copy_by_name(self):
        # Carrying a copy-only file into the home would bring it back, and
        # "rewritten" said nothing of a skill that went away.
        self.own_skill_in_both_folders()
        shutil.rmtree(self.project.root / HOME / AN_OWN_SKILL)
        stdout = self.project.materialize()
        self.assertIn(
            f"skills: {CLAUDE_COPY}/{AN_OWN_SKILL} is removed from the copy: "
            f"{HOME} no longer holds it",
            stdout,
        )
        self.assertFalse((self.project.root / CLAUDE_COPY / AN_OWN_SKILL).exists())
        self.assertFalse((self.project.root / HOME / AN_OWN_SKILL).exists())

    def test_bytecode_and_an_empty_folder_in_the_copy_are_no_content(self):
        # Neither is a skill's content: the rewrite drops both without a stop.
        self.project.install("claude")
        self.project.plant(
            f"{CLAUDE_COPY}/handoff-routing/__pycache__/x.cpython-311.pyc"
        )
        (self.project.root / CLAUDE_COPY / "left-empty").mkdir()
        self.project.materialize()
        assert_folders(self, self.project, claude=True)
        self.assertFalse((self.project.root / CLAUDE_COPY / "left-empty").exists())
        assert_doctor_passes(self, self.project)

    def test_a_name_with_control_characters_is_printed_without_them(self):
        # A folder name reached the stop list as the file system spells it:
        # an escape sequence and a line break in a message for a person.
        self.project.install("claude")
        self.project.plant(f"{CLAUDE_COPY}/odd\x1b[31m\nname/SKILL.md")
        said = self.project.stopped()
        self.assertNotIn("\x1b", said)
        self.assertIn(f"  {CLAUDE_COPY}/odd[31mname/SKILL.md\n", said)

    def test_a_skill_edited_in_the_copy_stops_the_install(self):
        # The home won without a line, and the edit was gone.
        self.own_skill_in_both_folders()
        self.project.plant(f"{CLAUDE_COPY}/{AN_OWN_SKILL_FILE}", "# edited\n")
        before = self.project.tree()
        self.assertIn(f"  {CLAUDE_COPY}/{AN_OWN_SKILL_FILE}\n", self.project.stopped())
        self.assertEqual(self.project.tree(), before)

    def test_a_skill_edited_in_both_folders_stops_the_install(self):
        self.own_skill_in_both_folders()
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}", "# edited in the home\n")
        self.project.plant(
            f"{CLAUDE_COPY}/{AN_OWN_SKILL_FILE}", "# edited in the copy\n"
        )
        before = self.project.tree()
        self.assertIn(f"  {CLAUDE_COPY}/{AN_OWN_SKILL_FILE}\n", self.project.stopped())
        self.assertEqual(self.project.tree(), before)

    def test_file_times_decide_nothing(self):
        # A checkout, a clone or a restore writes both files in any order; a
        # rule that read the times lost an edit or blocked one.
        self.own_skill_in_both_folders()
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}", "# edited in the home\n")
        self.project.set_every_time(HOME, LONG_AGO)
        self.project.set_every_time(CLAUDE_COPY, LATER)
        self.assertIn("were behind", self.project.materialize())
        self.project.plant(
            f"{CLAUDE_COPY}/{AN_OWN_SKILL_FILE}", "# edited in the copy\n"
        )
        self.project.set_every_time(HOME, LATER)
        self.project.set_every_time(CLAUDE_COPY, LONG_AGO)
        self.assertIn(f"  {CLAUDE_COPY}/{AN_OWN_SKILL_FILE}\n", self.project.stopped())

    def test_a_copy_without_its_record_stops_on_a_difference_and_passes_when_equal(
        self,
    ):
        # With no record the side that changed is unknown, so nothing is
        # overwritten.
        self.own_skill_in_both_folders()
        (self.project.root / CLAUDE_COPY / RECORD).unlink()
        self.project.materialize()
        (self.project.root / CLAUDE_COPY / RECORD).unlink()
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}", "# edited in the home\n")
        self.assertIn(f"  {CLAUDE_COPY}/{AN_OWN_SKILL_FILE}\n", self.project.stopped())

    def test_a_record_changed_to_match_an_edit_lets_the_edit_be_overwritten(self):
        # The record guards against an accident. Whoever can write the copy
        # can write the record: an edit recorded as written by the install
        # reads as a stale file. This pins that limit; it is no protection
        # against a project that means harm.
        self.own_skill_in_both_folders()
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}", "# edited in the home\n")
        self.project.plant(
            f"{CLAUDE_COPY}/{AN_OWN_SKILL_FILE}", "# edited in the copy\n"
        )
        digest = hashlib.sha256(b"# edited in the copy\n").hexdigest()
        record = self.project.root / CLAUDE_COPY / RECORD
        kept = [
            line
            for line in record.read_text(encoding="utf-8").splitlines()
            if not line.endswith(f"  {AN_OWN_SKILL_FILE}")
        ]
        record.write_text(
            "\n".join([*kept, f"{digest}  {AN_OWN_SKILL_FILE}"]) + "\n",
            encoding="utf-8",
        )
        self.project.materialize()
        self.assertEqual(
            self.project.files_of(CLAUDE_COPY)[AN_OWN_SKILL_FILE],
            b"# edited in the home\n",
        )

    def test_a_record_never_causes_a_delete_outside_the_copy(self):
        # A record is read from the project: a path in it that leaves the
        # folder, or a line in another form, is skipped.
        self.own_skill_in_both_folders()
        kept = self.project.root / "notes.md"
        kept.write_text("# kept\n", encoding="utf-8")
        record = self.project.root / CLAUDE_COPY / RECORD
        record.write_text(
            record.read_text(encoding="utf-8")
            + f"{'0' * 64}  ../../notes.md\nnot a record line\n",
            encoding="utf-8",
        )
        self.project.materialize()
        self.assertEqual(kept.read_text(encoding="utf-8"), "# kept\n")
        assert_doctor_passes(self, self.project)

    def test_the_copy_is_not_reported_as_extras(self):
        self.project.install("claude")
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}")
        stdout = self.project.materialize()
        self.assertIn(f"{HOME}/{AN_OWN_SKILL_FILE}", stdout)
        self.assertNotIn(f"{CLAUDE_COPY}/{AN_OWN_SKILL_FILE}", stdout)


class ToolListChange(unittest.TestCase):
    """Adding or removing Claude Code adds or removes its copy, and nothing else moves."""

    def setUp(self):
        self.project = a_scratch_project(self)

    def test_claude_removed_drops_the_copy_and_keeps_the_home(self):
        self.project.install("claude, codex")
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}")
        self.project.materialize()
        self.project.declare_tools(["codex"])
        stdout = self.project.materialize()
        self.assertIn(f"skills: {CLAUDE_COPY} removed", stdout)
        # The agent definitions of the removed tool are the extras report's.
        shutil.rmtree(self.project.root / ".claude/agents")
        assert_folders(self, self.project, claude=False)
        self.assertEqual(
            self.project.files_of(HOME)[AN_OWN_SKILL_FILE], SOME_OWN_TEXT.encode()
        )
        assert_skill_references_resolve(self, self.project)
        assert_doctor_passes(self, self.project)

    def test_claude_removed_stops_on_a_skill_found_only_in_the_copy(self):
        # Removing the folder outright would delete a skill written there.
        self.project.install("claude, codex")
        self.project.plant(f"{CLAUDE_COPY}/{AN_OWN_SKILL_FILE}")
        self.project.declare_tools(["codex"])
        before = self.project.tree()
        self.assertIn(f"  {CLAUDE_COPY}/{AN_OWN_SKILL_FILE}\n", self.project.stopped())
        self.assertEqual(self.project.tree(), before)

    def test_claude_removed_stops_on_an_own_skill_that_differs_in_the_copy(self):
        # The folder was removed and the home's text won, without a line.
        self.project.install("claude, codex")
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}")
        self.project.materialize()
        self.project.plant(f"{CLAUDE_COPY}/{AN_OWN_SKILL_FILE}", "# edited\n")
        self.project.declare_tools(["codex"])
        before = self.project.tree()
        self.assertIn(f"  {CLAUDE_COPY}/{AN_OWN_SKILL_FILE}\n", self.project.stopped())
        self.assertEqual(self.project.tree(), before)

    def test_a_copy_that_cannot_be_removed_fails_the_run_and_is_named(self):
        # "removed" was printed while a read-only folder was still there.
        self.project.install("claude, codex")
        locked = self.project.root / CLAUDE_COPY / "handoff-routing"
        locked.chmod(0o500)
        self.addCleanup(locked.chmod, 0o700)
        self.project.declare_tools(["codex"])
        said = self.project.stopped()
        self.assertIn(f"{CLAUDE_COPY} could not be removed", said)
        self.assertIn(f"{CLAUDE_COPY}/handoff-routing", said)

    def test_claude_added_writes_the_copy_with_the_projects_own_skills(self):
        self.project.install("vibe, codex")
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}")
        self.project.declare_tools(["claude", "vibe", "codex"])
        stdout = self.project.materialize()
        self.assertIn(f"skills: {CLAUDE_COPY} rewritten as a copy of {HOME}", stdout)
        assert_folders(self, self.project, claude=True)
        self.assertIn(AN_OWN_SKILL_FILE, self.project.files_of(CLAUDE_COPY))
        assert_skill_references_resolve(self, self.project)
        assert_doctor_passes(self, self.project)

    def test_the_plan_names_each_step_and_writes_nothing(self):
        self.project.install("claude, codex")
        self.project.declare_tools(["codex"])
        before = self.project.files_of(CLAUDE_COPY)
        plan = self.project.previewed()
        self.assertIn(f"skills:    the skills sit in {HOME}", plan)
        self.assertIn(f"skills:    {CLAUDE_COPY} removed", plan)
        self.assertEqual(self.project.files_of(CLAUDE_COPY), before)


class OlderInstall(unittest.TestCase):
    """An install from before the move keeps its skills in the Claude folder alone."""

    def setUp(self):
        self.project = a_scratch_project(self)

    def an_older_install(self, tools):
        """Install, then put the project back as an older install left it."""
        self.project.install(tools)
        shutil.rmtree(self.project.root / HOME)
        (self.project.root / ".agents").rmdir()
        (self.project.root / CLAUDE_COPY / RECORD).unlink()
        self.project.plant(f"{CLAUDE_COPY}/{AN_OWN_SKILL_FILE}")
        self.project.plant(f"{CLAUDE_COPY}/{A_RETIRED_SKILL_FILE}", "# retired\n")
        layout = self.project.root / LAYOUT
        text = layout.read_text(encoding="utf-8")
        declared = text.replace(
            "extensions = []", f'extensions = ["{CLAUDE_COPY}/{AN_OWN_SKILL}"]'
        )
        self.assertNotEqual(declared, text)
        layout.write_text(declared, encoding="utf-8")

    def test_the_doctor_names_the_move_before_it_is_made(self):
        self.an_older_install("claude, vibe")
        code, report = self.project.doctor_rows()
        self.assertEqual(code, 1, report)
        self.assertIn(f"{HOME} does not exist, and the project's skills sit in", report)

    def test_the_upgrade_moves_the_skills_and_carries_the_projects_own(self):
        self.an_older_install("claude, vibe")
        stdout = self.project.materialize()
        for step in (
            f"skills: 1 project file(s) carried from {CLAUDE_COPY} to {HOME}",
            f"skills: extension {CLAUDE_COPY}/{AN_OWN_SKILL} is now "
            f"{HOME}/{AN_OWN_SKILL} in {LAYOUT}",
            f"skills: {CLAUDE_COPY} rewritten as a copy of {HOME}",
        ):
            self.assertIn(step, stdout)
        assert_folders(self, self.project, claude=True)
        home = self.project.files_of(HOME)
        self.assertEqual(home[AN_OWN_SKILL_FILE], SOME_OWN_TEXT.encode())
        # A skill the harness retired is its own leftover, and is not carried.
        self.assertNotIn(A_RETIRED_SKILL_FILE, home)
        layout = (self.project.root / LAYOUT).read_text(encoding="utf-8")
        self.assertIn(f'extensions = ["{HOME}/{AN_OWN_SKILL}"]', layout)
        assert_skill_references_resolve(self, self.project)
        assert_doctor_passes(self, self.project)

    def test_the_upgrade_is_made_once(self):
        self.an_older_install("claude")
        self.project.materialize()
        after_first = self.project.files_of(HOME)
        stdout = self.project.materialize()
        self.assertNotIn("carried", stdout)
        self.assertEqual(self.project.files_of(HOME), after_first)

    def test_the_preview_of_the_upgrade_names_each_file_and_writes_nothing(self):
        self.an_older_install("claude, vibe")
        before = self.project.tree()
        plan = self.project.previewed()
        self.assertIn(f"1 project file(s) carried to {HOME}", plan)
        self.assertIn(f"carried {AN_OWN_SKILL_FILE}", plan)
        self.assertEqual(self.project.tree(), before)
        self.assertFalse((self.project.root / ".agents").exists())

    def test_an_upgrade_stopped_while_it_carried_is_completed_by_the_next_run(self):
        # The home appeared with the first carried file, so the next run took
        # the project for a moved one and dropped the second skill.
        self.an_older_install("claude")
        self.project.plant(f"{CLAUDE_COPY}/{A_SECOND_OWN_SKILL_FILE}")
        # As a run killed after its first carried file leaves the project.
        self.project.plant(f"{STAGING}/{AN_OWN_SKILL_FILE}")
        stdout = self.project.materialize()
        self.assertIn("skills: 2 project file(s) carried", stdout)
        self.assertFalse((self.project.root / STAGING).exists())
        for folder in SKILLS_FOLDERS:
            held = self.project.files_of(folder)
            self.assertIn(AN_OWN_SKILL_FILE, held, folder)
            self.assertIn(A_SECOND_OWN_SKILL_FILE, held, folder)
        assert_doctor_passes(self, self.project)

    def test_a_home_that_holds_part_of_the_own_skills_gets_the_rest(self):
        # The home with the first own skill, the second in the Claude folder
        # alone: the second was dropped from both folders without a line.
        self.an_older_install("claude")
        self.project.plant(f"{CLAUDE_COPY}/{A_SECOND_OWN_SKILL_FILE}")
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}")
        stdout = self.project.materialize()
        self.assertIn(f"skills:   carried {A_SECOND_OWN_SKILL_FILE}", stdout)
        for folder in SKILLS_FOLDERS:
            self.assertIn(
                A_SECOND_OWN_SKILL_FILE, self.project.files_of(folder), folder
            )

    def test_an_own_skill_that_differs_in_both_folders_of_an_older_install_stops(
        self,
    ):
        # Neither side is known to be the newer one, so neither is dropped.
        self.an_older_install("claude")
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}", "# another text\n")
        self.assertIn(f"  {CLAUDE_COPY}/{AN_OWN_SKILL_FILE}\n", self.project.stopped())

    def test_an_extension_list_on_several_lines_is_left_and_the_rename_is_printed(
        self,
    ):
        # A one-line pattern skipped this valid form without a word, and the
        # entry kept naming the folder the file had left.
        self.an_older_install("claude")
        layout = self.project.root / LAYOUT
        text = layout.read_text(encoding="utf-8")
        one_line = f'extensions = ["{CLAUDE_COPY}/{AN_OWN_SKILL}"]'
        several = f"extensions = [\n  '{CLAUDE_COPY}/{AN_OWN_SKILL}',\n]"
        self.assertIn(one_line, text)
        layout.write_text(text.replace(one_line, several), encoding="utf-8")
        with (self.project.root / ".gitignore").open("a", encoding="utf-8") as ignore:
            ignore.write(f"!{CLAUDE_COPY}/{AN_OWN_SKILL}\n")
        stdout = self.project.materialize()
        self.assertIn(
            f"skills: {LAYOUT} still lists the extension {CLAUDE_COPY}/{AN_OWN_SKILL}",
            stdout,
        )
        self.assertIn(f'Change the entry to "{HOME}/{AN_OWN_SKILL}".', stdout)
        self.assertIn(several, layout.read_text(encoding="utf-8"))
        # The re-include line is the installer's to rename on this path too.
        self.assertIn(
            f"!{HOME}/{AN_OWN_SKILL}",
            (self.project.root / ".gitignore").read_text(encoding="utf-8").splitlines(),
        )
        self.assertIn(AN_OWN_SKILL_FILE, self.project.files_of(HOME))

    def test_an_extension_whose_files_were_moved_by_hand_is_renamed_too(self):
        # Nothing was carried by the run, so the entry and its re-include
        # line kept naming the folder the files had left.
        self.an_older_install("claude")
        home = self.project.root / HOME / AN_OWN_SKILL
        home.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(self.project.root / CLAUDE_COPY / AN_OWN_SKILL, home)
        ignore = self.project.root / ".gitignore"
        with ignore.open("a", encoding="utf-8") as lines:
            lines.write(f"!{CLAUDE_COPY}/{AN_OWN_SKILL}\n")
        stdout = self.project.materialize()
        self.assertIn(
            f"skills: extension {CLAUDE_COPY}/{AN_OWN_SKILL} is now "
            f"{HOME}/{AN_OWN_SKILL} in {LAYOUT}",
            stdout,
        )
        layout = (self.project.root / LAYOUT).read_text(encoding="utf-8")
        self.assertIn(f'extensions = ["{HOME}/{AN_OWN_SKILL}"]', layout)
        self.assertIn(
            f"!{HOME}/{AN_OWN_SKILL}", ignore.read_text(encoding="utf-8").splitlines()
        )
        self.assertIn(AN_OWN_SKILL_FILE, self.project.files_of(HOME))
        self.assertNotIn(f"extension {CLAUDE_COPY}", self.project.materialize())

    def test_a_renamed_re_include_leaves_every_other_line_of_gitignore_as_written(
        self,
    ):
        # A line was split at a separator inside it, and its second half
        # became a pattern of its own.
        self.an_older_install("claude")
        ignore = self.project.root / ".gitignore"
        kept = ignore.read_text(encoding="utf-8")
        others = "# keep secrets out\u2028!.env\n# a form feed\x0c!.key\nbuild/\n"
        ignore.write_text(
            kept + others + f"!{CLAUDE_COPY}/{AN_OWN_SKILL}\n", encoding="utf-8"
        )
        self.project.materialize()
        after = ignore.read_bytes().decode("utf-8")
        self.assertIn(others + f"!{HOME}/{AN_OWN_SKILL}\n", after)

    def test_an_extension_in_the_claude_folder_alone_keeps_its_entry(self):
        # A declared path with no file in the home is not guessed at.
        self.an_older_install("claude")
        shutil.rmtree(self.project.root / CLAUDE_COPY / AN_OWN_SKILL)
        before = (self.project.root / LAYOUT).read_text(encoding="utf-8")
        self.assertNotIn("skills: extension", self.project.materialize())
        self.assertEqual(
            (self.project.root / LAYOUT).read_text(encoding="utf-8"), before
        )

    def test_the_re_include_lines_of_a_carried_extension_are_renamed(self):
        self.an_older_install("claude")
        ignore = self.project.root / ".gitignore"
        kept = ignore.read_text(encoding="utf-8")
        ignore.write_text(
            kept
            + f"!{CLAUDE_COPY}/{AN_OWN_SKILL}\n"
            + f"!/{CLAUDE_COPY}/{AN_OWN_SKILL}/\n"
            + f"!{CLAUDE_COPY}/{AN_OWN_SKILL}/**\n"
            + f"!{CLAUDE_COPY}/{AN_OWN_SKILL}/*.md\n",
            encoding="utf-8",
        )
        stdout = self.project.materialize()
        lines = ignore.read_text(encoding="utf-8").splitlines()
        for line in (
            f"!{HOME}/{AN_OWN_SKILL}",
            f"!/{HOME}/{AN_OWN_SKILL}/",
            f"!{HOME}/{AN_OWN_SKILL}/**",
            # A form the installer does not rewrite stays, and is named.
            f"!{CLAUDE_COPY}/{AN_OWN_SKILL}/*.md",
        ):
            self.assertIn(line, lines)
        self.assertIn(
            f"skills: .gitignore still names a renamed extension in the line "
            f"'!{CLAUDE_COPY}/{AN_OWN_SKILL}/*.md'",
            stdout,
        )

    def test_the_upgrade_of_a_project_without_claude_removes_the_claude_folder(self):
        self.an_older_install("claude, codex")
        self.project.declare_tools(["codex"])
        stdout = self.project.materialize()
        self.assertIn(f"carried from {CLAUDE_COPY} to {HOME}", stdout)
        self.assertIn(f"skills: {CLAUDE_COPY} removed", stdout)
        shutil.rmtree(self.project.root / ".claude/agents")
        assert_folders(self, self.project, claude=False)
        self.assertIn(AN_OWN_SKILL_FILE, self.project.files_of(HOME))
        assert_doctor_passes(self, self.project)

    def test_an_older_vibe_entry_is_kept_and_flagged_with_the_step(self):
        # The file is the project's: the installer never edits it.
        self.an_older_install("claude, vibe")
        config = self.project.root / ".vibe/config.toml"
        older = AN_OLDER_VIBE_ENTRY + config.read_text(encoding="utf-8")
        config.write_text(older, encoding="utf-8")
        self.project.materialize()
        self.assertEqual(config.read_text(encoding="utf-8"), older)
        code, report = self.project.doctor_rows()
        self.assertEqual(code, 0, report)
        self.assertIn("Delete the entry '.claude/skills' from skill_paths", report)


class WindowsLineEndings(unittest.TestCase):
    """A project file a rename touches keeps the line ending it had."""

    def setUp(self):
        self.root = a_folder(self)
        (self.root / "scripts").mkdir()
        self.files = {
            LAYOUT: f'[harness]\r\nextensions = ["{CLAUDE_COPY}/{AN_OWN_SKILL}"]\r\n',
            ".gitignore": f"build/\r\n!{CLAUDE_COPY}/{AN_OWN_SKILL}/\r\n",
        }
        for rel, text in self.files.items():
            (self.root / rel).write_bytes(text.encode())

    def test_a_renamed_extension_changes_its_own_line_alone(self):
        skills_tree = materialize.skills_tree
        moved = skills_tree.Settle(HOME, removed=(CLAUDE_COPY,))

        with materialize.write_guard.write_scope(self.root):
            skills_tree.carried_extensions(self.root, moved)

        for rel, text in self.files.items():
            with self.subTest(rel):
                self.assertEqual(
                    (self.root / rel).read_bytes().decode(),
                    text.replace(CLAUDE_COPY, HOME),
                )


class Links(unittest.TestCase):
    """No install writes through a link at a skills folder, and none places one."""

    def setUp(self):
        self.project = a_scratch_project(self)

    def test_a_link_at_either_folder_stops_the_install_before_it_writes(self):
        for link, real in ((HOME, CLAUDE_COPY), (CLAUDE_COPY, HOME)):
            with self.subTest(link=link):
                self.project.scaffold("claude, codex")
                for folder in SKILLS_FOLDERS:
                    shutil.rmtree(self.project.root / folder, ignore_errors=True)
                (self.project.root / real).mkdir(parents=True, exist_ok=True)
                (self.project.root / link).parent.mkdir(exist_ok=True)
                (self.project.root / link).symlink_to(f"../{real}")
                told = self.project.stopped()
                self.assertIn(f"materialize: {link} is a symbolic link", told)
                self.assertIn("so nothing was installed", told)
                self.assertEqual(self.project.files_of(real), {})
                self.assertFalse((self.project.root / "scripts/agent-team").exists())
                (self.project.root / link).unlink()

    def test_a_linked_parent_folder_stops_the_install(self):
        # .agents linked onto .claude makes the two folders one: rewriting
        # the copy would delete the home.
        self.project.install("claude")
        shutil.rmtree(self.project.root / ".agents")
        (self.project.root / ".agents").symlink_to(".claude")
        told = self.project.stopped()
        self.assertIn("materialize: .agents is a symbolic link", told)
        self.assertIn(A_HARNESS_SKILL, self.project.files_of(CLAUDE_COPY))

    def test_a_link_below_the_home_stops_the_install_and_is_named(self):
        # The linked skill was left out of the copy without a line, and a
        # linked harness skill folder took the install's files elsewhere.
        self.project.install("claude")
        elsewhere = self.project.root / "src"
        elsewhere.mkdir()
        for name in (AN_OWN_SKILL, "handoff-routing"):
            with self.subTest(linked=name):
                link = self.project.root / HOME / name
                shutil.rmtree(link, ignore_errors=True)
                link.symlink_to(elsewhere)
                said = self.project.stopped()
                self.assertIn(f"materialize: {HOME}/{name} is a symbolic link", said)
                self.assertEqual(list(elsewhere.iterdir()), [])
                link.unlink()

    def test_a_link_below_the_folder_of_an_older_install_stops_the_install(self):
        self.project.install("claude")
        shutil.rmtree(self.project.root / HOME)
        outside = self.project.root / "notes.md"
        outside.write_text("# kept\n", encoding="utf-8")
        (self.project.root / CLAUDE_COPY / "linked.md").symlink_to(outside)
        said = self.project.stopped()
        self.assertIn(f"materialize: {CLAUDE_COPY}/linked.md is a symbolic link", said)
        self.assertFalse((self.project.root / HOME).exists())

    def test_a_file_where_a_skills_folder_belongs_stops_the_install(self):
        self.project.scaffold("claude")
        (self.project.root / ".agents").write_text("not a folder\n", encoding="utf-8")
        said = self.project.stopped()
        self.assertIn(
            f"materialize: .agents is a file where the folder {HOME} belongs", said
        )
        self.assertFalse((self.project.root / "scripts/agent-team").exists())

    def test_a_file_where_one_skills_folder_belongs_stops_the_preview_too(self):
        # The plan passed, and the install stopped part-way on a raw error.
        self.project.scaffold("claude")
        blocker = self.project.root / HOME / "handoff-routing"
        blocker.parent.mkdir(parents=True)
        blocker.write_text("not a folder\n", encoding="utf-8")
        for flags in ((), ("--dry-run",)):
            with self.subTest(flags=flags):
                said = self.project.stopped(*flags)
                self.assertIn(
                    f"materialize: {HOME}/handoff-routing is a file where the "
                    f"folder {HOME}/handoff-routing belongs",
                    said,
                )
                self.assertFalse((self.project.root / "scripts/agent-team").exists())

    def test_a_file_or_a_link_where_the_install_builds_stops_the_preview_too(self):
        # The preview passed and the run stopped on a path outside the project.
        self.project.install("claude")
        outside = self.project.root.parent / "outside"
        outside.mkdir()
        for scratch in SCRATCH_FOLDERS:
            for kind in ("file", "link"):
                with self.subTest(scratch=scratch, kind=kind):
                    path = self.project.root / scratch
                    if kind == "file":
                        path.write_text("x", encoding="utf-8")
                    else:
                        path.symlink_to(outside)
                    for flags in ((), ("--dry-run",)):
                        said = self.project.stopped(*flags)
                        self.assertIn(f"materialize: {scratch} is no folder", said)
                    self.assertEqual(list(outside.iterdir()), [])
                    path.unlink()


class Killed(BaseException):
    """What a test raises where a run is stopped between two writes."""


class StoppedRuns(unittest.TestCase):
    """A run stopped at any write leaves a project the next run completes, with every own skill."""

    OWN = (AN_OWN_SKILL_FILE, A_SECOND_OWN_SKILL_FILE)

    def setUp(self):
        self.project = a_scratch_project(self)

    def an_older_install_of_an_older_release(self):
        """Leave the skills in the Claude folder alone, the harness's own in another text than this release ships."""
        self.project.install("claude")
        shutil.rmtree(self.project.root / ".agents")
        (self.project.root / CLAUDE_COPY / RECORD).unlink()
        for path in (self.project.root / CLAUDE_COPY).rglob("*.md"):
            path.write_text(AN_OLDER_RELEASE_TEXT, encoding="utf-8")
        for rel in self.OWN:
            self.project.plant(f"{CLAUDE_COPY}/{rel}")

    def run_stopped(self, verb, when):
        """Run the install in this process and stop it at the first call of a write verb that `when` accepts."""
        real = getattr(materialize.write_guard, verb)

        def stopping(*args):
            if when(*(Path(arg) for arg in args)):
                raise Killed
            return real(*args)

        request = materialize.Request(
            "generic", str(self.project.root), False, False, False
        )
        with (
            mock.patch.object(materialize.write_guard, verb, stopping),
            contextlib.redirect_stdout(io.StringIO()),
            self.assertRaises(Killed),
        ):
            materialize.materialize(request)

    def below(self, folder):
        root = self.project.root / folder
        return lambda *paths: root in paths[-1].parents

    def nth(self, count, accepts):
        seen = []

        def when(*paths):
            if accepts(*paths):
                seen.append(paths)
            return len(seen) == count

        return when

    def assert_completed_by_the_next_run(self):
        self.project.materialize()
        for folder in SKILLS_FOLDERS:
            held = self.project.files_of(folder)
            for rel in self.OWN:
                self.assertEqual(held.get(rel), SOME_OWN_TEXT.encode(), folder)
        assert_folders(self, self.project, claude=True)
        for scratch in SCRATCH_FOLDERS:
            self.assertFalse((self.project.root / scratch).exists(), scratch)
        assert_doctor_passes(self, self.project)

    def test_an_upgrade_stopped_at_any_write_is_completed_by_the_next_run(self):
        # After the rename the home held the own skills and the Claude folder
        # the older release: the next run named every harness skill as
        # "written there" and stopped for good.
        stops = {
            "while it carries": ("copy", self.nth(2, self.below(STAGING))),
            "before the rename to the home": (
                "rename",
                lambda src, dst: dst == self.project.root / HOME,
            ),
            "at the first installed skill": ("copy", self.nth(1, self.below(HOME))),
            "in the middle of the install": ("copy", self.nth(10, self.below(HOME))),
            "while it builds the copy": (
                "copy",
                self.nth(5, self.below(COPY_INCOMING)),
            ),
            "between the two renames of the copy": (
                "rename",
                lambda src, dst: src == self.project.root / COPY_INCOMING,
            ),
        }
        for point, (verb, when) in stops.items():
            with self.subTest(stopped=point):
                shutil.rmtree(self.project.root, ignore_errors=True)
                self.project.root.mkdir()
                subprocess.run(
                    [shutil.which("git"), "init", "-q"],
                    cwd=self.project.root,
                    check=True,
                )
                self.an_older_install_of_an_older_release()
                self.run_stopped(verb, when)
                self.assert_completed_by_the_next_run()

    def test_a_leftover_staging_beside_a_partial_home_is_completed(self):
        self.an_older_install_of_an_older_release()
        self.project.plant(f"{STAGING}/{AN_OWN_SKILL_FILE}")
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}")
        self.project.plant(f"{HOME}/{A_HARNESS_SKILL}", "# half an install\n")
        self.assert_completed_by_the_next_run()

    def test_a_rewrite_of_the_copy_stopped_inside_leaves_no_false_stop(self):
        # The record was deleted before the new copy was written; a run
        # stopped there made the next one call every file "written there".
        self.project.install("claude")
        for rel in self.OWN:
            self.project.plant(f"{HOME}/{rel}")
        self.project.materialize()
        self.project.plant(f"{HOME}/{AN_OWN_SKILL_FILE}", "# edited in the home\n")
        before = self.project.files_of(CLAUDE_COPY)
        self.run_stopped("copy", self.nth(5, self.below(COPY_INCOMING)))
        # The copy and its record are as the last complete install left them.
        self.assertEqual(self.project.files_of(CLAUDE_COPY), before)
        self.project.materialize()
        self.assertEqual(
            self.project.files_of(CLAUDE_COPY), self.project.files_of(HOME)
        )
        assert_doctor_passes(self, self.project)


if __name__ == "__main__":
    unittest.main()
