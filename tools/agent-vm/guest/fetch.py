#!/usr/bin/env python3
"""Download one file over HTTPS, checked against the checksum its publisher lists beside it."""

import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlsplit

TIMEOUT_S = 60
CHUNK = 1 << 20
MAX_LIST_BYTES = 8 << 20
MAX_FILE_BYTES = 1 << 30
GO_LIST = "https://go.dev/dl/?mode=json"
HEX_DIGITS = 64
USAGE = "usage: fetch.py file URL TARGET | listed SUMS-URL NAME-PART TARGET | go ARCH TARGET"


class FetchError(Exception):
    """A download that failed or did not match, phrased for a person."""


class HttpsOnly(urllib.request.HTTPRedirectHandler):
    """Follow a redirect to another HTTPS address and to nothing else."""

    def redirect_request(self, *args: object) -> urllib.request.Request | None:
        """Refuse a redirect that leaves HTTPS."""
        _check_scheme(str(args[-1]))
        return super().redirect_request(*args)  # type: ignore[arg-type]


def _check_scheme(url: str) -> None:
    if urlsplit(url).scheme != "https":
        raise FetchError(f"{url} is not an HTTPS address.")


def _download(url: str, target: Path, limit: int) -> str:
    """Write a file and return its SHA-256."""
    _check_scheme(url)
    opener = urllib.request.build_opener(HttpsOnly)
    digest, size = hashlib.sha256(), 0
    with opener.open(url, timeout=TIMEOUT_S) as reply, target.open("wb") as out:
        while chunk := reply.read(CHUNK):
            size += len(chunk)
            if size > limit:
                raise FetchError(f"{url} is larger than {limit} bytes.")
            digest.update(chunk)
            out.write(chunk)
    return digest.hexdigest()


def _read(url: str, target: Path) -> str:
    _download(url, target, MAX_LIST_BYTES)
    return target.read_text("utf-8")


def file_digest(path: Path) -> str:
    """Return the SHA-256 of a file."""
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def verified(
    url: str, target: Path, expected: str, limit: int = MAX_FILE_BYTES
) -> None:
    """Download a file under a working name and keep it only when it matches."""
    part = target.with_name(f"{target.name}.part")
    try:
        if _download(url, part, limit) != expected:
            raise FetchError(f"{url} does not match its published checksum.")
        part.replace(target)
    finally:
        part.unlink(missing_ok=True)


def listed_entry(sums: str, part: str) -> tuple[str, str]:
    """Find the one file of a checksum list whose name ends in the wanted part."""
    entries = [line.split() for line in sums.splitlines()]
    found = [
        (name.lstrip("*"), digest)
        for digest, name in (entry for entry in entries if len(entry) == len(("", "")))
        if name.lstrip("*").endswith(part) and len(digest) == HEX_DIGITS
    ]
    if len(found) != 1:
        raise FetchError(
            f"the checksum list names {len(found)} files ending in {part}."
        )
    return found[0]


def go_entry(listing: str, arch: str) -> tuple[str, str]:
    """Find the newest stable Go archive for Linux."""
    release = next(entry for entry in json.loads(listing) if entry["stable"])
    return next(
        (str(file["filename"]), str(file["sha256"]))
        for file in release["files"]
        if (file["os"], file["arch"], file["kind"]) == ("linux", arch, "archive")
    )


def main(argv: list[str]) -> int:
    """Run one download and report a failure as one line."""
    try:
        match argv:
            case ["file", url, target]:
                _download(url, Path(target), MAX_LIST_BYTES)
            case ["listed", sums_url, part, target]:
                name, digest = listed_entry(_read(sums_url, Path(target)), part)
                verified(urljoin(sums_url, name), Path(target), digest)
            case ["go", arch, target]:
                name, digest = go_entry(_read(GO_LIST, Path(target)), arch)
                verified(f"https://go.dev/dl/{name}", Path(target), digest)
            case _:
                print(USAGE, file=sys.stderr)
                return os.EX_USAGE
    except (FetchError, OSError, ValueError, KeyError, StopIteration) as exc:
        print(f"fetch.py: {exc or 'the list names no such file'}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
