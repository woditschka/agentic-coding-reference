"""The commit a slice starts from, as the first recorded routing decision carries it, over a real repository."""

import json
import os
import subprocess
import unittest

from tests.support import A_SLICE, a_routed_ledger, a_slice_record

# A second before and a second after the time every record carries.
BEFORE_THE_INTAKE = "2026-06-11T09:59:59Z"
AFTER_THE_INTAKE = "2026-06-11T10:00:01Z"
A_MEMBER_KEY = "api"


def an_intake():
    return a_slice_record("intake-decision", author="human")


class SliceStart(unittest.TestCase):
    """A project committed before its slice opened, its ledger at the default path."""

    def setUp(self):
        self.ledger = a_routed_ledger(self)
        self.root = self.ledger.log.parent
        self.ledger.log = self.root / ".scratch" / "handoff.jsonl"
        self.ledger.log.parent.mkdir()
        self.base = self.a_repository(self.root, BEFORE_THE_INTAKE)

    def a_repository(self, folder, committed_at):
        """Make the folder a repository with one empty commit made at the given time; return the commit."""
        folder.mkdir(exist_ok=True)
        self.git(folder, "init", "-q")
        return self.commit(folder, committed_at)

    def commit(self, folder, committed_at):
        self.git(
            folder,
            *("-c", "user.name=t", "-c", "user.email=t@example.invalid"),
            *("-c", "commit.gpgsign=false"),
            *("commit", "-q", "--allow-empty", "-m", "work"),
            GIT_COMMITTER_DATE=committed_at,
        )
        return self.git(folder, "rev-parse", "HEAD")

    def git(self, folder, *args, **variables):
        done = subprocess.run(
            ["git", "-C", str(folder), *args],
            check=True,
            capture_output=True,
            text=True,
            env={**os.environ, **variables},
        )
        return done.stdout.strip()

    def recorded_starts(self):
        """Record the next decision; return the start of every decision on the ledger."""
        self.ledger.route("--record", "--req-id", A_SLICE)
        records = [json.loads(line) for line in self.ledger.log_lines()]
        return [r.get("start") for r in records if r["type"] == "route-decision"]

    def test_the_first_decision_of_a_slice_carries_the_commit_it_starts_from(self):
        self.ledger.write_log(an_intake())

        self.assertEqual(self.recorded_starts(), [{"commit": self.base}])

    def test_a_later_decision_carries_no_start(self):
        self.ledger.write_log(an_intake())
        self.recorded_starts()

        self.assertEqual(self.recorded_starts(), [{"commit": self.base}, None])

    def test_a_decision_on_another_ledger_carries_no_start(self):
        self.ledger.log = self.root / "elsewhere.jsonl"
        self.ledger.write_log(an_intake())

        self.assertEqual(self.recorded_starts(), [None])

    def test_a_member_committed_by_the_opening_is_named_and_a_later_one_is_not(self):
        members = {A_MEMBER_KEY: BEFORE_THE_INTAKE, "late": AFTER_THE_INTAKE}
        commits = {
            key: self.a_repository(self.root / key, committed_at)
            for key, committed_at in members.items()
        }
        self.ledger.layout.write_text(
            "".join(f'[workspace.members.{k}]\npath = "{k}"\n' for k in members),
            encoding="utf-8",
        )
        self.ledger.write_log(an_intake())

        self.assertEqual(
            self.recorded_starts(),
            [
                {
                    "commit": self.base,
                    "members": {A_MEMBER_KEY: commits[A_MEMBER_KEY]},
                }
            ],
        )


if __name__ == "__main__":
    unittest.main()
