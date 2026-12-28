#!/usr/bin/env python3
"""The log guard: a raw write onto the handoff log denies, everything else defers."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_HOOK = _HERE / "handoff-log-guard.py"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hook = _load("handoff_log_guard", _HOOK)

LOG = ".scratch/handoff.jsonl"
HOOK_EXIT = 0
# Long enough that a scan quadratic in the command's length outlasts the hook's time limit.
A_LONG_RUN = 25_000
SILENCE = ""


def bash_payload(command):
    return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})


def write_payload(tool, file_path, key="file_path"):
    return json.dumps({"tool_name": tool, "tool_input": {key: file_path}})


def patch_payload(*lines):
    patch = "\n".join(("*** Begin Patch", *lines, "*** End Patch"))
    return json.dumps({"tool_name": "apply_patch", "tool_input": {"command": patch}})


class PatchTargets(unittest.TestCase):
    """Codex CLI's write tool: the patch text is the one argument."""

    def test_denies_a_patch_that_adds_updates_or_deletes_the_log(self):
        for header in ("Add File", "Update File", "Delete File"):
            with self.subTest(header=header):
                payload = patch_payload(f"*** {header}: {LOG}", "+{}")
                self.assertEqual(hook.decide(payload), hook.DENY_DECISION)

    def test_denies_a_patch_that_moves_another_file_onto_the_log(self):
        payload = patch_payload(
            "*** Update File: notes.jsonl", f"*** Move to: {LOG}", "@@", "+{}"
        )
        self.assertEqual(hook.decide(payload), hook.DENY_DECISION)

    def test_denies_the_log_among_other_files_and_in_other_spellings(self):
        for path in (f"/repo/{LOG}", "./.scratch//HANDOFF.jsonl", f"{LOG} \r"):
            with self.subTest(path=path):
                payload = patch_payload(
                    "*** Add File: a.txt", "+x", f"*** Update File: {path}", "+{}"
                )
                self.assertEqual(hook.decide(payload), hook.DENY_DECISION)

    def test_denies_a_header_behind_spaces_or_tabs(self):
        # Whether Codex trims a header line is unobserved; an indented one
        # passed the guard.
        for indent in ("  ", "\t", " \t "):
            with self.subTest(indent=indent):
                payload = patch_payload(f"{indent}*** Update File: {LOG}", "+{}")
                self.assertEqual(hook.decide(payload), hook.DENY_DECISION)

    def test_denies_a_bare_file_name_when_the_session_sits_in_the_scratch_folder(self):
        # A target is relative to the payload's cwd; from .scratch/ the bare
        # name passed the guard.
        text = "*** Begin Patch\n*** Update File: handoff.jsonl\n+{}"
        payload = {"tool_name": "apply_patch", "tool_input": {"command": text}}
        for cwd in ("/repo/.scratch", "/repo/.scratch/"):
            with self.subTest(cwd=cwd):
                held = json.dumps({**payload, "cwd": cwd})
                self.assertEqual(hook.decide(held), hook.DENY_DECISION)

    def test_a_working_folder_that_is_absent_or_no_text_changes_nothing(self):
        text = "*** Begin Patch\n*** Update File: handoff.jsonl\n+{}"
        payload = {"tool_name": "apply_patch", "tool_input": {"command": text}}
        for cwd in (None, 7, ["/repo/.scratch"], "/repo"):
            with self.subTest(cwd=cwd):
                self.assertIsNone(hook.decide(json.dumps({**payload, "cwd": cwd})))
        named = {
            "tool_name": "apply_patch",
            "tool_input": {"command": text.replace("handoff", ".scratch/handoff")},
        }
        self.assertEqual(
            hook.decide(json.dumps({**named, "cwd": 7})), hook.DENY_DECISION
        )

    def test_denies_a_shell_command_that_calls_the_patch_tool_on_the_log(self):
        # A patch sent through the shell as a heredoc passed the guard.
        command = "\n".join(
            (
                "apply_patch <<'EOF'",
                "*** Begin Patch",
                f"*** Update File: {LOG}",
                "+{}",
                "*** End Patch",
                "EOF",
            )
        )
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
        self.assertEqual(hook.decide(payload), hook.DENY_DECISION)

    def test_defers_a_shell_patch_on_other_files(self):
        command = "apply_patch <<'EOF'\n*** Update File: notes.md\n+x\nEOF"
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
        self.assertIsNone(hook.decide(payload))

    def test_defers_a_patch_on_other_files(self):
        payload = patch_payload("*** Add File: docs/handoff.jsonl", "+{}")
        self.assertIsNone(hook.decide(payload))

    def test_defers_the_log_path_inside_the_content_a_patch_writes(self):
        payload = patch_payload(
            "*** Add File: notes.md", f"+*** Update File: {LOG}", f"+see {LOG}"
        )
        self.assertIsNone(hook.decide(payload))

    def test_defers_a_patch_argument_that_is_no_text(self):
        for command in (None, 7, ["*** Add File: " + LOG], {"path": LOG}):
            with self.subTest(command=command):
                payload = json.dumps(
                    {"tool_name": "apply_patch", "tool_input": {"command": command}}
                )
                self.assertIsNone(hook.decide(payload))


class FileToolTargets(unittest.TestCase):
    def test_denies_every_write_tool_on_the_log(self):
        for tool in ("Write", "Edit", "MultiEdit"):
            with self.subTest(tool=tool):
                self.assertEqual(
                    hook.decide(write_payload(tool, LOG)), hook.DENY_DECISION
                )

    def test_denies_a_bare_file_name_when_the_session_sits_in_the_scratch_folder(self):
        payload = {"tool_name": "Write", "tool_input": {"file_path": "handoff.jsonl"}}
        for cwd in ("/repo/.scratch", "/repo/.scratch/"):
            with self.subTest(cwd=cwd):
                held = json.dumps({**payload, "cwd": cwd})
                self.assertEqual(hook.decide(held), hook.DENY_DECISION)

    def test_defers_a_bare_file_name_from_any_other_working_folder(self):
        payload = {"tool_name": "Write", "tool_input": {"file_path": "handoff.jsonl"}}
        for cwd in (None, 7, "/repo"):
            with self.subTest(cwd=cwd):
                self.assertIsNone(hook.decide(json.dumps({**payload, "cwd": cwd})))

    def test_denies_the_log_as_a_notebook_path(self):
        self.assertEqual(
            hook.decide(write_payload("NotebookEdit", LOG, key="notebook_path")),
            hook.DENY_DECISION,
        )

    def test_denies_absolute_and_nested_forms(self):
        for path in (f"/repo/{LOG}", f"sub/dir/{LOG}"):
            with self.subTest(path=path):
                self.assertEqual(
                    hook.decide(write_payload("Write", path)), hook.DENY_DECISION
                )

    def test_denies_the_log_path_on_a_second_line_of_the_argument(self):
        self.assertEqual(
            hook.decide(write_payload("Write", f"x\n{LOG}")),
            hook.DENY_DECISION,
        )

    def test_denies_the_notebook_path_when_the_file_path_is_empty(self):
        payload = json.dumps(
            {
                "tool_name": "NotebookEdit",
                "tool_input": {"file_path": "", "notebook_path": LOG},
            }
        )
        self.assertEqual(hook.decide(payload), hook.DENY_DECISION)

    def test_denies_the_notebook_path_beside_another_file_path(self):
        payload = json.dumps(
            {
                "tool_name": "NotebookEdit",
                "tool_input": {"file_path": "notes.ipynb", "notebook_path": LOG},
            }
        )
        self.assertEqual(hook.decide(payload), hook.DENY_DECISION)

    def test_denies_a_spelling_the_file_system_resolves_to_the_log(self):
        for path in (
            ".scratch//handoff.jsonl",
            "/p/.scratch/./handoff.jsonl",
            "/p/.scratch/sub/../handoff.jsonl",
            ".Scratch/Handoff.JSONL",
            f"x\n/p//{LOG}",
        ):
            with self.subTest(path=path):
                self.assertEqual(
                    hook.decide(write_payload("Write", path)), hook.DENY_DECISION
                )

    def test_defers_a_path_that_only_passes_through_the_log_name(self):
        for path in (f"{LOG}/../notes.md", f"{LOG}/child"):
            with self.subTest(path=path):
                self.assertIsNone(hook.decide(write_payload("Write", path)))

    def test_defers_a_non_string_path(self):
        payload = json.dumps({"tool_name": "Write", "tool_input": {"file_path": [LOG]}})
        self.assertIsNone(hook.decide(payload))

    def test_defers_a_lookalike_directory(self):
        self.assertIsNone(hook.decide(write_payload("Write", f"foo{LOG}")))

    def test_defers_other_files(self):
        self.assertIsNone(hook.decide(write_payload("Edit", ".scratch/notes.md")))

    def test_defers_a_missing_file_path(self):
        self.assertIsNone(
            hook.decide(json.dumps({"tool_name": "Write", "tool_input": {}}))
        )


class LinkedSpellings(unittest.TestCase):
    """A project folder holding the log, a link to its scratch folder, a link to the log, and an ordinary file."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.project = Path(holder.name).resolve()
        (self.project / ".scratch").mkdir()
        (self.project / ".scratch" / "handoff.jsonl").write_text("")
        (self.project / "notes.txt").write_text("")
        (self.project / "folder-link").symlink_to(".scratch")
        (self.project / "file-link.jsonl").symlink_to(".scratch/handoff.jsonl")
        (self.project / "notes-link.txt").symlink_to("notes.txt")

    def decide(self, payload):
        return hook.decide(json.dumps({**payload, "cwd": str(self.project)}))

    def written(self, path):
        return self.decide({"tool_name": "Write", "tool_input": {"file_path": path}})

    def test_denies_a_write_through_a_link_to_the_scratch_folder(self):
        for path in (
            "folder-link/handoff.jsonl",
            str(self.project / "folder-link" / "handoff.jsonl"),
        ):
            with self.subTest(path=path):
                self.assertEqual(self.written(path), hook.DENY_DECISION)

    def test_denies_a_write_through_a_link_to_the_log(self):
        for path in ("file-link.jsonl", str(self.project / "file-link.jsonl")):
            with self.subTest(path=path):
                self.assertEqual(self.written(path), hook.DENY_DECISION)

    def test_denies_a_link_to_the_folder_before_the_log_exists(self):
        (self.project / ".scratch" / "handoff.jsonl").unlink()

        self.assertEqual(self.written("folder-link/handoff.jsonl"), hook.DENY_DECISION)
        self.assertEqual(self.written("file-link.jsonl"), hook.DENY_DECISION)

    def test_denies_a_patch_through_a_link(self):
        patch = (
            "*** Begin Patch\n*** Update File: folder-link/handoff.jsonl\n*** End Patch"
        )
        payload = {"tool_name": "apply_patch", "tool_input": {"command": patch}}

        self.assertEqual(self.decide(payload), hook.DENY_DECISION)

    def test_denies_the_log_of_a_scratch_folder_that_is_itself_a_link(self):
        elsewhere = self.project / "elsewhere"
        elsewhere.mkdir()
        (self.project / "other").mkdir()
        (self.project / "other" / ".scratch").symlink_to(elsewhere)
        (self.project / "other" / "alias").symlink_to(elsewhere)
        inside = {"cwd": str(self.project / "other")}
        payload = {
            "tool_name": "Write",
            "tool_input": {"file_path": "alias/handoff.jsonl"},
        }

        self.assertEqual(
            hook.decide(json.dumps({**payload, **inside})), hook.DENY_DECISION
        )

    def test_defers_a_link_to_another_file_and_a_file_beside_the_links(self):
        for path in ("notes-link.txt", "notes.txt", "folder-link/other.jsonl"):
            with self.subTest(path=path):
                self.assertIsNone(self.written(path))

    def test_defers_a_path_that_cannot_be_resolved(self):
        self.assertIsNone(self.written("folder-link/\x00handoff.jsonl"))


class BashRedirectSignatures(unittest.TestCase):
    def assert_denies(self, command):
        self.assertEqual(hook.decide(bash_payload(command)), hook.DENY_DECISION)

    def assert_defers(self, command):
        self.assertIsNone(hook.decide(bash_payload(command)))

    def test_denies_append_and_truncate_redirects(self):
        self.assert_denies(f"echo x >> {LOG}")
        self.assert_denies(f"echo x > {LOG}")

    def test_denies_the_clobber_and_duplicating_redirects(self):
        for operator in (">|", ">&", "&>", "&>>", "2>", "1>>"):
            for gap in ("", " "):
                with self.subTest(operator=operator, gap=gap):
                    self.assert_denies(f"echo x {operator}{gap}{LOG}")

    def test_an_apostrophe_inside_double_quotes_pairs_with_nothing(self):
        self.assert_denies(f'echo "don\'t" >> {LOG}; echo "can\'t"')

    def test_a_double_quote_inside_single_quotes_pairs_with_nothing(self):
        self.assert_denies(f"echo 'say \"' >> {LOG}; echo '\"'")

    def test_an_escaped_quote_pairs_with_nothing(self):
        self.assert_denies(f'echo \\" >> {LOG}; echo \\"')
        self.assert_denies(f'echo "a\\"b" >> {LOG}; echo "c"')

    def test_denies_every_tee_form(self):
        self.assert_denies(f"echo x | tee {LOG}")
        self.assert_denies(f"echo x | tee -a {LOG}")
        self.assert_denies(f"echo x | tee --append {LOG}")

    def test_denies_tee_with_other_options_and_operands_before_the_log(self):
        for arguments in ("-i", "--", "-a -i", "other", "-a other.txt --"):
            with self.subTest(arguments=arguments):
                self.assert_denies(f"echo x | tee {arguments} {LOG}")

    def test_defers_tee_onto_other_files_beside_a_later_mention(self):
        self.assert_defers(f"echo x | tee other.txt; cat {LOG}")
        self.assert_defers(f"echo x | tee other.txt | grep -c x {LOG}")
        self.assert_defers(f"tee other.txt < {LOG}")

    def test_a_long_run_of_tee_words_onto_another_file_defers(self):
        self.assert_defers("tee " * A_LONG_RUN + "other.txt")

    def test_a_long_run_of_tee_words_before_the_log_denies(self):
        self.assert_denies("tee " * A_LONG_RUN + LOG)

    def test_a_long_run_of_redirect_operators_onto_another_file_defers(self):
        self.assert_defers("echo x " + ">" * A_LONG_RUN + "other.txt")

    def test_a_redirect_far_before_a_directory_of_the_log_denies(self):
        self.assert_denies("echo x >" + "a" * A_LONG_RUN + f"/{LOG}")

    def test_denies_a_repeated_slash_a_dot_segment_or_another_case(self):
        for target in (
            ".scratch//handoff.jsonl",
            "/p/.scratch/./handoff.jsonl",
            ".scratch/.//handoff.jsonl",
            ".Scratch/Handoff.JSONL",
        ):
            with self.subTest(target=target):
                self.assert_denies(f"echo x >> {target}")
                self.assert_denies(f"echo x | tee {target}")

    def test_denies_an_absolute_target_followed_by_a_chained_command(self):
        self.assert_denies(f"echo x >> /repo/{LOG}; echo done")

    def test_defers_a_redirect_to_other_files(self):
        self.assert_defers("echo x >> .scratch/other.jsonl")
        self.assert_defers("echo x >> handoff.jsonl")

    def test_defers_a_lookalike_tee_command(self):
        self.assert_defers(f"xtee {LOG}")

    def test_defers_a_quoted_mention(self):
        self.assert_defers(f"git commit -m 'fix: stop echo >> {LOG}'")
        self.assert_defers(f'git commit -m "fix: stop echo >> {LOG}"')

    def test_a_quoted_path_redirect_is_missed_by_design(self):
        # A quoted path is data to this scan; `handoff.py validate` in the
        # gate is the deterministic backstop.
        self.assert_defers(f"echo x >> '{LOG}'")

    def test_a_quote_pair_spanning_a_newline_still_denies(self):
        # Not stripped: a recoverable false positive, never a bypass.
        self.assert_denies(f"git commit -m 'line one\necho x >> {LOG}\nline three'")

    def test_a_non_string_tool_name_defers(self):
        for tool_name in (["Bash"], {"name": "Write"}, 7, None):
            with self.subTest(tool_name=tool_name):
                payload = json.dumps(
                    {
                        "tool_name": tool_name,
                        "tool_input": {"command": f"echo x >> {LOG}", "file_path": LOG},
                    }
                )
                self.assertIsNone(hook.decide(payload))

    def test_defers_other_tools_and_malformed_input(self):
        self.assertIsNone(
            hook.decide(json.dumps({"tool_name": "Glob", "tool_input": {}}))
        )
        self.assertIsNone(hook.decide("not json"))
        self.assertIsNone(hook.decide(json.dumps({"tool_input": "not a dict"})))


class ContinuedLines(unittest.TestCase):
    def test_a_target_after_a_backslash_and_a_line_break_denies(self):
        for writer in ("echo x >>", "echo x | tee -a"):
            with self.subTest(writer=writer):
                self.assertEqual(
                    hook.decide(bash_payload(f"{writer} \\\n  {LOG}")),
                    hook.DENY_DECISION,
                )

    def test_a_target_on_the_continued_line_of_a_heredoc_opener_denies(self):
        command = f"cat <<'EOF' \\\n  >> {LOG}\nforged\nEOF"

        self.assertEqual(hook.decide(bash_payload(command)), hook.DENY_DECISION)

    def test_a_write_on_the_line_after_a_comment_that_ends_in_a_backslash_denies(self):
        command = f"echo hi # don't \\\necho x >> {LOG} # don't"

        self.assertEqual(hook.decide(bash_payload(command)), hook.DENY_DECISION)

    def test_a_heredoc_opener_whose_comment_ends_in_a_backslash_ends_its_line(self):
        # Joined to the opener, the delimiter below would be missed, and the
        # write would pass as the body up to the later delimiter.
        command = f"cat <<'EOF' # \\\nEOF\necho x > {LOG}\nEOF"

        self.assertEqual(hook.decide(bash_payload(command)), hook.DENY_DECISION)

    def test_a_quoted_heredoc_body_keeps_its_line_breaks(self):
        # Joined, the body's last line would hide the delimiter, and the
        # lines up to a later one would go unread.
        command = f"cat <<'EOF'\nx\\\nEOF\necho y >> {LOG}\nEOF"

        self.assertEqual(hook.decide(bash_payload(command)), hook.DENY_DECISION)


class HeredocHandling(unittest.TestCase):
    def assert_denies(self, command):
        self.assertEqual(hook.decide(bash_payload(command)), hook.DENY_DECISION)

    def assert_defers(self, command):
        self.assertIsNone(hook.decide(bash_payload(command)))

    def test_a_sanctioned_append_with_a_forbidden_string_in_the_body_defers(self):
        self.assert_defers(
            "python3 scripts/agent-team/handoff.py append rec <<'EOF'\n"
            f'{{"note": "echo x >> {LOG}"}}\n'
            "EOF"
        )

    def test_a_redirect_chained_after_the_heredoc_closer_denies(self):
        self.assert_denies(
            f"python3 scripts/agent-team/handoff.py append rec <<'EOF'\n{{}}\nEOF\necho x >> {LOG}"
        )

    def test_a_quoted_heredoc_body_of_any_command_is_inert(self):
        self.assert_defers(f"cat <<'DOC'\necho x >> {LOG}\nDOC")

    def test_an_unquoted_heredoc_body_stays_scanned(self):
        self.assert_denies(f"cat <<DOC\necho x >> {LOG}\nDOC")

    def test_a_dash_heredoc_closes_on_a_tab_indented_delimiter(self):
        self.assert_defers(f"cat <<-'DOC'\n\techo x >> {LOG}\n\tDOC")

    def test_a_sanctioned_line_with_metacharacters_stays_scanned(self):
        self.assert_denies(f"python3 scripts/agent-team/handoff.py latest x > {LOG}")

    def test_a_heredoc_marker_inside_quotes_opens_no_body(self):
        for first in (
            "echo \"<<'EOF'\"",
            "echo '<<\"EOF\"'",
            "python3 scripts/agent-team/handoff.py append rec \"<<'EOF'\"",
        ):
            with self.subTest(first=first):
                self.assert_denies(f"{first}\necho x >> {LOG}\nEOF")

    def test_a_quoted_heredoc_in_a_command_substitution_of_a_string_is_a_body(self):
        self.assert_defers(
            f"git commit -m \"$(cat <<'EOF'\nfix: deny echo x >> {LOG}\nEOF\n)\""
        )

    def test_a_heredoc_marker_inside_a_string_that_spans_lines_opens_no_body(self):
        self.assert_denies(f"echo \"note <<'EOF'\n\" > {LOG}\nEOF")

    def test_a_heredoc_marker_inside_a_comment_opens_no_body(self):
        for first in ("echo hi # <<'EOF'", "# <<'EOF'", "echo hi;# <<'EOF'"):
            with self.subTest(first=first):
                self.assert_denies(f"{first}\necho x >> {LOG}\nEOF")

    def test_a_hash_inside_a_word_or_a_quote_starts_no_comment(self):
        for first in ("cat a#b <<'EOF'", "cat '# x' <<'EOF'", "cat \" #\" <<'EOF'"):
            with self.subTest(first=first):
                self.assert_defers(f"{first}\necho x >> {LOG}\nEOF")

    def test_a_delimiter_running_on_into_more_characters_opens_no_body(self):
        # The shell reads the whole word as the delimiter, so `DOC` closes nothing.
        for opener in ("<<'DOC'S", "<<DOC'S'", '<<"DOC"-x', "<<'DOC'$x"):
            with self.subTest(opener=opener):
                self.assert_denies(f"cat {opener}\nDOCS\necho x >> {LOG}\nDOC")

    def test_a_delimiter_ends_at_a_shell_operator(self):
        body = f"echo x >> {LOG}"
        for tail in (";", " ;true", "|cat", ")", ">out.txt", "<in.txt", "&"):
            with self.subTest(tail=tail):
                self.assert_defers(f"cat <<'DOC'{tail}\n{body}\nDOC")

    def test_a_here_string_opens_no_body(self):
        self.assert_denies(f"cat <<<'EOF'\necho x >> {LOG}\nEOF")

    def test_a_heredoc_without_its_closing_delimiter_stays_scanned(self):
        self.assert_denies(f"cat <<'DOC'\necho x >> {LOG}")

    def test_two_heredocs_on_one_line_close_in_order(self):
        body = f"echo x >> {LOG}"
        self.assert_defers(f"cat <<'A' <<'B'\n{body}\nA\n{body}\nB")
        self.assert_denies(f"cat <<'A' <<'B'\n{body}\nA\n{body}\nB\n{body}")
        # The unquoted first body expands, so it stays scanned.
        self.assert_denies(f"cat <<A <<'B'\n{body}\nA\nquiet\nB")
        self.assert_defers(f"cat <<A <<'B'\nquiet\nA\n{body}\nB")


class UncoveredByDesign(unittest.TestCase):
    """The guard reads redirects, `tee`, and the write tools; `handoff.py validate` is the control."""

    def assert_defers(self, command):
        self.assertIsNone(hook.decide(bash_payload(command)))

    def test_other_writers_defer(self):
        for command in (
            f"cp other.jsonl {LOG}",
            f"mv other.jsonl {LOG}",
            f"rm {LOG}",
            f"sed -i '' -e 1d {LOG}",
            f"truncate -s 0 {LOG}",
            f"dd if=other.jsonl of={LOG}",
        ):
            with self.subTest(command=command):
                self.assert_defers(command)

    def test_unusual_path_spellings_defer(self):
        for target in (
            ".scratch/handoff.json\\l",
            ".scratch/handoff.jsonl*",
            "$LOG",
            f'"{LOG}"',
        ):
            with self.subTest(target=target):
                self.assert_defers(f"echo x >> {target}")
                self.assertIsNone(hook.decide(write_payload("Write", target)))


class CrossHookInterlock(unittest.TestCase):
    """A deny here can never override the allow hook: both deciders run over one sanctioned corpus."""

    def test_the_guard_defers_on_everything_the_allow_hook_allows(self):
        allow_hook = _load("handoff_allow", _HERE / "handoff-allow.py")
        allow_suite = _load("test_handoff_allow", _HERE / "test_handoff_allow.py")
        self.assertTrue(allow_suite.SANCTIONED_COMMANDS)
        for name, command in allow_suite.SANCTIONED_COMMANDS.items():
            with self.subTest(name=name):
                sent = allow_suite.payload(command)
                self.assertIsNotNone(allow_hook.decide(sent))
                self.assertIsNone(hook.decide(bash_payload(command)))


class ExitContract(unittest.TestCase):
    """The hook process only ever exits 0; DENY is stdout JSON, DEFER is silence."""

    def run_hook(self, stdin_text):
        return subprocess.run(
            [sys.executable, str(_HOOK)],
            input=stdin_text,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_deny_prints_the_decision_with_its_reason_and_exits_zero(self):
        result = self.run_hook(bash_payload(f"echo x >> {LOG}"))
        self.assertEqual(result.returncode, HOOK_EXIT)
        self.assertEqual(json.loads(result.stdout), json.loads(hook.DENY_DECISION))

    def test_defer_is_silent_and_exits_zero(self):
        result = self.run_hook(bash_payload("ls -la"))
        self.assertEqual(result.returncode, HOOK_EXIT)
        self.assertEqual(result.stdout, SILENCE)

    def test_a_nul_byte_on_stdin_defers(self):
        result = self.run_hook("\x00garbage")
        self.assertEqual(result.returncode, HOOK_EXIT)
        self.assertEqual(result.stdout, SILENCE)


if __name__ == "__main__":
    unittest.main()
