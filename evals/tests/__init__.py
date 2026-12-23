"""The evals' tests; a developer's own git settings decide none of their results."""

from tests._engine_support import load

load("git_settings").leave_out_personal_git_settings()
