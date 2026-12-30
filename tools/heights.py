"""What came after version 1.0: cliffs 1 and 3 levels high, joints between all heights, wide ramps, and pieces where one
kind of cliff runs into another. This says which sets there are and builds their tiles."""
import numpy as np

from decor import STRUCTURES, path_of, shapes_of
from lower import HALF, SPOT, CX, junctions, lower, pack, small_ramps, straight_pieces, wobble, Part
from mods import CLIFFS, JOINTS
from pieces import braced, corner_list, numbered, rims
from tmplib import Tmp

WIDE = (4, 6)                                               # cells of slope in the one-piece ramps
STEPS = {"e": (1, 2), "f": (2, 3), "g": (3, 4)}             # set letter: the two heights that meet
FRONTS, REARS = (3, 5, 10, 15, 19), (23, 35)                # shapes in which two kinds of cliff can meet

# theater: [(prefix, one kind, the other)], kinds by their prefix
MIXED = {"sno": [("lxa", "lcn", "lcc"), ("lxb", "lci", "lcc"), ("lxc", "lcn", "lci"), ("lxd", "lcn", "ldw")],
         "urb": [("lxa", "lcc", "ldg")], "ubn": [("lxa", "lcn", "lcc")], "des": [("lxa", "lcn", "lcc")],
         "lun": [("lxa", "lcn", "lcc")]}


def kinds(ext):
    return CLIFFS[ext] + STRUCTURES.get(ext, [])


def shapes(c, wet):
    return shapes_of(c.copies, wet, sum(n for _, n in (c.water if wet else c.land)))


def meetings(a, b):
    """[(shape, in water)] that both kinds have."""
    wet = [(s, True) for s in FRONTS if s in shapes(a, True) and s in shapes(b, True)] if a.water and b.water else []
    return [(s, False) for s in FRONTS + REARS if s in shapes(a, False) and s in shapes(b, False)] + wet


def pairs(ext):
    of = {c.new: c for c in kinds(ext)}
    return [(prefix, of[a], of[b]) for prefix, a, b in MIXED.get(ext, [])]


def later_sets(ext):
    """[(file prefix, set name, count)], in ini order; only ever append."""
    out = []
    for c in kinds(ext):
        for land, water, level in (("a", "b", 1), ("c", "d", 3)):
            out.append((c.new + land, f"{level}-Level {c.label} Cliffs", len(shapes(c, False))))
            if c.water:
                out.append((c.new + water, f"{level}-Level {c.label} {c.wet} Cliffs", len(shapes(c, True))))
        out += [(c.new + k, f"{c.label} {lo}-To-{hi} Level Cliffs", JOINTS * (2 if c.water else 1))
                for k, (lo, hi) in STEPS.items()]
        out.append((c.new + "h", f"{c.label} Cliff Ramps All Heights", 2 * 8 + 3 * 4 * len(WIDE)))
    return out + [(p, f"{a.label} To {b.label} Cliffs", 8 * len(meetings(a, b))) for p, a, b in pairs(ext)]


def shapes_later(ext):
    """{prefix: shapes of its tiles} for the plain walls."""
    return {c.new + k: shapes(c, wet) for c in kinds(ext) for k, wet in (("a", 0), ("b", 1), ("c", 0), ("d", 1))
            if c.water or not wet}


def real_walls(t, c, wet):
    """[(tile, rim path or None, steel-braced, shape)] of a kind of full-height cliff."""
    paths = rims(c.copies, wet, True)
    return [(t.get(*f), corner_list(paths[i]) if i in paths else None,
             c.new in ("lcc", "ldw", "ldg") and braced(c.copies, i), s)
            for i, (f, s) in enumerate(zip(numbered(c.water if wet else c.land), shapes(c, wet)), 1)]


def build_kind(t, c):
    """All later sets of one kind of cliff; t: port.Theater."""
    dry = real_walls(t, c, False)
    wet = real_walls(t, c, True) if c.water else []
    for walls, letters in ((dry, "ac"), (wet, "bd")):
        for letter, level in zip(letters, (1, 3)) if walls else ():
            low = [lower(d, t.palette, p, steel, level) for d, p, steel, _ in walls]
            t.add(c.new + letter, low, [t.frames.wall(t.ext, d, l, s, walls is wet, level)
                                        for (d, _, _, s), l in zip(walls, low)])
    land = straight_pieces([w[0] for w in dry])
    sea = straight_pieces([w[0] for w in wet]) if wet else None
    for letter, (lo, hi) in STEPS.items():
        tiles = junctions(land, None, t.palette, low=lo, high=hi)
        twins = t.frames.junctions(t.ext, False, lo, hi)
        if sea:
            tiles += junctions(land, sea, t.palette, low=lo, high=hi)
            twins += t.frames.junctions(t.ext, True, lo, hi)
        t.add(c.new + letter, tiles, twins)
    slopes = {k: t.get(c.slopes, k) for k in (1, 2, 3, 4)}
    big = [t.get(c.big, i) for i in range(1, 11)] if c.big else None
    tiles, twins = [], []
    for level, widths in ((1, (0,)), (3, (0,)), (1, WIDE), (2, WIDE), (3, WIDE)):
        tiles += small_ramps(land, slopes, t.palette, big, levels=level, widths=widths, ground=t.ground)
        twins += t.frames.ramps(t.ext, level, widths)
    t.add(c.new + "h", tiles, twins)


def build_pair(t, prefix, a, b):
    """Walls that change from one kind of cliff to the other half way, at all four heights."""
    tiles, twins = [], []
    walls = {(c.new, wet): real_walls(t, c, wet) for c in (a, b) for wet in (False, True) if c.water or not wet}
    for level in (1, 2, 3, 4):
        for shape, wet in meetings(a, b):
            one, two = (next(w for w in walls[c.new, wet] if w[3] == shape and not w[2]) for c in (a, b))
            low = [w[0] if level == 4 else lower(w[0], t.palette, w[1], False, level) for w in (one, two)]
            path = corner_list(path_of(shape) or {23: "20 00", 35: "00 02"}[shape])
            full = max(one, two, key=lambda w: len(Tmp(w[0]).cells))
            twin = t.frames.wall(t.ext, full[0], low[0], shape, wet, level)
            for k, (left, right) in enumerate((low, low[::-1])):
                tiles.append(blend(left, right, path, 10 * shape + k))
                twins.append(twin)
    t.add(prefix, tiles, twins)


def blend(left, right, path, seed):
    """One wall tile whose left part comes from one tile and its right part from another of the same layout."""
    a, b = Tmp(left), Tmp(right)
    a, b = sorted((a, b), key=lambda t: -len(t.cells))      # Snow's own leave out a cell that is all water
    have = [{c.index: c.height for c in Tmp(d).cells} for d in (left, right)]
    if a.w != b.w or not {c.index: c.height for c in b.cells}.items() <= {c.index: c.height for c in a.cells}.items():
        raise ValueError("the two tiles are laid out differently")
    middle = sum(CX // 2 * (x - y) + CX // 2 for x, y in (path[0], path[-1])) / 2
    top = a.bounds()[1] - 90
    line = middle + 14 * (wobble(seed, 400, 9) - .5) + 6 * (wobble(seed + 1, 400, 2) - .5)
    grain = np.random.default_rng(seed).random((400, 400)) * 5
    cells = []
    for c in a.cells:
        spot = c.index % a.w, c.index // a.w
        parts = [Part(d, spot) if c.index in h else None for d, h in zip((left, right), have)]
        parts = parts[0] or parts[1], parts[1] or parts[0]
        x0, y0 = c.x, c.y - HALF * c.height

        def is_left(rows, columns):
            """Whether pixels, counted from the cell's corner, belong to the left tile."""
            y, x = rows + y0 - top, columns + x0
            return x + grain[y % 400, x % 400] < line[y]
        m = is_left(SPOT[:, 0], SPOT[:, 1])
        px = np.where(m, parts[0].pixels, parts[1].pixels)
        z = np.where(m, parts[0].depth, parts[1].depth)
        hang = []
        for p, mine in zip(parts, (True, False)):
            if p.extra:
                ex, ey, art, deep = p.extra
                rows, columns = np.mgrid[ey:ey + art.shape[0], ex:ex + art.shape[1]]
                art = np.where(is_left(rows, columns) == mine, art, 0)
                if art.any():
                    hang.append((ex, ey, art, deep))
        cells.append((spot, c.height, parts[0 if m.mean() > .5 else 1].head, px.astype(np.uint8), z.astype(np.uint8), hang))
    return pack(cells, a.w, a.h)
