#!/usr/bin/env python3
"""Generate deterministic neutral placeholder brand, portrait, and header assets.

Usage:
  python3 -I scripts/gen-placeholder-assets.py [--out-root DIR]

Produces the 26 neutral geometric placeholder files for the public repository
(the 4 chamfered frame SVGs are generated separately by scripts/gen-frame-art.py,
for 30 public placeholders in total):

  static/brand/penguin-color.png          512x512 RGBA transparent geometric emblem
  static/brand/penguin-glyph.svg          500x500 single-color #FBB03B SVG glyph
  static/brand/mascot-128.webp            128x128 WebP on #0F0F0F ground
  static/brand/mascot-256.webp            256x256 WebP on #0F0F0F ground
  static/brand/mascot-512.webp            512x512 WebP on #0F0F0F ground
  static/brand/favicon-32.png             32x32 RGBA transparent PNG
  static/brand/favicon-192.png            192x192 RGBA transparent PNG
  static/brand/favicon-512.png            512x512 RGBA transparent PNG
  static/brand/apple-touch-icon-180.png   180x180 RGB PNG on #0F0F0F ground
  static/brand/og-card.png                1200x630 RGB PNG on #0F0F0F ground
  content/posts/new-site-no-php/featured.png  byte-identical copy of og-card.png
  static/brand/portrait-320.webp          320x320 neutral silhouette WebP
  static/brand/portrait-640.webp          640x640 neutral silhouette WebP
  13 post and journal featured.{webp,jpg} neutral same-dimension header placeholders

Requires Pillow (PIL). Writes no EXIF, XMP, IPTC, or text metadata.
Refuses symlinks at --out-root, in any traversed directory component, or at any
output target, and writes all outputs atomically via confined exclusive temp files.
"""

from __future__ import annotations

import argparse
import errno
import hashlib
import io
import json
import math
import os
import pathlib
import re
import secrets
import stat
import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PIL import Image as PILImage

MASCOT_SIZES = (128, 256, 512)
PORTRAIT_SIZES = (320, 640)
FAVICON_SIZES = (32, 192, 512)
POST_HEADER_SPECS: tuple[tuple[str, int, int, str], ...] = (
    (
        "content/posts/the-stub-was-right-the-machine-was-not/featured.webp",
        1200,
        630,
        "WEBP",
    ),
    (
        "content/journal/the-modem-finally-survived-sleep/featured.webp",
        1200,
        630,
        "WEBP",
    ),
    (
        "content/posts/closing-the-lid-killed-my-cellular-modem/featured.webp",
        1200,
        630,
        "WEBP",
    ),
    ("content/posts/fafo-agent-observability/featured.webp", 720, 480, "WEBP"),
    (
        "content/posts/invalid-format-was-the-wrong-yubikey/featured.jpg",
        1400,
        788,
        "JPEG",
    ),
    (
        "content/posts/why-yubikeys-are-essential-in-the-age-of-ai/featured.webp",
        1200,
        633,
        "WEBP",
    ),
    (
        "content/journal/running-key-rotation-through-doppler/featured.webp",
        1536,
        1024,
        "WEBP",
    ),
    (
        "content/posts/why-i-rotate-keys-and-why-a-secrets-manager-makes-it-routine/featured.webp",
        1536,
        1024,
        "WEBP",
    ),
    (
        "content/posts/open-letter-to-congress-opposing-the-trace-act-and-safe-ai-act/featured.jpg",
        1400,
        735,
        "JPEG",
    ),
    ("content/posts/ai-and-security-a-crash-course/featured.webp", 1400, 735, "WEBP"),
    (
        "content/posts/ohio-data-center-regulations-hb-646-hb-176/featured.webp",
        1400,
        735,
        "WEBP",
    ),
    ("content/posts/my-ai-harness-is-the-shit/featured.webp", 1400, 735, "WEBP"),
    (
        "content/posts/diy-hardware-security-module-rp2350-and-yubikeys/featured.webp",
        1200,
        630,
        "WEBP",
    ),
)
HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
MAX_TOKENS_BYTES = 1024 * 1024
DIR_MODE = 0o755
FILE_MODE = 0o644
TMP_ATTEMPTS = 16


def _no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key!r}")
        out[key] = value
    return out


def _is_valid_relpath(rel: str) -> bool:
    if not rel or "\x00" in rel or "\\" in rel:
        return False
    if rel.startswith("/") or rel.endswith("/"):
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


def open_out_root(out_root: pathlib.Path) -> int:
    """Open --out-root step-by-step refusing symlinks in any component."""
    raw = os.fspath(out_root)
    if not raw or "\x00" in raw:
        sys.exit(f"invalid --out-root path: {out_root!r}")
    is_abs = raw.startswith("/")
    segments = [seg for seg in raw.split("/") if seg and seg != "."]
    try:
        cur_fd = os.open("/" if is_abs else ".", os.O_RDONLY | os.O_DIRECTORY)
    except OSError as exc:
        sys.exit(f"cannot open base directory for --out-root {out_root}: {exc}")

    traversed: list[str] = []
    try:
        for seg in segments:
            traversed.append(seg)
            prefix = ("/" if is_abs else "") + "/".join(traversed)
            try:
                next_fd = os.open(
                    seg,
                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                    dir_fd=cur_fd,
                )
            except OSError as exc:
                if exc.errno == errno.ENOENT:
                    sys.exit(f"missing --out-root directory: {out_root}")
                if exc.errno == errno.ELOOP or (
                    exc.errno == errno.ENOTDIR and _is_symlink_in_dir(cur_fd, seg)
                ):
                    sys.exit(f"refusing symlink in --out-root: {prefix}")
                if exc.errno == errno.ENOTDIR:
                    sys.exit(f"--out-root component is not a directory: {prefix}")
                sys.exit(f"cannot open --out-root {out_root}: {exc}")
            os.close(cur_fd)
            cur_fd = next_fd

        st = os.fstat(cur_fd)
        if not stat.S_ISDIR(st.st_mode):
            sys.exit(f"--out-root is not a directory: {out_root}")
    except BaseException:
        os.close(cur_fd)
        raise
    return cur_fd


def read_confined_text(
    root_fd: int, rel_path: str, max_bytes: int = MAX_TOKENS_BYTES
) -> str:
    """Read a regular UTF-8 file inside root_fd refusing any symlink component."""
    if not _is_valid_relpath(rel_path):
        sys.exit(f"invalid relative path: {rel_path!r}")
    parts = pathlib.PurePosixPath(rel_path).parts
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
                    sys.exit(f"missing required file: {rel_path}")
                if exc.errno == errno.ELOOP or (
                    exc.errno == errno.ENOTDIR and _is_symlink_in_dir(cur_fd, part)
                ):
                    sys.exit(f"refusing symlink directory component: {prefix}")
                sys.exit(f"cannot open directory {prefix}: {exc}")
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
                sys.exit(f"missing required file: {rel_path}")
            if exc.errno == errno.ELOOP:
                sys.exit(f"refusing symlink input file: {rel_path}")
            sys.exit(f"cannot open {rel_path}: {exc}")

        try:
            st = os.fstat(file_fd)
        except OSError as exc:
            os.close(file_fd)
            sys.exit(f"cannot stat {rel_path}: {exc}")
        if not stat.S_ISREG(st.st_mode):
            os.close(file_fd)
            sys.exit(f"refusing non-regular input file: {rel_path}")
        try:
            fh = os.fdopen(file_fd, "rb")
        except Exception:
            os.close(file_fd)
            raise

        with fh:
            raw = fh.read(max_bytes + 1)
        if len(raw) > max_bytes:
            sys.exit(f"input file exceeds size limit ({max_bytes} bytes): {rel_path}")
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            sys.exit(f"invalid UTF-8 in {rel_path}: {exc}")
    finally:
        if cur_fd != root_fd:
            os.close(cur_fd)


def preflight_output_paths(root_fd: int, rel_paths: list[str]) -> None:
    """Verify no existing output directory component or leaf target is a symlink."""
    for rel_path in rel_paths:
        if not _is_valid_relpath(rel_path):
            sys.exit(f"invalid output relative path: {rel_path!r}")
        parts = pathlib.PurePosixPath(rel_path).parts
        cur_fd = root_fd
        traversed: list[str] = []
        missing_parent = False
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
                        missing_parent = True
                        break
                    if exc.errno == errno.ELOOP or (
                        exc.errno == errno.ENOTDIR and _is_symlink_in_dir(cur_fd, part)
                    ):
                        sys.exit(f"refusing symlink directory component: {prefix}")
                    sys.exit(f"invalid output directory component {prefix}: {exc}")
                if cur_fd != root_fd:
                    os.close(cur_fd)
                cur_fd = next_fd

            if missing_parent:
                continue

            leaf = parts[-1]
            try:
                st = os.lstat(leaf, dir_fd=cur_fd)
            except FileNotFoundError:
                continue
            except OSError as exc:
                sys.exit(f"cannot inspect output target {rel_path}: {exc}")
            if stat.S_ISLNK(st.st_mode):
                sys.exit(f"refusing symlink output target: {rel_path}")
            if not stat.S_ISREG(st.st_mode):
                sys.exit(f"refusing non-regular output target: {rel_path}")
        finally:
            if cur_fd != root_fd:
                os.close(cur_fd)


def open_or_create_parent_dir(
    root_fd: int, parent_parts: tuple[str, ...]
) -> tuple[int, bool]:
    """Walk and create parent directories step-by-step under root_fd with O_NOFOLLOW."""
    if not parent_parts:
        return root_fd, False
    cur_fd = root_fd
    traversed: list[str] = []
    try:
        for part in parent_parts:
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
                    try:
                        os.mkdir(part, DIR_MODE, dir_fd=cur_fd)
                    except FileExistsError:
                        pass
                    except OSError as mkdir_exc:
                        sys.exit(f"cannot create directory {prefix}: {mkdir_exc}")
                    try:
                        next_fd = os.open(
                            part,
                            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                            dir_fd=cur_fd,
                        )
                    except OSError as reopen_exc:
                        if reopen_exc.errno == errno.ELOOP or (
                            reopen_exc.errno == errno.ENOTDIR
                            and _is_symlink_in_dir(cur_fd, part)
                        ):
                            sys.exit(f"refusing symlink directory component: {prefix}")
                        sys.exit(
                            f"cannot open directory component {prefix}: {reopen_exc}"
                        )
                elif exc.errno == errno.ELOOP or (
                    exc.errno == errno.ENOTDIR and _is_symlink_in_dir(cur_fd, part)
                ):
                    sys.exit(f"refusing symlink directory component: {prefix}")
                else:
                    sys.exit(f"cannot open directory component {prefix}: {exc}")

            if cur_fd != root_fd:
                os.close(cur_fd)
            cur_fd = next_fd
    except BaseException:
        if cur_fd != root_fd:
            os.close(cur_fd)
        raise
    return cur_fd, True


def write_confined_bytes(root_fd: int, rel_path: str, data: bytes) -> tuple[str, int]:
    """Atomically write data to rel_path under root_fd via an exclusive temp file."""
    if not _is_valid_relpath(rel_path):
        sys.exit(f"invalid output relative path: {rel_path!r}")
    parts = pathlib.PurePosixPath(rel_path).parts
    parent_fd, close_parent = open_or_create_parent_dir(root_fd, parts[:-1])
    leaf = parts[-1]
    try:
        try:
            st = os.lstat(leaf, dir_fd=parent_fd)
        except FileNotFoundError:
            st = None
        except OSError as exc:
            sys.exit(f"cannot inspect output target {rel_path}: {exc}")
        if st is not None:
            if stat.S_ISLNK(st.st_mode):
                sys.exit(f"refusing symlink output target: {rel_path}")
            if not stat.S_ISREG(st.st_mode):
                sys.exit(f"refusing non-regular output target: {rel_path}")

        tmp_name: str | None = None
        tmp_fd: int | None = None
        for _ in range(TMP_ATTEMPTS):
            candidate = f".{leaf}.{secrets.token_hex(8)}.tmp"
            try:
                tmp_fd = os.open(
                    candidate,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                    FILE_MODE,
                    dir_fd=parent_fd,
                )
                tmp_name = candidate
                break
            except FileExistsError:
                continue
            except OSError as exc:
                sys.exit(f"cannot create temporary file for {rel_path}: {exc}")

        if tmp_fd is None or tmp_name is None:
            sys.exit(f"could not allocate temporary file for {rel_path}")

        replaced = False
        try:
            try:
                fh = os.fdopen(tmp_fd, "wb")
            except Exception:
                os.close(tmp_fd)
                raise
            with fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp_name, leaf, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
            replaced = True
            try:
                os.fsync(parent_fd)
            except OSError as exc:
                sys.exit(f"failed to sync parent directory for {rel_path}: {exc}")
        finally:
            if not replaced:
                try:
                    os.unlink(tmp_name, dir_fd=parent_fd)
                except FileNotFoundError:
                    pass
    finally:
        if close_parent:
            os.close(parent_fd)

    return hashlib.sha256(data).hexdigest(), len(data)


def encode_image(img: PILImage.Image, fmt: str, **save_kwargs: object) -> bytes:
    buf = io.BytesIO()
    img.save(buf, fmt, **save_kwargs)
    return buf.getvalue()


def validate_hex_color(name: str, value: object) -> str:
    if not isinstance(value, str) or not HEX_COLOR_RE.fullmatch(value):
        sys.exit(f"invalid hex color for token {name!r}: {value!r}")
    return value


def hex_rgb(value: str) -> tuple[int, int, int]:
    validate_hex_color("color", value)
    return (int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16))


def regular_hex(cx: float, cy: float, radius: float) -> list[tuple[float, float]]:
    """Pointy-top regular hexagon centered at (cx, cy)."""
    pts: list[tuple[float, float]] = []
    for idx in range(6):
        angle = math.radians(60 * idx - 90)
        pts.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return pts


def diamond(cx: float, cy: float, rx: float, ry: float) -> list[tuple[float, float]]:
    return [(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)]


def chamfer_box(
    x0: float, y0: float, x1: float, y1: float, c: float
) -> list[tuple[float, float]]:
    return [
        (x0 + c, y0),
        (x1 - c, y0),
        (x1, y0 + c),
        (x1, y1 - c),
        (x1 - c, y1),
        (x0 + c, y1),
        (x0, y1 - c),
        (x0, y0 + c),
    ]


def draw_emblem_rgba(
    size: int,
    surface: tuple[int, int, int],
    amber: tuple[int, int, int],
    gray: tuple[int, int, int],
) -> PILImage.Image:
    """Draw a clean dark-theme geometric hexagonal emblem on transparent RGBA."""
    from PIL import Image, ImageDraw

    scale = 4
    s = size * scale
    cx = s / 2.0
    cy = s / 2.0
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer amber hex frame, dark surface interior, subtle inner border, geometric core.
    draw.polygon(regular_hex(cx, cy, s * 0.44), fill=(*amber, 255))
    draw.polygon(regular_hex(cx, cy, s * 0.385), fill=(*surface, 255))
    draw.polygon(regular_hex(cx, cy, s * 0.335), fill=(*gray, 96))
    draw.polygon(regular_hex(cx, cy, s * 0.315), fill=(*surface, 255))

    # Centered nested geometric diamond + core square (neutral placeholder mark).
    draw.polygon(diamond(cx, cy, s * 0.19, s * 0.19), fill=(*amber, 255))
    draw.polygon(diamond(cx, cy, s * 0.105, s * 0.105), fill=(*surface, 255))
    draw.polygon(diamond(cx, cy, s * 0.048, s * 0.048), fill=(*amber, 255))

    return img.resize((size, size), Image.Resampling.LANCZOS)


def make_glyph_svg(accent_hex: str) -> str:
    """Single-color 500x500 geometric SVG glyph (no script, style, text, or href)."""
    validate_hex_color("accent", accent_hex)
    cx, cy = 250.0, 250.0

    def poly_d(pts: list[tuple[float, float]]) -> str:
        return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"

    outer = poly_d(regular_hex(cx, cy, 220.0))
    inner = poly_d(regular_hex(cx, cy, 178.0))
    mid_d = poly_d(diamond(cx, cy, 100.0, 100.0))
    hole_d = poly_d(diamond(cx, cy, 56.0, 56.0))
    core_d = poly_d(diamond(cx, cy, 26.0, 26.0))
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="500" height="500" viewBox="0 0 500 500">'
        f'<path fill="{accent_hex}" fill-rule="evenodd" d="{outer} {inner}"/>'
        f'<path fill="{accent_hex}" fill-rule="evenodd" d="{mid_d} {hole_d}"/>'
        f'<path fill="{accent_hex}" d="{core_d}"/>'
        "</svg>\n"
    )


def draw_portrait_rgb(
    size: int,
    ground: tuple[int, int, int],
    surface: tuple[int, int, int],
    amber: tuple[int, int, int],
    gray: tuple[int, int, int],
) -> PILImage.Image:
    """Draw a clean neutral geometric person-silhouette portrait placeholder."""
    from PIL import Image, ImageDraw

    scale = 4
    s = size * scale
    cx = s / 2.0
    img = Image.new("RGB", (s, s), ground)
    draw = ImageDraw.Draw(img)

    # Outer chamfered plate.
    margin = s * 0.06
    chamfer = s * 0.09
    draw.polygon(
        chamfer_box(margin, margin, s - margin, s - margin, chamfer), fill=amber
    )
    pad = s * 0.075
    draw.polygon(
        chamfer_box(pad, pad, s - pad, s - pad, chamfer * 0.9),
        fill=surface,
    )

    # Subtle framing ring behind silhouette.
    ring_r = s * 0.34
    ring_cy = s * 0.50
    draw.ellipse(
        (cx - ring_r, ring_cy - ring_r, cx + ring_r, ring_cy + ring_r),
        outline=gray,
        width=max(2, int(s * 0.008)),
    )

    # Neutral geometric head (circle) and chamfered shoulders.
    head_r = s * 0.125
    head_cy = s * 0.365
    draw.ellipse(
        (cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r),
        fill=amber,
    )
    inner_head = head_r * 0.72
    draw.ellipse(
        (cx - inner_head, head_cy - inner_head, cx + inner_head, head_cy + inner_head),
        fill=surface,
    )
    dot_r = head_r * 0.32
    draw.ellipse(
        (cx - dot_r, head_cy - dot_r, cx + dot_r, head_cy + dot_r),
        fill=amber,
    )

    sh_top = s * 0.555
    sh_bot = s * 0.81
    sh_half = s * 0.25
    sh_chamfer = s * 0.075
    shoulders = [
        (cx - sh_half + sh_chamfer, sh_top),
        (cx + sh_half - sh_chamfer, sh_top),
        (cx + sh_half, sh_top + sh_chamfer),
        (cx + sh_half, sh_bot),
        (cx - sh_half, sh_bot),
        (cx - sh_half, sh_top + sh_chamfer),
    ]
    draw.polygon(shoulders, fill=amber)
    inset = s * 0.028
    shoulders_inner = [
        (cx - sh_half + sh_chamfer + inset * 0.6, sh_top + inset),
        (cx + sh_half - sh_chamfer - inset * 0.6, sh_top + inset),
        (cx + sh_half - inset, sh_top + sh_chamfer + inset * 0.5),
        (cx + sh_half - inset, sh_bot - inset),
        (cx - sh_half + inset, sh_bot - inset),
        (cx - sh_half + inset, sh_top + sh_chamfer + inset * 0.5),
    ]
    draw.polygon(shoulders_inner, fill=surface)

    return img.resize((size, size), Image.Resampling.LANCZOS)


def draw_og_card_rgb(
    emblem: PILImage.Image,
    ground: tuple[int, int, int],
    surface: tuple[int, int, int],
    amber: tuple[int, int, int],
) -> PILImage.Image:
    """Draw a 1200x630 dark-ground OG placeholder card with no text."""
    from PIL import Image, ImageDraw

    card = Image.new("RGB", (1200, 630), ground)
    draw = ImageDraw.Draw(card)

    # Outer geometric panel framing the centered placeholder emblem.
    draw.polygon(chamfer_box(60, 48, 1140, 582, 32), fill=surface)
    # Two vertical amber accent bars framing the emblem square.
    draw.rectangle((275, 0, 284, 629), fill=amber)
    draw.rectangle((915, 0, 924, 629), fill=amber)

    scaled = emblem.resize((460, 460), Image.Resampling.LANCZOS)
    card.paste(scaled, ((1200 - 460) // 2, (630 - 460) // 2), scaled)
    return card


def draw_post_header_rgb(
    width: int,
    height: int,
    emblem: PILImage.Image,
    ground: tuple[int, int, int],
    surface: tuple[int, int, int],
    amber: tuple[int, int, int],
    gray: tuple[int, int, int],
) -> PILImage.Image:
    """Draw a neutral WxH dark-ground post or journal header placeholder with no text."""
    from PIL import Image, ImageDraw

    card = Image.new("RGB", (width, height), ground)
    draw = ImageDraw.Draw(card)

    mx = round(width * 0.05)
    my = round(height * 0.075)
    chamfer = max(16, round(min(width, height) * 0.05))
    draw.polygon(chamfer_box(mx, my, width - mx, height - my, chamfer), fill=surface)

    emblem_size = round(min(height * 0.68, width * 0.45))
    rule_w = max(6, round(width * 0.008))
    rule_h = max(4, round(height * 0.008))
    gap = round(emblem_size * 0.62)
    cx = width // 2
    left_x = cx - gap - rule_w
    right_x = cx + gap

    # Vertical amber accent bars flanking the centered emblem.
    draw.rectangle((left_x, 0, left_x + rule_w - 1, height - 1), fill=amber)
    draw.rectangle((right_x, 0, right_x + rule_w - 1, height - 1), fill=amber)

    # Top and bottom amber accent rules along the chamfered panel.
    draw.rectangle(
        (mx + chamfer, my, width - mx - chamfer, my + rule_h - 1), fill=amber
    )
    draw.rectangle(
        (mx + chamfer, height - my - rule_h + 1, width - mx - chamfer, height - my),
        fill=amber,
    )

    if emblem_size <= emblem.width:
        scaled = emblem.resize((emblem_size, emblem_size), Image.Resampling.LANCZOS)
    else:
        scaled = draw_emblem_rgba(emblem_size, surface, amber, gray)
    card.paste(
        scaled, ((width - emblem_size) // 2, (height - emblem_size) // 2), scaled
    )
    return card


def encode_post_header(card: PILImage.Image, fmt: str) -> bytes:
    """Encode a post header placeholder as WEBP or JPEG with no metadata."""
    if fmt == "WEBP":
        return encode_image(card, "WEBP", quality=82, method=6)
    if fmt == "JPEG":
        return encode_image(card, "JPEG", quality=84, optimize=True)
    sys.exit(f"unsupported post header format: {fmt!r}")


def all_output_paths() -> list[str]:
    paths = [
        "static/brand/penguin-color.png",
        "static/brand/penguin-glyph.svg",
        *(f"static/brand/mascot-{size}.webp" for size in MASCOT_SIZES),
        *(f"static/brand/favicon-{size}.png" for size in FAVICON_SIZES),
        "static/brand/apple-touch-icon-180.png",
        "static/brand/og-card.png",
        "content/posts/new-site-no-php/featured.png",
        *(f"static/brand/portrait-{size}.webp" for size in PORTRAIT_SIZES),
        *(rel_path for rel_path, _, _, _ in POST_HEADER_SPECS),
    ]
    return paths


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--out-root",
        type=pathlib.Path,
        default=pathlib.Path(__file__).resolve().parent.parent,
    )
    args = ap.parse_args()

    root_fd = open_out_root(args.out_root)
    try:
        tokens_text = read_confined_text(root_fd, "brand/tokens.json")
        try:
            tokens = json.loads(tokens_text, object_pairs_hook=_no_duplicate_keys)
        except ValueError as exc:
            sys.exit(f"invalid brand/tokens.json: {exc}")
        if not isinstance(tokens, dict) or not isinstance(tokens.get("groups"), list):
            sys.exit("brand/tokens.json missing groups list")

        flat: dict[str, object] = {}
        for group in tokens["groups"]:
            if not isinstance(group, dict) or not isinstance(group.get("tokens"), dict):
                sys.exit("brand/tokens.json has malformed group entry")
            for k, v in group["tokens"].items():
                flat[k] = v

        bg_hex = validate_hex_color("bg", flat.get("bg"))
        surface_hex = validate_hex_color("surface", flat.get("surface"))
        accent_hex = validate_hex_color("accent", flat.get("accent"))
        gray_hex = validate_hex_color("gray", flat.get("gray"))
        ground = hex_rgb(bg_hex)
        surface = hex_rgb(surface_hex)
        amber = hex_rgb(accent_hex)
        gray = hex_rgb(gray_hex)

        preflight_output_paths(root_fd, all_output_paths())

        from PIL import Image

        results: list[tuple[str, str, int]] = []

        def emit(rel_path: str, data: bytes) -> None:
            digest, size = write_confined_bytes(root_fd, rel_path, data)
            results.append((rel_path, digest, size))

        # 1. Transparent RGBA geometric emblem + SVG glyph.
        emblem = draw_emblem_rgba(512, surface, amber, gray)
        emit(
            "static/brand/penguin-color.png",
            encode_image(emblem, "PNG", optimize=True),
        )
        emit(
            "static/brand/penguin-glyph.svg",
            make_glyph_svg(accent_hex).encode("utf-8"),
        )

        # 2. Dark-ground mascot WebPs (128, 256, 512).
        mascot_base = Image.new("RGB", (512, 512), ground)
        mascot_base.paste(emblem, (0, 0), emblem)
        for size in MASCOT_SIZES:
            img = (
                mascot_base
                if size == 512
                else mascot_base.resize((size, size), Image.Resampling.LANCZOS)
            )
            emit(
                f"static/brand/mascot-{size}.webp",
                encode_image(img, "WEBP", quality=82, method=6),
            )

        # 3. Favicons (32, 192, 512) and Apple touch icon (180 on #0F0F0F).
        for size in FAVICON_SIZES:
            img = (
                emblem
                if size == 512
                else emblem.resize((size, size), Image.Resampling.LANCZOS)
            )
            emit(
                f"static/brand/favicon-{size}.png",
                encode_image(img, "PNG", optimize=True),
            )

        tile = Image.new("RGB", (180, 180), ground)
        inner = emblem.resize((148, 148), Image.Resampling.LANCZOS)
        tile.paste(inner, (16, 16), inner)
        emit(
            "static/brand/apple-touch-icon-180.png",
            encode_image(tile, "PNG", optimize=True),
        )

        # 4. OG card (1200x630) and byte-identical post featured copy.
        card = draw_og_card_rgb(emblem, ground, surface, amber)
        og_bytes = encode_image(card, "PNG", optimize=True)
        emit("static/brand/og-card.png", og_bytes)
        emit("content/posts/new-site-no-php/featured.png", og_bytes)

        # 5. Neutral portrait placeholders (320, 640).
        portrait_base = draw_portrait_rgb(640, ground, surface, amber, gray)
        for size in PORTRAIT_SIZES:
            img = (
                portrait_base
                if size == 640
                else portrait_base.resize((size, size), Image.Resampling.LANCZOS)
            )
            emit(
                f"static/brand/portrait-{size}.webp",
                encode_image(img, "WEBP", quality=80, method=6),
            )

        # 6. Neutral post and journal featured header placeholders (12 files).
        header_cache: dict[tuple[int, int], PILImage.Image] = {}
        for rel_path, width, height, fmt in POST_HEADER_SPECS:
            size_key = (width, height)
            if size_key not in header_cache:
                header_cache[size_key] = draw_post_header_rgb(
                    width, height, emblem, ground, surface, amber, gray
                )
            emit(rel_path, encode_post_header(header_cache[size_key], fmt))

        for rel_path, digest, size in results:
            print(f"{rel_path} | {digest} | {size} bytes")
        return 0
    finally:
        os.close(root_fd)


if __name__ == "__main__":
    sys.exit(main())
