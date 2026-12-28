#!/usr/bin/env python3
"""Run one agent-dev verb: read the policy file and the tool's profile, write one document to stdout.

The launcher calls this for everything that reads or decides.
"""

import argparse
import contextlib
import errno
import json
import os
import shlex
import stat
import sys
import tempfile
import uuid
from collections.abc import Iterable, Iterator
from pathlib import Path

from agent_dev_config import (
    MODES,
    Config,
    ConfigError,
    ProxyPolicy,
    covers,
    emit_squid_conf,
    load,
    open_weight_policy,
    project_shadow_key,
    require_allow_list,
    shell_settings,
    squid_hosts,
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
CLOSE_THEN_CORRECT = (
    "Close every other session of this project and try again. If it fails"
    " again, correct the owner or the mode there."
)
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
        _remove_directory(path.name, parent)
    finally:
        os.close(parent)


def _remove_directory(name: str, parent: int) -> None:
    """Remove a directory by its name in an open one, with everything in it."""
    top = _open_directory(name, parent)
    try:
        pending = _empty_directory(top, top)
        while pending:
            inner = pending.pop()
            directory = _open_directory(inner, top)
            try:
                pending += _empty_directory(directory, top)
            finally:
                os.close(directory)
            os.rmdir(inner, dir_fd=top)
    finally:
        os.close(top)
    os.rmdir(name, dir_fd=parent)


def _is_directory(name: str, parent: int) -> bool | None:
    """Tell whether an entry of an open directory is a directory itself; None when it is absent."""
    try:
        entry = os.stat(name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return None
    return stat.S_ISDIR(entry.st_mode)


def _directory_or_nothing(name: str, parent: int) -> bool:
    """Tell whether an entry of an open directory is a directory, removing one of any other kind."""
    kind = _is_directory(name, parent)
    if kind is False:
        os.unlink(name, dir_fd=parent)
    return bool(kind)


def _make_directory(name: str, parent: int) -> int:
    """Open a directory by its name in an open one, putting it in place of whatever else has the name."""
    if not _directory_or_nothing(name, parent):
        os.mkdir(name, 0o700, dir_fd=parent)
    return _open_directory(name, parent)


def _make_file(name: str, parent: int) -> None:
    """Leave a regular file at a name in an open directory: the one there, or an empty one."""
    kind = _is_directory(name, parent)
    if kind:
        _remove_directory(name, parent)
    elif kind is False:
        entry = os.stat(name, dir_fd=parent, follow_symlinks=False)
        if stat.S_ISREG(entry.st_mode):
            return
        os.unlink(name, dir_fd=parent)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    os.close(os.open(name, flags, 0o600, dir_fd=parent))


def make_mount_points(shadow: Path, entries: Iterable[str]) -> None:
    """Give a shadow the entries the shared paths are mounted on, each written `dir|<path>` or `file|<path>`."""
    # A session of the same project may be running and owns the shadow, so
    # each part of a path is made in the open directory of the part before it.
    top = os.open(shadow, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for entry in entries:
            kind, _, relative = entry.partition("|")
            *parents, name = relative.split("/")
            directory = os.dup(top)
            try:
                for part in parents:
                    inner = _make_directory(part, directory)
                    os.close(directory)
                    directory = inner
                if kind == "dir":
                    os.close(_make_directory(name, directory))
                else:
                    _make_file(name, directory)
            finally:
                os.close(directory)
    finally:
        os.close(top)


def place_overlay(shadow: Path, name: str, overlay: Path) -> None:
    """Keep an overlay's directory beside the shadow, taking over the one an earlier version kept inside."""
    # The engine looks the source of a mount up by its path. Inside the shadow
    # a running session could put a link there first.
    overlay.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    beside = os.open(overlay.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        if _directory_or_nothing(overlay.name, beside):
            return
        # The entry is judged after the move, where no session can change it
        # any more, and has the overlay's name only once it passed. A launch
        # that ended in between left it here for this one.
        taken = f".taken-{overlay.name}"
        if not _directory_or_nothing(taken, beside):
            _take_directory(shadow, name, taken, beside)
        if _directory_or_nothing(taken, beside):
            os.rename(taken, overlay.name, src_dir_fd=beside, dst_dir_fd=beside)
        else:
            os.close(_make_directory(overlay.name, beside))
    finally:
        os.close(beside)


def _take_directory(shadow: Path, name: str, taken: str, beside: int) -> None:
    """Move a directory out of a shadow to a name in an open directory, when there is one."""
    inside = os.open(shadow, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if _is_directory(name, inside):
            # A directory moves only where its owner may write to it.
            os.close(_open_directory(name, inside))
            os.rename(name, taken, src_dir_fd=inside, dst_dir_fd=beside)
    finally:
        os.close(inside)


@contextlib.contextmanager
def _named(path: Path | str, advice: str) -> Iterator[None]:
    """Name the directory a step failed in: a step on an open one knows no path."""
    try:
        yield
    except OSError as exc:
        entry = f" at {exc.filename!r}" if exc.filename else ""
        raise ConfigError(f"{path}: {exc.strerror or exc}{entry}. {advice}") from exc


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
    # The link is back after either phase. A second session of the project
    # that closes later would read a missing link as a sign-out of its own
    # and remove a login made since.
    if not linked:
        # After a session the events are what the launcher reports: a folder
        # that takes no link must not hide a sign-out that already happened.
        try:
            link.symlink_to(shared)
        except OSError:
            if phase == "start":
                raise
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
    allowlist.add_argument("--ow", dest="open_weight", action="store_true")
    points = verbs.add_parser(
        "mount-points", help="make the shadow's entries for the shared paths on stdin"
    )
    points.add_argument("shadow")
    overlay = verbs.add_parser(
        "place-overlay", help="keep an overlay's directory out of the session's shadow"
    )
    overlay.add_argument("shadow")
    overlay.add_argument("name")
    overlay.add_argument("overlay")
    remove = verbs.add_parser("remove-tree", help="remove a directory a session wrote")
    remove.add_argument("path")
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


def _reaches_vendor(allow: tuple[str, ...], profile: Profile) -> bool:
    """Say whether the list admits the host the tool cannot work without."""
    host = profile.mandatory_host
    return not host or any(covers(entry, host) for entry in allow)


def _vendor_warning(profile: Profile, config_path: str) -> str:
    host = profile.mandatory_host
    return (
        f"{host} is not on the allow-list, so {profile.binary} will not reach its "
        f"API. Add it to allow under [egress] in {config_path}, or start with "
        f"--allow {host}."
    )


def _warn(profile: Profile, message: str) -> None:
    print(f"{profile.command}: {message}", file=sys.stderr)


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
        # The launcher asks for the list under allow-list egress alone, and
        # its `access` verb ends before the proxy rules are rendered.
        allow = config.allow + extra
        require_allow_list(allow, profile.mandatory_host)
        if not args.open_weight and not _reaches_vendor(allow, profile):
            _warn(profile, _vendor_warning(profile, args.config))
        return "".join(f"{domain}\n" for domain in squid_hosts(allow))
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
        elif args.verb == "mount-points":
            with _named(Path(args.shadow), CLOSE_THEN_CORRECT):
                make_mount_points(Path(args.shadow), sys.stdin.read().splitlines())
        elif args.verb == "place-overlay":
            places = f"{args.overlay} or {Path(args.shadow) / args.name}"
            with _named(places, CLOSE_THEN_CORRECT):
                place_overlay(Path(args.shadow), args.name, Path(args.overlay))
        elif args.verb == "remove-tree":
            path = Path(args.path)
            by_hand = f"A session left it. Close every session of the tool, then remove it by hand: rm -rf {shlex.quote(str(path))}"
            with _named(path, by_hand), contextlib.suppress(FileNotFoundError):
                _remove_tree(path)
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
