"""The append and validate paths against hostile record shapes, through the shipped schemas."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

from handoff.schema import load_schema, validate_record

from tests.support import (
    _HERE,
    _REPO_SCHEMAS,
    GOLDEN_RECORDS,
    a_ledger,
    a_record,
    golden_record,
)

DEEP = 1000
VERY_DEEP = 5_000
# ESC, DEL, a C1 control, a zero-width space, a line separator, and two direction controls.
TERMINAL_CHARACTERS = tuple(
    chr(code) for code in (0x1B, 0x7F, 0x9B, 0x200B, 0x2028, 0x202E, 0x2066)
)
# One value each anchored pattern of the shipped schemas accepts.
ANCHORED_SAMPLES = {
    "^REQ-[A-Z]+-[0-9]{3}$": "REQ-AB-001",
    "^NG-[0-9]+$": "NG-1",
    "^(dispatch|consultation:[1-9][0-9]{0,8}|intake:[1-9][0-9]{0,8})$": "dispatch",
    "^(product-requirements-expert|system-design-expert|feature-implementer|"
    "review-planner|[a-z][a-z0-9]*(-[a-z0-9]+)*-reviewer)$": "review-planner",
    "^[a-z][a-z0-9]*(-[a-z0-9]+)*-reviewer$": "doc-reviewer",
    "^(product-requirements-expert|system-design-expert|"
    "[a-z][a-z0-9]*(-[a-z0-9]+)*-reviewer)$": "doc-reviewer",
    "^[a-z][a-z0-9]*(-[a-z0-9]+)*$": "route-engine",
    "^[a-z][a-z0-9-]*-reviewer$": "doc-reviewer",
    "^[0-9a-f]{40,64}$": "a" * 40,
    "^(?![\\\\/]|[A-Za-z]:[\\\\/])(?:\\.\\./)?(?!(?:[^/]*/)*\\.\\.(?:/|$))"
    "[^\\u0000-\\u001f\\\\]+$": "src/a.txt",
}


def patterns_of(schema):
    """Yield every pattern string a schema declares, at any depth."""
    if isinstance(schema, dict):
        if isinstance(schema.get("pattern"), str):
            yield schema["pattern"]
        for value in schema.values():
            yield from patterns_of(value)
    elif isinstance(schema, list):
        for value in schema:
            yield from patterns_of(value)


def shipped_patterns():
    found = set()
    for path in sorted(_REPO_SCHEMAS.glob("*.schema.json")):
        found.update(patterns_of(json.loads(path.read_text(encoding="utf-8"))))
    return found


class TrailingNewline(unittest.TestCase):
    def test_every_anchored_pattern_of_the_shipped_schemas_has_a_sample(self):
        anchored = {p for p in shipped_patterns() if p.endswith("$")}

        self.assertEqual(anchored - set(ANCHORED_SAMPLES), set())

    def test_no_anchored_pattern_accepts_its_sample_with_a_trailing_newline(self):
        for pattern, sample in ANCHORED_SAMPLES.items():
            with self.subTest(pattern=pattern):
                schema = {"type": "string", "pattern": pattern}

                self.assertEqual(validate_record(sample, schema), [])
                self.assertTrue(validate_record(sample + "\n", schema))

    def test_a_req_id_with_a_trailing_newline_is_refused_in_every_golden_type(self):
        for record_type, _, _ in GOLDEN_RECORDS:
            with self.subTest(record_type=record_type):
                record = golden_record(record_type)
                schema = load_schema(str(_REPO_SCHEMAS), record_type)
                self.assertEqual(validate_record(record, schema), [])

                record["req_id"] += "\n"

                self.assertTrue(validate_record(record, schema))

    def test_a_timestamp_with_a_trailing_newline_is_refused(self):
        schema = {"type": "string", "format": "date-time"}

        self.assertEqual(validate_record("2026-11-28T00:00:00Z", schema), [])
        self.assertTrue(validate_record("2026-11-28T00:00:00Z\n", schema))


class TerminalCharacters(unittest.TestCase):
    def setUp(self):
        self.ledger = a_ledger(self)
        self.ledger.write_log(
            a_record(type="test-rec", note="".join(TERMINAL_CHARACTERS))
        )

    def assert_none_raw(self, out):
        for character in TERMINAL_CHARACTERS:
            with self.subTest(character=f"U+{ord(character):04X}"):
                self.assertNotIn(character, out)

    def test_show_prints_none_of_them_raw(self):
        code, out, _ = self.ledger.run_cli("show", "--file", str(self.ledger.log))

        self.assertEqual(code, 0)
        self.assert_none_raw(out)

    def test_latest_prints_none_of_them_raw_and_stays_the_same_json(self):
        for flags in ((), ("--pretty",), ("--with-line",)):
            with self.subTest(flags=flags):
                code, out, _ = self.ledger.run_cli(
                    "latest",
                    "--type",
                    "test-rec",
                    "--file",
                    str(self.ledger.log),
                    *flags,
                )

                self.assertEqual(code, 0)
                self.assert_none_raw(out)

        code, out, _ = self.ledger.run_cli(
            "latest", "--type", "test-rec", "--file", str(self.ledger.log)
        )
        self.assertEqual(json.loads(out)["note"], "".join(TERMINAL_CHARACTERS))


class AutofixLeftToTheAudit(unittest.TestCase):
    """A reviewer may word a finding's fix as an instruction; the audit judges the record, the append does not."""

    def setUp(self):
        self.ledger = a_ledger(self)

    def test_an_autofix_whose_content_differs_from_the_findings_fix_lands(self):
        for record_type in ("design-doc-autofix", "prd-autofix"):
            with self.subTest(record_type=record_type):
                record = golden_record(record_type)
                record["new_content"] = "Not what the finding's fix says."

                code, _, err = self.ledger.append(record, schemas=_REPO_SCHEMAS)

                self.assertEqual(code, 0, err)


class MalformedGateVocabulary(unittest.TestCase):
    def setUp(self):
        self.ledger = a_ledger(self)

    def test_a_malformed_layout_vocabulary_refuses_the_append_naming_its_key(self):
        for declared in ("verbs = []", 'verbs = "test"'):
            with self.subTest(declared=declared):
                self.ledger.layout.write_text(f"[gate]\n{declared}\n")

                code, _, err = self.ledger.run_cli(
                    "append",
                    "ef-rec",
                    "--file",
                    str(self.ledger.log),
                    "--schemas",
                    str(self.ledger.schemas),
                    "--layout",
                    str(self.ledger.layout),
                    stdin=json.dumps({"type": "ef-rec", "verbs": ["anything"]}),
                )

                self.assertEqual(code, 1)
                self.assertIn("gate.verbs", err)
                self.assertFalse(self.ledger.log.exists())


class ConsultationAuthor(unittest.TestCase):
    def test_an_author_that_is_not_an_agent_name_is_refused(self):
        for record_type in ("consultation-request", "consultation-response"):
            schema = load_schema(str(_REPO_SCHEMAS), record_type)
            for author in (
                "System-Design-Expert",
                "system-design-expert ",
                "a b",
                "x\n",
            ):
                with self.subTest(record_type=record_type, author=author):
                    record = {**golden_record(record_type), "author": author}

                    self.assertTrue(validate_record(record, schema))

    def test_the_human_and_an_agent_name_are_accepted(self):
        schema = load_schema(str(_REPO_SCHEMAS), "consultation-response")
        for author in ("human", "system-design-expert"):
            with self.subTest(author=author):
                record = {**golden_record("consultation-response"), "author": author}

                self.assertEqual(validate_record(record, schema), [])


class HostileBytes(unittest.TestCase):
    """The entry as a child process: the bytes reach stdin and the ledger as an agent sends them."""

    def setUp(self):
        import tempfile

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.log = self.root / "handoff.jsonl"
        self.schemas = self.root / "schemas"
        self.schemas.mkdir()
        (self.root / "scripts").mkdir()
        (self.root / "scripts" / "layout.toml").write_text("", encoding="utf-8")
        (self.schemas / "open-rec.schema.json").write_text(
            json.dumps({"type": "object", "required": ["type"]})
        )

    def run_entry(self, *argv, stdin=b""):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(_HERE / "handoff.py"),
                *argv,
                "--file",
                str(self.log),
                "--schemas",
                str(self.schemas),
            ],
            input=stdin,
            capture_output=True,
            check=False,
            cwd=self.root,
        )

    def assert_clean_refusal(self, done):
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertNotIn(b"Traceback", done.stderr)
        self.assertTrue(done.stderr.startswith(b"handoff.py: "))
        self.assertFalse(self.log.exists())

    def test_a_number_that_parses_to_infinity_is_refused_at_append(self):
        done = self.run_entry(
            "append", "open-rec", stdin=b'{"type": "open-rec", "n": 1e999}'
        )

        self.assert_clean_refusal(done)

    def test_a_number_that_parses_to_infinity_fails_validate(self):
        self.log.write_bytes(b'{"type": "open-rec", "n": 1e999}\n')

        done = self.run_entry("validate")

        self.assertEqual(done.returncode, 1)
        self.assertIn(b"line 1", done.stderr)
        self.assertNotIn(b"Traceback", done.stderr)

    def test_a_field_nested_a_thousand_deep_is_refused(self):
        nested = b"[" * DEEP + b"]" * DEEP
        record = b'{"type": "open-rec", "extra": ' + nested + b"}"

        self.assert_clean_refusal(self.run_entry("append", "open-rec", stdin=record))

    def test_a_lone_surrogate_is_refused(self):
        record = b'{"type": "open-rec", "note": "\\ud800"}'

        self.assert_clean_refusal(self.run_entry("append", "open-rec", stdin=record))

    def test_invalid_utf8_on_stdin_is_refused(self):
        record = b'{"type": "open-rec", "note": "\xff"}'

        self.assert_clean_refusal(self.run_entry("append", "open-rec", stdin=record))

    def test_a_very_deep_ledger_line_never_raises_in_the_lenient_readers(self):
        deep = b'{"type": "open-rec", "extra": ' + b"[" * VERY_DEEP + b"]" * VERY_DEEP
        self.log.write_bytes(deep + b"}\n")

        for argv in (("show",), ("route",), ("validate",)):
            with self.subTest(command=argv[0]):
                done = self.run_entry(*argv)

                self.assertNotIn(b"Traceback", done.stderr)
        heartbeat = b'{"type": "dispatch-start", "req_id": "REQ-A-001", "author": "doc-reviewer", "responding_to": [1]}'
        (self.schemas / "dispatch-start.schema.json").write_text(
            json.dumps({"type": "object", "required": ["type"]})
        )
        done = self.run_entry("append", "dispatch-start", stdin=heartbeat)
        self.assertNotIn(b"Traceback", done.stderr)

    def test_crlf_line_endings_fail_validate_naming_the_line(self):
        self.log.write_bytes(b'{"type": "open-rec"}\n{"type": "open-rec"}\r\n')

        done = self.run_entry("validate")

        self.assertEqual(done.returncode, 1)
        self.assertIn(b"line 2: CRLF line ending", done.stderr)


if __name__ == "__main__":
    unittest.main()
