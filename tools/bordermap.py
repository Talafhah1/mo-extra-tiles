"""A small map per theater that shows the thin borders: shapes to look at, two bases with ore, every frame below.
Writes dist/maps/border_THEATER.map."""
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

from borders import SLOTS, STYLES, frames, rules, slot
from features import switches
from groundmap import Flat, mines
from maplib import MapGrid, write_map
from mods import ROOT, THEATERS, tilesets
from testmap import TOP, file_name, ground

W, SLOT, COLUMNS, ROWS = 68, 36, 3, 3
FRAMES = frames()
BOX = lambda x0, y0, x1, y1: {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
# Areas to outline, around the middle of their place on the map. The styles take turns.
SHAPES = [
    [BOX(-3, -3, 3, 3)],
    [BOX(-4, -1, 4, 1) | BOX(-1, -4, 1, 4)],
    [BOX(-4, -4, 4, 4) - BOX(-2, -2, 2, 2), BOX(-1, -1, 1, 1)],                         # rings
    [{(x, y)} for x in range(-4, 5, 2) for y in range(-4, 5, 2)],                       # single cells
    [BOX(-5, y, 5, y) for y in (-4, -2, 0, 2, 4)],                                      # lanes
    [{(x, y) for x in range(-5, 6) for y in range(-5, 6) if x * x + y * y < 27} - {(0, 0), (2, 1), (-2, -2), (-3, -2)}],
    [{(x, y) for x in range(-4, 5) for y in range(-4, 5) if (x + y) % 2}],              # checkers, corner to corner
]


def outlines(area):
    """{cell: frame} that draws a line round an area, on its own cells."""
    out = {}
    for x, y in area:
        side = [(x, y - 1) in area, (x + 1, y) in area, (x, y + 1) in area, (x - 1, y) in area]
        diagonal = [(x + 1, y - 1) in area, (x + 1, y + 1) in area, (x - 1, y + 1) in area, (x - 1, y - 1) in area]
        look = tuple(k for k in range(4) if not side[k]), \
            tuple(k for k in range(4) if side[k] and side[(k + 1) % 4] and not diagonal[k])
        if any(look):
            out[x, y] = FRAMES.index(look)
    return out


def make(ext):
    ini_name, theater, _ = THEATERS[ext]
    with open(os.path.join(ROOT, "dist", ini_name), encoding="latin-1") as f:
        ini = f.read()
    sets, rng = tilesets(ini), random.Random(4)
    bases = (COLUMNS - 1, 0), (0, ROWS - 1)
    top = TOP + ROWS * SLOT + 6
    grid = MapGrid(W, (top + 4 * 2 * len(STYLES)) // 2 + 12)
    at = lambda x, y: grid.at(x, y + (x + y & 1))
    centre = lambda p: at(10 + p[0] * SLOT + SLOT // 2, TOP + p[1] * SLOT + SLOT // 2)
    built = set()
    for n, (areas, spot) in enumerate(zip(SHAPES, (s for s in ((i, j) for j in range(ROWS) for i in range(COLUMNS)) if s not in bases))):
        x, y = centre(spot)
        for a, area in enumerate(areas):
            style = (n + a + 1) % len(STYLES)
            for (i, j), k in outlines(area).items():
                grid.overlay[x + i, y + j] = slot(ext), style * len(FRAMES) + k
            built |= {(x + i, y + j) for i, j in area}
    for k in range(len(STYLES) * len(FRAMES)):              # two rows per style
        c = at(10 + 5 * (k % 23), top + k // 23 * 4)
        grid.overlay[c] = slot(ext), k
        built.add(c)
    starts = [centre(b) for b in bases]
    busy, _ = mines(grid, starts, built, rng)
    ground(grid, Flat(), ini, sets, busy, rng, [], 0 if ext == "lun" else top - 6, True, bare=grid.overlay)
    title = {"ubn": "New Urban"}.get(ext, theater.title())
    path = os.path.join(ROOT, "dist", "maps", f"border_{file_name(ext)}.map")
    write_map(path, grid, theater, f"[2] Border Showcase ({title})", starts)
    with open(path, "a", encoding="latin-1", newline="\r\n") as f:
        f.write("\n" + rules(ext))
    return f"{os.path.basename(path)}: {grid.w}x{grid.h}, {len(STYLES)} x {len(FRAMES)} frames of {SLOTS[ext]}"


def main():
    os.makedirs(os.path.join(ROOT, "dist", "maps"), exist_ok=True)
    todo = sys.argv[1:] or list(THEATERS)
    for ext in todo:                                        # an earlier selection may have had these
        path = os.path.join(ROOT, "dist", "maps", f"border_{file_name(ext)}.map")
        if os.path.exists(path):
            os.remove(path)
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(make, [e for e in todo if switches(e)["Borders"]]):
            print(line)


if __name__ == "__main__":
    main()
