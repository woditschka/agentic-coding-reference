#!/usr/bin/env python3
"""Prune retired engine files from a consumer project on the marketplace channel.

    python3 prune-retired.py <plugin-root> <target-dir> [--dry-run]

Removes each path of the plugin's bundled retired-paths manifest present in
the target, bounded to the engine-sliver namespaces this channel's installs
own and to paths that resolve inside the target; anything else is reported
for hand removal. Runs from the read-only plugin cache; stdlib only.
"""

import contextlib
import glob
import os
import re
import sys
import tomllib

sys.dont_write_bytecode = True

from pathlib import Path  # noqa: E402

USAGE = (
    "usage: prune-retired.py <plugin-root> <target-dir> [--dry-run] [--former-layout]"
)
POSITIONAL_ARGS = 2
USAGE_EXIT = 2
_CTRL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")
# The agent bodies of a copy-channel install never fall under a prune.
_NEVER_PRUNED_PREFIX = ".claude/agents/"
# The harness's own directory under scripts/.
_ENGINE_PREFIX = "scripts/agent-team/"
# One stack alone shipped a gate script, and its plugin still carries it. On
# any other stack a script of that name is the project's.
_FORMER_GATE = "scripts/gate.sh"
_GATE = f"{_ENGINE_PREFIX}gate.sh"


def _printable(text: str) -> str:
    # Line separators and direction marks are dropped with the control bytes.
    return "".join(ch for ch in _CTRL_RE.sub("", text) if ch.isprintable())


def parse_manifest(text: str) -> list[str]:
    """Return the manifest entries minus comments, blanks, and any hostile or malformed shape."""
    # The producer battery validates the manifest; this is defense in depth.
    entries = []
    for raw in text.splitlines():
        if raw.lstrip().startswith("#"):
            continue
        entry = raw.strip()
        if not entry:
            continue
        parts = Path(entry).parts
        if (
            Path(entry).is_absolute()
            or ".." in parts
            or "." in parts
            or not parts
            or "#" in entry
            or any(ch.isspace() for ch in entry)
        ):
            continue
        entries.append(entry)
    return entries


def engine_sliver(plugin_root: Path) -> tuple[str, ...] | None:
    """Return the deletable namespaces from the bundled registry, or None when it is unreadable."""
    # The bundled registry sits beside this script in the plugin cache.
    sys.path.insert(0, str(plugin_root))
    try:
        from registry import ENGINE_SLIVER  # noqa: PLC0415
    except Exception:  # noqa: BLE001 — any import defect means report-only
        return None
    # scripts/ as a whole stays a deletable namespace: the manifest retires the
    # engines an older install left beside the engine directory. prune_file
    # holds that to the run that creates the directory.
    return ("scripts/", *(f"{p.rstrip('/')}/" for p in ENGINE_SLIVER))


def declared_extensions(target: Path) -> list[str] | None:
    """Return the declared extension entries, or None when the layout exists and cannot be read."""
    layout = target / "scripts" / "layout.toml"
    if not layout.is_file():
        return []
    try:
        table = tomllib.loads(layout.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, OSError):
        return None
    harness = table.get("harness")
    if not isinstance(harness, dict):
        return []
    exts = harness.get("extensions", [])
    if not isinstance(exts, list) or not all(isinstance(e, str) for e in exts):
        return None
    return exts


def under(path: str, prefixes: list[str] | tuple[str, ...]) -> bool:
    """Report whether a path is one of the prefixes or beneath one."""
    return any(
        path == p.rstrip("/") or path.startswith(p.rstrip("/") + "/") for p in prefixes
    )


def _contained(candidate: Path, target_resolved: Path) -> bool:
    # A symlink, or a path through one, that resolves outside is never deleted.
    try:
        return candidate.resolve(strict=True).is_relative_to(target_resolved)
    except OSError:
        return False


def _dir_files(base: Path) -> list[Path]:
    # os.walk with followlinks=False: pathlib's rglob follows directory
    # symlinks on Python 3.11 and 3.12.
    found: list[Path] = []
    for root, _dirs, files in os.walk(base, followlinks=False):
        found.extend(Path(root) / name for name in files)
    return sorted(found)


def _candidates(target: Path, entry: str) -> list[Path]:
    if entry.endswith("/"):
        base = target / entry.rstrip("/")
        return _dir_files(base) if base.is_dir() and not base.is_symlink() else []
    path = target / entry
    return [path] if path.is_file() else []


class Pruner:
    """One prune over a target: the manifest, the plugin's produced set, and the guards."""

    def __init__(
        self, plugin_root: Path, target: Path, *, dry_run: bool, former_layout: bool
    ) -> None:
        """Read the produced set, the sliver, and the target's declared extensions."""
        self.target = target
        self.former_layout = former_layout
        self.target_resolved = target.resolve()
        self.dry_run = dry_run
        self.sliver = engine_sliver(plugin_root)
        engine = plugin_root / "_engine"
        self.produced = {
            p.relative_to(engine).as_posix() for p in engine.rglob("*") if p.is_file()
        }
        self.extensions = declared_extensions(target)
        self.removed = 0
        self.removed_files: list[Path] = []

    def kept_reason(self, candidate: Path) -> str | None:
        """Return why a candidate stays, the empty string when silently, or None when the prune removes it."""
        rel = candidate.relative_to(self.target).as_posix()
        shown = _printable(rel)
        # A path the current plugin still produces wins over a stale manifest.
        if (
            rel in self.produced
            or rel.startswith(_NEVER_PRUNED_PREFIX)
            or (rel == _FORMER_GATE and _GATE not in self.produced)
        ):
            return ""
        # Beside the engine directory a file is the project's once the
        # directory exists; a retired name on it is a coincidence.
        if (
            rel.startswith("scripts/")
            and not rel.startswith(_ENGINE_PREFIX)
            and not self.former_layout
        ):
            return ""
        if under(rel, self.extensions or []):
            return f"prune: kept {shown} (declared extension)"
        if self.sliver is None or not under(rel, self.sliver):
            # Outside the namespaces this channel's installs own, a consumer
            # file at a colliding name would be unrecoverable.
            where = (
                "the folders this install owns are not known"
                if self.sliver is None
                else "it lies outside the folders this install owns"
            )
            return (
                f"prune: {shown} has the name of a file an earlier harness "
                f"release installed, and {where}, so it was left in place. "
                "Remove it by hand, or list it in [harness] extensions to "
                "keep it."
            )
        if not _contained(candidate, self.target_resolved):
            return f"prune: skipped {shown} (resolves outside the project)"
        return None

    def prune_file(self, candidate: Path) -> None:
        """Remove one candidate, or report why it stays."""
        reason = self.kept_reason(candidate)
        if reason is not None:
            if reason:
                print(reason)
            return
        shown = _printable(candidate.relative_to(self.target).as_posix())
        if self.dry_run:
            print(f"prune: would remove {shown} (retired)")
        else:
            candidate.unlink()
            print(f"prune: removed {shown} (retired)")
            self.removed_files.append(candidate)
        self.removed += 1

    def clean_former_layout(self) -> None:
        """Remove the bytecode of each removed engine beside the engine directory, then the folders left empty."""
        for engine in self.removed_files:
            rel = engine.relative_to(self.target).as_posix()
            if rel.startswith("scripts/") and not rel.startswith(_ENGINE_PREFIX):
                # A leftover that will not go is no reason to stop the prune.
                with contextlib.suppress(OSError):
                    self._remove_what_it_leaves(engine)

    def _remove_what_it_leaves(self, engine: Path) -> None:
        cache = engine.parent / "__pycache__"
        if cache.is_dir() and not cache.is_symlink():
            for compiled in cache.glob(f"{glob.escape(engine.stem)}.*.pyc"):
                compiled.unlink()
            if not any(cache.iterdir()):
                cache.rmdir()
        folder = engine.parent
        while folder != self.target / "scripts":
            if folder.is_dir() and (folder.is_symlink() or any(folder.iterdir())):
                return
            if folder.is_dir():
                folder.rmdir()
            folder = folder.parent

    def empties(self, entry: str) -> bool:
        """Report whether a prune leaves a retired directory empty, so that it goes too."""
        base = self.target / entry.rstrip("/")
        if not base.is_dir() or base.is_symlink():
            return False
        if not _contained(base, self.target_resolved):
            return False
        for root, dirs, files in os.walk(base, followlinks=False):
            # A linked directory is no candidate and is never removed.
            if any((Path(root) / name).is_symlink() for name in dirs):
                return False
            if any(self.kept_reason(Path(root) / name) is not None for name in files):
                return False
        return True

    def remove_empty_dirs(self, entry: str) -> None:
        """Remove a fully emptied retired directory tree bottom-up, keeping any dir a kept file lives in."""
        base = self.target / entry.rstrip("/")
        if self.dry_run or not base.is_dir() or base.is_symlink():
            return
        # A symlinked parent would walk, and empty, a tree outside the project.
        if not _contained(base, self.target_resolved):
            return
        subdirs = sorted(
            (p for p in base.rglob("*") if p.is_dir() and not p.is_symlink()),
            reverse=True,
        )
        for d in subdirs:
            if not any(d.iterdir()):
                d.rmdir()
        if not any(base.iterdir()):
            base.rmdir()


def removals(plugin_root: Path, target: Path) -> frozenset[str]:
    """Return the target-relative paths a prune removes, a directory with a trailing slash; write nothing."""
    manifest = plugin_root / "retired-paths.txt"
    if not manifest.is_file():
        return frozenset()
    pruner = Pruner(plugin_root, target, dry_run=True, former_layout=False)
    if pruner.extensions is None:
        return frozenset()
    removed: set[str] = set()
    for entry in parse_manifest(manifest.read_text(encoding="utf-8")):
        removed.update(
            candidate.relative_to(target).as_posix()
            for candidate in _candidates(target, entry)
            if pruner.kept_reason(candidate) is None
        )
        if entry.endswith("/") and pruner.empties(entry):
            removed.add(entry)
    return frozenset(removed)


def prune(
    plugin_root: Path, target: Path, *, dry_run: bool, former_layout: bool = False
) -> int:
    """Prune the target against the plugin's manifest and return the exit code."""
    manifest = plugin_root / "retired-paths.txt"
    if not manifest.is_file():
        print(
            "prune: the plugin carries no retired-paths.txt, so there is "
            "nothing to remove."
        )
        return 0
    entries = parse_manifest(manifest.read_text(encoding="utf-8"))
    pruner = Pruner(plugin_root, target, dry_run=dry_run, former_layout=former_layout)
    if pruner.sliver is None:
        print(
            "prune: the plugin's list of installed paths could not be read, "
            "so nothing is removed and each file an earlier release left is "
            "only named. Reinstall the plugin.",
            file=sys.stderr,
        )
    if pruner.extensions is None:
        print(
            "prune: scripts/layout.toml could not be read as TOML, or its "
            "[harness] extensions is not a list of paths, so no file an "
            "earlier release left was removed. Correct the file, then run "
            "the plugin's materialize skill again.",
            file=sys.stderr,
        )
        return 0
    for entry in entries:
        for candidate in _candidates(target, entry):
            pruner.prune_file(candidate)
        if entry.endswith("/"):
            pruner.remove_empty_dirs(entry)
    pruner.clean_former_layout()
    if pruner.removed == 0:
        print("prune: no retired files removed")
    return 0


def main(argv: list[str]) -> int:
    """Prune from the command line and return the exit code."""
    flags = {"--dry-run", "--former-layout"}
    args = [a for a in argv[1:] if a not in flags]
    dry_run = "--dry-run" in argv[1:]
    former_layout = "--former-layout" in argv[1:]
    if len(args) != POSITIONAL_ARGS:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    return prune(
        Path(args[0]).resolve(),
        Path(args[1]).resolve(),
        dry_run=dry_run,
        former_layout=former_layout,
    )


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
