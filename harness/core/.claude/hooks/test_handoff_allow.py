#!/usr/bin/env python3
"""The allow hook: sanctioned handoff.py commands allow, everything else defers, nothing denies."""

import argparse
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_HOOK = _HERE / "handoff-allow.py"


def _load():
    spec = importlib.util.spec_from_file_location("handoff_allow", _HOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hook = _load()

HOOK_EXIT = 0
SILENCE = ""


# The hook takes the folder above its tool folder for the project.
_PROJECT = _HERE.parent.parent


def payload(command, cwd=_PROJECT):
    """Build a Bash payload sent from the project's top folder, or from another one."""
    return json.dumps(
        {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}
    )


CANONICAL_APPEND = (
    "python3 scripts/agent-team/handoff.py append build-failure <<'EOF'\n"
    '{"type": "build-failure", "req_id": "REQ-DEMO-001"}\n'
    "EOF"
)

# Every command the suite expects the hook to allow. The log guard's suite
# reads this corpus for its cross-hook interlock.
SANCTIONED_COMMANDS = {
    "a_read_query": "python3 scripts/agent-team/handoff.py latest --type review-feedback --req-id REQ-DEMO-001",
    "the_route_query": "python3 scripts/agent-team/handoff.py route",
    "a_recorded_route": "python3 scripts/agent-team/handoff.py route --record --req-id REQ-DEMO-001",
    "a_read_of_the_human_records": (
        "python3 scripts/agent-team/handoff.py latest --type human-decision --req-id REQ-DEMO-001"
    ),
    "an_option_sharing_a_first_letter_with_a_path_option": (
        "python3 scripts/agent-team/handoff.py show --last 5"
    ),
    "the_canonical_heredoc_append": CANONICAL_APPEND,
    "a_double_quoted_delimiter": (
        'python3 scripts/agent-team/handoff.py append prd-entry <<"EOF"\n{}\nEOF'
    ),
    "a_record_type_starting_with_a_digit": (
        "python3 scripts/agent-team/handoff.py append 2fa-note <<'EOF'\n{}\nEOF"
    ),
    "a_log_redirect_quoted_in_the_record_body": (
        "python3 scripts/agent-team/handoff.py append rec <<'EOF'\n"
        '{"note": "echo x >> .scratch/handoff.jsonl"}\n'
        "EOF"
    ),
    "blank_lines_after_the_delimiter": CANONICAL_APPEND + "\n   \n\t\n",
    "leading_blanks_on_the_command_line": " \tpython3 scripts/agent-team/handoff.py validate",
    "a_trailing_blank_line_without_a_heredoc": (
        "python3 scripts/agent-team/handoff.py validate\n  "
    ),
}

# The three options every subcommand accepts; each redirects the log, the
# schema directory, or the layout file to a caller-chosen path.
PATH_OPTIONS = ("--file", "--schemas", "--layout", "--window-tiers")
# The options of the engine that take a value and name no path. Any other
# option that takes a value must be one the hook defers on.
NO_PATH_OPTIONS = frozenset({"--req-id", "--type", "--next", "--reason", "--last"})
# The engine beside this hook, in the source and in a project alike.
_ENGINE = _HERE.parent.parent / "scripts" / "agent-team" / "handoff.py"
EXPECTED_FORBIDDEN_METACHARS = frozenset("$`;&|>()")


class SanctionedCommands(unittest.TestCase):
    def test_every_sanctioned_command_allows(self):
        for name, command in SANCTIONED_COMMANDS.items():
            with self.subTest(name=name):
                self.assertEqual(hook.decide(payload(command)), hook.ALLOW_DECISION)

    def test_every_subcommand_allows(self):
        # Arguments are not parsed here: the engine rejects a malformed call.
        for subcommand in (
            "append rec",
            "validate",
            "audit-autofix",
            "latest",
            "next-retry",
            "route",
            "tier",
            "show",
            "view",
        ):
            with self.subTest(subcommand=subcommand):
                self.assertEqual(
                    hook.decide(
                        payload(f"python3 scripts/agent-team/handoff.py {subcommand}")
                    ),
                    hook.ALLOW_DECISION,
                )


A_ROUTE_QUERY = "python3 scripts/agent-team/handoff.py route"
# Each payload names no folder the hook can hold against the project's.
PAYLOADS_WITHOUT_A_USABLE_FOLDER = {
    "no working directory": {},
    "an empty one": {"cwd": ""},
    "a number": {"cwd": 7},
    "a list": {"cwd": ["."]},
    "a NUL byte": {"cwd": "\0"},
    "a folder that does not exist": {"cwd": str(_PROJECT / "absent")},
}


class WorkingFolder(unittest.TestCase):
    """The relative engine path names the project's engine at its top folder alone."""

    def test_a_folder_below_the_project_defers(self):
        self.assertIsNone(hook.decide(payload(A_ROUTE_QUERY, cwd=_HERE)))

    def test_a_payload_that_names_no_usable_folder_defers(self):
        for name, working_folder in PAYLOADS_WITHOUT_A_USABLE_FOLDER.items():
            with self.subTest(name=name):
                sent = {
                    "tool_name": "Bash",
                    "tool_input": {"command": A_ROUTE_QUERY},
                    **working_folder,
                }
                self.assertIsNone(hook.decide(json.dumps(sent)))

    def test_another_spelling_of_the_top_folder_allows(self):
        with tempfile.TemporaryDirectory() as scratch:
            link = Path(scratch) / "link"
            link.symlink_to(_PROJECT, target_is_directory=True)

            decision = hook.decide(payload(A_ROUTE_QUERY, cwd=link))

        self.assertEqual(decision, hook.ALLOW_DECISION)


def engine_value_options():
    """Return each option of each engine subcommand that takes a value, by subcommand."""
    spec = importlib.util.spec_from_file_location("handoff_entry_for_hook", _ENGINE)
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    parser = engine.build_parser()
    subcommands = next(
        action.choices
        for action in parser._actions
        if isinstance(action, argparse._SubParsersAction)
    )
    return {
        name: {
            option
            for action in subparser._actions
            if action.nargs != 0
            for option in action.option_strings
        }
        for name, subparser in subcommands.items()
    }


class DeferredCommands(unittest.TestCase):
    def assert_defers(self, command):
        self.assertIsNone(hook.decide(payload(command)))

    def test_a_route_override_is_approved(self):
        # The coordinator records one on its own; the engine never lets it lift a halt.
        for command in (
            "python3 scripts/agent-team/handoff.py route-override --req-id REQ-DEMO-001 "
            '--next code-reviewer --reason "the owner ordered a second review"',
            "python3 scripts/agent-team/handoff.py 'route-override' --req-id REQ-DEMO-001",
        ):
            with self.subTest(command=command):
                self.assertEqual(hook.decide(payload(command)), hook.ALLOW_DECISION)

    def test_a_human_decision_append_defers(self):
        # Only this record lifts a standing halt.
        for record_type in ("human-decision", "Human-Decision"):
            with self.subTest(record_type=record_type):
                self.assert_defers(
                    f"python3 scripts/agent-team/handoff.py append {record_type} <<'EOF'\n"
                    '{"type": "human-decision"}\n'
                    "EOF"
                )

    def test_a_human_decision_append_without_a_heredoc_defers(self):
        for command in (
            "python3 scripts/agent-team/handoff.py append human-decision",
            "python3 scripts/agent-team/handoff.py append -- human-decision",
            "python3 scripts/agent-team/handoff.py append 'human-decision'",
        ):
            with self.subTest(command=command):
                self.assert_defers(command)

    def test_the_hook_defers_on_every_engine_option_that_names_a_path(self):
        self.assertEqual(hook.PATH_OPTIONS, PATH_OPTIONS)
        for subcommand, options in engine_value_options().items():
            for option in sorted(options - NO_PATH_OPTIONS):
                with self.subTest(subcommand=subcommand, option=option):
                    self.assertIn(option, hook.PATH_OPTIONS)

    def test_a_window_tiers_file_on_the_view_defers(self):
        self.assert_defers(
            "python3 scripts/agent-team/handoff.py view --window-tiers /etc/hosts"
        )

    def test_every_forbidden_metacharacter_defers(self):
        for meta in sorted(hook.FORBIDDEN_METACHARS):
            with self.subTest(meta=meta):
                self.assert_defers(
                    f"python3 scripts/agent-team/handoff.py latest x{meta}"
                )

    def test_the_forbidden_metacharacter_set_is_the_expected_one(self):
        self.assertEqual(hook.FORBIDDEN_METACHARS, EXPECTED_FORBIDDEN_METACHARS)

    def test_every_accepted_spelling_of_a_path_option_defers(self):
        # argparse accepts each prefix of a long option that names one option.
        for option in PATH_OPTIONS:
            for end in range(len("--") + 1, len(option) + 1):
                spelled = option[:end]
                for argument in (f"{spelled} other", f"{spelled}=other"):
                    with self.subTest(argument=argument):
                        self.assert_defers(
                            f"python3 scripts/agent-team/handoff.py validate {argument}"
                        )

    def test_a_path_option_after_other_arguments_defers(self):
        self.assert_defers(
            "python3 scripts/agent-team/handoff.py latest --type rec --file other.jsonl"
        )

    def test_a_quoted_path_option_defers(self):
        for argument in ("'--file' x", '"--schemas"=x', "--lay'out' x", "--fi\\le x"):
            with self.subTest(argument=argument):
                self.assert_defers(
                    f"python3 scripts/agent-team/handoff.py validate {argument}"
                )

    def test_a_brace_expansion_on_the_plain_path_defers(self):
        # The shell expands the braces into a path option after the hook ran.
        self.assert_defers(
            "python3 scripts/agent-team/handoff.py validate --{file,file}=x"
        )

    def test_a_glob_spelling_of_a_path_option_defers(self):
        # The shell may expand the pattern into a path option after the hook ran.
        for argument in ("--fil? /tmp/other.jsonl", "--fil[e]=x", "--*=x", "-?file=x"):
            with self.subTest(argument=argument):
                self.assert_defers(
                    f"python3 scripts/agent-team/handoff.py validate {argument}"
                )

    def test_an_unbalanced_quote_on_the_plain_path_defers(self):
        self.assert_defers("python3 scripts/agent-team/handoff.py validate 'open")

    def test_an_input_redirect_outside_the_heredoc_form_defers(self):
        for command in (
            "python3 scripts/agent-team/handoff.py validate < input.json",
            "python3 scripts/agent-team/handoff.py append rec <record.json",
            "python3 scripts/agent-team/handoff.py append rec <<<text",
        ):
            with self.subTest(command=command):
                self.assert_defers(command)

    def test_a_path_option_on_the_heredoc_line_defers(self):
        self.assert_defers(
            "python3 scripts/agent-team/handoff.py append rec --file=x <<'EOF'\n{}\nEOF"
        )

    def test_another_tool_carrying_a_sanctioned_command_defers(self):
        tool_input = {"command": "python3 scripts/agent-team/handoff.py route"}
        for tool_name in ("Write", "", None, ["Bash"]):
            with self.subTest(tool_name=tool_name):
                self.assertIsNone(
                    hook.decide(
                        json.dumps({"tool_name": tool_name, "tool_input": tool_input})
                    )
                )

    def test_a_payload_without_a_tool_name_defers(self):
        self.assertIsNone(
            hook.decide(
                json.dumps(
                    {
                        "tool_input": {
                            "command": "python3 scripts/agent-team/handoff.py route"
                        }
                    }
                )
            )
        )

    def test_a_leading_character_the_shell_does_not_treat_as_blank_defers(self):
        for lead in ("\f", "\v", "\r", "\u00a0", "\u2003"):
            with self.subTest(lead=repr(lead)):
                self.assert_defers(
                    f"{lead}python3 scripts/agent-team/handoff.py validate"
                )

    def test_an_option_shaped_record_type_defers(self):
        for record_type in ("--help", "-h", "_rec"):
            with self.subTest(record_type=record_type):
                self.assert_defers(
                    f"python3 scripts/agent-team/handoff.py append {record_type} <<'EOF'\n{{}}\nEOF"
                )

    def test_another_script_defers(self):
        self.assert_defers("python3 scripts/other.py latest")

    def test_a_bare_invocation_without_arguments_defers(self):
        self.assert_defers("python3 scripts/agent-team/handoff.py")

    def test_a_longer_script_name_sharing_the_prefix_defers(self):
        self.assert_defers("python3 scripts/agent-team/handoff.pyx latest")

    def test_an_unquoted_heredoc_delimiter_defers(self):
        self.assert_defers(
            "python3 scripts/agent-team/handoff.py append rec <<EOF\n{}\nEOF"
        )

    def test_mismatched_heredoc_quotes_defer(self):
        # The (?P=quote) backreference: <<'EOF" is not a quoted delimiter.
        self.assert_defers(
            "python3 scripts/agent-team/handoff.py append rec <<'EOF\"\n{}\nEOF"
        )

    def test_a_quoted_heredoc_operator_as_an_argument_defers(self):
        # A quoted <<'EOF' is a literal string to the shell, so the lines
        # after it are real commands, not an inert body.
        self.assert_defers(
            "python3 scripts/agent-team/handoff.py append x \"<<'EOF'\"\nrm -rf .\nEOF"
        )

    def test_a_noncanonical_heredoc_line_defers(self):
        self.assert_defers(
            "python3 scripts/agent-team/handoff.py append rec extra-arg <<'EOF'\n{}\nEOF"
        )

    def test_a_command_after_the_closing_delimiter_defers(self):
        self.assert_defers(CANONICAL_APPEND + "\nrm -rf .")

    def test_an_unterminated_heredoc_defers(self):
        self.assert_defers(
            "python3 scripts/agent-team/handoff.py append rec <<'EOF'\n{}"
        )

    def test_a_trailing_command_line_without_a_heredoc_defers(self):
        self.assert_defers("python3 scripts/agent-team/handoff.py validate\nrm -rf .")

    def test_an_empty_command_defers(self):
        self.assert_defers("")

    def test_a_missing_command_defers(self):
        self.assertIsNone(
            hook.decide(json.dumps({"tool_name": "Bash", "tool_input": {}}))
        )

    def test_a_non_string_command_defers(self):
        self.assertIsNone(
            hook.decide(
                json.dumps(
                    {"tool_name": "Bash", "tool_input": {"command": ["python3"]}}
                )
            )
        )

    def test_a_malformed_payload_defers(self):
        self.assertIsNone(hook.decide("not json"))

    def test_a_non_object_payload_defers(self):
        self.assertIsNone(hook.decide(json.dumps("just a string")))


class ExitContract(unittest.TestCase):
    """The hook process only ever exits 0; ALLOW is stdout JSON, DEFER is silence."""

    def run_hook(self, stdin_text):
        return subprocess.run(
            [sys.executable, str(_HOOK)],
            input=stdin_text,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_allow_prints_the_decision_and_exits_zero(self):
        result = self.run_hook(payload("python3 scripts/agent-team/handoff.py route"))
        self.assertEqual(result.returncode, HOOK_EXIT)
        self.assertEqual(json.loads(result.stdout), json.loads(hook.ALLOW_DECISION))

    def test_defer_is_silent_and_exits_zero(self):
        result = self.run_hook(payload("rm -rf ."))
        self.assertEqual(result.returncode, HOOK_EXIT)
        self.assertEqual(result.stdout, SILENCE)

    def test_a_nul_byte_on_stdin_defers(self):
        result = self.run_hook("\x00garbage")
        self.assertEqual(result.returncode, HOOK_EXIT)
        self.assertEqual(result.stdout, SILENCE)


if __name__ == "__main__":
    unittest.main()
