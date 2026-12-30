"""Render a map's terrain straight from its IsoMapPack5 and the installed tiles. No game needed."""
import base64
import hashlib
import os
import re
import struct
import sys

import numpy as np
from PIL import Image

from mixlib import Mix
from mods import ROOT, THEATERS, MentalOmega, find, tilesets, variants
from tmplib import Tmp, blit, load_palette


def lzo_unpack_stored(b):
    """Inverse of maplib.lzo_store (literal-only streams)."""
    if b[0] > 17:
        return b[1:1 + b[0] - 17]
    i, n = 1, 18
    while b[i] == 0:
        i, n = i + 1, n + 255
    n += b[i]
    return b[i + 1:i + 1 + n]


def render(path, void=(255, 0, 255)):
    with open(path, encoding="latin-1") as f:
        text = f.read()
    w, h = map(int, re.search(r"(?s)\[Map\].*?\nSize=0,0,(\d+),(\d+)", text).groups())
    theater = re.search(r"(?m)^Theater=(\w+)", text)[1]
    ext = next(e for e, t in THEATERS.items() if t[1] == theater)
    with open(os.path.join(ROOT, "dist", THEATERS[ext][0]), encoding="latin-1") as f:
        sets = tilesets(f.read())
    mixes = [Mix(os.path.join(ROOT, "dist", "expandmo90.mix"))] + MentalOmega().theater(ext)
    pal = load_palette(find(mixes, f"iso{ext}.pal"))
    raw = base64.b64decode("".join(re.findall(
        r"(?m)^\d+=(.*)$", re.search(r"(?s)\[IsoMapPack5\](.*?)(\n\[|\Z)", text)[1])))
    data, i = b"", 0
    while i < len(raw):
        c, _ = struct.unpack_from("<HH", raw, i)
        data += lzo_unpack_stored(raw[i + 4:i + 4 + c])
        i += 4 + c
    cells = [struct.unpack_from("<HHiBBB", data, k) for k in range(0, len(data) - 10, 11)]
    top = 90
    img = np.full((h * 30 + top + 30, w * 60, 3), void, np.uint8)
    cache = {}
    for x, y, tile, sub, level, _ in sorted(cells, key=lambda c: (c[0] + c[1], c[0])):
        if (tile, sub) not in cache:
            _, name, _, start = next(s for s in sets if s[3] <= tile < s[3] + s[2])
            looks = cache[tile, sub] = []
            for _, tmp in variants(mixes, f"{name}{tile - start + 1:02d}", ext):
                t = Tmp(tmp)
                cell = next(c for c in t.cells if c.index == sub)
                cell.ex -= cell.x                   # draw this cell alone, at the origin
                cell.ey -= cell.y
                cell.x = cell.y = cell.height = 0
                t.cells = [cell]
                looks.append(t)
        looks = cache[tile, sub]                    # like the game, mix the random variants
        look = looks[hashlib.md5(b"%d,%d" % (x, y)).digest()[0] % len(looks)]
        blit(img, look, (x - y + w - 1) * 30, (x + y - w - 1) * 15 - level * 15 + top, pal)
    return img


if __name__ == "__main__":
    out = sys.argv[2]
    Image.fromarray(render(sys.argv[1])).save(out)
    print(out)
