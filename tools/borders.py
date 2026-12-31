"""Thin borders as an overlay: a line along any edges of a cell, for marking out areas on any ground.

The line is the outline of Mental Omega's first "Misc Pavements" tile in Urban, pixel by pixel. A cell can hold only one
overlay, so there is a frame for every way borders can come together in it: any of its four edges, and dots at the
corners where the lines of two neighbours meet. The same frames follow in other colours, then an empty one per colour for
the inside of an area, which is how a map editor knows that the cell belongs to it. Theater palettes differ, so every
theater has a file of its own, in a slot of Mental Omega's overlay list that is empty.
"""
import itertools
import struct

import numpy as np

from features import switches
from lower import SPOT
from mods import THEATERS, MentalOmega, find
from tmplib import Tmp, load_palette

SLOTS = {"tem": "DUMMY2", "sno": "DUMMY3", "urb": "DUMMY4", "ubn": "DUMMY5", "des": "DUMMY6", "lun": "DUMMY7"}
FIRST_SLOT = 6                                              # DUMMY2's place in the overlay list; the others follow
SOURCE = "urb", "mpavm01"
W, H = 60, 30
NE, SE, SW, NW = range(4)                                   # edges, clockwise from the upper right
PAD = 4                                                     # room around the cell for the shadow, the same on all sides
CAST = (0, 1), (1, 1)                                       # where the shadow falls: right and down, like all of them
THICK = 3                                                   # rows of the line
STYLES = "grey", "warning", "red", "yellow", "white"        # each has all the frames, one style after the other
PAINT = {"red": (205, 25, 20), "yellow": (240, 205, 30), "white": (228, 228, 224), "black": (40, 40, 40)}
STRIPE = 5                                                  # columns; two of them have to divide half a cell
DARK = 156                                                  # the outline is darker than this, the paving lighter
CELL = np.zeros((H, W), bool)
CELL[SPOT[:, 0], SPOT[:, 1]] = True
TOP, LAST = CELL.argmax(0), H - 1 - CELL[::-1].argmax(0)


def frames():
    """(edges, corners) of all 46 frames, single edges first. Corner k lies between the edges k and k + 1."""
    out = []
    for count in range(5):
        for edges in itertools.combinations(range(4), count):
            free = [k for k in range(4) if k not in edges and (k + 1) % 4 not in edges]
            for dots in range(len(free) + 1):
                out += [(edges, c) for c in itertools.combinations(free, dots) if edges or c]
    return sorted(out, key=lambda f: (not f[0], bool(f[1]), len(f[0]), len(f[1])))


COUNT = len(frames())                                       # per style
FILE = len(STYLES) * (COUNT + 1)                            # in the whole file, without the shadows


def around(joined):
    """The frame within a style for a cell whose neighbours on some sides belong to the same area, None if all do.
    joined: eight flags, clockwise from the upper right edge, which is also the editor's order."""
    look = tuple(k for k in range(4) if not joined[2 * k]), \
        tuple(k for k in range(4) if joined[2 * k] and joined[(2 * k + 2) % 8] and not joined[2 * k + 1])
    return frames().index(look) if any(look) else None


def number(style, k):
    """A frame's number in the file. style: its place in STYLES, k: the frame within the style, None for the empty one."""
    return len(STYLES) * COUNT + style if k is None else style * COUNT + k


def outline(pixels, palette):
    """The tile's outline as an array of palette entries, 0 elsewhere. pixels: the 900 of its cell."""
    out = np.zeros((H, W), np.uint8)
    out[SPOT[:, 0], SPOT[:, 1]] = pixels
    rows = np.arange(H)[:, None]
    rim = CELL & ((rows - TOP < THICK) | (LAST - rows < THICK)) & (np.asarray(palette)[out].mean(2) < DARK)
    return np.where(rim, out, 0)


def frame(rim, edges, corners):
    """One frame from the outline. Lines keep their thickness up to the cell's left and right tips, where the outline
    itself runs out of room, so that they go on into the next cell without a gap."""
    out = np.zeros((H, W), np.uint8)
    for k in edges:
        upper, right = k in (NE, NW), k in (NE, SE)
        for x in range(W // 2, W) if right else range(W // 2):
            x2 = x
            while LAST[x2] - TOP[x2] < 2 * THICK:           # like the same line further in
                x2 += -2 if right else 2
            for j in range(THICK):
                y, y2 = (TOP[x] + j, TOP[x2] + j) if upper else (LAST[x] - j, LAST[x2] - j)
                if rim[y2, x2]:
                    out[y, x] = rim[y2, x2]
    tips = [np.s_[:, W - 8:], np.s_[H - 1 - THICK:, W // 2 - 2:W // 2 + 2], np.s_[:, :8],
            np.s_[:THICK, W // 2 - 2:W // 2 + 2]]
    for k in range(4):
        if k in edges and (k + 1) % 4 in edges and k in (0, 2):
            out[tips[k]] = rim[tips[k]]                     # a corner of the outline as it is
    for k in corners:
        if k in (1, 3):
            out[tips[k]] = rim[tips[k]]
        else:                                               # both lines run on into the tip
            spot = np.s_[:, W - 2:] if k == 0 else np.s_[:, :2]
            both = [frame(rim, (e,), ())[spot] for e in (k, k + 1)]
            out[spot] = np.where(both[0], both[0], both[1])
    return out


def shadow(picture):
    """The shadow of a frame, which darkens the ground. The line itself stays clear of it."""
    out = np.zeros_like(picture)
    for dx, dy in CAST:
        out |= np.roll(picture, (dy, dx), (0, 1)) > 0
    out[:, W + PAD:] = 0                                    # the next cell casts its own, and two would show as a dark speck
    return np.where(picture, 0, out)


def shp(pictures):
    """SHP bytes, uncompressed: the frames, then their shadows."""
    pictures = [np.pad(p, PAD) for p in pictures]
    pictures += [shadow(p) for p in pictures]
    n = len(pictures)
    head, body = struct.pack("<4H", 0, W + 2 * PAD, H + 2 * PAD, n), b""
    for p in pictures:
        rows, cols = np.flatnonzero(p.any(1)), np.flatnonzero(p.any(0))
        if not len(rows):                                   # one clear pixel: the editor labels frames without any
            rows = cols = [PAD]
        y, x, h, w = rows[0], cols[0], rows[-1] - rows[0] + 1, cols[-1] - cols[0] + 1
        head += struct.pack("<4H4I", x, y, w, h, 1, 0, 0, 8 + 24 * n + len(body))
        body += p[y:y + h, x:x + w].tobytes()
        body += bytes(-len(body) % 8)
    return head + body


def build(rim, source, palette):
    """The overlay for a theater. source: the palette of the outline, palette: the theater's."""
    source, palette = np.asarray(source, float), np.asarray(palette, float)

    def closest(colour):                                    # the last colours may be animated
        d = palette[1:240] - colour                         # a wrong tint shows more than a wrong brightness
        return 1 + (3 * d.mean(1) ** 2 + 5 * ((d - d.mean(1, keepdims=True)) ** 2).sum(1)).argmin()

    used = np.unique(rim[rim > 0])
    grey = np.arange(256, dtype=np.uint8)
    if not np.array_equal(source, palette):
        grey[used] = [closest(source[i]) for i in used]
    looks = {n: np.full(256, closest(c), np.uint8) for n, c in PAINT.items()} | {"grey": grey}
    for look in looks.values():
        look[0] = 0
    lines, stripe = [frame(rim, *f) for f in frames()], np.arange(W) // STRIPE % 2 == 0
    paint = lambda style, p: np.where(stripe, looks["yellow"][p], looks["black"][p]) if style == "warning" \
        else looks[style][p]
    return shp([paint(style, p) for style in STYLES for p in lines] + [np.zeros((H, W), np.uint8)] * len(STYLES))


def slot(ext):
    """The overlay's number, as maps store it."""
    return FIRST_SLOT + int(SLOTS[ext][5:]) - 2


def rules(ext):
    """What a map has to say about the overlay: Mental Omega's rules do not describe the empty slots."""
    where = "New Urban" if ext == "ubn" else THEATERS[ext][1].title()
    return f"[{SLOTS[ext]}]\nName=Thin Borders ({where})\nLegalTarget=false\nNoUseTileLandType=false\n"


def build_all():
    """{file name: SHP bytes} for the theaters that have borders switched on."""
    mo, (home, tile) = MentalOmega(), SOURCE
    palette = lambda ext: load_palette(find(mo.theater(ext), f"iso{ext}.pal"))
    source, out = palette(home), {}
    rim = outline(Tmp(find(mo.theater(home), f"{tile}.{home}")).cells[0].pixels, source)
    for ext, name in SLOTS.items():
        if switches(ext)["Borders"]:
            if find(mo.theater(ext), f"{name}.shp"):
                raise SystemExit(f"{name} is taken")
            out[f"{name.lower()}.shp"] = build(rim, source, palette(ext))
    return out
