#!/usr/bin/env python3
"""Render the route-rule inventory from the routing sources.

Usage: harness/render-route-rules.py [--check]

Walks the calls of the decision constructors (_dispatch, _bounce, _blocked,
_escalate) by AST in every module that builds a decision,
harness/core/scripts/agent-team/handoff/routing.py and the route command
harness/core/scripts/agent-team/handoff.py, and writes the complete rule
inventory to
harness/core/.claude/skills/handoff-routing/route-rules.md: every rule
`route` can print, with its decision kind and dispatch target. --check
compares instead of writing and exits 1 on drift, which the battery reads. A
non-literal rule argument is an error — the inventory must be total, so
the constructors accept only literal rule names.

The default mode writes only when the content changed. Stdlib only.
Tested by tests/test_render_route_rules.py.
"""

import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import write_guard  # noqa: E402

ENGINES = HERE / "core" / "scripts" / "agent-team"
ROUTING = ENGINES / "handoff" / "routing.py"
# The route command blocks on a log or a layout it cannot read before the
# routing module runs.
COMMAND = ENGINES / "handoff.py"
SOURCES = (ROUTING, COMMAND)
RECORDS = ENGINES / "handoff" / "records.py"
OUTPUT = HERE / "core" / ".claude" / "skills" / "handoff-routing" / "route-rules.md"

USAGE = "usage: harness/render-route-rules.py [--check]"
CHECK_ARGV_LENGTH = 2

# Constructor name -> (rule-argument index, decision-kind label). A call is
# matched by its bare name, as a module function (`_dispatch(...)`) or as a
# method on the route context (`ctx.dispatch(...)`).
CONSTRUCTORS: dict[str, tuple[int, str]] = {
    "dispatch": (1, "dispatch"),
    "bounce": (1, "dispatch (bounce)"),
    "blocked": (0, "blocked"),
    "escalate": (0, "escalate"),
}


def constructor_name(func: ast.expr) -> str | None:
    """Return the constructor a call names, or None when it names something else."""
    if isinstance(func, ast.Name):
        name = func.id
    elif isinstance(func, ast.Attribute):
        name = func.attr
    else:
        return None
    key = name.lstrip("_")
    return key if key in CONSTRUCTORS else None


HEADER = """\
# Route Rules — the generated decision inventory

<!-- GENERATED from scripts/agent-team/handoff/routing.py and
     scripts/agent-team/handoff.py — do not edit by hand; regenerated and
     drift-gated upstream in the reference. -->

Every rule `scripts/agent-team/handoff.py route` can print, with its decision kind and
dispatch target. The decision JSON names the matched rule; this inventory is
the lookup. The narrative contract is `route-spec.md`; the judgment-facing
summaries are `SKILL.md`'s. A target of *(computed)* is resolved from the log
at decision time (the roster, the requester, the recorded upstream).

| Rule | Decision | Dispatches |
|---|---|---|
"""


def module_constants(source: str) -> dict[str, str]:
    """Module-level ``NAME = "literal"`` string assignments in one source."""
    constants: dict[str, str] = {}
    for node in ast.parse(source).body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1):
            continue
        target = node.targets[0]
        value = node.value
        if (
            isinstance(target, ast.Name)
            and isinstance(value, ast.Constant)
            and isinstance(value.value, str)
        ):
            constants[target.id] = value.value
    return constants


def _resolve(node: ast.expr, constants: dict[str, str]) -> str | None:
    """One element of a dispatch target as a string, or None if dynamic."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name) and node.id in constants:
        return constants[node.id]
    return None


def _target(call: ast.Call, name: str, constants: dict[str, str]) -> str:
    """Return the dispatch target of one constructor call, or the computed marker."""
    if name in ("blocked", "escalate"):
        return "—"
    if not call.args:
        return "(computed)"
    first = call.args[0]
    if isinstance(first, (ast.List, ast.Tuple)):
        names = [_resolve(element, constants) for element in first.elts]
        if names and all(name is not None for name in names):
            return ", ".join(f"`{name}`" for name in names)
        return "(computed)"
    single = _resolve(first, constants)
    return f"`{single}`" if single is not None else "(computed)"


def _rule(call: ast.Call, index: int) -> ast.expr | None:
    """Return the rule argument of one constructor call, positional or keyword."""
    if len(call.args) > index:
        return call.args[index]
    for keyword in call.keywords:
        if keyword.arg == "rule":
            return keyword.value
    return None


def extract(source: str, constants: dict[str, str]) -> dict[str, set[tuple[str, str]]]:
    """Map each rule name to its set of (decision kind, dispatch target).

    Raises ValueError naming every constructor call whose rule argument is
    not a string literal — a partial inventory must never render.
    """
    tree = ast.parse(source)
    rules: dict[str, set[tuple[str, str]]] = {}
    errors: list[str] = []
    # A constructor's own body may forward to another constructor (_bounce
    # delegates to _dispatch); those internal calls carry parameters, not
    # rule literals, so calls inside the constructor definitions are skipped.
    internal: list[tuple[int, int]] = [
        (node.lineno, node.end_lineno or node.lineno)
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name.lstrip("_") in CONSTRUCTORS
    ]
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if any(start <= node.lineno <= end for start, end in internal):
            continue
        name = constructor_name(node.func)
        if name is None:
            continue
        index, kind = CONSTRUCTORS[name]
        rule = _rule(node, index)
        if not (isinstance(rule, ast.Constant) and isinstance(rule.value, str)):
            errors.append(f"line {node.lineno}: {name} rule is not a literal")
            continue
        rules.setdefault(rule.value, set()).add((kind, _target(node, name, constants)))
    if errors:
        raise ValueError("non-literal rule arguments:\n" + "\n".join(errors))
    return rules


def collect(
    sources: tuple[Path, ...] = SOURCES, records: Path = RECORDS
) -> dict[str, set[tuple[str, str]]]:
    """Map each rule of every source to its variants; a rule two sources raise keeps both."""
    shared = module_constants(records.read_text(encoding="utf-8"))
    rules: dict[str, set[tuple[str, str]]] = {}
    for path in sources:
        source = path.read_text(encoding="utf-8")
        try:
            found = extract(source, shared | module_constants(source))
        except ValueError as exc:
            raise ValueError(f"{path.name}: {exc}") from None
        for rule, variants in found.items():
            rules.setdefault(rule, set()).update(variants)
    return rules


def render(rules: dict[str, set[tuple[str, str]]]) -> str:
    """Render the complete inventory as one markdown document."""
    lines = [HEADER]
    for rule in sorted(rules):
        variants = sorted(rules[rule])
        kinds = " · ".join(kind for kind, _ in variants)
        targets = " · ".join(target for _, target in variants)
        lines.append(f"| `{rule}` | {kinds} | {targets} |\n")
    lines.append(f"\n{len(rules)} rules.\n")
    return "".join(lines)


def main(argv: list[str]) -> int:
    """Render the inventory, or compare it under --check, and return the exit code."""
    check = False
    if len(argv) == CHECK_ARGV_LENGTH and argv[1] == "--check":
        check = True
    elif len(argv) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        content = render(collect())
    except OSError as exc:
        print(f"cannot read the routing sources: {exc}", file=sys.stderr)
        return 1
    except (SyntaxError, ValueError) as exc:
        print(f"cannot extract rules: {exc}", file=sys.stderr)
        return 1
    committed = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
    shown = (
        str(OUTPUT.relative_to(HERE.parent))
        if OUTPUT.is_relative_to(HERE.parent)
        else str(OUTPUT)
    )
    if check:
        if committed != content:
            print(
                f"{shown} drifted from the routing sources — regenerate with "
                "harness/render-route-rules.py",
                file=sys.stderr,
            )
            return 1
        return 0
    if committed != content:
        with write_guard.write_scope(OUTPUT.parent):
            write_guard.write_text(OUTPUT, content)
        print(f"wrote {shown}")
    else:
        print(f"{shown} already current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
