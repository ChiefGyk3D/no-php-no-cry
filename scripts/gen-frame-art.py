#!/usr/bin/env python3
"""Placeholder frame art generator (docs/borders.md). Writes generic chamfered SVGs under static/brand/.

The public repository ships clean, symmetric chamfered-rectangle placeholder frames so anyone can
clone and build the site without private brand artwork. Production overlays private frame art from
a separate repository. Static art, no glow. The "-amber" button variant draws its inner accent
lines in ink so they stay visible on a solid amber fill.
Usage: scripts/gen-frame-art.py [--check] [outdir]
"""

import os
import sys

AMBER = "#FBB03B"
INK = "#2D200B"
BORDER_STROKE = "#8A8A8A"
FRAME_GRAD = (
    '<linearGradient id="m" x1="0" x2="1" y1="0" y2="0">'
    '<stop offset="0" stop-color="#141414"/>'
    '<stop offset=".5" stop-color="#3A3A3A"/>'
    '<stop offset="1" stop-color="#1A1A1A"/>'
    "</linearGradient>"
)


def fmt(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def chamfer_points(
    x0: float, y0: float, x1: float, y1: float, c: float
) -> list[tuple[float, float]]:
    """Eight-vertex symmetric chamfered rectangle, clockwise."""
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


def poly_path(pts: list[tuple[float, float]]) -> str:
    return "M" + " L".join(f"{fmt(x)} {fmt(y)}" for x, y in pts) + "Z"


def corner_bracket(w: float, h: float, c: float, t: float, mx: int, my: int) -> str:
    """Simple symmetric chamfered corner bracket, mirrored into any quadrant."""
    arm = min(w * 0.18, h * 0.44)
    pts = [
        (c, 0.0),
        (arm, 0.0),
        (arm, t),
        (c + t * 0.45, t),
        (t, c + t * 0.45),
        (t, min(h * 0.45, arm * 0.9)),
        (0.0, min(h * 0.45, arm * 0.9)),
        (0.0, c),
    ]
    mapped = [(w - x if mx else x, h - y if my else y) for x, y in pts]
    return f'<path d="{poly_path(mapped)}" fill="url(#m)" stroke="{BORDER_STROKE}" stroke-opacity=".75" stroke-width=".9" stroke-linejoin="round"/>'


def svg(w: int, h: int, rule: str = AMBER, fill: tuple[str, str] | None = None) -> str:
    """Generate a generic symmetric chamfered placeholder frame SVG."""
    chamfer = round(min(w, h) * 0.22, 2)
    inset_x = round(max(2.5, w * 0.025), 2)
    inset_y = round(max(2.5, h * 0.055), 2)
    t = round(max(3.0, min(w, h) * 0.085), 2)
    rule_h = round(max(1.5, h * 0.03), 2)
    rule_x = round(w * 0.24, 2)
    rule_w = round(w - 2 * rule_x, 2)
    top_y = round(inset_y + 1.2, 2)
    bot_y = round(h - inset_y - 1.2 - rule_h, 2)

    parts = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" preserveAspectRatio="none">'
            f"<defs>{FRAME_GRAD}</defs>"
        )
    ]

    if fill:
        color, op = fill
        fill_pts = chamfer_points(
            inset_x,
            inset_y,
            w - inset_x,
            h - inset_y,
            max(3.0, chamfer - 1.0),
        )
        parts.append(
            f'<path d="{poly_path(fill_pts)}" fill="{color}" fill-opacity="{op}"/>'
        )

    # Clean outer chamfered hairline border.
    outer_pts = chamfer_points(0.75, 0.75, w - 0.75, h - 0.75, chamfer)
    parts.append(
        f'<path d="{poly_path(outer_pts)}" fill="none" stroke="{BORDER_STROKE}" stroke-opacity=".75" stroke-width="1.2" stroke-linejoin="round"/>'
    )

    # Top and bottom centered accent rules.
    parts.append(
        f'<rect x="{fmt(rule_x)}" y="{fmt(top_y)}" width="{fmt(rule_w)}" height="{fmt(rule_h)}" rx="{fmt(rule_h / 2)}" fill="{rule}"/>'
    )
    parts.append(
        f'<rect x="{fmt(rule_x)}" y="{fmt(bot_y)}" width="{fmt(rule_w)}" height="{fmt(rule_h)}" rx="{fmt(rule_h / 2)}" fill="{rule}"/>'
    )

    # Four symmetric corner brackets.
    for mx in (0, 1):
        for my in (0, 1):
            parts.append(corner_bracket(float(w), float(h), chamfer, t, mx, my))

    parts.append("</svg>")
    return "".join(parts)


# The Home hero (L3) tint is clipped by a CSS polygon in assets/css/borders.css (.bx.l3::after): the
# inner outline of the four brackets, the vertices of the inline art in layouts/_partials/frame.html
# (top-left corner, from the top edge down to the left edge), mirrored to the other three corners.
# scripts/test-borders.sh compares the stylesheet with hero_clip() below (issue 285).
HERO_CLIP = [
    (147, 50.5),
    (133, 51.5),
    (97, 52.5),
    (82, 69.5),
    (62, 70.5),
    (54, 71.5),
    (54, 97.5),
    (41, 110.5),
    (39, 114),
    (39, 150),
]


def hero_clip():
    """The polygon as (x, y) pairs of (fraction of the box, multiple of --s): x = a + b*s*px form.
    Each vertex is ((mirror_x, px), (mirror_y, py)); mirrored values are measured from the far edge."""
    out = []
    for mx, my, rev in ((0, 0, 1), (1, 0, 0), (1, 1, 1), (0, 1, 0)):
        c = [((mx, x), (my, y)) for x, y in HERO_CLIP]
        out += c[::-1] if rev else c
    return out


FILLS = {"button": (AMBER, "0.16"), "tile": (AMBER, "0.16")}
TILE_HOVER = (AMBER, "0.26")
SIZES = [("button", 140, 44), ("tile", 330, 79)]


def files():
    for name, w, h in SIZES:
        yield f"frame-faithful-{name}.svg", svg(w, h, rule=AMBER, fill=FILLS[name])
        if name == "tile":
            yield (
                f"frame-faithful-{name}-hover.svg",
                svg(w, h, rule=AMBER, fill=TILE_HOVER),
            )
        else:
            yield (
                f"frame-faithful-{name}-amber.svg",
                svg(w, h, rule=INK, fill=(AMBER, "1")),
            )


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--check"]
    out = (
        args[0]
        if args
        else os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "..", "static", "brand"
        )
    )
    bad = 0
    for fn, data in files():
        p = os.path.join(out, fn)
        if "--check" in sys.argv:
            if not os.path.exists(p):
                print("stale:", fn)
                bad = 1
            else:
                with open(p, encoding="utf-8") as fh:
                    if fh.read() != data:
                        print("stale:", fn)
                        bad = 1
        else:
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(data)
    sys.exit(bad)
