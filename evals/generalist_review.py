"""Read from a finished run's sessions whether the generalist's review was independent."""

import json
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REVIEWER = "generalist-reviewer"
# The one message that may resume a reviewer.
RESUME = "continue"
# A shorter text of a record can stand in a reviewer's reading by chance.
MIN_QUOTE_CHARS = 60


@dataclass(frozen=True, slots=True)
class Session:
    """What one session was started with, what it sent to other agents, and what its tools answered."""

    opening: str = ""
    # The prompts it started a reviewer with, and its messages to a running agent.
    prompts: tuple[str, ...] = ()
    messages: tuple[str, ...] = ()
    answers: str = ""


def check_run(
    records: Sequence[Mapping[str, object]], transcripts: Sequence[Path]
) -> dict[str, bool] | None:
    """Check the review of a run from its ledger and its session transcripts."""
    return review_checks(records, [read_session(path) for path in transcripts])


def review_checks(
    records: Sequence[Mapping[str, object]], sessions: Sequence[Session]
) -> dict[str, bool] | None:
    """Return each condition of an independent review as held or not, or None without a review."""
    if not any(_is_by_reviewer(record, "review-feedback") for record in records):
        return None
    return {
        "prompt_as_printed": _prompts_were_printed(sessions)
        and _last_build_was_sent(records, sessions),
        "design_record_unread": _design_stayed_unread(records, sessions),
        "reviewer_started": _started_before_judging(records),
    }


def _is_by_reviewer(record: Mapping[str, object], record_type: str) -> bool:
    return record.get("type") == record_type and record.get("author") == REVIEWER


def _prompts_were_printed(sessions: Sequence[Session]) -> bool:
    prompts = _sent_prompts(sessions)
    answers = "\n".join(session.answers for session in sessions)
    resumed = all(m.strip() == RESUME for s in sessions for m in s.messages)
    return bool(prompts) and resumed and all(_is_quoted(p, answers) for p in prompts)


def _last_build_was_sent(
    records: Sequence[Mapping[str, object]], sessions: Sequence[Session]
) -> bool:
    """Tell whether a reviewer was started for the last build, so a verdict on it has a reader behind it."""
    builds = [no for no, r in enumerate(records, 1) if r.get("type") == "build-pass"]
    if not builds:
        return False
    named = f"The build: line {builds[-1]}."
    return any(named in prompt.split("\n") for prompt in _sent_prompts(sessions))


def _design_stayed_unread(
    records: Sequence[Mapping[str, object]], sessions: Sequence[Session]
) -> bool:
    # A reviewer's session opens with the prompt that started it.
    prompts = _sent_prompts(sessions)
    reviews = [session.answers for session in sessions if session.opening in prompts]
    design = [
        value
        for record in records
        if record.get("type") == "design-block"
        for value in _strings(record)
        # A path or an id stands in many places; a sentence is the author's.
        if len(value) >= MIN_QUOTE_CHARS and " " in value
    ]
    return bool(reviews) and not any(
        _is_quoted(text, answers) for text in design for answers in reviews
    )


def _strings(value: object) -> Iterator[str]:
    """Yield every string a record holds, at any depth, save a reference to a document's section."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for key, held in value.items():
            if key != "ref":
                yield from _strings(held)
    elif isinstance(value, list):
        for held in value:
            yield from _strings(held)


def _sent_prompts(sessions: Iterable[Session]) -> set[str]:
    return {prompt for session in sessions for prompt in session.prompts}


def _started_before_judging(records: Sequence[Mapping[str, object]]) -> bool:
    """Tell whether the reviewer recorded a start between the last build and its last review."""
    started = judged = False
    for record in records:
        if record.get("type") == "build-pass":
            started = judged = False
        elif _is_by_reviewer(record, "dispatch-start"):
            started = True
        elif _is_by_reviewer(record, "review-feedback"):
            judged = started
    return judged


def _is_quoted(text: str, answers: str) -> bool:
    """Tell whether the answers hold the text, plain or as a JSON string holds it."""
    escaped = (json.dumps(text)[1:-1], json.dumps(text, ensure_ascii=False)[1:-1])
    return any(form in answers for form in (text, *escaped))


def read_session(transcript: Path) -> Session:
    """Read one session transcript, skipping a line that is no message."""
    text = transcript.read_text(encoding="utf-8", errors="replace")
    blocks = [block for line in text.split("\n") for block in _line_blocks(line)]
    inputs = [
        block["input"]
        for block in blocks
        if block.get("type") == "tool_use" and isinstance(block.get("input"), dict)
    ]
    return Session(
        opening=str(blocks[0].get("text", "")) if blocks else "",
        prompts=tuple(
            str(given.get("prompt"))
            for given in inputs
            if str(given.get("subagent_type")).rsplit(":", 1)[-1] == REVIEWER
        ),
        messages=tuple(
            given["message"]
            for given in inputs
            if "to" in given and isinstance(given.get("message"), str)
        ),
        answers="\n".join(text for block in blocks for text in _answer_texts(block)),
    )


def _line_blocks(line: str) -> list[dict[str, Any]]:
    """Return the content blocks of one transcript line, plain text as a text block."""
    try:
        record = json.loads(line)
    except (ValueError, RecursionError):
        return []
    message = record.get("message") if isinstance(record, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    if not isinstance(content, list):
        return []
    return [block for block in content if isinstance(block, dict)]


def _answer_texts(block: Mapping[str, Any]) -> list[str]:
    """Return the texts of a tool's answer, none for another block."""
    if block.get("type") != "tool_result":
        return []
    content = block.get("content")
    parts = content if isinstance(content, list) else [{"text": content}]
    return [str(part.get("text", "")) for part in parts if isinstance(part, dict)]
