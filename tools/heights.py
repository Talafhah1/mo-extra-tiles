"""What came after version 1.0: cliffs 1 and 3 levels high, joints between all heights, ramps of any width, and pieces where one
kind of cliff runs into another. This says which sets there are and builds their tiles."""
from decor import STRUCTURES, path_of, shapes_of
from joins import Join
from lower import junctions, lower, small_ramps, straight_pieces
from mods import CLIFFS, JOINTS, LAT, RAMPS
from pieces import braced, corner_list, numbered, rims
from tmplib import Tmp

STEPS = {"e": (1, 2), "f": (2, 3), "g": (3, 4)}             # set letter: the two heights that meet
FRONTS, REARS = (3, 5, 10, 15, 19), (23, 35)                # shapes in which two kinds of cliff can meet

# theater: [(prefix, one kind, the other)], kinds by their prefix
MIXED = {"sno": [("lxa", "lcn", "lcc"), ("lxb", "lci", "lcc"), ("lxc", "lcn", "lci"), ("lxd", "lcn", "ldw")],
         "urb": [("lxa", "lcc", "ldg"), ("lxb", "lcc", "ldg"), ("lxc", "lgp", "lgg"), ("lxd", "lgp", "lgg"),
                 ("lxe", "lgp", "lgr"), ("lxf", "lgr", "lgg")],
         "ubn": [("lxa", "lcn", "lcc")], "des": [("lxa", "lcn", "lcc")],
         "lun": [("lxa", "lcn", "lcc")]}
RAGGED = {("urb", "lxb"), ("urb", "lxd")}                   # the same pair again, with a crumbled edge
FLOORED = ("lcc", "ldg", *(c.new for c in LAT))             # kinds that test maps put on matching ground
STONE = ("lcc", "ldw", "ldg", *(c.new for c in LAT))        # walls that come steel-braced too


def kinds(ext):
    return CLIFFS[ext] + STRUCTURES.get(ext, []) + (LAT if ext == "urb" else [])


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
        if c.ground:                                        # not in version 1.0, nor among Mental Omega's own
            for land, water, name in (("l", "w", "Low"), ("x", "y", "4-Level")):
                out += [(c.new + land, f"{name} {c.label} Cliffs", len(shapes(c, False))),
                        (c.new + water, f"{name} {c.label} {c.wet} Cliffs", len(shapes(c, True)))]
            out += [(c.new + "t", f"{c.label} Low-To-High Cliffs", JOINTS),
                    (c.new + "u", f"{c.label} {c.wet} Low-To-High Cliffs", JOINTS),
                    (c.new + "r", f"Low {c.label} Cliff Ramps", RAMPS)]
        for land, water, level in (("a", "b", 1), ("c", "d", 3)):
            out.append((c.new + land, f"{level}-Level {c.label} Cliffs", len(shapes(c, False))))
            if c.water:
                out.append((c.new + water, f"{level}-Level {c.label} {c.wet} Cliffs", len(shapes(c, True))))
        out += [(c.new + k, f"{c.label} {lo}-To-{hi} Level Cliffs", JOINTS * (2 if c.water else 1))
                for k, (lo, hi) in STEPS.items()]
        out.append((c.new + "h", f"{c.label} Cliff Ramps All Heights", 2 * 8 + 3 * 4))
    return out + [(p, f"{a.label} To {b.label} Cliffs" + " Ragged" * ((ext, p) in RAGGED), 8 * len(meetings(a, b))) for p, a, b in pairs(ext)]


def shapes_later(ext):
    """{prefix: shapes of its tiles} for the plain walls."""
    return {c.new + k: shapes(c, wet) for c in kinds(ext) for k, wet in (("a", 0), ("b", 1), ("c", 0), ("d", 1))
            if c.water or not wet}


def real_walls(t, c, wet):
    """[(tile, rim path or None, steel-braced, shape)] of a kind of full-height cliff."""
    paths = rims(c.copies, wet, True)
    return [(t.get(*f), corner_list(paths[i]) if i in paths else None,
             c.new in STONE and braced(c.copies, i), s)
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
    if c.ground:
        for walls, letter in ((dry, "x"), (wet, "y")):
            t.add(c.new + letter, [w[0] for w in walls],
                  [t.frames.wall(t.ext, d, d, s, walls is wet, 4) for d, _, _, s in walls])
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
    for level, middle in ((1, False), (3, False), (1, True), (2, True), (3, True)):
        tiles += small_ramps(land, slopes, t.palette, big, levels=level, middle=middle, ground=t.ground)
        twins += t.frames.ramps(t.ext, level, middle)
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
            for left, right in ((0, 1), (1, 0)):
                join = Join(t, path, level if shape not in REARS else 0, level, wet, 10 * shape + left)
                tiles.append(joined(t, join, prefix, low, (a, b), left, right))
                twins.append(twin)
    t.add(prefix, tiles, twins)


def joined(t, join, prefix, low, pair, left, right):
    """One mixed tile. low: the tiles of both kinds; left, right: which of them goes where."""
    one, two = low[left], low[right]
    if (t.ext, prefix) in RAGGED:
        return join.cut(one, two, join.ragged())
    if pair[0].big and pair[1].big:
        return join.cut(one, two, join.alike(one, two))
    if pair[0].big:                                         # the rock comes first in every pair
        return join.posted(*low, left == 0, .11 if t.ext == "sno" else .17)   # Snow's kerbs are narrow
    grassy = [c.ground == "green" or c.new == "ldg" for c in pair]
    return join.cut(one, two, join.tufted(grassy[left] if any(grassy) else None))
