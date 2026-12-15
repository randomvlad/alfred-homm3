#!/usr/bin/env python3
"""Compose the panel's background image from the wiki's leather and border assets.

Run after changing the window size in ui.json:
    uv run --with pillow python3 scripts/build_background.py

AlfredUI backgrounds only take colours, so ui.json stacks this pre-composed
image under the panel. The leather is tiled across the window and the border
is 9-sliced around it: corners kept whole, plain middle segments repeated.
The border's outer lines are curved to match macOS's rounded window corners.
Output is @2x for Retina displays.
"""
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "scripts" / "assets"
UI_DIR = ROOT / "workflow" / "homm3.alfredui"
OUTPUT = UI_DIR / "resources" / "background.png"

SCALE = 2  # Retina
CORNER = 48  # border corner slice in px; covers the gold corner ornaments
EDGE = 17  # border thickness in px
FRAME = 9  # outer px of the border made of flat-coloured lines, rounded at the corners
WINDOW_RADIUS = 12  # macOS window corner radius in pt; measured from a screenshot
SUPERSAMPLE = 4  # samples per axis per px when antialiasing the rounded lines


def window_size():
    window = json.loads((UI_DIR / "ui.json").read_text())["window"]
    return window["size"]["width"], window["size"]["height"]


def tile(canvas, img, box):
    """Repeat img over box (x0, y0, x1, y1) of canvas, clipping at the edge."""
    x0, y0, x1, y1 = box
    region = Image.new("RGBA", (x1 - x0, y1 - y0))
    for x in range(0, x1 - x0, img.width):
        for y in range(0, y1 - y0, img.height):
            region.paste(img, (x, y))
    canvas.alpha_composite(region, (x0, y0))


def leather_layer(width, height):
    leather = Image.open(ASSETS / "leather-dark.png").convert("RGBA")
    leather = leather.resize((leather.width * SCALE, leather.height * SCALE), Image.BICUBIC)
    layer = Image.new("RGBA", (width * SCALE, height * SCALE))
    tile(layer, leather, (0, 0, layer.width, layer.height))
    return layer


def border_layer(width, height):
    """Build the border at 1x so the pixel art can be scaled up crisply."""
    src = Image.open(ASSETS / "border-blue.png").convert("RGBA")
    s, c = src.width, CORNER
    layer = Image.new("RGBA", (width, height))
    # Plain edge segments between the corners, repeated along each side.
    tile(layer, src.crop((c, 0, s - c, EDGE)), (c, 0, width - c, EDGE))
    tile(layer, src.crop((c, s - EDGE, s - c, s)), (c, height - EDGE, width - c, height))
    tile(layer, src.crop((0, c, EDGE, s - c)), (0, c, EDGE, height - c))
    tile(layer, src.crop((s - EDGE, c, s, s - c)), (width - EDGE, c, width, height - c))
    # Corners.
    layer.alpha_composite(src.crop((0, 0, c, c)), (0, 0))
    layer.alpha_composite(src.crop((s - c, 0, s, c)), (width - c, 0))
    layer.alpha_composite(src.crop((0, s - c, c, s)), (0, height - c))
    layer.alpha_composite(src.crop((s - c, s - c, s, s)), (width - c, height - c))
    return layer.resize((width * SCALE, height * SCALE), Image.NEAREST)


def frame_colours():
    """Colours of the border's outer lines, from the outside in, read off its left edge."""
    src = Image.open(ASSETS / "border-blue.png").convert("RGBA")
    return [src.getpixel((x, src.height // 2)) for x in range(FRAME)]


def round_corner(corner, colours):
    """Redraw the outer lines of a top-left corner to follow the window's rounded corner.

    macOS clips the window to a rounded rectangle, which would otherwise cut the
    straight lines off at each corner.
    """
    r = WINDOW_RADIUS * SCALE
    for y in range(r):
        for x in range(r):
            samples = []
            for sy in range(SUPERSAMPLE):
                for sx in range(SUPERSAMPLE):
                    px = x + (sx + 0.5) / SUPERSAMPLE
                    py = y + (sy + 0.5) / SUPERSAMPLE
                    # Depth inside the rounded edge, in 1x px.
                    depth = (r - ((r - px) ** 2 + (r - py) ** 2) ** 0.5) / SCALE
                    if depth >= FRAME:
                        samples.append(corner.getpixel((x, y)))
                    else:
                        samples.append(colours[max(0, int(depth))])
            corner.putpixel((x, y), tuple(sum(c) // len(samples) for c in zip(*samples)))


def round_corners(layer):
    colours = frame_colours()
    size = WINDOW_RADIUS * SCALE
    w, h = layer.size
    flips = {
        (0, 0): [],
        (w - size, 0): [Image.FLIP_LEFT_RIGHT],
        (0, h - size): [Image.FLIP_TOP_BOTTOM],
        (w - size, h - size): [Image.FLIP_LEFT_RIGHT, Image.FLIP_TOP_BOTTOM],
    }
    for (x, y), ops in flips.items():
        corner = layer.crop((x, y, x + size, y + size))
        for op in ops:
            corner = corner.transpose(op)
        round_corner(corner, colours)
        for op in reversed(ops):
            corner = corner.transpose(op)
        layer.paste(corner, (x, y))


def main():
    width, height = window_size()
    image = leather_layer(width, height)
    image.alpha_composite(border_layer(width, height))
    round_corners(image)
    image.convert("RGB").save(OUTPUT, optimize=True)
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({image.width}x{image.height})")


if __name__ == "__main__":
    main()
