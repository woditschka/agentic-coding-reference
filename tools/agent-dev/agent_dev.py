#!/usr/bin/env python3
"""Run one agent-dev verb: read the policy file and the tool's profile, write one document to stdout.

The launcher calls this for everything that reads or decides.
"""

import argparse
import errno
import json
import os
import shlex
import stat
import sys
import tempfile
import uuid
from pathlib import Path

from agent_dev_config import (
    MODES,
    Config,
    ConfigError,
    ProxyPolicy,
    emit_squid_conf,
    load,
    open_weight_policy,
    project_shadow_key,
    shell_settings,
    validate_domain,
)
from agent_dev_profiles import (
    Profile,
    name_rank,
    profile_for,
    project_key_rule,
    shell_profile,
)

# A login file is a few kilobytes of JSON. The bound keeps a file a session
# wrote from being read whole into the launcher.
LOGIN_MAX_BYTES = 1024 * 1024
LOGIN_PHASES = ("start", "exit")


def _read_login(path: Path) -> bytes | None:
    """Read a login file a session may have written; None unless it is a plain JSON object."""
    # The session owns both directories this is read from. A link is never
    # followed, a second name for the file is refused, and nothing read here
    # is ever printed.
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        status = os.fstat(descriptor)
        if not stat.S_ISREG(status.st_mode) or status.st_nlink != 1:
            return None
        content = b""
        # One read may return less than the file holds, and the bound is on
        # what is read: a size taken first could be outgrown.
        while len(content) <= LOGIN_MAX_BYTES:
            chunk = os.read(descriptor, LOGIN_MAX_BYTES + 1 - len(content))
            if not chunk:
                break
            content += chunk
    finally:
        os.close(descriptor)
    if len(content) > LOGIN_MAX_BYTES:
        return None
    try:
        document = json.loads(content)
    except (ValueError, RecursionError):
        return None
    return content if isinstance(document, dict) else None


def _open_directory(name: str, parent: int) -> int:
    """Open a directory by its name in an open one, following no link, and give the owner its bits."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    try:
        directory = os.open(name, flags, dir_fd=parent)
    except PermissionError:
        try:
            os.chmod(name, 0o700, dir_fd=parent, follow_symlinks=False)
        except (NotImplementedError, ValueError) as exc:
            # A system that cannot change a mode without following a link.
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES)) from exc
        directory = os.open(name, flags, dir_fd=parent)
    os.fchmod(directory, 0o700)
    return directory


def _empty_directory(directory: int, top: int) -> list[str]:
    """Remove the files of an open directory and move its directories up into the top one.

    Returns the names the directories have there.
    """
    moved = []
    for name in os.listdir(directory):
        entry = os.stat(name, dir_fd=directory, follow_symlinks=False)
        if not stat.S_ISDIR(entry.st_mode):
            os.unlink(name, dir_fd=directory)
        elif directory == top:
            moved.append(name)
        else:
            # A directory moves only where its owner may write to it.
            os.close(_open_directory(name, directory))
            place = f".removed-{uuid.uuid4().hex}"
            os.rename(name, place, src_dir_fd=directory, dst_dir_fd=top)
            moved.append(place)
    return moved


def _remove_tree(path: Path) -> None:
    """Remove a directory a session built, whatever it left inside, touching nothing outside it."""
    # A session still running can swap any entry for a link between two steps.
    # Each step therefore names one entry of an open directory, and no path is
    # looked up again. Moving every level up leaves no nesting too deep to name
    # and keeps the number of open directories the same at any depth.
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        top = _open_directory(path.name, parent)
        try:
            pending = _empty_directory(top, top)
            while pending:
                name = pending.pop()
                directory = _open_directory(name, top)
                try:
                    pending += _empty_directory(directory, top)
                finally:
                    os.close(directory)
                os.rmdir(name, dir_fd=top)
        finally:
            os.close(top)
        os.rmdir(path.name, dir_fd=parent)
    finally:
        os.close(parent)


def _remove(path: Path) -> None:
    """Remove whatever sits at one path, following no link."""
    try:
        if path.is_symlink() or not path.is_dir():
            path.unlink(missing_ok=True)
        else:
            _remove_tree(path)
    except OSError as exc:
        raise ConfigError(
            f"{path} is in the way of the login file and could not be removed "
            f"({exc.strerror or exc}). Close every other session of the tool, then remove it by hand: rm -rf {shlex.quote(str(path))}"
        ) from exc


def _store_login(content: bytes, shared: Path) -> None:
    """Write the shared login owner-only, by a rename beside it."""
    descriptor, name = tempfile.mkstemp(prefix=".login-", dir=shared.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            # mkstemp creates the file with mode 0600.
            handle.write(content)
        Path(name).replace(shared)
    except OSError:
        Path(name).unlink(missing_ok=True)
        raise


def _newer(one: Path, other: Path) -> bool:
    """Tell whether one file was written after another, following no link."""
    return one.lstat().st_mtime_ns > other.lstat().st_mtime_ns


def _exists(path: Path) -> bool:
    """Tell whether anything sits at the path, a dangling link included."""
    # A folder the session locked must raise: read as an empty one, it would
    # pass for a sign-out and end the login of every project.
    try:
        path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    return True


def link_login(shared: Path, link: Path, phase: str) -> list[str]:
    """Keep one login for every project: reconcile a shadow's login path with the shared file.

    Returns the events the launcher reports, one word each.
    """
    events = []
    if _exists(shared) and _read_login(shared) is None:
        _remove(shared)
        events.append("shared-refused")
    linked = link.is_symlink() and link.readlink() == shared
    if _exists(link) and not linked:
        # A file of the shadow's own: a login from before the shared one, or
        # one a session wrote after it signed out.
        content = _read_login(link)
        if content is None:
            events.append("project-refused")
        elif not _exists(shared):
            _store_login(content, shared)
            events.append("adopted" if phase == "start" else "returned")
        elif phase == "exit" or _newer(link, shared):
            # At the start this is a login whose session ended with its
            # launcher killed, before the exit phase could take it over.
            _store_login(content, shared)
            events.append("returned" if phase == "exit" else "project-newer")
        else:
            events.append("project-replaced")
        _remove(link)
    elif phase == "exit" and not linked and _exists(shared):
        # The tool's sign-out removes the link and leaves its target.
        _remove(shared)
        events.append("signed-out")
    if phase == "start" and not linked:
        link.symlink_to(shared)
    return events


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tool", required=True)
    verbs = parser.add_subparsers(dest="verb", required=True)
    verbs.add_parser("profile", help="the tool's profile as KEY=VALUE lines")
    key = verbs.add_parser("project-key", help="the shadow key of one project path")
    key.add_argument("path")
    tool_key = verbs.add_parser(
        "tool-project-key", help="the tool's own directory name for one project"
    )
    tool_key.add_argument("path")
    rename = verbs.add_parser("rename-onto", help="move one file onto another path")
    rename.add_argument("source")
    rename.add_argument("target")
    settings = verbs.add_parser("settings", help="KEY=VALUE lines for the launcher")
    settings.add_argument("config")
    conf = verbs.add_parser("squid-conf", help="the proxy policy for one launch")
    conf.add_argument("config")
    # Once per subnet of the session's network: one per address family.
    conf.add_argument("--subnet", action="append", required=True)
    conf.add_argument("--mode", choices=MODES)
    conf.add_argument("--allow", action="append", default=[])
    conf.add_argument("--ide-gateway")
    conf.add_argument("--ide-port", type=int)
    # --ow opens the reverse port to the [open-weight] peer; --host-gateway is what
    # a peer of "host" resolves to (the engine's name for the host machine).
    conf.add_argument("--ow", dest="open_weight", action="store_true")
    conf.add_argument("--host-gateway")
    conf.add_argument("--label")
    allowlist = verbs.add_parser(
        "allowlist", help="the effective allow-list, one per line"
    )
    allowlist.add_argument("config")
    allowlist.add_argument("--allow", action="append", default=[])
    login = verbs.add_parser(
        "login-link", help="keep one login file for every project's shadow"
    )
    login.add_argument("--phase", choices=LOGIN_PHASES, required=True)
    login.add_argument("shared")
    login.add_argument("link")
    session = verbs.add_parser(
        "session-settings", help="the settings document the session receives"
    )
    session.add_argument("config")
    session.add_argument("--ow", dest="open_weight", action="store_true")
    return parser.parse_args(argv)


def _render(args: argparse.Namespace, profile: Profile, config: Config) -> str:
    """Render the document one verb asks for."""
    if args.verb == "settings":
        return shell_settings(config, name_rank)
    if args.verb == "session-settings":
        return profile.session_settings(config, open_weight=args.open_weight)
    # Per-run --allow entries apply to this launch only; the file is never
    # rewritten.
    extra = tuple(validate_domain(entry, "--allow") for entry in args.allow)
    if args.verb == "allowlist":
        return "".join(f"{domain}\n" for domain in config.allow + extra)
    return emit_squid_conf(
        ProxyPolicy(
            subnets=tuple(args.subnet),
            mode=args.mode or config.mode,
            allow=config.allow + extra,
            tool=profile.command,
            label=args.label or profile.command,
            mandatory_host=profile.mandatory_host,
            ide_gateway=args.ide_gateway,
            ide_port=args.ide_port,
            open_weight=(
                open_weight_policy(
                    config, args.host_gateway, profile.inference_path_regex
                )
                if args.open_weight
                else None
            ),
        )
    )


def _load_policy(path: str, profile: Profile) -> Config:
    """Read the policy file as one tool reads it, refusing a table the tool has no setting for."""
    config = load(
        Path(path),
        str(Path.home()),
        reads_telemetry=bool(profile.telemetry_off) or profile.telemetry_in_settings,
    )
    if config.open_weight is not None and not profile.inference_path_regex:
        # A table that does nothing would read as policy: refuse it by name.
        raise ConfigError(
            f"{path} has an [open-weight] table, which this tool has no "
            "setting for. Remove it."
        )
    return config


def _tool_project_key(profile: Profile, path: str) -> str:
    rule = project_key_rule(profile)
    if rule is None:
        raise ConfigError(f"{profile.command} keeps no directory per project")
    return rule(path)


def main(argv: list[str] | None = None) -> int:
    """Run one verb and write its document to stdout."""
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    prefix = "agent-dev"
    try:
        profile = profile_for(args.tool)
        prefix = profile.command
        if args.verb == "profile":
            sys.stdout.write(shell_profile(profile))
        elif args.verb == "project-key":
            sys.stdout.write(project_shadow_key(args.path) + "\n")
        elif args.verb == "tool-project-key":
            sys.stdout.write(_tool_project_key(profile, args.path) + "\n")
        elif args.verb == "rename-onto":
            # rename(2): replaces a link at the target itself and fails on a
            # directory, where `mv` would follow a link to one and move the
            # file inside it.
            Path(args.source).replace(args.target)
        elif args.verb == "login-link":
            events = link_login(Path(args.shared), Path(args.link), args.phase)
            sys.stdout.write("".join(f"{event}\n" for event in events))
        else:
            config = _load_policy(args.config, profile)
            sys.stdout.write(_render(args, profile, config))
    except (ConfigError, ValueError, OSError) as exc:
        print(f"{prefix}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
