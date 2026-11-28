"""Check the slice's requirement id is recorded in the PRD and named in the design doc.

A leaf over two files: presence outside HTML comments is the deterministic
floor, and a tree without the design brief passes vacuously and says so.
"""

import re
from pathlib import Path

REQ_ID = re.compile(r"^REQ-[A-Z]+-[0-9]{3}$")

PRD = "docs/prd.md"
DESIGN = "docs/system-design.md"


# An HTML comment is not rendered: an id inside one records nothing. An
# unclosed comment hides the rest of the file, as a renderer would.
_HTML_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)


def design_doc_absent(root: Path) -> bool:
    """Return whether the tree has no design doc, the one case the check passes without checking."""
    return not (root / DESIGN).is_file()


def check_contracts_sync(req_id: str, root: Path) -> list[str]:
    """Return the failures of the slice's design-doc sync; empty when it passes or the design doc is absent."""
    if not REQ_ID.fullmatch(req_id):
        return [f"{req_id!r} is not a req_id (expected REQ-<AREA>-<NNN>)"]
    if design_doc_absent(root):
        return []
    present = re.compile(rf"\b{re.escape(req_id)}\b")
    failures: list[str] = []
    for name, absent, missing in (
        (
            PRD,
            f"{PRD} is absent while {DESIGN} exists — the slice implements a "
            "requirement no PRD records",
            f"{req_id} appears nowhere in {PRD} — the slice implements a "
            "requirement the PRD does not record",
        ),
        (
            DESIGN,
            f"{DESIGN} is absent",
            f"{req_id} appears nowhere in {DESIGN} — add it to the Contracts "
            "table row(s) of the implementing type(s)",
        ),
    ):
        text = _rendered_text(root / name)
        if text is None:
            failures.append(absent)
        elif isinstance(text, UnicodeDecodeError):
            failures.append(
                f"{name} is not valid UTF-8 ({text.reason}); cannot be checked"
            )
        elif not present.search(text):
            failures.append(missing)
    return failures


def _rendered_text(path: Path) -> str | UnicodeDecodeError | None:
    """Return the file's text without its HTML comments; None when absent, the error when it does not decode."""
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return exc
    return _HTML_COMMENT.sub("", text)
