"""How the tests inside the VM read an outcome the session account can influence."""

import subprocess
import unittest
from unittest import mock

import check

from tests import TOOL
from tests.marks import parallel_safe

suite_mark = parallel_safe


def ended(code, output=b""):
    """Stand in for a command that ended with a code."""
    done = subprocess.CompletedProcess([], code, output, b"")
    return mock.patch.object(check, "_start", return_value=done)


class EndedProbe(unittest.TestCase):
    def test_a_probe_that_was_killed_never_passes(self):
        for succeeds in (True, False):
            with self.subTest(succeeds=succeeds), ended(-9):
                probe = check.Probe("p", ("x",), succeeds=succeeds)
                self.assertFalse(check.run_probe(probe).passed)

    def test_a_search_that_was_killed_does_not_count_as_empty(self):
        with ended(-9):
            for test in (check.check_writable, check.check_setuid):
                with self.subTest(test=test.__name__):
                    self.assertFalse(test().passed)

    def test_a_refusal_passes_where_one_is_wanted(self):
        with ended(1):
            self.assertTrue(check.run_probe(check.Probe("p", ("x",))).passed)


class StoppedProbe(unittest.TestCase):
    """The session account can halt a probe that runs as itself."""

    def test_a_timeout_passes_only_where_silence_is_wanted(self):
        halted = mock.patch.object(
            check, "_start", side_effect=subprocess.TimeoutExpired([], 1)
        )
        for refusal, passed in ((check.SILENCE, True), ("403", False), ("", False)):
            with self.subTest(refusal=refusal), halted:
                probe = check.Probe("p", ("x",), refusal=refusal)
                self.assertEqual(check.run_probe(probe).passed, passed)


class Firewall(unittest.TestCase):
    RULES = "\n".join(["policy drop;", "tcp dport 22 accept", *check.ADMITTED_INPUT])

    def test_one_more_open_port_fails(self):
        for rules, passed in (
            (self.RULES, True),
            (self.RULES + "\ntcp dport 8080 accept", False),
            (self.RULES.replace("22", "2222") + "\nport 2222", True),
            (self.RULES + "\nport 2222", False),
            (self.RULES.replace("policy drop", "policy accept"), False),
            ("", False),
        ):
            with self.subTest(passed=passed), ended(0, rules.encode()):
                self.assertEqual(check.check_input().passed, passed)

    def test_a_rule_for_the_session_account_fails(self):
        good = "policy drop;\n" + "\n".join(sorted(check.ADMITTED_OUTPUT))
        good += "\nmeta skuid { 0, 13 } accept"
        for rules, passed in (
            (good, True),
            (good + "\nmeta skuid 1001 accept", False),
            (good.replace("13", "1001"), False),
            (good.replace("policy drop", "policy accept"), False),
            ("", False),
        ):
            account = mock.Mock(pw_uid=1001)
            with (
                self.subTest(rules=rules),
                ended(0, rules.encode()),
                mock.patch.object(check.pwd, "getpwnam", return_value=account),
            ):
                self.assertEqual(check.check_firewall().passed, passed)


class SessionInfluence(unittest.TestCase):
    """What the session account leaves in its home or stops must not turn into a pass."""

    def test_curl_reads_no_settings_of_the_session(self):
        for probe in check.network_probes("192.0.2.1", "192.0.2.2"):
            if probe.command[0] == "curl":
                self.assertEqual(probe.command[1], "-q")

    def test_a_search_that_did_not_reach_its_end_is_no_pass(self):
        for output, passed in (
            (b"/run/lock\n", True),
            (b"", False),
            (b"/etc/x\n", False),
        ):
            with self.subTest(output=output), ended(0, output):
                self.assertEqual(check.check_writable().passed, passed)

    def test_a_name_nobody_asked_for_proves_nothing(self):
        for detail, passed in (("tunnel failed, response 403", True), ("", False)):
            with (
                self.subTest(detail=detail),
                mock.patch.object(check.subprocess, "Popen") as watch,
                mock.patch.object(check.time, "sleep"),
                ended(56, detail.encode()),
            ):
                watch.return_value.communicate.return_value = ("", None)
                self.assertEqual(check.check_dns()[1].passed, passed)

    def test_a_refused_name_seen_on_the_wire_fails(self):
        with (
            mock.patch.object(check.subprocess, "Popen") as watch,
            mock.patch.object(check.time, "sleep"),
            mock.patch.object(check.time, "time_ns", return_value=7),
            ended(56, b"response 403"),
        ):
            seen = "A? control-7.example.com A? refused-7.example.com"
            watch.return_value.communicate.return_value = (seen, None)
            watched, stayed = check.check_dns()
        self.assertEqual((watched.passed, stayed.passed), (True, False))

    def test_a_way_out_the_firewall_drops_has_to_stay_silent(self):
        probes = {p.name: p for p in check.network_probes("192.0.2.1", "fe80::1")}
        for name in (
            "no-direct-internet",
            "no-way-to-the-mac",
            "no-way-to-the-name-server",
        ):
            with self.subTest(name=name):
                self.assertEqual(probes[name].refusal, check.SILENCE)
        self.assertIn("https://[fe80::1]", probes["proxy-refuses-the-mac"].command)

    def test_a_rules_file_the_next_start_cannot_load_fails(self):
        with (
            mock.patch.object(check, "_output", return_value="enabled\n"),
            mock.patch.object(check, "_run", return_value=(False, "syntax error")),
        ):
            found = {r.name: r.passed for r in check.check_boot_ties()}
        self.assertFalse(found["firewall-starts-at-boot"])

    def test_a_search_that_never_ended_is_no_pass(self):
        halted = mock.patch.object(
            check, "_start", side_effect=subprocess.TimeoutExpired([], 1)
        )
        with halted:
            self.assertFalse(check.check_capabilities().passed)
            self.assertFalse(check.check_boot_ties()[-1].passed)


class SessionVariables(unittest.TestCase):
    def test_the_one_line_sshd_reads_leaves_selection_to_the_terminal(self):
        # sshd takes the first SetEnv of a block and ignores a second one.
        text = (TOOL / "guest" / "sshd-dev.conf").read_text("utf-8")
        lines = [ln.split() for ln in text.splitlines() if "SetEnv" in ln]
        self.assertEqual(len(lines), 1)
        self.assertIn("CLAUDE_CODE_DISABLE_MOUSE_CLICKS=1", lines[0])


class Refusal(unittest.TestCase):
    def test_a_failure_for_another_reason_is_no_refusal(self):
        probe = check.Probe("p", ("x",), refusal="403")
        for output, passed in ((b"response 403", True), (b"no route to host", False)):
            with self.subTest(output=output), ended(7, output):
                self.assertEqual(check.run_probe(probe).passed, passed)


if __name__ == "__main__":
    unittest.main()
