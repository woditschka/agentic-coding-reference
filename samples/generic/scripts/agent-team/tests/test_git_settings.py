"""A developer's own git settings reach no test: the package takes them out when it loads."""

import os
import unittest
from unittest import mock

from tests.git_settings import leave_out_personal_git_settings

SOME_FOLDER = "/home/developer/.config"


class PersonalGitSettings(unittest.TestCase):
    def test_loading_the_test_package_has_left_them_out(self):
        self.assertEqual(os.environ["GIT_CONFIG_GLOBAL"], os.devnull)
        self.assertEqual(os.environ["GIT_CONFIG_SYSTEM"], os.devnull)
        self.assertEqual(os.environ["XDG_CONFIG_HOME"], os.devnull)

    def test_a_variable_that_names_another_repository_is_dropped(self):
        with mock.patch.dict(os.environ, {"GIT_DIR": SOME_FOLDER}):
            leave_out_personal_git_settings()

            self.assertNotIn("GIT_DIR", os.environ)

    def test_a_variable_that_is_not_gits_is_kept(self):
        with mock.patch.dict(os.environ, {"HOME": SOME_FOLDER}):
            leave_out_personal_git_settings()

            self.assertEqual(os.environ["HOME"], SOME_FOLDER)


if __name__ == "__main__":
    unittest.main()
