import json
import pathlib
import unittest

import fetch

from tests.marks import parallel_safe

suite_mark = parallel_safe

DIGEST = "a" * 64


class PublishedLists(unittest.TestCase):
    def test_the_one_matching_file_is_found(self):
        sums = f"{DIGEST}  node-v26.1.0-linux-arm64.tar.xz\n{'b' * 64}  node-v26.1.0-linux-x64.tar.xz\n"
        self.assertEqual(
            fetch.listed_entry(sums, "linux-arm64.tar.xz"),
            ("node-v26.1.0-linux-arm64.tar.xz", DIGEST),
        )

    def test_no_match_or_two_matches_are_refused(self):
        for sums in ("", f"{DIGEST}  a.tgz\n{DIGEST}  b.tgz\n", "short  a.tgz\n"):
            with self.subTest(sums=sums), self.assertRaises(fetch.FetchError):
                fetch.listed_entry(sums, ".tgz")

    def test_the_newest_stable_go_is_taken(self):
        def release(stable, name):
            file = {
                "filename": name,
                "sha256": DIGEST,
                "os": "linux",
                "arch": "arm64",
                "kind": "archive",
            }
            return {"stable": stable, "files": [file]}

        listing = json.dumps([release(False, "rc"), release(True, "good")])
        self.assertEqual(fetch.go_entry(listing, "arm64"), ("good", DIGEST))

    def test_an_address_without_https_is_refused(self):
        with self.assertRaisesRegex(fetch.FetchError, "not an HTTPS"):
            fetch.verified("http://example.com/x", pathlib.Path("x"), DIGEST)
