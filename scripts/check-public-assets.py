#!/usr/bin/env python3
"""Verify that the public repository ships only approved placeholder assets.

Usage: python3 -I scripts/check-public-assets.py [repo-root]

Enforces EXPECTED_PLACEHOLDER_SHA256 (the authoritative pinned SHA-256 baseline
for all 30 public placeholders) and verifies that:
  1. neither brand/public-placeholders.json nor brand/approved-assets.txt
     traverses or is a symlink (both are opened with O_NOFOLLOW as regular files),
  2. brand/approved-assets.txt has no malformed lines or duplicate paths,
  3. brand/public-placeholders.json contains the exact 30 pinned paths in
     EXPECTED_PLACEHOLDER_SHA256 with matching SHA-256 digests (no missing
     entries, no unpinned entries, and no altered digests),
  4. every placeholder path stays inside repo-root with no symlink in any path
     component, exists as a regular file opened via confined no-follow
     descriptors, matches its pinned SHA-256 on disk, and matches
     brand/approved-assets.txt,
  5. content/posts/new-site-no-php/featured.png matches
     static/brand/og-card.png (same SHA-256 hash), and
  6. every file under static/brand/ (excluding static/brand/icons/ and
     static/brand/share/) is listed in brand/public-placeholders.json.

Fails loudly if a real private brand asset, coordinated manifest edit, unlisted
brand file, symlink, or modified binary is committed to the public repository,
or if either manifest drifts.
"""

import errno
import hashlib
import json
import os
import pathlib
import re
import stat
import sys
from collections.abc import Mapping
from types import MappingProxyType

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_MANIFEST_BYTES = 4 * 1024 * 1024
EXCLUDED_BRAND_SUBDIRS = frozenset({"icons", "share"})
POST_FEATURED_PATH = "content/posts/new-site-no-php/featured.png"
OG_CARD_PATH = "static/brand/og-card.png"

# Authoritative pinned SHA-256 digests for all 30 public placeholders.
# Updating any placeholder intentionally requires a code-reviewed change here
# alongside brand/public-placeholders.json and brand/approved-assets.txt.
EXPECTED_PLACEHOLDER_SHA256: Mapping[str, str] = MappingProxyType(
    {
        "content/journal/running-key-rotation-through-doppler/featured.webp": (
            "274edca44180367add037ff6f6f7b5cddfb451d586a5431e06a980ecb951a66c"
        ),
        "content/journal/the-modem-finally-survived-sleep/featured.webp": (
            "f26848001a1c9378dc0cf162c57a6153ef0acd62d64d769d42153988d52c99a3"
        ),
        "content/posts/ai-and-security-a-crash-course/featured.webp": (
            "7931bc1b959ad575d1629bc299c951a1f6eeab82290dc345fe7ef664d11dde56"
        ),
        "content/posts/closing-the-lid-killed-my-cellular-modem/featured.webp": (
            "f26848001a1c9378dc0cf162c57a6153ef0acd62d64d769d42153988d52c99a3"
        ),
        "content/posts/diy-hardware-security-module-rp2350-and-yubikeys/featured.webp": (
            "f26848001a1c9378dc0cf162c57a6153ef0acd62d64d769d42153988d52c99a3"
        ),
        "content/posts/fafo-agent-observability/featured.webp": (
            "bae09b73405e767fe98f01dd537a1d84979e0f97a6a59f6087cf6324a8d362a5"
        ),
        "content/posts/invalid-format-was-the-wrong-yubikey/featured.jpg": (
            "0d2333f891f73b2dbf0a1cb86dcec2b44c640f31a3f678baca7f7859c9775ac4"
        ),
        "content/posts/my-ai-harness-is-the-shit/featured.webp": (
            "7931bc1b959ad575d1629bc299c951a1f6eeab82290dc345fe7ef664d11dde56"
        ),
        POST_FEATURED_PATH: (
            "79acc44d3e88a33f191ec2183e443eeb7968ccbbd654fbd40d3824f4c38c31a6"
        ),
        "content/posts/ohio-data-center-regulations-hb-646-hb-176/featured.webp": (
            "7931bc1b959ad575d1629bc299c951a1f6eeab82290dc345fe7ef664d11dde56"
        ),
        "content/posts/open-letter-to-congress-opposing-the-trace-act-and-safe-ai-act/featured.jpg": (
            "cfc001f5f757919fd17fc65f83f353bcbd3329591f907e278546b14a153c5a58"
        ),
        "content/posts/the-stub-was-right-the-machine-was-not/featured.webp": (
            "f26848001a1c9378dc0cf162c57a6153ef0acd62d64d769d42153988d52c99a3"
        ),
        "content/posts/why-i-rotate-keys-and-why-a-secrets-manager-makes-it-routine/featured.webp": (
            "274edca44180367add037ff6f6f7b5cddfb451d586a5431e06a980ecb951a66c"
        ),
        "content/posts/why-yubikeys-are-essential-in-the-age-of-ai/featured.webp": (
            "665bf2e935826b9aac2675814bcdb23f47610ff1b5dfd90d759c7b7d5a925a70"
        ),
        "static/brand/apple-touch-icon-180.png": (
            "203e498c7c29955f6be37525990c2c25a99968325b7d8b26b07544054f6c41b9"
        ),
        "static/brand/favicon-192.png": (
            "7a0081ad0c44cadcc6875672b50285a4856c6c96853030a124d930c21d3f634b"
        ),
        "static/brand/favicon-32.png": (
            "2c88dbd6af64b38a3b6e2f779cdc09a8b700ce9a806fdda499e08222ce4065f6"
        ),
        "static/brand/favicon-512.png": (
            "c300bad36b24b01cab5000c76a9abff95ea05ec57e56022b4225a53177f452f2"
        ),
        "static/brand/frame-faithful-button-amber.svg": (
            "e688b9de717018ff52bf803cd4264af63cd413d48aa630b6857ae19bd14cbd71"
        ),
        "static/brand/frame-faithful-button.svg": (
            "064b5f0d1744a6c2852c3c80af9e5186b22f8e361ce5c162eee2c2eccc466906"
        ),
        "static/brand/frame-faithful-tile-hover.svg": (
            "17c8d82e85ff8c9546f1ecdb91ba2447b379ff4b1afad36dbce16c6e4d2a5eed"
        ),
        "static/brand/frame-faithful-tile.svg": (
            "279d4597ecc81d63c6282d8886215bb4a48ff97a657c13530cecccf4852ec9a5"
        ),
        "static/brand/mascot-128.webp": (
            "424073910bf900577fd96f49e4a43bf96dcc689ff020c3f86695c6afb12a121b"
        ),
        "static/brand/mascot-256.webp": (
            "44c5597bc0bf23b9ad3e1eaadc8303c71f6d04c7b371582db6f9a1e50bedeeb5"
        ),
        "static/brand/mascot-512.webp": (
            "b68a2b3e03f483af59aa56d3345afe1bb1ee0d3636214b27e595e149bb75c60e"
        ),
        OG_CARD_PATH: (
            "79acc44d3e88a33f191ec2183e443eeb7968ccbbd654fbd40d3824f4c38c31a6"
        ),
        "static/brand/penguin-color.png": (
            "c300bad36b24b01cab5000c76a9abff95ea05ec57e56022b4225a53177f452f2"
        ),
        "static/brand/penguin-glyph.svg": (
            "d9a9c89b3a77234db26f417d78b35198d4b67bff216f215c4c931cb47d294355"
        ),
        "static/brand/portrait-320.webp": (
            "c4bcbb08b6e19923cfa4c5be71301406b006c50431dac20e740ad2a08bbda8ee"
        ),
        "static/brand/portrait-640.webp": (
            "e54589958b4555fc9e027300162273093921d2e05bed09b518709fedb9779a07"
        ),
    }
)
REQUIRED_PLACEHOLDER_PATHS = frozenset(EXPECTED_PLACEHOLDER_SHA256)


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


def is_valid_relpath(rel: object) -> bool:
    if not isinstance(rel, str) or not rel or "\x00" in rel:
        return False
    if "\\" in rel or rel.startswith("/") or rel.endswith("/"):
        return False
    parts = pathlib.PurePosixPath(rel).parts
    if not parts or any(p in ("", ".", "..") for p in parts):
        return False
    return "/".join(parts) == rel


def _is_symlink_in_dir(dir_fd: int, name: str) -> bool:
    try:
        st = os.lstat(name, dir_fd=dir_fd)
    except OSError:
        return False
    return stat.S_ISLNK(st.st_mode)


def open_confined_regular(
    root_fd: int, rel: pathlib.PurePosixPath
) -> tuple[int | None, str | None, str | None]:
    """Open rel under root_fd step-by-step with O_NOFOLLOW and verify S_ISREG."""
    parts = rel.parts
    cur_fd = root_fd
    traversed: list[str] = []
    try:
        for part in parts[:-1]:
            traversed.append(part)
            prefix = "/".join(traversed)
            try:
                next_fd = os.open(
                    part,
                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                    dir_fd=cur_fd,
                )
            except OSError as exc:
                if exc.errno == errno.ENOENT:
                    return None, "missing", prefix
                if exc.errno == errno.ELOOP or (
                    exc.errno == errno.ENOTDIR and _is_symlink_in_dir(cur_fd, part)
                ):
                    return None, "symlink", prefix
                if exc.errno == errno.ENOTDIR:
                    return None, "nonreg", prefix
                return None, "oserror", f"{prefix}: {exc}"
            if cur_fd != root_fd:
                os.close(cur_fd)
            cur_fd = next_fd

        leaf = parts[-1]
        try:
            file_fd = os.open(
                leaf,
                os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                dir_fd=cur_fd,
            )
        except OSError as exc:
            if exc.errno == errno.ENOENT:
                return None, "missing", rel.as_posix()
            if exc.errno == errno.ELOOP:
                return None, "symlink", rel.as_posix()
            return None, "oserror", f"{rel.as_posix()}: {exc}"

        try:
            st = os.fstat(file_fd)
        except OSError as exc:
            os.close(file_fd)
            return None, "oserror", f"{rel.as_posix()}: {exc}"

        if not stat.S_ISREG(st.st_mode):
            os.close(file_fd)
            return None, "nonreg", rel.as_posix()

        return file_fd, None, None
    finally:
        if cur_fd != root_fd:
            os.close(cur_fd)


def read_text_fd(fd: int, max_bytes: int = MAX_MANIFEST_BYTES) -> str:
    try:
        fh = os.fdopen(fd, "rb")
    except Exception:
        os.close(fd)
        raise
    with fh:
        raw = fh.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError(f"file exceeds maximum size ({max_bytes} bytes)")
    return raw.decode("utf-8")


def sha256_fd(fd: int) -> str:
    h = hashlib.sha256()
    try:
        fh = os.fdopen(fd, "rb")
    except Exception:
        os.close(fd)
        raise
    with fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_approved_text(text: str) -> tuple[dict[str, str], list[str]]:
    approved: dict[str, str] = {}
    errors: list[str] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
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


def open_manifest_fd(
    root_fd: int, rel_str: str, label: str
) -> tuple[int | None, str | None]:
    rel = pathlib.PurePosixPath(rel_str)
    fd, err_kind, detail = open_confined_regular(root_fd, rel)
    if err_kind is None and fd is not None:
        return fd, None
    if err_kind == "symlink":
        return None, f"{label} traverses or is a symlink: {detail}"
    if err_kind == "missing":
        return None, f"{label} is missing: {detail}"
    if err_kind == "nonreg":
        return None, f"{label} is not a regular file: {detail}"
    return None, f"could not open {label}: {detail}"


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        print("usage: check-public-assets.py [repo-root]", file=sys.stderr)
        return 2

    root = (
        pathlib.Path(argv[0]).resolve()
        if argv
        else pathlib.Path(__file__).resolve().parent.parent
    )

    try:
        root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    except OSError as exc:
        print(f"could not open repository root {root}: {exc}")
        return 1

    try:
        return _check_repo(root, root_fd)
    finally:
        os.close(root_fd)


def _check_repo(root: pathlib.Path, root_fd: int) -> int:
    manifest_fd, manifest_err = open_manifest_fd(
        root_fd, "brand/public-placeholders.json", "public-placeholders manifest"
    )
    if manifest_err is not None or manifest_fd is None:
        print(manifest_err)
        return 1

    try:
        manifest_text = read_text_fd(manifest_fd)
        data = json.loads(manifest_text, object_pairs_hook=_no_duplicate_keys)
    except (OSError, ValueError) as exc:
        print(f"could not read brand/public-placeholders.json: {exc}")
        return 1

    approved_fd, approved_err = open_manifest_fd(
        root_fd, "brand/approved-assets.txt", "approved-assets manifest"
    )
    if approved_err is not None or approved_fd is None:
        print(approved_err)
        return 1

    try:
        approved_text = read_text_fd(approved_fd)
        approved, approved_errors = parse_approved_text(approved_text)
    except (OSError, ValueError) as exc:
        print(f"could not read brand/approved-assets.txt: {exc}")
        return 1

    placeholders = data.get("placeholders") if isinstance(data, dict) else None
    if not isinstance(placeholders, dict) or not placeholders:
        print("brand/public-placeholders.json has no placeholders mapping")
        return 1

    findings: list[str] = list(approved_errors)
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

        pinned = EXPECTED_PLACEHOLDER_SHA256.get(rel)
        if pinned is None:
            findings.append(
                f"{rel}: unpinned placeholder path in brand/public-placeholders.json "
                "is not in EXPECTED_PLACEHOLDER_SHA256"
            )
            continue

        if want != pinned:
            findings.append(
                f"{rel}: brand/public-placeholders.json sha256 ({want}) does not match "
                f"pinned placeholder digest ({pinned})"
            )

        rel_posix = pathlib.PurePosixPath(rel)
        target_fd, err_kind, detail = open_confined_regular(root_fd, rel_posix)
        if err_kind == "symlink":
            findings.append(
                f"{rel}: symlink is not allowed in placeholder path ({detail})"
            )
            continue
        if err_kind == "missing":
            findings.append(f"{rel}: placeholder file is missing")
            continue
        if err_kind == "nonreg":
            findings.append(f"{rel}: placeholder path is not a regular file")
            continue
        if err_kind is not None or target_fd is None:
            findings.append(f"{rel}: could not open placeholder file ({detail})")
            continue

        try:
            actual = sha256_fd(target_fd)
        except OSError as exc:
            findings.append(f"{rel}: could not read placeholder file ({exc})")
            continue

        actual_hashes[rel] = actual
        if actual != pinned:
            findings.append(
                f"{rel}: sha256 mismatch against pinned public placeholder "
                f"(expected {pinned}, file {actual}; "
                "do not commit private brand assets to the public repository)"
            )

        manifest_sha = approved.get(rel)
        if manifest_sha is None:
            findings.append(f"{rel}: missing from brand/approved-assets.txt")
        elif manifest_sha != pinned:
            findings.append(
                f"{rel}: sha256 mismatch between pinned placeholder ({pinned}) "
                f"and brand/approved-assets.txt ({manifest_sha})"
            )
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
