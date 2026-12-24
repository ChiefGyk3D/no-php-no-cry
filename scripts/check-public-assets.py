#!/usr/bin/env python3
"""Verify that the public repository ships only approved placeholder assets.

Usage: python3 -I scripts/check-public-assets.py [repo-root]

Reads brand/public-placeholders.json and verifies that every listed path:
  1. stays inside repo-root and exists as a regular file (not a symlink escape),
  2. has the exact expected public placeholder SHA-256 on disk, and
  3. is listed in brand/approved-assets.txt with the exact same SHA-256.

Fails loudly if a real private brand asset or modified binary is committed to
the public repository, or if either manifest drifts.
"""

import hashlib
import json
import os
import pathlib
import re
import sys

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def parse_approved(path: pathlib.Path) -> dict[str, str]:
    approved: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split(" | ", 2)
        if len(parts) >= 2:
            approved[parts[0]] = parts[1]
    return approved


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        print("usage: check-public-assets.py [repo-root]", file=sys.stderr)
        return 2

    root = (
        pathlib.Path(argv[0]).resolve()
        if argv
        else pathlib.Path(__file__).resolve().parent.parent
    )
    manifest_path = root / "brand" / "public-placeholders.json"
    approved_path = root / "brand" / "approved-assets.txt"

    if not manifest_path.is_file():
        print(f"public-placeholders manifest is missing: {manifest_path}")
        return 1
    if not approved_path.is_file():
        print(f"approved-assets manifest is missing: {approved_path}")
        return 1

    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"could not read brand/public-placeholders.json: {exc}")
        return 1

    placeholders = data.get("placeholders") if isinstance(data, dict) else None
    if not isinstance(placeholders, dict) or not placeholders:
        print("brand/public-placeholders.json has no placeholders mapping")
        return 1

    approved = parse_approved(approved_path)
    findings: list[str] = []
    root_real = os.path.realpath(root)

    for rel, want in sorted(placeholders.items()):
        if (
            not isinstance(rel, str)
            or not rel
            or rel.startswith("/")
            or ".." in pathlib.PurePosixPath(rel).parts
        ):
            findings.append(
                f"invalid placeholder path in brand/public-placeholders.json: {rel!r}"
            )
            continue
        if not isinstance(want, str) or not HEX64_RE.fullmatch(want):
            findings.append(
                f"{rel}: expected sha256 in brand/public-placeholders.json is not 64 hex chars"
            )
            continue

        target = root / rel
        if target.is_symlink():
            findings.append(f"{rel}: symlink is not allowed for a placeholder asset")
            continue
        if not target.is_file():
            findings.append(f"{rel}: placeholder file is missing")
            continue
        target_real = os.path.realpath(target)
        if not target_real.startswith(root_real + os.sep):
            findings.append(f"{rel}: resolved path escapes repository root")
            continue

        actual = sha256_file(target)
        if actual != want:
            findings.append(
                f"{rel}: sha256 mismatch against public placeholder (expected {want}, file {actual}; "
                "do not commit private brand assets to the public repository)"
            )

        manifest_sha = approved.get(rel)
        if manifest_sha is None:
            findings.append(f"{rel}: missing from brand/approved-assets.txt")
        elif manifest_sha != want:
            findings.append(
                f"{rel}: sha256 mismatch between brand/public-placeholders.json ({want}) "
                f"and brand/approved-assets.txt ({manifest_sha})"
            )

    if findings:
        for line in findings:
            print(line)
        return 1

    print(f"public placeholder assets ok ({len(placeholders)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
