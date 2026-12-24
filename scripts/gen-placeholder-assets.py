#!/usr/bin/env python3
"""Generate deterministic neutral placeholder brand, portrait, and header assets.

Usage:
  python3 -I scripts/gen-placeholder-assets.py [--out-root DIR]

Produces the 25 neutral geometric placeholder files for the public repository
(the 4 chamfered frame SVGs are generated separately by scripts/gen-frame-art.py,
for 29 public placeholders in total):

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
  12 post and journal featured.{webp,jpg} neutral same-dimension header placeholders

Requires Pillow (PIL). Writes no EXIF, XMP, IPTC, or text metadata.
"""

import argparse
import hashlib
import json
import math
import pathlib
import re
import sys

from PIL import Image, ImageDraw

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
)
HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
) -> Image.Image:
    """Draw a clean dark-theme geometric hexagonal emblem on transparent RGBA."""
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
) -> Image.Image:
    """Draw a clean neutral geometric person-silhouette portrait placeholder."""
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
    emblem: Image.Image,
    ground: tuple[int, int, int],
    surface: tuple[int, int, int],
    amber: tuple[int, int, int],
) -> Image.Image:
    """Draw a 1200x630 dark-ground OG placeholder card with no text."""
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
    emblem: Image.Image,
    ground: tuple[int, int, int],
    surface: tuple[int, int, int],
    amber: tuple[int, int, int],
    gray: tuple[int, int, int],
) -> Image.Image:
    """Draw a neutral WxH dark-ground post or journal header placeholder with no text."""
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


def save_post_header(card: Image.Image, out: pathlib.Path, fmt: str) -> None:
    """Save a post header placeholder as WEBP or JPEG with no metadata."""
    out.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "WEBP":
        card.save(out, "WEBP", quality=82, method=6)
    elif fmt == "JPEG":
        card.save(out, "JPEG", quality=84, optimize=True)
    else:
        sys.exit(f"unsupported post header format: {fmt!r}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--out-root",
        type=pathlib.Path,
        default=pathlib.Path(__file__).resolve().parent.parent,
    )
    args = ap.parse_args()

    root = args.out_root.resolve()
    tokens_path = root / "brand/tokens.json"
    if not tokens_path.is_file():
        sys.exit(f"missing tokens file: {tokens_path}")

    tokens = json.loads(tokens_path.read_text(encoding="utf-8"))
    flat = {k: v for g in tokens["groups"] for k, v in g["tokens"].items()}
    bg_hex = validate_hex_color("bg", flat.get("bg"))
    surface_hex = validate_hex_color("surface", flat.get("surface"))
    accent_hex = validate_hex_color("accent", flat.get("accent"))
    gray_hex = validate_hex_color("gray", flat.get("gray"))
    ground = hex_rgb(bg_hex)
    surface = hex_rgb(surface_hex)
    amber = hex_rgb(accent_hex)
    gray = hex_rgb(gray_hex)

    brand_dir = root / "static/brand"
    brand_dir.mkdir(parents=True, exist_ok=True)
    post_dir = root / "content/posts/new-site-no-php"
    post_dir.mkdir(parents=True, exist_ok=True)

    outputs: list[pathlib.Path] = []

    # 1. Transparent RGBA geometric emblem + SVG glyph.
    emblem = draw_emblem_rgba(512, surface, amber, gray)
    p_color = brand_dir / "penguin-color.png"
    emblem.save(p_color, "PNG", optimize=True)
    outputs.append(p_color)

    p_glyph = brand_dir / "penguin-glyph.svg"
    p_glyph.write_text(make_glyph_svg(accent_hex), encoding="utf-8")
    outputs.append(p_glyph)

    # 2. Dark-ground mascot WebPs (128, 256, 512).
    mascot_base = Image.new("RGB", (512, 512), ground)
    mascot_base.paste(emblem, (0, 0), emblem)
    for size in MASCOT_SIZES:
        out = brand_dir / f"mascot-{size}.webp"
        img = (
            mascot_base
            if size == 512
            else mascot_base.resize((size, size), Image.Resampling.LANCZOS)
        )
        img.save(out, "WEBP", quality=82, method=6)
        outputs.append(out)

    # 3. Favicons (32, 192, 512) and Apple touch icon (180 on #0F0F0F).
    for size in FAVICON_SIZES:
        out = brand_dir / f"favicon-{size}.png"
        img = (
            emblem
            if size == 512
            else emblem.resize((size, size), Image.Resampling.LANCZOS)
        )
        img.save(out, "PNG", optimize=True)
        outputs.append(out)

    tile = Image.new("RGB", (180, 180), ground)
    inner = emblem.resize((148, 148), Image.Resampling.LANCZOS)
    tile.paste(inner, (16, 16), inner)
    p_apple = brand_dir / "apple-touch-icon-180.png"
    tile.save(p_apple, "PNG", optimize=True)
    outputs.append(p_apple)

    # 4. OG card (1200x630) and byte-identical post featured copy.
    card = draw_og_card_rgb(emblem, ground, surface, amber)
    p_og = brand_dir / "og-card.png"
    card.save(p_og, "PNG", optimize=True)
    outputs.append(p_og)

    p_featured = post_dir / "featured.png"
    p_featured.write_bytes(p_og.read_bytes())
    outputs.append(p_featured)

    # 5. Neutral portrait placeholders (320, 640).
    portrait_base = draw_portrait_rgb(640, ground, surface, amber, gray)
    for size in PORTRAIT_SIZES:
        out = brand_dir / f"portrait-{size}.webp"
        img = (
            portrait_base
            if size == 640
            else portrait_base.resize((size, size), Image.Resampling.LANCZOS)
        )
        img.save(out, "WEBP", quality=80, method=6)
        outputs.append(out)

    # 6. Neutral post and journal featured header placeholders (12 files).
    header_cache: dict[tuple[int, int], Image.Image] = {}
    for rel_path, width, height, fmt in POST_HEADER_SPECS:
        size_key = (width, height)
        if size_key not in header_cache:
            header_cache[size_key] = draw_post_header_rgb(
                width, height, emblem, ground, surface, amber, gray
            )
        out = root / rel_path
        save_post_header(header_cache[size_key], out, fmt)
        outputs.append(out)

    for out in outputs:
        rel = out.relative_to(root)
        print(f"{rel} | {sha256(out)} | {out.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
