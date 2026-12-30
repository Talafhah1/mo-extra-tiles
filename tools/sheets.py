"""Labelled sprite sheets of every new tile: docs/sheets/THEATER_CLIFF.png."""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from edges import ground_sets
from heights import STEEL, kinds
from mixlib import Mix
from mods import CLIFFS, ROOT, THEATERS, MentalOmega, find, own_sets, tilesets
from shores import shore_sets
from tmplib import Tmp, blit, load_palette

WIDTH, GAP, BG = 1900, 10, (38, 42, 50)
OUT = os.path.join(ROOT, "docs", "sheets")


def sheet(path, heading, sets, mix, ext, pal):
    """One picture; sets: [(prefix, title, count)]. Returns how many tiles it shows."""
    spots, labels, y, shown = [], [(8, 8, heading, (255, 255, 255), 22)], 44, 0
    for prefix, title, count in sets:
        labels.append((8, y, f"{title}   {prefix}01-{prefix}{count:02d}", (255, 210, 90), 16))
        y, x, row = y + 26, GAP, 0
        for i in range(1, count + 1):
            stem = f"{prefix}{i:02d}"
            t = Tmp(mix.read(next(n for n in (f"{stem}.{ext}", f"{stem}a.{ext}") if n in mix)))
            x0, y0, x1, y1 = t.bounds()
            wide = max(x1 - x0, 18)
            if x + wide > WIDTH - GAP:
                x, y, row = GAP, y + row + 24, 0
            spots.append((t, x - x0, y + 14 - y0))
            labels.append((x, y, f"{i:02d}", (170, 180, 195), 11))
            x, row, shown = x + wide + GAP, max(row, y1 - y0), shown + 1
        y += row + 34
    img = np.full((y, WIDTH, 3), BG, np.uint8)
    for t, x, ty in spots:
        blit(img, t, x, ty, pal)
    im = Image.fromarray(img)
    draw = ImageDraw.Draw(im)
    for x, ly, text, colour, size in labels:
        draw.text((x, ly), text, fill=colour, font=ImageFont.load_default(size))
    im.save(path, optimize=True)
    return shown


def theater(ext):
    mix = Mix(os.path.join(ROOT, "dist", "expandmo90.mix"))
    pal = load_palette(find(MentalOmega().theater(ext), f"iso{ext}.pal"))
    name = THEATERS[ext][1].title() if ext != "ubn" else "New Urban"
    file = name.lower().replace(" ", "")
    old = own_sets(ext, 1)
    new, plain = own_sets(ext)[len(old):], {c.new for c in CLIFFS[ext]}
    pages = []
    for c in kinds(ext):
        low = c.label.lower()
        if c.new in plain:
            pages.append((low, f"low {low} cliffs, with 2-to-4 transitions and small ramps", [t for t in old if t[0][:-1] == c.new]))
        pages.append((f"{low} heights", f"{low} cliffs {'of all heights' if c.ground else '1 and 3 levels high'}, joints between heights, ramps",
                      [t for t in new if t[0][:-1] == c.new]))
    pages.append(("steel plate heights", "steel plate cliffs 1 and 3 levels high, joints between heights, ramps",
                  [t for t in new if t[0][:-1] == STEEL]))
    pages.append(("waterfalls", "waterfalls and caves for all heights and grounds", [t for t in new if t[0][1] in "1234" and t[0][3] in "fc"]))
    pages.append(("decorative heights", "decorative cliffs 1 and 3 levels high", [t for t in new if t[0][1] in "13" and t[0][3] not in "fc"]))
    pages.append(("decorative", "low decorative cliffs", [t for t in old if t[0][:-1] not in plain]))
    pages.append(("mixed", "where one kind of cliff turns into another, at 1, 2, 3 and 4 levels",
                  [t for t in new if t[0].startswith("lx")]))
    pages.append(("bridges", "low bridges", [t for t in new if t[0].startswith("lb")]))
    pages.append(("ground", "soft edges between grounds", ground_sets(ext)))
    pages.append(("shorelines", "shorelines for other grounds", shore_sets(ext)))
    with open(os.path.join(ROOT, "dist", THEATERS[ext][0]), encoding="latin-1") as f:
        frames = [(f, n, c) for n, f, c, _ in tilesets(f.read()) if f[1:] in {p for p, _, _ in own_sets(ext)}]
    first = {"m" + p for p, _, _ in old}
    how = "how map editors draw them in framework mode"
    pages += [("framework", how, [f for f in frames if f[0] in first]),
              ("framework heights", how, [f for f in frames if f[0] not in first])]
    lines, pages = [], [p for p in pages if p[2]]
    for label, title, sets in pages:
        path = os.path.join(OUT, f"{file}_{label.replace(' ', '_')}.png")
        lines.append(f"{os.path.basename(path)}: {sheet(path, f'{name}: {title}', sets, mix, ext, pal)} tiles")
    return lines


def main():
    os.makedirs(OUT, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        for lines in pool.map(theater, sys.argv[1:] or THEATERS):
            print("\n".join(lines))


if __name__ == "__main__":
    main()
