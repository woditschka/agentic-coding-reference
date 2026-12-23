"""Keeps the developer's own git settings out of a test process."""

import os


def leave_out_personal_git_settings() -> None:
    """Make git read no configuration, ignore file or hook but a test's own, in this process and all it starts."""
    for name in [name for name in os.environ if name.startswith("GIT_")]:
        del os.environ[name]
    os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
    os.environ["GIT_CONFIG_SYSTEM"] = os.devnull
    # Git reads the default ignore and attributes files here, whatever its configuration says.
    os.environ["XDG_CONFIG_HOME"] = os.devnull
