#!/usr/bin/env python3
"""Generate the integration's brand images.

Home Assistant (>= 2026.3) serves brand images from
``custom_components/<domain>/brand/``. The spec asks for a square icon at
256x256 plus a 512x512 ``@2x`` variant, PNG, with a transparent background and
no padding around the subject.

The mark is a three-segment donut: the three usage windows (5-hour, weekly,
monthly). It has to stay legible at 32 px in a device list, so it is drawn with
a fat ring and no inner detail.

Usage:  python scripts/generate_brand.py
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

RESAMPLE = Image.Resampling.LANCZOS

# Drawn oversized and downsampled: Pillow's arc drawing is aliased otherwise.
SUPERSAMPLE = 4
CANVAS = 256 * SUPERSAMPLE
CENTER = CANVAS / 2
OUTER_RADIUS = CANVAS * 0.485
RING_WIDTH = CANVAS * 0.155
GAP_DEGREES = 7.0

# Mid-tone colours so the same file reads on a light and a dark background.
SEGMENTS: tuple[tuple[float, str], ...] = (
    (0.36, "#0F9E8F"),  # 5-hour  — teal
    (0.34, "#2F6FED"),  # weekly  — blue
    (0.30, "#7C5CFF"),  # monthly — violet
)


def _polar(angle_deg: float, radius: float) -> tuple[float, float]:
    angle = math.radians(angle_deg)
    return CENTER + radius * math.cos(angle), CENTER + radius * math.sin(angle)


def render() -> Image.Image:
    """Draw the donut mark on a transparent canvas."""
    image = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    ring_radius = OUTER_RADIUS - RING_WIDTH / 2

    # Segments are laid out over the 360 deg minus the gaps between them.
    usable = 360.0 - GAP_DEGREES * len(SEGMENTS)
    start = -90.0 + GAP_DEGREES / 2

    for fraction, colour in SEGMENTS:
        sweep = usable * fraction
        end = start + sweep
        # A rounded cap sticks out by RING_WIDTH/2 along the arc. Shorten the
        # arc by exactly that much on both ends so the drawn segment spans
        # start..end and the gap between segments stays visually real.
        cap_degrees = math.degrees((RING_WIDTH / 2) / ring_radius)
        # Pillow strokes an arc INWARD from its bounding box, so the box is the
        # outer radius and ring_radius (the stroke centre) is where caps sit.
        box = (
            CENTER - OUTER_RADIUS,
            CENTER - OUTER_RADIUS,
            CENTER + OUTER_RADIUS,
            CENTER + OUTER_RADIUS,
        )
        # The arc runs half a cap past each end point so it tucks underneath
        # the cap circles; otherwise antialiasing leaves a hairline seam.
        draw.arc(
            box,
            start=start + cap_degrees / 2,
            end=end - cap_degrees / 2,
            fill=colour,
            width=int(RING_WIDTH),
        )
        for angle in (start + cap_degrees, end - cap_degrees):
            x, y = _polar(angle, ring_radius)
            r = RING_WIDTH / 2
            draw.ellipse((x - r, y - r, x + r, y + r), fill=colour)
        start = end + GAP_DEGREES

    return image


def main() -> None:
    """Write the PNGs next to the integration."""
    out = Path(__file__).resolve().parent.parent / "custom_components" / "opencode_go" / "brand"
    out.mkdir(parents=True, exist_ok=True)

    mark = render()
    for filename, size in (("icon.png", 256), ("icon@2x.png", 512)):
        resized = mark.resize((size, size), RESAMPLE)
        resized.save(out / filename, format="PNG", optimize=True)
        print(f"wrote {out / filename} ({size}x{size})")


if __name__ == "__main__":
    main()
