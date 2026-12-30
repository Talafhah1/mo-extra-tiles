"""A map per theater that shows the new shorelines: a lake in each ground, two bases with ore, every piece below.
Writes dist/maps/shore_THEATER.map."""
import os
import random
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from edges import PAIRS, plain_sets
from groundmap import SLOT, Flat, blob, mines, paint
from maplib import MapGrid, write_map
from mods import ROOT, THEATERS, MentalOmega, general, tilesets
from shores import COUNT, SHORES, shapes, shore_sets
from testmap import TOP, Ground, file_name, ground

COLUMNS = 4


def lake(centre, rng):
    """Cells of a lake: a few rectangles, no part or gap narrower than three cells."""
    x, y = centre
    out = set()
    for _ in range(3):
        a, b, w, h = rng.randint(-6, -1), rng.randint(-6, -1), rng.randint(4, 8), rng.randint(4, 8)
        out |= {(x + i, y + j) for i in range(a, a + w) for j in range(b, b + h)}
    block = [(i, j) for i in range(3) for j in range(3)]

    def opened(cells):
        return {(i + a, j + b) for i, j in cells if all((i + a, j + b) in cells for a, b in block) for a, b in block}
    out = opened(out)
    frame = {(x + i, y + j) for i in range(-12, 13) for j in range(-12, 13)}
    return frame - opened(frame - out)


def shore(water, pieces, used, rng):
    """{cell: (piece, x, y)} of shoreline pieces round a lake, or None if they do not fit. Prefers those least used."""
    area = {(x + i, y + j) for x, y in water for i in (-1, 0, 1) for j in (-1, 0, 1)}
    joined = []                                             # cells that have to be in the same piece
    for x, y in {(x - i, y - j) for x, y in area for i in (0, 1) for j in (0, 1)}:
        square = [(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]
        wet = [c in water for c in square]
        if wet in ([True, False, False, True], [False, True, True, False]):
            return None
        if sum(wet) in (1, 3):
            joined.append(frozenset(square))
    for x, y in area:
        joined += [frozenset(((x, y), c)) for c in ((x + 1, y), (x, y + 1)) if ((x, y) in water) != (c in water)]
    about = {}
    for group in joined:
        for c in group:
            about.setdefault(c, []).append(group)

    def fits(group, taken):
        x0, y0 = min(group)
        for n, (w, h, land) in pieces.items():
            for i in range(-2, 3):
                for j in range(-3, 4):
                    at = x0 + i, y0 + j
                    cells = {(at[0] + a, at[1] + b): (a, b) for a, b in land}
                    if group <= cells.keys() and not cells.keys() & taken.keys() and \
                            all((c not in water) == land[p] for c, p in cells.items()) and \
                            all(g <= cells.keys() for c in cells for g in about.get(c, ())):
                        yield {c: (n, *p) for c, p in cells.items()}

    tries = [0]

    def solve(taken):
        left = [g for g in joined if not next(iter(g)) in taken]
        if not left:
            return taken
        tries[0] += 1
        if tries[0] > 400:
            return None
        options = min((list(fits(g, taken)) for g in rng.sample(left, min(6, len(left)))), key=len)
        options.sort(key=lambda o: used[next(iter(o.values()))[0]] + rng.random())
        for o in options:
            done = solve(taken | o)
            if done:
                return done
        return None
    done = solve({})
    if done:
        used.update(n for n, a, b in done.values() if (a, b) == min(pieces[n][2]))
    return done


def make(ext):
    ini_name, theater, _ = THEATERS[ext]
    with open(os.path.join(ROOT, "dist", ini_name), encoding="latin-1") as f:
        ini = f.read()
    sets, rng, wobble, used = tilesets(ini), random.Random(6), Ground(21, 3), Counter()
    start, grounds, pieces = {f: s for _, f, _, s in reversed(sets)}, plain_sets(ext, ini), shapes(MentalOmega())
    lats = {g: sets[lat][3] for g, (_, lat) in grounds.items() if lat}
    lats |= {b: start[p] for p, a, b, _, _ in PAIRS[ext] if a == "clear" and p in start}
    coasts, water = SHORES[ext], sets[general(ini, "WaterSet")][3]
    rows = max(2, -(-(len(coasts) + 2) // COLUMNS))
    W = COLUMNS * SLOT // 2 + 8
    bases = (COLUMNS - 1, 0), (0, rows - 1)
    spots = [(i, j) for j in range(rows) for i in range(COLUMNS) if (i, j) not in bases]
    top, across = TOP + rows * SLOT + 6, (2 * W - 12) // 7
    lines = -(-COUNT // across)
    h = (top + len(coasts) * (lines * 7 + 2)) // 2 + 10
    grid = MapGrid(W, h)
    at = lambda x, y: grid.at(x, y + (x + y & 1))
    centre = lambda p: at(8 + p[0] * SLOT + SLOT // 2, TOP + p[1] * SLOT + SLOT // 2)
    built = set()
    for (prefix, name, _, _), spot in zip(coasts, spots):
        c = centre(spot)
        coast = None
        while coast is None:
            wet = lake(c, rng)
            coast = shore(wet, pieces, used, rng) if len(wet) > 45 else None
        for q, (n, x, y) in coast.items():
            grid.cells[q] = [start[prefix] + n - 1, y * pieces[n][0] + x, 0]
        for x, y in wet - coast.keys():
            grid.cells[x, y] = [water, x % 2 + 2 * (y % 2), 0]
        built |= wet | coast.keys()
        if name != "clear":
            field = blob(c, 9.5, wobble) | {(x + i, y + j) for x, y in wet for i in range(-2, 3) for j in range(-2, 3)}
            field |= {(x + i, y + j) for x, y in coast for i in (-1, 0, 1) for j in (-1, 0, 1)}
            paint(grid, field - wet - coast.keys(), sets[grounds[name][0]][3], lats.get(name), lambda q: q not in field)
            built |= field
    for k, (prefix, _, _, _) in enumerate(coasts):
        for n, (w, _, land) in pieces.items():
            x, y = at(8 + (n - 1) % across * 7, top + k * (lines * 7 + 2) + (n - 1) // across * 7)
            for a, b in land:
                grid.cells[x + a, y + b] = [start[prefix] + n - 1, b * w + a, 0]
                built.add((x + a, y + b))
    starts = [centre(b) for b in bases]
    busy, fields = mines(grid, starts, built, rng)
    ground(grid, Flat(), ini, sets, busy, rng, [], top - 6, ext == "urb")
    title = {"ubn": "New Urban"}.get(ext, theater.title())
    path = os.path.join(ROOT, "dist", "maps", f"shore_{file_name(ext)}.map")
    write_map(path, grid, theater, f"[2] Shoreline Showcase ({title})", starts)
    return f"{os.path.basename(path)}: {W}x{h}, {len(coasts)} lakes with {len(used)} of {COUNT} pieces, {fields} ore mines"


def main():
    os.makedirs(os.path.join(ROOT, "dist", "maps"), exist_ok=True)
    todo = sys.argv[1:] or list(THEATERS)
    for ext in todo:                                        # an earlier selection may have had these
        path = os.path.join(ROOT, "dist", "maps", f"shore_{file_name(ext)}.map")
        if os.path.exists(path):
            os.remove(path)
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(make, [e for e in todo if shore_sets(e)]):
            print(line)


if __name__ == "__main__":
    main()
