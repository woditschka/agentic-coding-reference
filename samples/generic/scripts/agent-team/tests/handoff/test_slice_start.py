#!/usr/bin/env python3
"""The commits a slice starts from: the moment it opened, and the heads that were committed by then."""

import unittest

from handoff import Head, slice_opening, starting_commits

from tests.support import A_SLICE, SOME_TS, a_slice_record, entries

THE_OPENING = 1_000.5
BY_THE_OPENING = 999
AFTER_THE_OPENING = 1_001
A_COMMIT = "a" * 40
ANOTHER_COMMIT = "b" * 40
A_LATER_TS = "2026-06-11T10:00:05Z"


def an_intake(**fields):
    return a_slice_record("intake-decision", author="human", **fields)


def a_head(commit=A_COMMIT, seconds=BY_THE_OPENING):
    return Head(commit, seconds)


class SliceOpening(unittest.TestCase):
    """The moment a requirement opened, while its intake is all it holds."""

    def opening(self, *records):
        return slice_opening(entries(*records), A_SLICE)

    def test_the_first_intake_is_the_opening_however_many_follow(self):
        first = self.opening(an_intake(ts=SOME_TS))

        self.assertIsNotNone(first)
        self.assertEqual(
            self.opening(an_intake(ts=SOME_TS), an_intake(ts=A_LATER_TS)), first
        )

    def test_any_other_record_of_the_slice_closes_its_opening(self):
        for later in ("dispatch-start", "prd-entry", "route-decision"):
            with self.subTest(later=later):
                self.assertIsNone(self.opening(an_intake(), a_slice_record(later)))

    def test_the_work_of_another_slice_leaves_the_opening_alone(self):
        another = a_slice_record("prd-entry", req_id="REQ-B-001")

        self.assertIsNotNone(self.opening(an_intake(), another))

    def test_a_slice_without_a_record_has_no_opening(self):
        self.assertIsNone(self.opening())

    def test_an_intake_without_a_readable_time_has_no_opening(self):
        self.assertIsNone(self.opening(an_intake(ts="soon")))


class StartingCommits(unittest.TestCase):
    """What a slice's first decision records as its start."""

    def test_a_head_committed_by_the_opening_is_the_start(self):
        self.assertEqual(
            starting_commits(THE_OPENING, a_head(), ()), {"commit": A_COMMIT}
        )

    def test_a_commit_in_the_openings_own_second_is_the_start(self):
        head = a_head(seconds=int(THE_OPENING))

        self.assertEqual(starting_commits(THE_OPENING, head, ()), {"commit": A_COMMIT})

    def test_a_head_that_cannot_prove_it_came_first_leaves_no_start(self):
        for shape, head in {
            "committed after": a_head(seconds=AFTER_THE_OPENING),
            "no commit": a_head(commit=None),
            "no commit time": a_head(seconds=None),
        }.items():
            with self.subTest(shape):
                self.assertIsNone(starting_commits(THE_OPENING, head, ()))

    def test_no_member_is_read_where_the_projects_head_proves_no_start(self):
        unread = iter([("api", a_head())])

        starting_commits(THE_OPENING, a_head(commit=None), unread)

        self.assertEqual(len(list(unread)), 1)

    def test_only_the_members_committed_by_the_opening_are_named(self):
        members = {
            "api": a_head(ANOTHER_COMMIT),
            "late": a_head(seconds=AFTER_THE_OPENING),
            "empty": a_head(commit=None),
        }

        self.assertEqual(
            starting_commits(THE_OPENING, a_head(), members.items()),
            {"commit": A_COMMIT, "members": {"api": ANOTHER_COMMIT}},
        )


if __name__ == "__main__":
    unittest.main()
