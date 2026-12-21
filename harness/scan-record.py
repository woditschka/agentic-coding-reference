#!/usr/bin/env python3
"""Sum a set of scanner reports and compare the sum with the recorded scan.

Usage: harness/scan-record.py <reports-dir> --begin
       harness/scan-record.py <reports-dir> [--write]
       harness/scan-record.py --scanned

The folder holds two SkillSpector JSON reports per plugin: `<plugin>.json`
from a plain scan and `<plugin>-baseline.json` from a scan under the plugin's
shipped baseline. It holds the same pair for each generated branch, named
`marketplace` and `agent-team`: a scan of the branch's whole tree, as
`release-branch.sh export` wrote it under .scratch/branches/. The sum keeps,
per plugin and per branch, each finding as rule and file with its count, the
count per severity, the score and advice of both scans, and the files
inspected in part. Line numbers are left out, so an edit above a finding is
no change.

Without a flag the sum is compared with harness/marketplace/scan-record.json:
every difference prints on its own line and the exit code is 1. --write
replaces the record. Only a static scan is recorded: a scan with the model
stage differs between two runs, so its sum is compared and never written
(exit 2). The scanner is run by the scan-plugins skill, never from here.

The sum also keeps one digest per plugin, over every file of the built plugin
except the five a release writes. A symlink counts by its name and target and
is never followed. A branch's digest is over its exported tree, with the
stamp files left out and the version read as one fixed word where a file
states it.
--begin keeps the digests of the built plugins and the exported branches beside the
reports, before the scanner writes one. --write refuses reports with no
digests kept before them, and a plugin whose digest differs from the kept
one: a build copies each file with the time of its source, so a file's time
says nothing about the build. A comparison names such a plugin as a
difference. --scanned reads no report: it compares the digests of the plugins
and the exported branches on disk with the recorded ones, and exits 1 when
one changed after its scan or was never scanned. release-version.sh exports
the branches and runs it before a cut.
Stdlib only.
"""

import fnmatch
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import write_guard  # noqa: E402

RECORD = HERE / "marketplace" / "scan-record.json"
PLUGINS = HERE.parent / ".scratch" / "marketplace" / "plugins"
# The tree of each generated branch, as release-branch.sh export writes it.
BRANCHES = HERE.parent / ".scratch" / "branches"
# The two kinds of folder a scan reads, as the record names them.
GROUPS = ("plugins", "branches")
# A release writes these after the scan; every other file is what was scanned.
RELEASE_WRITTEN = frozenset(
    {"VERSION", "VERSION-DATE", "retired-paths.txt", "UPGRADE-FLOOR"}
)
# A release writes one key of the plugin manifest; the rest of it was scanned.
MANIFEST = ".claude-plugin/plugin.json"
MANIFEST_RELEASE_KEY = "version"
# What a machine leaves in a folder and git ignores: never part of a plugin.
# Where a branch tree holds the files a release writes: the installer's folder
# on the branch agent-team, each plugin's on the branch marketplace.
BRANCH_STAMP_FOLDERS = ("harness", "plugins/*")
# The files of a branch tree that state the release's version in their text.
BRANCH_VERSIONED = (
    "README.md",
    ".claude-plugin/*.json",
    "plugins/*/.claude-plugin/*.json",
)
VERSION_AS_SCANNED = b"{{VERSION}}"
MACHINE_FILES = frozenset({".DS_Store"})
MACHINE_DIRS = frozenset({"__pycache__"})
BASELINED_SUFFIX = "-baseline"
# The digests of the plugins as --begin found them before their scan, kept
# beside the reports. A report ends in .json, so this name is none.
KEPT_DIGESTS = "plugins.sha256"
USAGE = (
    "usage: harness/scan-record.py <reports-dir> --begin\n"
    "       harness/scan-record.py <reports-dir> [--write]\n"
    "       harness/scan-record.py --scanned"
)
SAME_EXIT = 0
DIFFERENT_EXIT = 1
USAGE_EXIT = 2

# A report is tool output over project files, and the record is a file a
# person can edit: every text of either reaches the terminal with its
# non-printable characters replaced.
_UNPRINTABLE_RE = re.compile(r"[^\x20-\x7e]")

Summary = dict[str, Any]

CHANGED = "files changed since the recorded scan"

# The per-plugin sums that are counts by key, and the word a difference uses.
COUNT_KEYS = {"findings": "finding", "severities": "severity", "open": "open finding"}


class ScanRecordError(Exception):
    """A report folder or a record that cannot be summed or read."""


def _shown(value: object) -> str:
    return _UNPRINTABLE_RE.sub("?", str(value))


def _report(path: Path) -> dict[str, Any]:
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ScanRecordError(
            f"{_shown(path.name)}: not a readable JSON report"
        ) from error
    if not isinstance(report, dict) or not isinstance(report.get("issues"), list):
        raise ScanRecordError(f"{_shown(path.name)}: not a scanner report")
    return report


def _findings(report: dict[str, Any], name: str) -> dict[str, int]:
    try:
        keys = [
            _shown(f"{issue['id']} {issue['location']['file']}")
            for issue in report["issues"]
        ]
    except (KeyError, TypeError) as error:
        raise ScanRecordError(f"{name}: a finding lacks its rule or file") from error
    return dict(sorted(Counter(keys).items()))


def _field(report: dict[str, Any], name: str, *path: str) -> object:
    value: object = report
    for key in path:
        if not isinstance(value, dict) or key not in value:
            raise ScanRecordError(f"{name}: the report lacks {'.'.join(path)}")
        value = value[key]
    return value


def _score(report: dict[str, Any], name: str) -> int | float:
    score = _field(report, name, "risk_assessment", "score")
    if isinstance(score, bool) or not isinstance(score, int | float):
        raise ScanRecordError(f"{name}: the score is not a number")
    return score


def _advice(report: dict[str, Any], name: str) -> str:
    return _shown(_field(report, name, "risk_assessment", "recommendation"))


def _partial_files(report: dict[str, Any], name: str) -> list[str]:
    exceptions = _field(report, name, "analysis_completeness", "ledger_exceptions")
    try:
        paths = {_shown(entry["path"]) for entry in exceptions}  # type: ignore[attr-defined]
    except (KeyError, TypeError) as error:
        raise ScanRecordError(
            f"{name}: a file inspected in part lacks its path"
        ) from error
    return sorted(paths)


def _plugin_summary(
    plain: tuple[str, dict[str, Any]], baselined: tuple[str, dict[str, Any]]
) -> Summary:
    plain_name, plain_report = plain
    baselined_name, baselined_report = baselined
    findings = _findings(plain_report, plain_name)
    severities = Counter(
        _shown(issue.get("severity")) for issue in plain_report["issues"]
    )
    return {
        "findings": findings,
        "severities": dict(sorted(severities.items())),
        "score": _score(plain_report, plain_name),
        "advice": _advice(plain_report, plain_name),
        "open": _findings(baselined_report, baselined_name),
        "open_score": _score(baselined_report, baselined_name),
        "open_advice": _advice(baselined_report, baselined_name),
        "partial_files": _partial_files(plain_report, plain_name),
    }


def _plugin_files(plugin_dir: Path) -> list[Path]:
    """Return every file and symlink of the plugin that a scan stands for."""
    if not plugin_dir.is_dir():
        raise ScanRecordError(f"{_shown(plugin_dir.name)}: no such plugin directory")
    found = []
    for folder, dirs, files in os.walk(plugin_dir):
        base = Path(folder)
        links = [name for name in dirs if (base / name).is_symlink()]
        dirs[:] = [d for d in dirs if d not in MACHINE_DIRS and d not in links]
        for name in (*files, *links):
            path = base / name
            relative = path.relative_to(plugin_dir).as_posix()
            if relative not in RELEASE_WRITTEN and name not in MACHINE_FILES:
                found.append(path)
    return sorted(found)


def _branch_files(branch_dir: Path) -> list[Path]:
    """Return every file and symlink of an exported branch tree."""
    # The export holds tracked files alone: none is a machine's leftover.
    if not branch_dir.is_dir():
        raise ScanRecordError(f"{_shown(branch_dir.name)}: no such exported branch")
    found = []
    for folder, dirs, files in os.walk(branch_dir):
        base = Path(folder)
        links = [name for name in dirs if (base / name).is_symlink()]
        dirs[:] = [d for d in dirs if d not in links]
        found += [base / name for name in (*files, *links)]
    return sorted(found)


def _is_release_written(name: str) -> bool:
    """Return whether a release writes this file of a branch whole."""
    folder, _, base = name.rpartition("/")
    # A pattern's "*" stands for one folder name: fnmatch alone crosses "/".
    return base in RELEASE_WRITTEN and any(
        folder.count("/") == holder.count("/") and fnmatch.fnmatchcase(folder, holder)
        for holder in BRANCH_STAMP_FOLDERS
    )


def _states_the_version(name: str) -> bool:
    """Return whether a release writes its version into this file of a branch."""
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in BRANCH_VERSIONED)


def _branch_version(branch_dir: Path) -> bytes:
    """Return the version an exported branch tree is stamped with, empty when it has none."""
    for holder in BRANCH_STAMP_FOLDERS:
        for stamp in sorted(branch_dir.glob(f"{holder}/VERSION")):
            if stamp.is_file() and not stamp.is_symlink():
                return stamp.read_bytes().strip()
    return b""


def plugin_digest(plugin_dir: Path) -> str:
    """Return one digest over the plugin's files, the release-written ones left out."""
    whole = hashlib.sha256()
    for path in _plugin_files(plugin_dir):
        name = path.relative_to(plugin_dir).as_posix()
        if path.is_symlink():
            content = f"link:{path.readlink()}"
        elif name == MANIFEST:
            content = hashlib.sha256(_manifest_as_scanned(path)).hexdigest()
        else:
            content = hashlib.sha256(path.read_bytes()).hexdigest()
        whole.update(f"{name}\0{content}\n".encode("utf-8", "surrogateescape"))
    return whole.hexdigest()


def branch_digest(branch_dir: Path) -> str:
    """Return one digest over an exported branch tree, what a release writes left out."""
    # A release stamps the tree after its scan. The stamp files are left out,
    # and the version reads as one fixed word where a file states it, so the
    # tree a release ships compares equal to the one that was scanned.
    version = _branch_version(branch_dir)
    whole = hashlib.sha256()
    for path in _branch_files(branch_dir):
        name = path.relative_to(branch_dir).as_posix()
        if _is_release_written(name):
            continue
        if path.is_symlink():
            content = f"link:{path.readlink()}"
        else:
            raw = path.read_bytes()
            if version and _states_the_version(name):
                raw = raw.replace(version, VERSION_AS_SCANNED)
            content = hashlib.sha256(raw).hexdigest()
        whole.update(f"{name}\0{content}\n".encode("utf-8", "surrogateescape"))
    return whole.hexdigest()


def _names_apart(plugins: list[str], branches: list[str]) -> None:
    """Refuse a branch that is named as a plugin is: one name is one entry of the kept digests."""
    shared = sorted(set(plugins) & set(branches))
    if shared:
        raise ScanRecordError(
            f"{_shown(', '.join(shared))}: the name of a plugin and of an "
            "exported branch"
        )


def _folders(root: Path) -> list[str]:
    """Return the names of the folders directly under a root, none when it is absent."""
    if not root.is_dir():
        return []
    return sorted(
        path.name for path in root.iterdir() if path.is_dir() and not path.is_symlink()
    )


def _manifest_as_scanned(path: Path) -> bytes:
    # A manifest that is no JSON object counts whole, so damage shows as a change.
    raw = path.read_bytes()
    try:
        manifest = json.loads(raw)
    except ValueError:
        return raw
    if not isinstance(manifest, dict):
        return raw
    manifest.pop(MANIFEST_RELEASE_KEY, None)
    return json.dumps(manifest, sort_keys=True).encode("utf-8")


def _read_kept(kept: Path) -> dict[str, str]:
    # One line per plugin: the digest, two spaces, the name.
    digests = {}
    for line in kept.read_text(encoding="utf-8").splitlines():
        digest, _, name = line.partition("  ")
        if name:
            digests[name] = digest
    return digests


def keep_digests(reports: Path, plugins: Path, branches: Path) -> int:
    """Keep the digest of every built plugin and exported branch beside the reports a scan is about to write."""
    names = _folders(plugins)
    if not names:
        raise ScanRecordError(f"{_shown(plugins)}: no built plugin found")
    lines = [f"{plugin_digest(plugins / name)}  {name}\n" for name in names]
    exported = _folders(branches)
    _names_apart(names, exported)
    lines += [f"{branch_digest(branches / name)}  {name}\n" for name in exported]
    kept = reports / KEPT_DIGESTS
    try:
        with write_guard.write_scope(reports):
            write_guard.mkdir(reports, parents=True, exist_ok=True)
            write_guard.write_text(kept, "".join(lines), encoding="utf-8")
    except OSError as error:
        raise ScanRecordError(
            f"{_shown(kept)}: the digests cannot be kept ({_shown(error)})"
        ) from error
    return len(names) + len(exported)


def digests_at_scan(reports: Path) -> dict[str, str] | None:
    """Return each plugin's digest as kept before the scan, or None when none was kept before every report."""
    kept = reports / KEPT_DIGESTS
    try:
        oldest_report = min(path.stat().st_mtime for path in reports.glob("*.json"))
        # Digests kept after a report say nothing of what that report read.
        if not kept.is_file() or kept.stat().st_mtime > oldest_report:
            return None
        return _read_kept(kept)
    except (OSError, ValueError) as error:
        raise ScanRecordError(
            f"{_shown(kept)}: the kept digests cannot be read ({_shown(error)})"
        ) from error


def _changed_since_scan(at_scan: dict[str, str], scanned: Summary) -> list[str]:
    """Return the plugins whose files are no longer the ones kept before the scan."""
    return [
        name
        for group in GROUPS
        for name, summary in scanned[group].items()
        if at_scan.get(name) != summary["digest"]
    ]


def summarize(reports: Path, plugins: Path, branches: Path | None = None) -> Summary:
    """Return the sum of every plugin's and every branch's two reports in the folder."""
    found = sorted(reports.glob("*.json"))
    plain_paths = [p for p in found if not p.stem.endswith(BASELINED_SUFFIX)]
    if not plain_paths:
        raise ScanRecordError(f"{_shown(reports)}: no plain report found")
    for path in found:
        twin = path.with_name(f"{path.stem.removesuffix(BASELINED_SUFFIX)}.json")
        if twin not in plain_paths:
            raise ScanRecordError(f"{_shown(twin.name)}: the plain report is missing")
    sums: dict[str, dict[str, Summary]] = {group: {} for group in GROUPS}
    exported = set(_folders(branches)) if branches is not None else set()
    _names_apart(_folders(plugins), sorted(exported))
    scanners: set[str] = set()
    modes: set[bool] = set()
    for plain_path in plain_paths:
        baselined_path = plain_path.with_name(
            f"{plain_path.stem}{BASELINED_SUFFIX}.json"
        )
        if not baselined_path.is_file():
            raise ScanRecordError(
                f"{_shown(baselined_path.name)}: the baselined report is missing"
            )
        plain, baselined = _report(plain_path), _report(baselined_path)
        for report, path in ((plain, plain_path), (baselined, baselined_path)):
            name = _shown(path.name)
            scanners.add(
                _shown(_field(report, name, "metadata", "skillspector_version"))
            )
            mode = _field(report, name, "metadata", "llm_requested")
            if not isinstance(mode, bool):
                raise ScanRecordError(f"{name}: llm_requested is not true or false")
            modes.add(mode)
        summary = _plugin_summary(
            (_shown(plain_path.name), plain),
            (_shown(baselined_path.name), baselined),
        )
        stem = plain_path.stem
        if branches is not None and stem in exported:
            summary["digest"] = branch_digest(branches / stem)
            sums["branches"][_shown(stem)] = summary
        else:
            summary["digest"] = plugin_digest(plugins / stem)
            sums["plugins"][_shown(stem)] = summary
    if len(scanners) != 1 or len(modes) != 1:
        raise ScanRecordError(
            f"{_shown(reports)}: the reports are of more than one scanner or mode"
        )
    return {"scanner": scanners.pop(), "model_stage": modes.pop(), **sums}


def read_record(record: Path) -> Summary:
    """Return the recorded scan."""
    try:
        recorded = json.loads(record.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ScanRecordError(f"{record.name}: no readable record") from error
    if not isinstance(recorded, dict) or not isinstance(recorded.get("plugins"), dict):
        raise ScanRecordError(f"{record.name}: not a scan record")
    if recorded.get("model_stage") is not False:
        raise ScanRecordError(f"{record.name}: not the record of a static scan")
    # A record written before the branches were scanned holds none.
    if not isinstance(recorded.setdefault("branches", {}), dict):
        raise ScanRecordError(f"{record.name}: not a scan record")
    for group in GROUPS:
        for name, summary in recorded[group].items():
            if not _is_plugin_record(summary):
                raise ScanRecordError(
                    f"{record.name}: the entry of {_shown(name)} is not a scan's sum"
                )
    return recorded


def _is_counts(value: object) -> bool:
    return isinstance(value, dict) and all(
        isinstance(count, int) and not isinstance(count, bool)
        for count in value.values()
    )


def _is_plugin_record(summary: object) -> bool:
    return (
        isinstance(summary, dict)
        and all(_is_counts(summary.get(key)) for key in COUNT_KEYS)
        and isinstance(summary.get("digest"), str)
        and isinstance(summary.get("partial_files"), list)
        and all(isinstance(path, str) for path in summary["partial_files"])
    )


def _count_differences(
    plugin: str, word: str, old: dict[str, int], new: dict[str, int]
) -> list[str]:
    lines = []
    for key in sorted(old.keys() | new.keys()):
        if key not in old:
            lines.append(f"{plugin}: new {word} {key} ({new[key]})")
        elif key not in new:
            lines.append(f"{plugin}: gone {word} {_shown(key)} ({old[key]})")
        elif old[key] != new[key]:
            lines.append(
                f"{plugin}: {word} {key} {old[key]} recorded, {new[key]} scanned"
            )
    return lines


def _plugin_differences(plugin: str, old: Summary, new: Summary) -> list[str]:
    lines = []
    for key, word in COUNT_KEYS.items():
        lines += _count_differences(plugin, word, old[key], new[key])
    for key, label in (
        ("score", "score"),
        ("advice", "advice"),
        ("open_score", "score under the baseline"),
        ("open_advice", "advice under the baseline"),
    ):
        if old.get(key) != new[key]:
            lines.append(
                f"{plugin}: {label} {_shown(old.get(key))} recorded, {new[key]} scanned"
            )
    if old["digest"] != new["digest"]:
        lines.append(f"{plugin}: {CHANGED}")
    was, now = set(old["partial_files"]), set(new["partial_files"])
    lines += [f"{plugin}: now inspected in part {path}" for path in sorted(now - was)]
    lines += [
        f"{plugin}: no longer inspected in part {_shown(path)}"
        for path in sorted(was - now)
    ]
    return lines


def differences(recorded: Summary, scanned: Summary) -> list[str]:
    """Return one line per difference between the recorded scan and this one."""
    lines = []
    if recorded.get("scanner") != scanned["scanner"]:
        lines.append(
            f"scanner: {_shown(recorded.get('scanner'))} recorded, "
            f"{scanned['scanner']} scanned"
        )
    for group in GROUPS:
        old, new = recorded[group], scanned[group]
        for plugin in sorted(old.keys() | new.keys()):
            if plugin not in old:
                lines.append(f"{plugin}: scanned, not recorded")
            elif plugin not in new:
                lines.append(f"{_shown(plugin)}: recorded, not scanned")
            else:
                lines += _plugin_differences(plugin, old[plugin], new[plugin])
    return lines


def _print_summary(scanned: Summary) -> None:
    stage = "static and model stages" if scanned["model_stage"] else "static stage"
    print(f"scanner {scanned['scanner']}, {stage}")
    sums = {**scanned["plugins"], **scanned["branches"]}
    for plugin, summary in sums.items():
        severities = ", ".join(f"{n} {s}" for s, n in summary["severities"].items())
        print(
            f"{plugin}: {sum(summary['findings'].values())} findings ({severities}), "
            f"score {summary['score']} {summary['advice']}; under the baseline "
            f"{sum(summary['open'].values())} open, score {summary['open_score']} "
            f"{summary['open_advice']}; {len(summary['partial_files'])} files in part"
        )


def _compare(scanned: Summary, record: Path) -> int:
    try:
        lines = differences(read_record(record), scanned)
    except ScanRecordError as error:
        print(f"scan-record: {error}", file=sys.stderr)
        return DIFFERENT_EXIT
    for line in lines:
        print(line)
    if not lines:
        print("no difference from the recorded scan")
    return DIFFERENT_EXIT if lines else SAME_EXIT


def _scanned(record: Path, plugins: Path, branches: Path) -> int:
    """Compare the plugins and exported branches on disk with the digests of the recorded scan."""
    try:
        whole = read_record(record)
        recorded = {**whole["plugins"], **whole["branches"]}
        on_disk = {
            path.name: plugin_digest(path)
            for path in sorted(plugins.iterdir())
            if path.is_dir()
        }
        exported = _folders(branches)
        _names_apart(sorted(on_disk), exported)
        on_disk.update((name, branch_digest(branches / name)) for name in exported)
    except (ScanRecordError, OSError, ValueError) as error:
        print(f"scan-record: {_shown(error)}", file=sys.stderr)
        return DIFFERENT_EXIT
    lines = [
        f"{_shown(name)}: {CHANGED}"
        for name in sorted(recorded.keys() & on_disk.keys())
        if recorded[name]["digest"] != on_disk[name]
    ]
    lines += [
        f"{_shown(name)}: not scanned"
        for name in sorted(on_disk.keys() - recorded.keys())
    ]
    lines += [
        f"{_shown(name)}: recorded, no such plugin or exported branch"
        for name in sorted(recorded.keys() - on_disk.keys())
    ]
    for line in lines:
        print(line)
    if not lines:
        print("the plugins and branches are the ones the recorded scan read")
    return DIFFERENT_EXIT if lines else SAME_EXIT


def _write(scanned: Summary, at_scan: dict[str, str] | None, record: Path) -> int:
    """Replace the record with the sum of a static scan of the plugins as they stand."""
    if scanned["model_stage"]:
        print(
            "scan-record: a scan with the model stage is compared, never recorded",
            file=sys.stderr,
        )
        return USAGE_EXIT
    if at_scan is None:
        print(
            "scan-record: no digests were kept before these reports, so the "
            "plugins they read are unknown — run scan-record.py <reports-dir> "
            "--begin, then scan again",
            file=sys.stderr,
        )
        return USAGE_EXIT
    stale = _changed_since_scan(at_scan, scanned)
    if stale:
        print(
            f"scan-record: a file of {', '.join(stale)} changed after the scan "
            "began — run --begin and scan again",
            file=sys.stderr,
        )
        return USAGE_EXIT
    with write_guard.write_scope(record.parent):
        write_guard.write_text(
            record, json.dumps(scanned, indent=2, sort_keys=True) + "\n"
        )
    print(f"recorded in {record.name}")
    return SAME_EXIT


def main(
    argv: list[str],
    record: Path = RECORD,
    plugins: Path = PLUGINS,
    branches: Path = BRANCHES,
) -> int:
    """Sum the reports, then compare the sum with the record or write it."""
    if argv[1:] == ["--scanned"]:
        return _scanned(record, plugins, branches)
    flags = [arg for arg in argv[1:] if arg.startswith("--")]
    paths = [arg for arg in argv[1:] if not arg.startswith("--")]
    if len(paths) != 1 or flags not in ([], ["--write"], ["--begin"]):
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    reports = Path(paths[0])
    try:
        if flags == ["--begin"]:
            count = keep_digests(reports, plugins, branches)
            print(
                f"kept the digest of each of {count} built plugins and exported "
                f"branches in {KEPT_DIGESTS}"
            )
            return SAME_EXIT
        scanned = summarize(reports, plugins, branches)
        at_scan = digests_at_scan(reports)
    except ScanRecordError as error:
        print(f"scan-record: {error}", file=sys.stderr)
        return USAGE_EXIT
    _print_summary(scanned)
    if flags:
        return _write(scanned, at_scan, record)
    same = _compare(scanned, record)
    stale = _changed_since_scan(at_scan, scanned) if at_scan is not None else []
    for name in stale:
        print(f"{_shown(name)}: files changed after the scan began — scan again")
    return DIFFERENT_EXIT if stale else same


if __name__ == "__main__":
    sys.exit(main(sys.argv))
