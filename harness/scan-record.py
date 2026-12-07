#!/usr/bin/env python3
"""Sum a set of scanner reports and compare the sum with the recorded scan.

Usage: harness/scan-record.py <reports-dir> [--write]

The folder holds two SkillSpector JSON reports per plugin: `<plugin>.json`
from a plain scan and `<plugin>-baseline.json` from a scan under the plugin's
shipped baseline. The sum keeps, per plugin, each finding as rule and file
with its count, the score and advice of both scans, and the files inspected
in part. Line numbers are left out, so an edit above a finding is no change.

Without a flag the sum is compared with harness/marketplace/scan-record.json:
every difference prints on its own line and the exit code is 1. --write
replaces the record. Only a static scan is recorded: a scan with the model
stage differs between two runs, so its sum is compared and never written
(exit 2). The scanner is run by the scan-plugins skill, never from here.
Stdlib only.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import write_guard  # noqa: E402

RECORD = HERE / "marketplace" / "scan-record.json"
BASELINED_SUFFIX = "-baseline"
USAGE = "usage: harness/scan-record.py <reports-dir> [--write]"
SAME_EXIT = 0
DIFFERENT_EXIT = 1
USAGE_EXIT = 2

# A report is tool output over project files: a name reaches the terminal
# with every non-printable character replaced.
_UNPRINTABLE_RE = re.compile(r"[^\x20-\x7e]")

Summary = dict[str, Any]


class ScanRecordError(Exception):
    """A report folder or a record that cannot be summed or read."""


def _shown(text: str) -> str:
    return _UNPRINTABLE_RE.sub("?", text)


def _report(path: Path) -> dict[str, Any]:
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ScanRecordError(f"{path.name}: not a readable JSON report") from error
    if not isinstance(report, dict) or not isinstance(report.get("issues"), list):
        raise ScanRecordError(f"{path.name}: not a scanner report")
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


def _plugin_summary(
    plain: dict[str, Any], baselined: dict[str, Any], name: str
) -> Summary:
    severities = Counter(str(issue.get("severity")) for issue in plain["issues"])
    return {
        "findings": _findings(plain, name),
        "severities": dict(sorted(severities.items())),
        "score": _field(plain, name, "risk_assessment", "score"),
        "advice": _field(plain, name, "risk_assessment", "recommendation"),
        "open": _findings(baselined, name),
        "open_score": _field(baselined, name, "risk_assessment", "score"),
        "open_advice": _field(baselined, name, "risk_assessment", "recommendation"),
        "partial_files": _field(
            plain, name, "analysis_completeness", "partially_inspected_files"
        ),
    }


def summarize(reports: Path) -> Summary:
    """Return the sum of every plugin's two reports in the folder."""
    plain_paths = sorted(
        path
        for path in reports.glob("*.json")
        if not path.stem.endswith(BASELINED_SUFFIX)
    )
    if not plain_paths:
        raise ScanRecordError(f"{reports}: no report found")
    plugins: dict[str, Summary] = {}
    scanners: set[str] = set()
    modes: set[bool] = set()
    for plain_path in plain_paths:
        baselined_path = plain_path.with_name(
            f"{plain_path.stem}{BASELINED_SUFFIX}.json"
        )
        if not baselined_path.is_file():
            raise ScanRecordError(
                f"{baselined_path.name}: the baselined report is missing"
            )
        plain, baselined = _report(plain_path), _report(baselined_path)
        for report, path in ((plain, plain_path), (baselined, baselined_path)):
            scanners.add(
                str(_field(report, path.name, "metadata", "skillspector_version"))
            )
            modes.add(bool(_field(report, path.name, "metadata", "llm_requested")))
        plugins[_shown(plain_path.stem)] = _plugin_summary(
            plain, baselined, plain_path.name
        )
    if len(scanners) != 1 or len(modes) != 1:
        raise ScanRecordError(
            f"{reports}: the reports are of more than one scanner or mode"
        )
    return {"scanner": scanners.pop(), "model_stage": modes.pop(), "plugins": plugins}


def read_record(record: Path) -> Summary:
    """Return the recorded scan."""
    try:
        recorded = json.loads(record.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ScanRecordError(f"{record.name}: no readable record") from error
    if not isinstance(recorded, dict) or not isinstance(recorded.get("plugins"), dict):
        raise ScanRecordError(f"{record.name}: not a scan record")
    return recorded


def _count_differences(
    plugin: str, word: str, old: dict[str, int], new: dict[str, int]
) -> list[str]:
    lines = []
    for key in sorted(old.keys() | new.keys()):
        if key not in old:
            lines.append(f"{plugin}: new {word} {key} ({new[key]})")
        elif key not in new:
            lines.append(f"{plugin}: gone {word} {key} ({old[key]})")
        elif old[key] != new[key]:
            lines.append(
                f"{plugin}: {word} {key} {old[key]} recorded, {new[key]} scanned"
            )
    return lines


def _plugin_differences(plugin: str, old: Summary, new: Summary) -> list[str]:
    lines = _count_differences(
        plugin, "finding", old.get("findings", {}), new["findings"]
    )
    lines += _count_differences(
        plugin, "open finding", old.get("open", {}), new["open"]
    )
    for key, label in (
        ("score", "score"),
        ("advice", "advice"),
        ("open_score", "score under the baseline"),
        ("open_advice", "advice under the baseline"),
        ("partial_files", "files inspected in part"),
    ):
        if old.get(key) != new[key]:
            lines.append(
                f"{plugin}: {label} {old.get(key)} recorded, {new[key]} scanned"
            )
    return lines


def differences(recorded: Summary, scanned: Summary) -> list[str]:
    """Return one line per difference between the recorded scan and this one."""
    lines = []
    if recorded.get("scanner") != scanned["scanner"]:
        lines.append(
            f"scanner: {_shown(str(recorded.get('scanner')))} recorded, "
            f"{scanned['scanner']} scanned"
        )
    old, new = recorded["plugins"], scanned["plugins"]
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
    for plugin, summary in scanned["plugins"].items():
        severities = ", ".join(f"{n} {s}" for s, n in summary["severities"].items())
        print(
            f"{plugin}: {sum(summary['findings'].values())} findings ({severities}), "
            f"score {summary['score']} {summary['advice']}; under the baseline "
            f"{sum(summary['open'].values())} open, score {summary['open_score']} "
            f"{summary['open_advice']}; {summary['partial_files']} files in part"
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


def main(argv: list[str], record: Path = RECORD) -> int:
    """Sum the reports, then compare the sum with the record or write it."""
    flags = [arg for arg in argv[1:] if arg.startswith("--")]
    paths = [arg for arg in argv[1:] if not arg.startswith("--")]
    if len(paths) != 1 or any(flag != "--write" for flag in flags):
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    try:
        scanned = summarize(Path(paths[0]))
    except ScanRecordError as error:
        print(f"scan-record: {error}", file=sys.stderr)
        return USAGE_EXIT
    _print_summary(scanned)
    if not flags:
        return _compare(scanned, record)
    if scanned["model_stage"]:
        print(
            "scan-record: a scan with the model stage is compared, never recorded",
            file=sys.stderr,
        )
        return USAGE_EXIT
    with write_guard.write_scope(record.parent):
        write_guard.write_text(
            record, json.dumps(scanned, indent=2, sort_keys=True) + "\n"
        )
    print(f"recorded in {record.name}")
    return SAME_EXIT


if __name__ == "__main__":
    sys.exit(main(sys.argv))
