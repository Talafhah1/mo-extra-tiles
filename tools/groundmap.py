"""A map per theater that shows the ground transitions: a patch of each pair, two bases with ore, every tile below.
Writes dist/maps/ground_THEATER.map."""
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

from edges import COUNT, PAIRS, ground_sets, plain_sets
from maplib import MapGrid, write_map
from mods import ROOT, THEATERS, tilesets
from testmap import ORE, ORE_LOOKS, TOP, Ground, file_name, ground

SLOT, COLUMNS = 36, 5                                       # half cells across, and rows down
SIDES = (1, (0, -1)), (2, (1, 0)), (4, (0, 1)), (8, (-1, 0))


class Flat:
    """Stands in for the cliffs that testmap.ground asks about."""
    boxes = []

    def ground(self, cell):
        return 0


def blob(centre, size, wobble):
    """Cells of a ragged round patch."""
    x, y = centre
    return {(x + i, y + j) for i in range(-12, 13) for j in range(-12, 13)
            if (i * i + j * j) ** .5 + 5 * (wobble(x + i, y + j) - .5) < size}


def paint(grid, cells, tile, lat, away):
    """Lay a ground, with transitions where it meets the ground of the cells for which away() is true."""
    for x, y in cells:
        mask = sum(bit for bit, (i, j) in SIDES if away((x + i, y + j))) if lat is not None else 0
        grid.cells[x, y] = [lat + mask if mask else tile, 0, 0]


def mines(grid, starts, built, rng):
    """Two ore fields with mines for each base. Returns (cells to keep free of trees, number of mines)."""
    busy, fields = set(built), 0
    for s in starts:
        busy |= {(s[0] + a, s[1] + b) for a in range(-6, 7) for b in range(-6, 7)}
        for i, j in ((-8, 1), (1, -8)):
            c, fields = (s[0] + i, s[1] + j), fields + 1
            near = {(c[0] + a, c[1] + b) for a in range(-3, 4) for b in range(-3, 4)} - built
            grid.terrain[c] = f"TIBTRE0{1 + fields % 3}"
            for a, b in near:
                if 0 < (a - c[0]) ** 2 + (b - c[1]) ** 2 <= 8 + rng.random() * 4 and (a, b) in grid.cells:
                    grid.overlay[a, b] = ORE + rng.randrange(ORE_LOOKS), 11
            busy |= near
    return busy, fields


def make(ext):
    ini_name, theater, _ = THEATERS[ext]
    with open(os.path.join(ROOT, "dist", ini_name), encoding="latin-1") as f:
        ini = f.read()
    sets, rng, wobble = tilesets(ini), random.Random(4), Ground(21, 3)
    start, grounds = {f: s for _, f, _, s in reversed(sets)}, plain_sets(ext, ini)
    plain = {f: sets[i][3] for f, (i, _) in grounds.items()}
    lats = {(a, b): start[p] for p, a, b, _, _ in PAIRS[ext]}
    for g, (_, lat) in grounds.items():                     # Mental Omega's own
        if lat:
            lats.setdefault(("clear", g), sets[lat][3])
    pairs = PAIRS[ext]
    rows = max(3, -(-(len(pairs) + 2) // COLUMNS))
    W = COLUMNS * SLOT // 2 + 8
    bases = (COLUMNS - 1, 0), (0, rows - 1)
    spots = [(i, j) for j in range(rows) for i in range(COLUMNS) if (i, j) not in bases]
    top = TOP + rows * SLOT + 6
    h = (top + 4 * -(-len(pairs) // 2)) // 2 + 12
    grid = MapGrid(W, h)

    def at(x, y):
        return grid.at(x, y + (x + y & 1))

    centre = lambda p: at(8 + p[0] * SLOT + SLOT // 2, TOP + p[1] * SLOT + SLOT // 2)
    built = set()
    for (prefix, around, inside, _, _), spot in zip(pairs, spots):
        c = centre(spot)
        outer = blob(c, 8.2, wobble) if around != "clear" else set()
        inner = blob(c, 4.6 if outer else 6.4, Ground(len(prefix) + spots.index(spot), 3))
        inner -= {(c[0] + 1, c[1])}                         # a hole
        if outer:
            outer |= {(x + i, y + j) for x, y in inner for i in (-1, 0, 1) for j in (-1, 0, 1)}
            paint(grid, outer, plain[around], lats.get(("clear", around)), lambda q: q not in outer)
        paint(grid, inner, plain[inside], lats[around, inside], lambda q: q not in inner)
        built |= inner | outer
    for n, (prefix, around, inside, _, _) in enumerate(pairs):          # two to a row
        for k in range(COUNT):
            c = at(6 + n % 2 * (W - 4) + 5 * k, top + n // 2 * 4)
            grid.cells[c] = [start[prefix] + k, 0, 0]
            built.add(c)
    starts = [centre(b) for b in bases]
    busy, fields = mines(grid, starts, built, rng)
    ground(grid, Flat(), ini, sets, busy, rng, [], 0 if ext == "lun" else top - 6, ext == "urb")
    title = {"ubn": "New Urban"}.get(ext, theater.title())
    path = os.path.join(ROOT, "dist", "maps", f"ground_{file_name(ext)}.map")
    write_map(path, grid, theater, f"[2] Ground Showcase ({title})", starts)
    return f"{os.path.basename(path)}: {W}x{h}, {len(pairs)} pairs, {COUNT * len(pairs)} new tiles, {fields} ore mines"


def main():
    os.makedirs(os.path.join(ROOT, "dist", "maps"), exist_ok=True)
    todo = sys.argv[1:] or list(THEATERS)
    for ext in todo:                                        # an earlier selection may have had these
        path = os.path.join(ROOT, "dist", "maps", f"ground_{file_name(ext)}.map")
        if os.path.exists(path):
            os.remove(path)
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(make, [e for e in todo if ground_sets(e)]):
            print(line)


if __name__ == "__main__":
    main()
