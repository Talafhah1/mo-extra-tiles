"""What came after version 1.0: cliffs 1 and 3 levels high, joints between all heights, ramps of any width, and pieces where one
kind of cliff runs into another. This says which sets there are and builds their tiles."""
from decor import BRICK, DECOR, EDGE_ON, FEATURES, STRUCTURES, Walls, path_of, shapes_of
from joins import along_grid, join, ragged, top_of
from lower import junctions, lower, small_ramps, straight_pieces
from features import WHOLE
from mods import CLIFFS, JOINTS, LAT, MORE, RAMPS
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
GRID = {("urb", p) for p in ("lxa", "lxc", "lxe", "lxf")}    # these meet along the grid, all others in a crumbled edge
FLOORED = ("lcc", "ldg", "lgd", "lgb", "ldb", "ldp", *(c.new for c in LAT))             # kinds that test maps put on matching ground
STONE = ("lcc", "ldw", "ldg", *(c.new for c in LAT))        # walls that come steel-braced too


def kinds(ext, version=None):
    """version: 2 or 3 for only what came with it."""
    return (CLIFFS[ext] + STRUCTURES.get(ext, []) + (LAT if ext == "urb" else []) if version != 3 else []) + \
        (MORE.get(ext, []) if version != 2 else [])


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
    return sets_of(kinds(ext, 2)) + [(p, f"{a.label} To {b.label} Cliffs" + " Ragged" * (ext == "urb" and (ext, p) not in GRID), 8 * len(meetings(a, b))) for p, a, b in pairs(ext)]


def sets_of(some):
    """The sets of these kinds of cliffs, but for those of version 1.0."""
    out = []
    for c in some:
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
    return out


STEEL = "lds"


def steel(ext):
    """Snow's steel plate walls and their joints, see decor.DECOR."""
    return [d for d in DECOR[ext] if d.prefix in (STEEL, STEEL + "l")]


def features(ext):
    """Waterfalls and caves after version 1.0: [(prefix, set name, parts as in decor.Walls but with numbers, level)]."""
    out, title = [], lambda level: "Low" if level == 2 else f"{level}-Level"
    for d in DECOR[ext]:
        if d.prefix in WHOLE:
            parts = [(f, [*range(1, (n if isinstance(n, int) else len(n)) + 1)], squash, frame) for f, n, squash, frame in d.parts]
            out += [(f"l{k}{d.prefix[2:]}", d.name.replace("Low", title(k)), parts, k) for k in (1, 3)]
    for c in kinds(ext):
        if c.ground and c.new != "lgb":
            for letter, name in (("f", "Waterfalls"), ("c", "Water Caves")):
                parts = [(f"{f}@{c.ground}", *more) for f, *more in FEATURES[ext, c.new == "lgd", letter]]
                out += [(f"l{k}{c.new[2]}{letter}", f"{title(k)} {c.label} {name}", parts, k) for k in (1, 2, 3, 4)]
    return out


# Decorative walls that version 3 has at 1 and 3 levels too: {prefix: name, or None for that of the 2-level set}
EXTRAS = {"ldwm": None, "ldwn": None, "ldrl": None, "ldxl": None, "ldxw": None, "ldgl": "Low Urban Grass Cliff Extras",
          "ldbl": "Low Red Brick Corners", "ldbw": "Low Red Brick Docks"}


def is_extra(prefix, tile_set, shape):
    """Whether a tile of these sets needs other heights: not if seen edge-on, nor if it is part of a kind of cliff."""
    if shape is None or shape in EDGE_ON:
        return False
    return {"ldgl": tile_set != "gliff", "ldbl": isinstance(shape, str), "ldbw": tile_set == "docks"}.get(prefix, True)


def extras(ext):
    """[(prefix, set name, decor.Walls, level)]"""
    return [(f"l{level}{d.prefix[2:]}", (EXTRAS[d.prefix] or d.name).replace("Low", f"{level}-Level"), trimmed(d), level)
            for d in DECOR[ext] if d.prefix in EXTRAS for level in (1, 3)]


def trimmed(d):
    """A decorative set without the tiles that are no extras; their places stay, as False."""
    parts = [(name, [s if is_extra(d.prefix, "docks" if name == "wrgiff" and i > len(BRICK) else name, s) else False
                     for i, s in enumerate(shapes, 1)], steel) for name, shapes, steel in d.parts]
    return Walls(d.prefix, d.name, *parts, wet=d.wet)


def newest_sets(ext):
    """What came after version 2.0; only ever append."""
    out = sets_of(kinds(ext, 3)) + [(p, name, sum(len(numbers) for _, numbers, *_ in parts)) for p, name, parts, _ in features(ext)]
    for d in steel(ext):
        if isinstance(d, Walls):
            out += [(STEEL + k, f"{level}-Level Steel Plate Cliffs", d.count()) for k, level in (("a", 1), ("c", 3))]
        else:
            out += [(STEEL + k, f"Steel Plate {lo}-To-{hi} Level Cliffs", JOINTS) for k, (lo, hi) in STEPS.items()]
            out.append((STEEL + "h", "Steel Plate Cliff Ramps All Heights", 2 * 8 + 3 * 4))
    return out + [(p, name, d.count()) for p, name, d, _ in extras(ext)]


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
    big = [t.get(c.big, i) for i in range(1, 11)] if c.big else None
    build_joints(t, c.new, straight_pieces([w[0] for w in dry]), straight_pieces([w[0] for w in wet]) if wet else None,
                 {k: t.get(c.slopes, k) for k in (1, 2, 3, 4)}, big, t.open_ground(c))


def build_joints(t, prefix, land, sea, slopes, big=None, ground=None):
    """Where two heights meet, and ramps."""
    for letter, (lo, hi) in STEPS.items():
        tiles = junctions(land, None, t.palette, low=lo, high=hi)
        twins = t.frames.junctions(t.ext, False, lo, hi)
        if sea:
            tiles += junctions(land, sea, t.palette, low=lo, high=hi)
            twins += t.frames.junctions(t.ext, True, lo, hi)
        t.add(prefix + letter, tiles, twins)
    tiles, twins = [], []
    for level, middle in ((1, False), (3, False), (1, True), (2, True), (3, True)):
        tiles += small_ramps(land, slopes, t.palette, big, levels=level, middle=middle, ground=ground, usual=t.ground)
        twins += t.frames.ramps(t.ext, level, middle)
    t.add(prefix + "h", tiles, twins)


def build_features(t):
    """Waterfalls and caves of version 3, and steel plate at the heights it lacked."""
    for prefix, _, parts, level in features(t.ext):
        t.features(prefix, parts, level)
    for d in steel(t.ext):
        if isinstance(d, Walls):
            for letter, level in (("a", 1), ("c", 3)):
                t.walls(d, STEEL + letter, level)
        else:
            dry, _, slopes = t.straights(d)
            build_joints(t, STEEL, dry, None, slopes)
    for prefix, _, d, level in extras(t.ext):
        t.walls(d, prefix, level)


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
                one, two = low[left], low[right]
                if (t.ext, prefix) in GRID:
                    grassy = [c.ground == "green" or c.new == "ldg" for c in (a, b)]
                    edge = along_grid(path, level if shape not in REARS else 0, level, grassy[left] if any(grassy) else None)
                else:
                    edge = ragged(path, 10 * shape + left, top_of(one, two))
                tiles.append(join(one, two, edge))
                twins.append(twin)
    t.add(prefix, tiles, twins)
