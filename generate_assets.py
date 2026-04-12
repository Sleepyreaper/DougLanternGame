#!/usr/bin/env python3
"""
Generate all image assets for Lanterns: The Harvest Festival.
No external AI services needed — pure Pillow procedural generation.

Outputs to static/assets/:
  - logo.png            Lobby logo
  - bg-lake.png         Lobby background
  - board-texture.png   Board area texture
  - lanterns-strip.png  3×2 lantern sprite sheet for card pips
  - tile-sample.png     Tutorial example tile
"""

import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ASSETS = os.path.join(os.path.dirname(__file__), "static", "assets")

COLORS = {
    "red": (220, 53, 69),
    "orange": (253, 126, 20),
    "green": (40, 167, 69),
    "blue": (0, 123, 255),
    "purple": (155, 89, 182),
    "white": (240, 240, 240),
    "black": (44, 44, 44),
}

ACCENT = (240, 160, 48)
BG_DARK = (10, 14, 26)
BG_PANEL = (26, 32, 53)


# ─────────────────────── helpers ────────────────────────


def lerp_color(c1, c2, t):
    """Linear interpolate between two RGB tuples."""
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def draw_radial_gradient(img, center, radius, inner_color, outer_color):
    """Draw a radial gradient onto an existing image."""
    draw = ImageDraw.Draw(img)
    cx, cy = center
    for r in range(radius, 0, -1):
        t = 1 - r / radius
        color = lerp_color(outer_color, inner_color, t)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)


def draw_lantern(draw, cx, cy, w, h, color, glow_color=None):
    """Draw a stylized Chinese lantern at (cx, cy) with given size."""
    # Glow behind
    if glow_color:
        for i in range(8, 0, -1):
            alpha = 30 - i * 3
            gc = (*glow_color, max(alpha, 0))
            draw.ellipse(
                [cx - w // 2 - i * 2, cy - h // 2 - i * 2,
                 cx + w // 2 + i * 2, cy + h // 2 + i * 2],
                fill=gc
            )

    r, g, b = color
    light = (min(r + 60, 255), min(g + 60, 255), min(b + 60, 255))
    dark = (max(r - 40, 0), max(g - 40, 0), max(b - 40, 0))

    # String
    draw.line([cx, cy - h // 2 - 8, cx, cy - h // 2 + 2], fill=(180, 140, 80), width=2)

    # Top cap
    cap_w = w // 3
    draw.rounded_rectangle(
        [cx - cap_w, cy - h // 2 - 2, cx + cap_w, cy - h // 2 + 4],
        radius=2, fill=(180, 140, 80)
    )

    # Main body (ellipse)
    draw.ellipse(
        [cx - w // 2, cy - h // 2 + 2, cx + w // 2, cy + h // 2 - 6],
        fill=color
    )

    # Highlight on left side (only if lantern is large enough)
    hl_x0 = cx - w // 2 + 4
    hl_x1 = cx - w // 2 + max(w // 3, 6)
    hl_y0 = cy - h // 2 + 6
    hl_y1 = cy + h // 2 - 12
    if hl_x1 > hl_x0 and hl_y1 > hl_y0:
        draw.ellipse([hl_x0, hl_y0, hl_x1, hl_y1], fill=light)

    # Ribs (vertical lines)
    body_top = cy - h // 2 + 4
    body_bot = cy + h // 2 - 8
    for dx in [-w // 4, 0, w // 4]:
        draw.line([cx + dx, body_top, cx + dx, body_bot], fill=dark, width=1)

    # Bottom cap
    draw.rounded_rectangle(
        [cx - cap_w, cy + h // 2 - 8, cx + cap_w, cy + h // 2 - 2],
        radius=2, fill=(180, 140, 80)
    )

    # Tassel
    draw.line([cx, cy + h // 2 - 2, cx, cy + h // 2 + 4], fill=(180, 140, 80), width=2)
    draw.line([cx - 3, cy + h // 2 + 4, cx + 3, cy + h // 2 + 4], fill=(200, 160, 60), width=1)


def draw_tile_quadrants(draw, x, y, size, colors_dict, outline_color=(255, 255, 255, 40)):
    """Draw a tile with 4 colored triangular quadrants."""
    half = size // 2
    cx, cy = x + half, y + half

    quads = {
        "north": [(cx, cy), (x, y), (x + size, y)],
        "east": [(cx, cy), (x + size, y), (x + size, y + size)],
        "south": [(cx, cy), (x + size, y + size), (x, y + size)],
        "west": [(cx, cy), (x, y + size), (x, y)],
    }

    for direction, pts in quads.items():
        color = COLORS[colors_dict[direction]]
        draw.polygon(pts, fill=color)

    # Inner dividers
    div_color = (0, 0, 0, 80)
    draw.line([cx, cy, cx, y], fill=div_color, width=1)
    draw.line([cx, cy, x + size, cy], fill=div_color, width=1)
    draw.line([cx, cy, cx, y + size], fill=div_color, width=1)
    draw.line([cx, cy, x, cy], fill=div_color, width=1)

    # Border
    draw.rounded_rectangle([x, y, x + size, y + size], radius=4,
                           outline=outline_color, width=1)


# ─────────────────── asset generators ───────────────────


def generate_logo():
    """Create game logo: 'LANTERNS' text with decorative lanterns."""
    W, H = 600, 200
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Try system fonts
    title_size = 60
    sub_size = 18
    try:
        title_font = ImageFont.truetype("/System/Library/Fonts/Georgia.ttf", title_size)
    except (OSError, IOError):
        try:
            title_font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Georgia.ttf", title_size)
        except (OSError, IOError):
            title_font = ImageFont.load_default()
    try:
        sub_font = ImageFont.truetype("/System/Library/Fonts/Geneva.ttf", sub_size)
    except (OSError, IOError):
        try:
            sub_font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Geneva.ttf", sub_size)
        except (OSError, IOError):
            sub_font = ImageFont.load_default()

    # Draw small decorative lanterns on sides
    lantern_colors = [COLORS["red"], COLORS["orange"], COLORS["green"],
                      COLORS["blue"], COLORS["purple"], COLORS["white"]]
    positions = [(50, 70), (90, 50), (510, 70), (550, 50)]
    for i, (lx, ly) in enumerate(positions):
        draw_lantern(draw, lx, ly, 28, 40, lantern_colors[i % len(lantern_colors)])

    # Title text with warm glow
    title = "LANTERNS"
    bbox = draw.textbbox((0, 0), title, font=title_font)
    tw = bbox[2] - bbox[0]
    tx = (W - tw) // 2
    ty = 40

    # Glow behind text
    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_layer)
    glow_draw.text((tx, ty), title, fill=(240, 160, 48, 120), font=title_font)
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=8))
    img = Image.alpha_composite(img, glow_layer)
    draw = ImageDraw.Draw(img)

    # Main text
    draw.text((tx, ty), title, fill=ACCENT, font=title_font)

    # Subtitle
    subtitle = "The Harvest Festival"
    bbox2 = draw.textbbox((0, 0), subtitle, font=sub_font)
    sw = bbox2[2] - bbox2[0]
    draw.text(((W - sw) // 2, ty + 70), subtitle, fill=(200, 180, 140), font=sub_font)

    # Decorative line under subtitle
    line_y = ty + 98
    draw.line([(W // 2 - 80, line_y), (W // 2 + 80, line_y)], fill=(180, 140, 80, 150), width=1)

    # Lantern emoji row
    small_w, small_h = 16, 22
    start_x = W // 2 - (7 * 26) // 2
    for i, (name, color) in enumerate(COLORS.items()):
        draw_lantern(draw, start_x + i * 26 + 13, line_y + 28, small_w, small_h, color)

    img.save(os.path.join(ASSETS, "logo.png"))
    print("  ✓ logo.png")


def generate_bg_lake():
    """Create atmospheric dark lake background with water ripples and lantern reflections."""
    W, H = 1200, 900
    img = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(img)

    # Gradient from deep blue-black to dark teal
    for y in range(H):
        t = y / H
        c = lerp_color((8, 12, 28), (12, 24, 40), t)
        draw.line([(0, y), (W, y)], fill=c)

    # Subtle water ripples
    rng = random.Random(42)  # deterministic
    ripple_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ripple_layer)
    for _ in range(60):
        rx = rng.randint(0, W)
        ry = rng.randint(H // 3, H)
        rw = rng.randint(40, 200)
        alpha = rng.randint(5, 15)
        rd.ellipse([rx - rw, ry - 3, rx + rw, ry + 3],
                   fill=(80, 120, 160, alpha))

    img = Image.alpha_composite(img.convert("RGBA"), ripple_layer)

    # Distant lantern reflections on water
    reflection_colors = [
        (220, 53, 69), (253, 126, 20), (40, 167, 69),
        (0, 123, 255), (155, 89, 182), (240, 200, 80),
    ]
    for i in range(12):
        rx = rng.randint(50, W - 50)
        ry = rng.randint(H // 4, H - 100)
        color = reflection_colors[i % len(reflection_colors)]
        alpha = rng.randint(10, 25)
        for r in range(30, 0, -1):
            a = int(alpha * (1 - r / 30))
            rd2 = ImageDraw.Draw(img)
            rd2.ellipse([rx - r, ry - r // 3, rx + r, ry + r // 3],
                        fill=(*color, max(a, 1)))

    # Floating lanterns in sky (distant, small)
    for i in range(8):
        lx = rng.randint(60, W - 60)
        ly = rng.randint(40, H // 3)
        size = rng.randint(8, 16)
        color = reflection_colors[i % len(reflection_colors)]
        # glow
        for r in range(size * 2, 0, -1):
            a = int(15 * (1 - r / (size * 2)))
            rd3 = ImageDraw.Draw(img)
            rd3.ellipse([lx - r, ly - r, lx + r, ly + r],
                        fill=(*color, max(a, 1)))
        draw_lantern(ImageDraw.Draw(img), lx, ly, size, int(size * 1.4), color)

    # Vignette (darker edges)
    vignette = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vignette)
    for i in range(100):
        alpha = int(120 * (1 - i / 100))
        vd.rectangle([i, i, W - i, H - i], outline=(0, 0, 0, alpha))
    img = Image.alpha_composite(img, vignette)

    img.convert("RGB").save(os.path.join(ASSETS, "bg-lake.png"), quality=85)
    print("  ✓ bg-lake.png")


def generate_board_texture():
    """Create dark subtle board texture."""
    W, H = 800, 600
    img = Image.new("RGB", (W, H), (14, 20, 40))
    draw = ImageDraw.Draw(img)

    rng = random.Random(99)

    # Subtle cross-hatch pattern
    for y in range(0, H, 4):
        for x in range(0, W, 4):
            noise = rng.randint(-6, 6)
            base = 20
            c = max(0, min(255, base + noise))
            draw.point((x, y), fill=(c, c + 2, c + 5))

    # Very faint grid lines (like a game board mat)
    for x in range(0, W, 80):
        draw.line([(x, 0), (x, H)], fill=(30, 38, 60), width=1)
    for y in range(0, H, 80):
        draw.line([(0, y), (W, y)], fill=(30, 38, 60), width=1)

    # Slight radial brightening in center
    center_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(center_layer)
    cx, cy = W // 2, H // 2
    for r in range(300, 0, -2):
        a = int(10 * (1 - r / 300))
        cd.ellipse([cx - r, cy - r, cx + r, cy + r],
                   fill=(30, 50, 80, max(a, 0)))
    img = Image.alpha_composite(img.convert("RGBA"), center_layer).convert("RGB")

    # Soft blur to smooth noise
    img = img.filter(ImageFilter.GaussianBlur(radius=0.8))

    img.save(os.path.join(ASSETS, "board-texture.png"), quality=85)
    print("  ✓ board-texture.png")


def generate_lanterns_strip():
    """
    Create 3×2 sprite sheet of lantern icons for card pips.
    Layout (matches CSS background-position):
      Row 0: orange, green, blue
      Row 1: purple, red, white
    Each cell: 88×112px (displayed at 44×56 CSS px, 2× for retina).
    """
    CELL_W, CELL_H = 88, 112
    COLS, ROWS = 3, 2
    W = CELL_W * COLS  # 264
    H = CELL_H * ROWS  # 224

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    grid = [
        [("orange", COLORS["orange"]), ("green", COLORS["green"]), ("blue", COLORS["blue"])],
        [("purple", COLORS["purple"]), ("red", COLORS["red"]), ("white", COLORS["white"])],
    ]

    for row_idx, row in enumerate(grid):
        for col_idx, (name, color) in enumerate(row):
            cx = col_idx * CELL_W + CELL_W // 2
            cy = row_idx * CELL_H + CELL_H // 2

            # Lantern glow on dark background
            r, g, b = color
            glow = (r, g, b)

            # Draw lantern
            draw_lantern(draw, cx, cy, 48, 68, color, glow_color=glow)

    img.save(os.path.join(ASSETS, "lanterns-strip.png"))
    print("  ✓ lanterns-strip.png")


def generate_tile_sample():
    """Create example tile for the tutorial — shows 4 colored quadrants with label."""
    SIZE = 300  # tile area
    PAD = 40
    W = SIZE + PAD * 2
    H = SIZE + PAD * 2 + 50

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background panel
    draw.rounded_rectangle([0, 0, W - 1, H - 1], radius=12,
                           fill=(20, 28, 50, 200), outline=(60, 70, 100, 150))

    # Draw the tile
    tile_colors = {"north": "red", "east": "green", "south": "blue", "west": "orange"}
    draw_tile_quadrants(draw, PAD, PAD, SIZE, tile_colors,
                        outline_color=(255, 255, 255, 80))

    # Platform marker in center
    cx = PAD + SIZE // 2
    cy = PAD + SIZE // 2
    draw.ellipse([cx - 16, cy - 16, cx + 16, cy + 16],
                 fill=(255, 215, 0), outline=(184, 134, 11), width=2)

    # Edge labels
    try:
        label_font = ImageFont.truetype("/System/Library/Fonts/Geneva.ttf", 16)
    except (OSError, IOError):
        label_font = ImageFont.load_default()

    labels = [
        ("N", cx, PAD + 20),
        ("E", PAD + SIZE - 20, cy),
        ("S", cx, PAD + SIZE - 24),
        ("W", PAD + 20, cy),
    ]
    for text, lx, ly in labels:
        draw.text((lx - 5, ly - 8), text, fill=(255, 255, 255, 200), font=label_font)

    # Caption
    caption = "Starting Tile"
    try:
        cap_font = ImageFont.truetype("/System/Library/Fonts/Geneva.ttf", 14)
    except (OSError, IOError):
        cap_font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), caption, font=cap_font)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) // 2, PAD + SIZE + 16), caption,
              fill=(200, 180, 140), font=cap_font)

    img.save(os.path.join(ASSETS, "tile-sample.png"))
    print("  ✓ tile-sample.png")


# ─────────────────────── main ───────────────────────────


def main():
    os.makedirs(ASSETS, exist_ok=True)
    print("Generating Lanterns assets...")
    generate_logo()
    generate_bg_lake()
    generate_board_texture()
    generate_lanterns_strip()
    generate_tile_sample()
    print(f"\nAll assets written to {ASSETS}/")


if __name__ == "__main__":
    main()
