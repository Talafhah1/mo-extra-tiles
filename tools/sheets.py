"""Labelled sprite sheets of every new tile and border: docs/sheets/KIND/THEATER.png, one folder per kind."""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import borders
from bridges import shp_frame
from edges import ground_sets
from features import switches
from fixes import fix_sets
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


def border_sheet(path, heading, mix, ext, pal):
    """Every frame of the thin borders at twice its size, on the theater's own ground and with its shadow."""
    data = mix.read(f"{borders.SLOTS[ext].lower()}.shp")
    ground = Tmp(find(MentalOmega().theater(ext), f"clear01.{ext}"))
    count, pad = borders.COUNT, borders.PAD
    w, h, scale, across = borders.W + 2 * pad, borders.H + 2 * pad, 2, 12
    rows = -(-count // across)
    step, down = WIDTH // across, h * scale + 26
    part = 34 + rows * down
    im = Image.new("RGB", (WIDTH, 44 + len(borders.STYLES) * part), BG)
    draw = ImageDraw.Draw(im)
    draw.text((8, 8), heading, fill=(255, 255, 255), font=ImageFont.load_default(22))
    for s, style in enumerate(borders.STYLES):
        top, first = 44 + s * part, s * count
        draw.text((8, top), f"{style}   frames {first}-{first + count - 1}", fill=(255, 210, 90), font=ImageFont.load_default(16))
        for k in range(count):
            cell = np.full((h, w, 3), BG, np.uint8)
            for i, j in [(i, j) for i in range(-2, 3) for j in range(-2, 3) if (i + j) % 2 == 0]:   # and the cells around it
                blit(cell, ground, pad + i * borders.W // 2, pad + j * borders.H // 2, pal)
            line, shade = (shp_frame(data, i) for i in (first + k, first + k + borders.FILE))
            cell[shade > 0] //= 2
            cell[line > 0] = np.asarray(pal)[line[line > 0]]
            x, y = GAP + k % across * step, top + 26 + k // across * down
            draw.text((x, y), str(first + k), fill=(170, 180, 195), font=ImageFont.load_default(13))
            im.paste(Image.fromarray(cell).resize((w * scale, h * scale), Image.NEAREST), (x, y + 14))
    im.save(path, optimize=True)
    return len(borders.STYLES) * count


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
            pages.append((f"cliffs/{file}_{low}", f"low {low} cliffs, with 2-to-4 transitions and small ramps", [t for t in old if t[0][:-1] == c.new]))
        pages.append((f"cliffs/{file}_{low}_heights", f"{low} cliffs {'of all heights' if c.ground else '1 and 3 levels high'}, joints between heights, ramps",
                      [t for t in new if t[0][:-1] == c.new]))
    pages.append((f"cliffs/{file}_steel_plate_heights", "steel plate cliffs 1 and 3 levels high, joints between heights, ramps",
                  [t for t in new if t[0][:-1] == STEEL]))
    pages.append((f"waterfalls/{file}", "waterfalls and caves for all heights and grounds", [t for t in new if t[0][1] in "1234" and t[0][3] in "fc"]))
    pages.append((f"decorative/{file}_heights", "decorative cliffs 1 and 3 levels high", [t for t in new if t[0][1] in "13" and t[0][3] not in "fc"]))
    pages.append((f"decorative/{file}", "low decorative cliffs", [t for t in old if t[0][:-1] not in plain]))
    pages.append((f"mixed/{file}", "where one kind of cliff turns into another, at 1, 2, 3 and 4 levels",
                  [t for t in new if t[0].startswith("lx")]))
    pages.append((f"bridges/{file}", "low bridges", [t for t in new if t[0].startswith("lb")]))
    pages.append((f"ground/{file}", "soft edges between grounds", ground_sets(ext)))
    pages.append((f"fixes/{file}", "corners that line up with the Asphalt Borders", fix_sets(ext)))
    pages.append((f"shorelines/{file}", "shorelines for other grounds", shore_sets(ext)))
    with open(os.path.join(ROOT, "dist", THEATERS[ext][0]), encoding="latin-1") as f:
        frames = [(f, n, c) for n, f, c, _ in tilesets(f.read()) if f[1:] in {p for p, _, _ in own_sets(ext)}]
    first = {"m" + p for p, _, _ in old}
    how = "how map editors draw them in framework mode"
    pages += [(f"framework/{file}", how, [f for f in frames if f[0] in first]),
              (f"framework/{file}_heights", how, [f for f in frames if f[0] not in first])]
    lines, pages = [], [p for p in pages if p[2]]
    for label, title, sets in pages:
        label = label.replace(" ", "_")
        path = os.path.join(OUT, *f"{label}.png".split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        lines.append(f"{label}: {sheet(path, f'{name}: {title}', sets, mix, ext, pal)} tiles")
    if switches(ext)["Borders"]:
        path = os.path.join(OUT, "borders", f"{file}.png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        lines.append(f"borders/{file}: {border_sheet(path, f'{name}: thin borders', mix, ext, pal)} frames")
    return lines


def main():
    with ProcessPoolExecutor(6) as pool:
        for lines in pool.map(theater, sys.argv[1:] or THEATERS):
            print("\n".join(lines))


if __name__ == "__main__":
    main()
