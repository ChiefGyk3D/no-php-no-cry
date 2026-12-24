#!/usr/bin/env python3
"""Verify that the public repository ships only approved placeholder assets.

Usage: python3 -I scripts/check-public-assets.py [repo-root]

Reads brand/public-placeholders.json and verifies that:
  1. neither brand/public-placeholders.json nor brand/approved-assets.txt
     traverses or is a symlink (and both are regular files),
  2. brand/approved-assets.txt has no malformed lines or duplicate paths,
  3. every listed placeholder path stays inside repo-root with no symlink in
     any path component, exists as a regular file, matches its expected public
     placeholder SHA-256 on disk, and matches brand/approved-assets.txt,
  4. every required placeholder path in REQUIRED_PLACEHOLDER_PATHS is present
     in brand/public-placeholders.json,
  5. content/posts/new-site-no-php/featured.png matches
     static/brand/og-card.png (same SHA-256 hash), and
  6. every file under static/brand/ (excluding static/brand/icons/ and
     static/brand/share/) is listed in brand/public-placeholders.json.

Fails loudly if a real private brand asset, unlisted brand file, symlink, or
modified binary is committed to the public repository, or if either manifest
drifts.
"""

import hashlib
import json
import os
import pathlib
import re
import stat
import sys

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
EXCLUDED_BRAND_SUBDIRS = frozenset({"icons", "share"})
POST_FEATURED_PATH = "content/posts/new-site-no-php/featured.png"
OG_CARD_PATH = "static/brand/og-card.png"
REQUIRED_PLACEHOLDER_PATHS = frozenset(
    {
        "content/journal/running-key-rotation-through-doppler/featured.webp",
        "content/journal/the-modem-finally-survived-sleep/featured.webp",
        "content/posts/ai-and-security-a-crash-course/featured.webp",
        "content/posts/closing-the-lid-killed-my-cellular-modem/featured.webp",
        "content/posts/fafo-agent-observability/featured.webp",
        "content/posts/invalid-format-was-the-wrong-yubikey/featured.jpg",
        "content/posts/my-ai-harness-is-the-shit/featured.webp",
        POST_FEATURED_PATH,
        "content/posts/ohio-data-center-regulations-hb-646-hb-176/featured.webp",
        "content/posts/open-letter-to-congress-opposing-the-trace-act-and-safe-ai-act/featured.jpg",
        "content/posts/the-stub-was-right-the-machine-was-not/featured.webp",
        "content/posts/why-i-rotate-keys-and-why-a-secrets-manager-makes-it-routine/featured.webp",
        "content/posts/why-yubikeys-are-essential-in-the-age-of-ai/featured.webp",
        "static/brand/apple-touch-icon-180.png",
        "static/brand/favicon-192.png",
        "static/brand/favicon-32.png",
        "static/brand/favicon-512.png",
        "static/brand/frame-faithful-button-amber.svg",
        "static/brand/frame-faithful-button.svg",
        "static/brand/frame-faithful-tile-hover.svg",
        "static/brand/frame-faithful-tile.svg",
        "static/brand/mascot-128.webp",
        "static/brand/mascot-256.webp",
        "static/brand/mascot-512.webp",
        OG_CARD_PATH,
        "static/brand/penguin-color.png",
        "static/brand/penguin-glyph.svg",
        "static/brand/portrait-320.webp",
        "static/brand/portrait-640.webp",
    }
)


def _no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key!r}")
        out[key] = value
    return out


def find_symlink_component(
    root: pathlib.Path, rel: pathlib.PurePosixPath
) -> str | None:
    cur = root
    for part in rel.parts:
        cur = cur / part
        if cur.is_symlink():
            return cur.relative_to(root).as_posix()
    return None


def is_regular_no_symlink(path: pathlib.Path) -> bool:
    try:
        st = path.lstat()
    except OSError:
        return False
    return stat.S_ISREG(st.st_mode)


def is_valid_relpath(rel: object) -> bool:
    if not isinstance(rel, str) or not rel:
        return False
    if "\\" in rel or rel.startswith("/") or rel.endswith("/"):
        return False
    parts = pathlib.PurePosixPath(rel).parts
    if not parts or any(p in ("", ".", "..") for p in parts):
        return False
    return "/".join(parts) == rel


def parse_approved(path: pathlib.Path) -> tuple[dict[str, str], list[str]]:
    approved: dict[str, str] = {}
    errors: list[str] = []
    for lineno, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line or line.startswith("#"):
            continue
        parts = line.split(" | ")
        if len(parts) != 4:
            errors.append(
                f"brand/approved-assets.txt:{lineno}: malformed line "
                "(expected 4 ' | '-separated fields)"
            )
            continue
        rel, digest, source, verification = parts
        if (
            not is_valid_relpath(rel)
            or not HEX64_RE.fullmatch(digest)
            or not source.strip()
            or not verification.strip()
        ):
            errors.append(
                f"brand/approved-assets.txt:{lineno}: malformed entry "
                "(invalid path, sha256, or empty field)"
            )
            continue
        if rel in approved:
            errors.append(f"brand/approved-assets.txt:{lineno}: duplicate path {rel!r}")
            continue
        approved[rel] = digest
    return approved, errors


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_manifest_file(
    root: pathlib.Path, rel_str: str, label: str
) -> tuple[pathlib.Path | None, str | None]:
    rel = pathlib.PurePosixPath(rel_str)
    sym = find_symlink_component(root, rel)
    if sym is not None:
        return None, f"{label} traverses or is a symlink: {sym}"
    path = root / rel
    if not path.exists():
        return None, f"{label} is missing: {path}"
    if not is_regular_no_symlink(path):
        return None, f"{label} is not a regular file: {path}"
    return path, None


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        print("usage: check-public-assets.py [repo-root]", file=sys.stderr)
        return 2

    root = (
        pathlib.Path(argv[0]).resolve()
        if argv
        else pathlib.Path(__file__).resolve().parent.parent
    )

    manifest_path, manifest_err = check_manifest_file(
        root, "brand/public-placeholders.json", "public-placeholders manifest"
    )
    if manifest_err is not None or manifest_path is None:
        print(manifest_err)
        return 1

    approved_path, approved_err = check_manifest_file(
        root, "brand/approved-assets.txt", "approved-assets manifest"
    )
    if approved_err is not None or approved_path is None:
        print(approved_err)
        return 1

    try:
        data = json.loads(
            manifest_path.read_text(encoding="utf-8"),
            object_pairs_hook=_no_duplicate_keys,
        )
    except (OSError, ValueError) as exc:
        print(f"could not read brand/public-placeholders.json: {exc}")
        return 1

    placeholders = data.get("placeholders") if isinstance(data, dict) else None
    if not isinstance(placeholders, dict) or not placeholders:
        print("brand/public-placeholders.json has no placeholders mapping")
        return 1

    try:
        approved, approved_errors = parse_approved(approved_path)
    except (OSError, ValueError) as exc:
        print(f"could not read brand/approved-assets.txt: {exc}")
        return 1
    findings: list[str] = list(approved_errors)
    root_real = os.path.realpath(root)
    actual_hashes: dict[str, str] = {}

    for req in sorted(REQUIRED_PLACEHOLDER_PATHS):
        if req not in placeholders:
            findings.append(
                f"{req}: required placeholder path is missing from "
                "brand/public-placeholders.json"
            )

    for rel, want in sorted(placeholders.items()):
        if not is_valid_relpath(rel):
            findings.append(
                f"invalid placeholder path in brand/public-placeholders.json: {rel!r}"
            )
            continue
        if not isinstance(want, str) or not HEX64_RE.fullmatch(want):
            findings.append(
                f"{rel}: expected sha256 in brand/public-placeholders.json is not 64 hex chars"
            )
            continue

        rel_posix = pathlib.PurePosixPath(rel)
        sym = find_symlink_component(root, rel_posix)
        if sym is not None:
            findings.append(
                f"{rel}: symlink is not allowed in placeholder path ({sym})"
            )
            continue

        target = root / rel_posix
        if not target.exists():
            findings.append(f"{rel}: placeholder file is missing")
            continue
        if not is_regular_no_symlink(target):
            findings.append(f"{rel}: placeholder path is not a regular file")
            continue
        target_real = os.path.realpath(target)
        if not target_real.startswith(root_real + os.sep):
            findings.append(f"{rel}: resolved path escapes repository root")
            continue

        actual = sha256_file(target)
        actual_hashes[rel] = actual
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

    featured_want = placeholders.get(POST_FEATURED_PATH)
    og_want = placeholders.get(OG_CARD_PATH)
    if (
        isinstance(featured_want, str)
        and isinstance(og_want, str)
        and HEX64_RE.fullmatch(featured_want)
        and HEX64_RE.fullmatch(og_want)
        and featured_want != og_want
    ):
        findings.append(
            f"{POST_FEATURED_PATH}: manifest sha256 ({featured_want}) "
            f"does not match {OG_CARD_PATH} ({og_want})"
        )

    featured_actual = actual_hashes.get(POST_FEATURED_PATH)
    og_actual = actual_hashes.get(OG_CARD_PATH)
    if (
        featured_actual is not None
        and og_actual is not None
        and featured_actual != og_actual
    ):
        findings.append(
            f"{POST_FEATURED_PATH}: file sha256 ({featured_actual}) "
            f"does not match {OG_CARD_PATH} ({og_actual})"
        )

    brand_rel = pathlib.PurePosixPath("static/brand")
    brand_sym = find_symlink_component(root, brand_rel)
    brand_dir = root / brand_rel
    if brand_sym is not None:
        findings.append(f"static/brand: symlink is not allowed ({brand_sym})")
    elif not brand_dir.is_dir():
        findings.append("static/brand: directory is missing")
    else:
        for dirpath_str, dirnames, filenames in os.walk(
            brand_dir, topdown=True, followlinks=False
        ):
            dirpath = pathlib.Path(dirpath_str)
            dirnames.sort()
            filenames.sort()

            kept_dirs: list[str] = []
            for dname in dirnames:
                dpath = dirpath / dname
                drel = dpath.relative_to(root).as_posix()
                if dpath.is_symlink():
                    findings.append(
                        f"{drel}: symlink directory is not allowed under static/brand/"
                    )
                    continue
                if dirpath == brand_dir and dname in EXCLUDED_BRAND_SUBDIRS:
                    continue
                kept_dirs.append(dname)
            dirnames[:] = kept_dirs

            for fname in filenames:
                fpath = dirpath / fname
                frel = fpath.relative_to(root).as_posix()
                if frel not in placeholders:
                    findings.append(
                        f"{frel}: unlisted file under static/brand/ is not in "
                        "brand/public-placeholders.json"
                    )

    if findings:
        for line in findings:
            print(line)
        return 1

    print(f"public placeholder assets ok ({len(placeholders)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
