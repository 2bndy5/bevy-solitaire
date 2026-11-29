#!/usr/bin/env python3
"""Generates the extra card decks and card backs in `assets/decks` and `assets/backs`, the
pile outlines in `assets/slots`, and the app icon in `assets/icons`.

Everything is drawn from vector shapes (suits are parametric curves, not font glyphs), so the only
input is the Ubuntu font already in `assets/fonts`. Cards are drawn at twice their final size and
scaled down for smooth edges.

Usage (from the repository root; needs Pillow):

    python3 tools/generate_decks.py

The output is committed, so this only needs re-running after changing it.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "assets" / "fonts" / "UbuntuNerdFont-Medium.ttf"

# Final card size: the same 7:10 shape as the card meshes.
WIDTH, HEIGHT = 420, 600
SCALE = 2  # drawn at this multiple, then scaled down
W, H = WIDTH * SCALE, HEIGHT * SCALE
RADIUS = 30 * SCALE  # corner radius
PAPER = (251, 250, 246, 255)
EDGE = (190, 186, 176, 255)
# Card faces get a wider, stronger edge than the backs, so where cards overlap in a fanned pile
# each one's top edge stands out against the face below it.
FACE_EDGE = (112, 108, 100, 255)
FACE_BORDER = 6  # pixels at the final size

RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
SUITS = {"c": "Clubs", "d": "Diamonds", "h": "Hearts", "s": "Spades"}

RED = (200, 16, 46)
BLACK = (26, 26, 30)
# For dark cards: light enough to read on charcoal, still clearly two different colors.
CORAL = (255, 112, 104)
ICE = (222, 230, 240)
DARK_PAPER = (38, 40, 46, 255)
DARK_EDGE = (78, 82, 92, 255)
# Lighter than the charcoal paper, for the same reason.
DARK_FACE_EDGE = (150, 156, 170, 255)


@dataclass
class Deck:
    name: str
    # Two colors, as in a traditional deck: one for hearts and diamonds, one for clubs and spades.
    red: tuple[int, int, int]
    black: tuple[int, int, int]
    large_print: bool = False
    paper: tuple[int, int, int, int] = PAPER
    edge: tuple[int, int, int, int] = FACE_EDGE

    def color(self, suit: str) -> tuple[int, int, int]:
        return self.red if suit in "hd" else self.black


DECKS = [
    Deck("modern", RED, BLACK),
    Deck("large-print", RED, BLACK, large_print=True),
    Deck("modern-dark", CORAL, ICE, paper=DARK_PAPER, edge=DARK_FACE_EDGE),
    Deck("large-print-dark", CORAL, ICE, large_print=True, paper=DARK_PAPER, edge=DARK_FACE_EDGE),
]


# --- Suit shapes ---------------------------------------------------------------------------------
# Each returns a list of polygons (lists of points) in a unit box: x and y in [-1, 1], y down.


def heart(steps: int = 120) -> list[list[tuple[float, float]]]:
    points = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        points.append((x / 17, -(y + 2.5) / 15))
    return [points]


def diamond(steps: int = 30) -> list[list[tuple[float, float]]]:
    # A rhombus with gently inward-curved sides.
    corners = [(0, -1), (0.78, 0), (0, 1), (-0.78, 0)]
    points = []
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
        for i in range(steps):
            t = i / steps
            bow = 0.08 * math.sin(math.pi * t)
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            # Pull toward the center for the curve.
            x -= bow * (1 if x > 0 else -1) * (abs(x) > 1e-6)
            y -= bow * (1 if y > 0 else -1) * (abs(y) > 1e-6)
            points.append((x, y))
    return [points]


def circle(cx: float, cy: float, r: float, steps: int = 60) -> list[tuple[float, float]]:
    return [
        (cx + r * math.cos(2 * math.pi * i / steps), cy + r * math.sin(2 * math.pi * i / steps))
        for i in range(steps)
    ]


def stem(top: float) -> list[tuple[float, float]]:
    # A flared stem from y = top down to the bottom of the box.
    return [(-0.07, top), (0.07, top), (0.16, 0.8), (0.42, 1.0), (-0.42, 1.0), (-0.16, 0.8)]


def spade() -> list[list[tuple[float, float]]]:
    body = [(x * 1.0, -y * 0.92 - 0.12) for x, y in heart()[0]]
    return [body, stem(0.2)]


def club() -> list[list[tuple[float, float]]]:
    r = 0.36
    return [
        circle(0, -0.5, r),
        circle(-0.46, 0.08, r),
        circle(0.46, 0.08, r),
        circle(0, -0.05, 0.22),
        stem(0.0),
    ]


SHAPES = {"h": heart, "d": diamond, "s": spade, "c": club}


def draw_suit(draw: ImageDraw.ImageDraw, suit: str, cx: float, cy: float, size: float,
              color, flip: bool = False) -> None:
    """Draws `suit` centered on (cx, cy), `size` pixels tall, upside down if `flip`."""
    half = size / 2
    for polygon in SHAPES[suit]():
        draw.polygon(
            [(cx + x * half, cy + (-y if flip else y) * half) for x, y in polygon],
            fill=color,
        )


# --- Card faces ----------------------------------------------------------------------------------


def blank_card(paper=PAPER, edge=EDGE,
               border: int = 3) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """A card with an `edge` colored border, `border` pixels wide at the final size."""
    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, W - 1, H - 1), RADIUS, fill=edge)
    border *= SCALE
    draw.rounded_rectangle((border, border, W - 1 - border, H - 1 - border), RADIUS - border,
                           fill=paper)
    return image, draw


def font(size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT), int(size))


# Every face is drawn top-down, with no upside-down half: on screen, cards never turn around.
# The top band holds the index (rank on the left, suit on the right), big enough to read from just
# the strip of a card that shows in a fanned pile. The tables fan face-up cards at least
# `BAND` of a card's height apart, so the whole index always shows.
BAND = 0.28
# Below the band, the body holds the pips (or the court figure).
BODY_TOP, BODY_BOTTOM = BAND + 0.02, 0.965


def fit_font(text: str, height: float) -> ImageFont.FreeTypeFont:
    """The font size at which `text`'s glyphs (not counting descenders) are `height` tall."""
    size = height
    for _ in range(4):
        box = font(size).getbbox(text, anchor="ls")
        size *= height / (box[3] - box[1] if box[3] > 0 else -box[1])
    return font(size)


def draw_index(image: Image.Image, rank: str, suit: str, color, large: bool, paper) -> None:
    """Draws the rank in the top-left corner and the suit in the top-right one."""
    draw = ImageDraw.Draw(image)
    top = 0.035 * H
    rank_height = (0.215 if large else 0.185) * H
    suit_size = (0.2 if large else 0.17) * H
    margin = (0.07 if large else 0.075) * W
    text_font = fit_font("8", rank_height)
    # "10" is squeezed into the room of one wide digit and a half.
    if rank == "10":
        narrow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(narrow).text((0, 0), rank, font=text_font, fill=color, anchor="lt")
        box = narrow.getbbox()
        glyphs = narrow.crop(box)
        width = int(glyphs.width * 0.78)
        glyphs = glyphs.resize((width, glyphs.height), Image.LANCZOS)
        image.alpha_composite(glyphs, (int(margin), int(top)))
    else:
        left = margin - text_font.getbbox(rank, anchor="lt")[0]
        draw.text((left, top), rank, font=text_font, fill=color, anchor="lt")
    # Line the suit up with the rank's glyphs, top and bottom.
    suit_center_y = top + rank_height / 2
    suit_width = suit_size * (0.78 if suit == "d" else 0.92)
    draw_suit(draw, suit, W - margin - suit_width / 2, suit_center_y, suit_size, color)
    # A faint rule under the band, between the index and the body.
    rule_y = BAND * H
    draw.line((margin, rule_y, W - margin, rule_y), fill=tint(color, 0.8, paper), width=SCALE * 2)


def body_y(fraction: float) -> float:
    """Maps a fraction of the body's height (0 = its top, 1 = its bottom) to pixels."""
    return (BODY_TOP + (BODY_BOTTOM - BODY_TOP) * fraction) * H


# Pip positions as (column, row) fractions: the column across the card, the row down the body.
# Pips below the middle are drawn upside down, as on a traditional card.
L, C, R = 0.3, 0.5, 0.7
T, B = 0.12, 0.88
PIPS = {
    "2": [(C, T), (C, B)],
    "3": [(C, T), (C, 0.5), (C, B)],
    "4": [(L, T), (R, T), (L, B), (R, B)],
    "5": [(L, T), (R, T), (C, 0.5), (L, B), (R, B)],
    "6": [(L, T), (R, T), (L, 0.5), (R, 0.5), (L, B), (R, B)],
    "7": [(L, T), (R, T), (C, 0.31), (L, 0.5), (R, 0.5), (L, B), (R, B)],
    "8": [(L, T), (R, T), (C, 0.31), (L, 0.5), (R, 0.5), (C, 0.69), (L, B), (R, B)],
    "9": [(L, T), (R, T), (L, 0.373), (R, 0.373), (C, 0.5), (L, 0.627), (R, 0.627), (L, B),
          (R, B)],
    "10": [(L, T), (R, T), (C, 0.247), (L, 0.373), (R, 0.373), (L, 0.627), (R, 0.627),
           (C, 0.753), (L, B), (R, B)],
}


def draw_pips(draw: ImageDraw.ImageDraw, rank: str, suit: str, color) -> None:
    # Big pips, a little smaller on the busiest cards so they don't touch.
    size = (0.1 if rank in ("9", "10") else 0.115) * H
    for x, y in PIPS[rank]:
        draw_suit(draw, suit, x * W, body_y(y), size, color, flip=y > 0.5)


def draw_ace(draw: ImageDraw.ImageDraw, suit: str, color) -> None:
    draw_suit(draw, suit, W / 2, body_y(0.5), 0.42 * H, color)


def tint(color, amount: float, paper=PAPER):
    """Mixes `color` toward the `paper` color by `amount` (0 = color, 1 = paper)."""
    return tuple(int(c + (p - c) * amount) for c, p in zip(color, paper[:3])) + (255,)


def crown(draw: ImageDraw.ImageDraw, cx: float, base: float, width: float, points: int, color,
          gold) -> None:
    """A crown with `points` peaks, its band's bottom at `base`."""
    height = width * 0.55
    band = height * 0.28
    outline = [(cx - width / 2, base)]
    for i in range(points * 2 + 1):
        x = cx - width / 2 + width * i / (points * 2)
        y = base - height if i % 2 == 0 else base - height * 0.45
        outline.append((x, y))
    outline.append((cx + width / 2, base))
    draw.polygon(outline, fill=gold, outline=color, width=SCALE * 2)
    draw.rectangle((cx - width / 2, base - band, cx + width / 2, base), fill=color)
    for i in range(0, points * 2 + 1, 2):
        x = cx - width / 2 + width * i / (points * 2)
        r = width * 0.045
        draw.ellipse((x - r, base - height - r, x + r, base - height + r), fill=color)


def cap(draw: ImageDraw.ImageDraw, cx: float, base: float, width: float, color, gold) -> None:
    """A rounded cap with a brim and a pom-pom, for the Jack."""
    height = width * 0.5
    # The crown of the cap: a half ellipse sitting on the brim.
    draw.pieslice((cx - width * 0.36, base - height * 1.5, cx + width * 0.36, base), 180, 360,
                  fill=gold, outline=color, width=SCALE * 2)
    # The brim.
    draw.rounded_rectangle((cx - width / 2, base - height * 0.22, cx + width / 2, base),
                           3 * SCALE, fill=color)
    # The pom-pom.
    r = width * 0.09
    top = base - height * 0.75
    draw.ellipse((cx - r, top - r, cx + r, top + r), fill=color)


def draw_court(image: Image.Image, rank: str, suit: str, color, paper) -> None:
    """A court card's figure: a crown (or cap) over the rank's letter on a tinted suit emblem, in
    a frame filling the body."""
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = 0.17 * W, body_y(0.0), 0.83 * W, body_y(1.0)
    draw.rounded_rectangle((left, top, right, bottom), 14 * SCALE,
                           fill=tint(color, 0.88, paper), outline=color, width=3 * SCALE)
    gold = (232, 183, 58, 255)
    middle_x = W / 2
    emblem_y = body_y(0.63)
    draw_suit(draw, suit, middle_x, emblem_y, 0.36 * H, tint(color, 0.6, paper))
    draw.text((middle_x, emblem_y), rank, font=fit_font(rank, 0.17 * H), fill=color,
              anchor="mm")
    crown_width = 0.4 * W
    crown_base = body_y(0.3)
    if rank == "K":
        crown(draw, middle_x, crown_base, crown_width, 3, color, gold)
    elif rank == "Q":
        crown(draw, middle_x, crown_base, crown_width * 0.8, 2, color, gold)
    else:
        cap(draw, middle_x, crown_base, crown_width * 0.85, color, gold)


def draw_large_print_center(draw: ImageDraw.ImageDraw, rank: str, suit: str, color,
                            paper) -> None:
    """Large-print cards show one big suit (and, for courts, the letter on it) in the body."""
    center_y = body_y(0.5)
    if rank in ("J", "Q", "K"):
        draw_suit(draw, suit, W * 0.5, center_y, 0.5 * H, tint(color, 0.7, paper))
        draw.text((W * 0.5, center_y), rank, font=fit_font(rank, 0.3 * H), fill=color,
                  anchor="mm")
    else:
        draw_suit(draw, suit, W * 0.5, center_y, 0.5 * H, color)


def make_face(deck: Deck, rank: str, suit: str) -> Image.Image:
    image, draw = blank_card(deck.paper, deck.edge, FACE_BORDER)
    color = deck.color(suit) + (255,)
    if deck.large_print:
        draw_large_print_center(draw, rank, suit, color, deck.paper)
    elif rank == "A":
        draw_ace(draw, suit, color)
    elif rank in ("J", "Q", "K"):
        draw_court(image, rank, suit, color, deck.paper)
    else:
        draw_pips(draw, rank, suit, color)
    draw_index(image, rank, suit, color, deck.large_print, deck.paper)
    return image.resize((WIDTH, HEIGHT), Image.LANCZOS)


# --- Card backs ----------------------------------------------------------------------------------


@dataclass
class Back:
    name: str
    base: tuple[int, int, int]
    accent: tuple[int, int, int]
    pattern: str
    # Dark backs get a dark border, to match the dark decks.
    dark: bool = False


BACKS = [
    Back("teal-lattice", (14, 98, 104), (120, 200, 196), "lattice"),
    Back("crimson-weave", (128, 20, 36), (232, 120, 120), "weave"),
    Back("midnight-stars", (18, 24, 58), (236, 214, 140), "stars"),
    Back("graphite", (40, 42, 48), (98, 104, 116), "lattice", dark=True),
]


def make_back(back: Back) -> Image.Image:
    image, draw = blank_card(DARK_PAPER, DARK_EDGE) if back.dark else blank_card()
    margin = 0.055 * W
    inner = (margin, margin, W - margin, H - margin)
    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    panel_draw = ImageDraw.Draw(panel)
    panel_draw.rectangle((0, 0, W, H), fill=back.base + (255,))
    accent = back.accent + (255,)
    if back.pattern == "lattice":
        step = 0.075 * W
        for i in range(-30, 30):
            x = i * step
            panel_draw.line((x, 0, x + H, H), fill=accent, width=2 * SCALE)
            panel_draw.line((x + H, 0, x, H), fill=accent, width=2 * SCALE)
    elif back.pattern == "weave":
        step = 0.06 * W
        for row, y in enumerate(range(0, H, int(step))):
            for col, x in enumerate(range(0, W, int(step))):
                if (row + col) % 2:
                    panel_draw.rounded_rectangle((x + 3, y + step * 0.3, x + step - 3,
                                                  y + step * 0.7), 6, fill=accent)
                else:
                    panel_draw.rounded_rectangle((x + step * 0.3, y + 3, x + step * 0.7,
                                                  y + step - 3), 6, fill=accent)
    else:  # stars
        rng = random.Random(7)
        for _ in range(260):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            r = rng.choice([1.5, 2, 2, 3, 4]) * SCALE
            panel_draw.ellipse((x - r, y - r, x + r, y + r), fill=accent)
    # A medallion in the middle.
    cx, cy, r = W / 2, H / 2, 0.2 * W
    panel_draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=back.base + (255,), outline=accent,
                       width=4 * SCALE)
    for i, suit in enumerate("shdc"):
        angle = math.pi / 2 * i - math.pi / 2
        draw_suit(panel_draw, suit, cx + math.cos(angle) * r * 0.5, cy + math.sin(angle) * r * 0.5,
                  r * 0.6, accent)
    # Keep the pattern inside a rounded inner border.
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle(inner, RADIUS * 0.6, fill=255)
    image.paste(panel, (0, 0), mask)
    draw.rounded_rectangle(inner, RADIUS * 0.6, outline=back.base + (255,), width=3 * SCALE)
    return image.resize((WIDTH, HEIGHT), Image.LANCZOS)


def slot(mark: str, size: float) -> Image.Image:
    """A white slot with a faint border and `mark` (text, `size` pixels tall at the final size) in
    the middle. Multiplied by the table's outline color, the mark says what the pile is for."""
    image = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(image)
    shade = (185, 185, 185)
    inset = 14 * SCALE
    draw.rounded_rectangle(
        (inset, inset, W - inset, H - inset), radius=18 * SCALE, outline=shade, width=4 * SCALE
    )
    draw.text((W / 2, H / 2), mark, fill=shade, font=font(size * SCALE), anchor="mm")
    return image.resize((WIDTH, HEIGHT), Image.LANCZOS)


def make_foundation_slot() -> Image.Image:
    """A large "A": marks the piles that are built up from Ace."""
    return slot("A", 150)


def make_recycle_slot() -> Image.Image:
    """Circling arrows (the Font Awesome "refresh" icon): marks a stock that turns the waste back
    over once it runs out."""
    return slot("\uf021", 200)


# --- App icon ------------------------------------------------------------------------------------

FELT = (31, 94, 51, 255)


def make_icon(size: int = 256) -> Image.Image:
    """The app icon: two fanned cards, the front one with a heart, on the felt.

    Drawn on the same 108-unit grid as the Android launcher icon
    (`android/app/src/main/res/drawable/ic_launcher_foreground.xml`), then cropped to the cards,
    since a desktop or browser icon has no launcher mask around it."""
    unit = 16 * SCALE  # pixels per grid unit, while drawing
    grid = 108 * unit

    def card(left, top, angle, fill, with_heart):
        layer = Image.new("RGBA", (grid, grid), (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)
        box = (left * unit, top * unit, (left + 34) * unit, (top + 46) * unit)
        draw.rounded_rectangle(box, radius=4 * unit, fill=fill, outline=(150, 150, 150, 255),
                               width=unit // 2)
        if with_heart:
            draw_suit(draw, "h", (left + 17) * unit, (top + 21) * unit, 18 * unit,
                      (211, 47, 47, 255))
        # Android rotates clockwise for positive angles; Pillow, counterclockwise.
        return layer.rotate(-angle, resample=Image.BICUBIC, center=(54 * unit, 54 * unit))

    icon = Image.new("RGBA", (grid, grid), (0, 0, 0, 0))
    ImageDraw.Draw(icon).rounded_rectangle((0, 0, grid, grid), radius=24 * unit, fill=FELT)
    icon.alpha_composite(card(34, 32, -12, (221, 221, 221, 255), False))
    icon.alpha_composite(card(40, 30, 8, (255, 255, 255, 255), True))
    # Crop to the cards, keeping a margin of felt and the rounded corners' shape.
    margin = 14 * unit
    cropped = icon.crop((margin, margin, grid - margin, grid - margin))
    mask = Image.new("L", cropped.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *cropped.size), radius=18 * unit, fill=255)
    cropped.putalpha(mask)
    return cropped.resize((size, size), Image.LANCZOS)


def main() -> None:
    for deck in DECKS:
        out = ROOT / "assets" / "decks" / deck.name
        out.mkdir(parents=True, exist_ok=True)
        for number, rank in enumerate(RANKS, start=1):
            for suit in SUITS:
                make_face(deck, rank, suit).save(out / f"{number}{suit}.png", optimize=True)
        print(f"wrote {out.relative_to(ROOT)}")
    out = ROOT / "assets" / "backs"
    out.mkdir(parents=True, exist_ok=True)
    for back in BACKS:
        make_back(back).save(out / f"{back.name}.png", optimize=True)
        print(f"wrote {(out / back.name).relative_to(ROOT)}.png")
    out = ROOT / "assets" / "slots"
    out.mkdir(parents=True, exist_ok=True)
    for name, make in (("foundation", make_foundation_slot), ("recycle", make_recycle_slot)):
        make().save(out / f"{name}.png", optimize=True)
        print(f"wrote {(out / name).relative_to(ROOT)}.png")
    out = ROOT / "assets" / "icons"
    out.mkdir(parents=True, exist_ok=True)
    make_icon().save(out / "icon.png", optimize=True)
    print(f"wrote {(out / 'icon.png').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
