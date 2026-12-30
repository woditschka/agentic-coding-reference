"""Place a project's skills where its tools read them: the home, its copy for Claude Code, and the one move of an older install.

The rule itself, which folders a tool set holds, is `skills_folders` in the
shipped `project.py`; this module loads it from there and holds what an
install does with it. The harness keeps its skills under `.claude/skills` in
its own tree, and an install writes them into the home, `.agents/skills`,
byte for byte: every shipped reference names the home, so no text is
rewritten. An older install kept its skills in the Claude folder alone. Its
own files there are carried into the home once. The Claude folder is then
rewritten from the home on every run, or removed where the project carries no
Claude Code.

No file a person may have written is dropped. A file of the Claude folder
that was written there, by its content and the record of the last install,
stops the install before its first write and is named. The one move and
every rewrite of the copy are built in a sibling folder and end on a rename,
so a run stopped at any write can be run again.
"""

import importlib.util
import re
import tomllib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from types import ModuleType
from typing import Protocol

import write_guard
from registry import runtime_files, text_and_newline
from retired_paths import covered, read_manifest

HERE = Path(__file__).resolve().parent
RULE_MODULE = HERE / "core" / "scripts" / "agent-team" / "project.py"
EXTENSIONS_LINE = re.compile(r"^extensions = \[(.*)\](?=\r?$)", re.MULTILINE)
# The folders an install builds in and swaps by rename, each a sibling of the
# folder it becomes or replaces: the carried files of the one move, the new
# copy, and the copy being replaced. A run that was stopped leaves one behind,
# and the next run removes it.
STAGING_NAME = ".skills-incoming"
OUTGOING_NAME = ".skills-outgoing"
# What a file carried into an existing home is called until it is complete.
INCOMING_SUFFIX = ".incoming"
# What a re-include line of .gitignore may carry around the path it names.
REINCLUDE = re.compile(r"^!(/?)(.*?)(/\*\*|/\*|/)?$")


class SkillsFolders(Protocol):
    """The answer of the rule, as `project.py` returns it."""

    @property
    def home(self) -> str:
        """Return the folder the skills are installed into."""

    @property
    def mirror(self) -> str | None:
        """Return the folder that copies the home, or None."""

    @property
    def absent(self) -> tuple[str, ...]:
        """Return the folders the project does not hold."""


class SkillsTreeError(Exception):
    """A skills folder the install cannot settle; the message is a sentence without a program name."""


@cache
def rule() -> ModuleType:
    """Return the shipped module that states the rule."""
    spec = importlib.util.spec_from_file_location("harness_project", RULE_MODULE)
    if spec is None or spec.loader is None:
        raise SkillsTreeError(
            f"{RULE_MODULE} could not be loaded, so nothing was changed. "
            "Restore the file in the clone of the reference, then run "
            "materialize again."
        )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def folders_for(tools: Iterable[str]) -> SkillsFolders:
    """Return where the skills of a project with these tools sit."""
    folders: SkillsFolders = rule().skills_folders(tuple(tools))
    return folders


def placed(rel: str) -> str:
    """Return where a runtime file of the harness tree lands in a project: a skill lands in the home."""
    source: str = rule().CLAUDE_SKILLS + "/"
    home: str = rule().SHARED_SKILLS
    return f"{home}/{rel[len(source) :]}" if rel.startswith(source) else rel


@dataclass(frozen=True)
class Settle:
    """What one install does to the skills folders before it copies: the files carried, the folders removed, what the copy is behind in."""

    home: str
    # (former folder, path below it) of each project file moved into the home.
    carried: tuple[tuple[str, str], ...] = ()
    removed: tuple[str, ...] = ()
    # Files of the copy that the home changed since the last install.
    stale: tuple[str, ...] = ()
    # Files of the copy that the home no longer holds.
    dropped: tuple[str, ...] = ()

    @property
    def moves(self) -> bool:
        """Tell whether the install changes a folder at all."""
        return bool(self.carried or self.removed)


def shown(text: str) -> str:
    """Return a path as a message prints it: a name may hold a line break or a control character."""
    out: str = rule().printable(text)
    return out


def _linked_part(target: Path, folder: str) -> str | None:
    path = target
    for part in Path(folder).parts:
        path = path / part
        if path.is_symlink():
            return path.relative_to(target).as_posix()
    return None


def _links_below(root: Path) -> Iterator[str]:
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            yield path.relative_to(root).as_posix()


def scratch_folders(folders: SkillsFolders) -> tuple[str, ...]:
    """Return the sibling folders an install builds in: the staging of the one move, the new copy, the copy being replaced."""
    claude = Path(rule().CLAUDE_SKILLS).parent
    return (
        staging_folder(folders.home),
        (claude / STAGING_NAME).as_posix(),
        (claude / OUTGOING_NAME).as_posix(),
    )


def _refuse_unusable_folders(
    target: Path, folders: SkillsFolders, produced: set[str]
) -> None:
    # runtime_files skips a link, so a linked skill would leave the copy
    # without a line, and a linked folder would take the install's writes to
    # wherever it leads.
    for folder in rule().SKILLS_FOLDERS:
        linked = _linked_part(target, folder)
        if linked is None and (target / folder).is_dir():
            below = next(_links_below(target / folder), None)
            linked = None if below is None else f"{folder}/{below}"
        if linked is not None:
            raise SkillsTreeError(
                f"{shown(linked)} is a symbolic link, and the harness keeps "
                "skills in real files, so nothing was installed. Replace the "
                "link with the file or folder it names, or remove it, then "
                "run materialize again."
            )
    for scratch in scratch_folders(folders):
        path = target / scratch
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise SkillsTreeError(
                f"{scratch} is no folder, and the install builds the skills "
                "folders in a folder of that name, so nothing was installed. "
                "Move it away, then run materialize again."
            )
    home = folders.home
    wanted = {home, *(Path(rel).parent.as_posix() for rel in produced)}
    for folder in sorted(wanted):
        if folder != home and not folder.startswith(home + "/"):
            continue
        blocker = _file_in_the_way(target, folder)
        if blocker is not None:
            raise SkillsTreeError(
                f"{shown(blocker)} is a file where the folder {folder} "
                "belongs, so nothing was installed. Move the file away, then "
                "run materialize again."
            )
    claude: str = rule().CLAUDE_SKILLS
    blocker = _file_in_the_way(target, claude)
    if blocker is not None:
        raise SkillsTreeError(
            f"{shown(blocker)} is a file where the folder {claude} belongs, "
            "so nothing was installed. Move the file away, then run "
            "materialize again."
        )


def _file_in_the_way(target: Path, folder: str) -> str | None:
    path = target
    for part in Path(folder).parts:
        path = path / part
        if path.exists() and not path.is_dir():
            return path.relative_to(target).as_posix()
    return None


def plan_settle(target: Path, folders: SkillsFolders, produced: set[str]) -> Settle:
    """Return what an install must move, or raise before anything is written.

    `produced` holds the project-relative paths the install writes. A file of
    the Claude folder that the install writes anyway is the harness's, and so
    is one the retired-paths manifest names. Every other file there is the
    project's.

    With no home beside it the folder is an older install's, and its project
    files are carried into the home, whether a declared extension or not; the
    extras report then names each for the materialize skill to classify.

    With a home beside it the rule's `copy_state` compares the two by
    content. A stale file, which still has the digest the last install
    recorded, is rewritten. A file written in a recorded copy may be a
    person's work: the install stops and names it.

    A copy without a record is an older install's, or one whose move was
    stopped part-way. There a harness file is rewritten, a project file the
    home lacks is carried, and only a project file that differs in both
    folders stops the install.
    """
    _refuse_unusable_folders(target, folders, produced)
    claude: str = rule().CLAUDE_SKILLS
    home = folders.home
    root = target / claude
    if not root.is_dir():
        return Settle(home)
    retired = read_manifest()

    def of_the_project(rel: str) -> bool:
        return f"{home}/{rel}" not in produced and not covered(
            f"{claude}/{rel}", retired
        )

    removed = (claude,) if folders.mirror is None else ()
    if not (target / home).is_dir():
        files: list[str] = rule().skill_files(root)
        own = tuple((claude, rel) for rel in files if of_the_project(rel))
        return Settle(home, own, removed)
    state = rule().copy_state(target / home, root)
    edited: tuple[str, ...] = state.edited
    carried: tuple[tuple[str, str], ...] = ()
    if not (root / rule().COPY_RECORD).is_file():
        own_edited = [rel for rel in edited if of_the_project(rel)]
        carried = tuple(
            (claude, rel) for rel in own_edited if not (target / home / rel).exists()
        )
        edited = tuple(rel for rel in own_edited if (target / home / rel).exists())
    if edited:
        listed = "\n".join(f"  {shown(f'{claude}/{rel}')}" for rel in edited)
        raise SkillsTreeError(
            f"{len(edited)} file(s) in {claude} were written there and "
            f"would be lost, so nothing was installed:\n{listed}\n"
            f"{claude} is a copy that every install rewrites from {home}. "
            f"Move each file into {home}, or delete it, then run materialize "
            "again."
        )
    dropped = tuple(rel for rel in state.stale if not (target / home / rel).is_file())
    stale = tuple(rel for rel in state.stale if rel not in dropped)
    return Settle(home, carried, removed, stale, dropped)


def staging_folder(home: str) -> str:
    """Return the sibling of the home in which the one move collects its files."""
    return (Path(home).parent / STAGING_NAME).as_posix()


def _remove(target: Path, folder: str) -> None:
    write_guard.remove_tree(target / folder)
    left = target / folder
    if left.exists() or left.is_symlink():
        remaining = next(
            (p.relative_to(target).as_posix() for p in sorted(left.rglob("*"))),
            folder,
        )
        raise SkillsTreeError(
            f"{folder} could not be removed: {shown(remaining)} is still "
            "there. The install stopped at that step. Remove the folder by "
            "hand, or make it writable, then run materialize again."
        )


def _clear_scratch(target: Path, scratch: str) -> None:
    # What a run that was stopped left behind; the up-front check has held it
    # to a real folder.
    if (target / scratch).is_dir():
        _remove(target, scratch)


def settle(target: Path, plan: Settle) -> list[str]:
    """Carry the project's own skill files into the home, remove the former copy, and return the report lines.

    With no home yet, the carried files are collected in a sibling folder,
    which becomes the home in one rename: a run stopped before the rename
    leaves no home, and the next run carries every file again. Into a home
    that exists, each file is written under a temporary name and renamed, so
    a stopped run leaves no half-written skill that would read as an edit.
    """
    staging = staging_folder(plan.home)
    _clear_scratch(target, staging)
    lines = []
    if plan.carried:
        into = plan.home if (target / plan.home).is_dir() else staging
        for former, rel in plan.carried:
            dest = target / into / rel
            write_guard.mkdir(dest.parent, parents=True, exist_ok=True)
            partial = dest.with_name(dest.name + INCOMING_SUFFIX)
            write_guard.copy(target / former / rel, partial)
            write_guard.rename(partial, dest)
        if into == staging:
            write_guard.rename(target / staging, target / plan.home)
        formers = ", ".join(dict.fromkeys(former for former, _ in plan.carried))
        lines.append(
            f"skills: {len(plan.carried)} project file(s) carried from "
            f"{formers} to {plan.home}"
        )
        lines.extend(f"skills:   carried {shown(rel)}" for _, rel in plan.carried)
    for former in plan.removed:
        _remove(target, former)
        lines.append(
            f"skills: {former} removed — the project carries no Claude Code, "
            f"and its tools read {plan.home}"
        )
    return lines


def copy_lines(plan: Settle, copy: str | None) -> list[str]:
    """Return what the rewrite changes in the copy beyond the harness's own files, as the plan and the run both print it."""
    if copy is None:
        return []
    lines = []
    if plan.stale:
        lines.append(
            f"{len(plan.stale)} file(s) of {copy} were behind {plan.home} and "
            "are rewritten from it"
        )
    skills = list(dict.fromkeys(shown(rel.split("/", 1)[0]) for rel in plan.dropped))
    lines.extend(
        f"{copy}/{skill} is removed from the copy: {plan.home} no longer holds it"
        for skill in skills
    )
    return lines


def _declared_extensions(layout: Path) -> list[str]:
    try:
        data = tomllib.loads(layout.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return []
    harness = data.get("harness")
    declared = harness.get("extensions") if isinstance(harness, dict) else None
    if not isinstance(declared, list):
        return []
    return [entry for entry in declared if isinstance(entry, str)]


def carried_extensions(target: Path, plan: Settle) -> list[str]:
    """Rename the declared extensions that sat in a former folder, in the layout and in .gitignore; return the report lines.

    An entry also counts when a person moved its files: it names a path in
    the Claude folder, and the home holds that path. The entries are read as
    TOML. The line is rewritten only where it is the one-line form the
    scaffold writes; any other form is the project's own text, and the rename
    is printed for a person to make.
    """
    formers = {former for former, _ in plan.carried} | set(plan.removed)
    layout = target / "scripts" / "layout.toml"
    if not layout.is_file():
        return []
    declared = _declared_extensions(layout)
    renamed = {
        entry: plan.home + entry[len(former) :]
        for entry in declared
        for former in formers
        if entry == former or entry.startswith(former + "/")
    }
    renamed.update(_moved_by_hand(target, plan.home, declared))
    if not renamed:
        return []
    text, _ = text_and_newline(layout)
    match = EXTENSIONS_LINE.search(text)
    one_line = [] if match is None else _one_line_entries(match.group(1))
    reincluded = _rename_reincludes(target / ".gitignore", renamed)
    if match is None or one_line != declared:
        return [
            f"skills: scripts/layout.toml still lists the extension "
            f"{shown(old)}, and the file is now under {plan.home}. The line "
            f'was left as written. Change the entry to "{shown(new)}".'
            for old, new in renamed.items()
        ] + reincluded
    entries = list(dict.fromkeys(renamed.get(entry, entry) for entry in declared))
    line = "extensions = [" + ", ".join(f'"{e}"' for e in entries) + "]"
    write_guard.write_text(
        layout, text[: match.start()] + line + text[match.end() :], encoding="utf-8"
    )
    lines = [
        f"skills: extension {shown(old)} is now {shown(new)} in scripts/layout.toml"
        for old, new in renamed.items()
    ]
    return lines + reincluded


def _moved_by_hand(target: Path, home: str, declared: list[str]) -> dict[str, str]:
    """Return the entries below the Claude folder whose path the home holds, each with its path there."""
    former: str = rule().CLAUDE_SKILLS
    moved = {}
    for entry in declared:
        below = entry.rstrip("/")[len(former) :]
        if not entry.startswith(former + "/") or not below.strip("/"):
            continue
        # The entry is the project's text: a path that leaves the home is
        # never looked up.
        if ".." in Path(below).parts or "//" in entry or "/./" in entry:
            continue
        if (target / (home + below)).exists():
            moved[entry] = home + entry[len(former) :]
    return moved


def _one_line_entries(inner: str) -> list[str] | None:
    entries = []
    for part in inner.split(","):
        entry = part.strip()
        if not entry:
            continue
        if not re.fullmatch(r'"[^"\\]*"', entry):
            return None
        entries.append(entry[1:-1])
    return entries


def _rename_reincludes(gitignore: Path, renamed: dict[str, str]) -> list[str]:
    """Rename the re-include lines of the renamed extensions; return a line for each one left as written."""
    if not gitignore.is_file() or gitignore.is_symlink():
        return []
    by_path = {old.rstrip("/"): new.rstrip("/") for old, new in renamed.items()}
    # Split at the line feed alone, as git reads the file: a separator inside
    # a line stays in it.
    text, _ = text_and_newline(gitignore)
    lines = text.removesuffix("\n").split("\n")
    out = []
    left = []
    for line in lines:
        match = REINCLUDE.match(line.removesuffix("\r"))
        if match is not None and match.group(2) in by_path:
            suffix = match.group(3) or ""
            ending = "\r" if line.endswith("\r") else ""
            out.append(f"!{match.group(1)}{by_path[match.group(2)]}{suffix}{ending}")
            continue
        out.append(line)
        if any(old in line for old in by_path) and not line.lstrip().startswith("#"):
            left.append(
                f"skills: .gitignore still names a renamed extension in the "
                f"line '{shown(line)}', which was left as written. Change the path "
                "in it by hand."
            )
    if out != lines:
        write_guard.write_text(gitignore, "\n".join(out) + "\n", encoding="utf-8")
    return left


def write_mirror(target: Path, folders: SkillsFolders) -> int:
    """Rewrite Claude Code's copy of the home, file for file, and return how many files it holds.

    The new copy is built beside the old one with its record, then swapped in
    by rename, so the files and the record that describes them change
    together. A run stopped while it builds leaves the old copy as it was.
    One stopped between the two renames leaves no copy, and the next run
    writes it.
    """
    if folders.mirror is None:
        return 0
    _, incoming, outgoing = scratch_folders(folders)
    _clear_scratch(target, incoming)
    _clear_scratch(target, outgoing)
    home = target / folders.home
    copied = 0
    digests = {}
    for rel in runtime_files(home):
        dest = target / incoming / rel
        write_guard.mkdir(dest.parent, parents=True, exist_ok=True)
        write_guard.copy(home / rel, dest)
        digests[rel] = rule().file_digest(dest)
        copied += 1
    # What this run wrote, so the next one can tell a file the home outdated
    # from a file written in the copy.
    write_guard.mkdir(target / incoming, parents=True, exist_ok=True)
    write_guard.write_text(
        target / incoming / rule().COPY_RECORD,
        rule().copy_record_text(digests),
        encoding="utf-8",
    )
    if (target / folders.mirror).is_dir():
        write_guard.rename(target / folders.mirror, target / outgoing)
    write_guard.rename(target / incoming, target / folders.mirror)
    _remove(target, outgoing)
    return copied
