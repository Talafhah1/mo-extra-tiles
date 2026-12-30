"""What came after version 1.0: cliffs 1 and 3 levels high, joints between all heights, ramps of any width, and pieces where one
kind of cliff runs into another. This says which sets there are and builds their tiles."""
import numpy as np

from decor import STRUCTURES, path_of, shapes_of
from lower import HALF, SPOT, CX, junctions, lower, pack, small_ramps, straight_pieces, wobble, Part
from mods import CLIFFS, JOINTS
from pieces import braced, corner_list, numbered, rims
from tmplib import Tmp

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
        out.append((c.new + "h", f"{c.label} Cliff Ramps All Heights", 2 * 8 + 3 * 4))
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
            join = Join(t, path, level if shape not in REARS else 0, level, wet)
            for left, right in ((0, 1), (1, 0)):
                tiles.append(join(low[left], low[right], (a, b)[left].big, (a, b)[right].big, left == 1))
                twins.append(twin)
    t.add(prefix, tiles, twins)


class Join:
    """Puts the left part of one wall tile and the right part of another together, both laid out alike.

    The ground divides square to the wall, along the grid, so there is as much of it above as below. Built walls end in
    a clean edge; rock stands in front of them, cut along its own cracks and outlines, and throws a little shadow."""
    REACH = 9                                               # how far rock may come out over the edge, in pixels
    SHADE = (.5, .62, .74, .86, .94)                        # of a built wall, going away from the rock
    TUFTS = (1, 2, 4, 3, 1, 0, 2, 5, 6, 3, 2, 0, 1, 4, 3)   # grass over a pavement's edge, going away from the wall

    def __init__(self, t, path, drop, level, wet):
        """drop: levels of wall that show; level: height of the ground on top."""
        self.palette, self.wet = t.palette.astype(float), wet
        ends = sorted(((CX // 2 * (x - y) + CX // 2, HALF * (x + y)), (x, y)) for x, y in (path[0], path[-1]))
        self.x, foot = ((ends[0][0][k] + ends[1][0][k]) / 2 for k in (0, 1))
        dx, dy = (ends[1][1][k] - ends[0][1][k] for k in (0, 1))
        self.slope = np.clip(2 * (-dy - dx) / (dx - dy), -2, 2) if dx != dy else 0      # of a line square to the wall
        self.rim, self.foot = foot - HALF * level, foot - HALF * (level - drop)
        self.rows = np.arange(-200, 300)
        away = np.minimum(self.rows - self.rim, 0) + np.maximum(self.rows - self.foot, 0)
        self.away = np.abs(away).astype(int)
        self.edge = self.x + self.slope * away
        ground = np.concatenate([self.palette[g] for g in t.ground])
        self.ground = self.common(ground)

    def common(self, rgb):
        """For each palette entry, how common colours like it are."""
        near = np.exp(-((self.palette[:, None] - rgb[None, ::7]) ** 2).sum(2) / 300)
        return np.log(near.mean(1) + 1e-4)

    def picture(self, data):
        """A tile as seen: palette entries, by row (see rows) and column from -100 on."""
        out = np.zeros((500, 400), np.uint8)
        t = Tmp(data)
        for c in t.cells:
            keep = c.pixels > 0
            out[(SPOT[:, 0] + c.y - HALF * c.height + 200)[keep], (SPOT[:, 1] + c.x + 100)[keep]] = c.pixels[keep]
        for c in t.cells:
            if c.extra is not None:
                y, x = np.nonzero(c.extra)
                out[y + c.ey - HALF * c.height + 200, x + c.ex + 100] = c.extra[y, x]
        return out

    def seam(self, cost, slack):
        """The cheapest line down the rows. cost: by row and place across; slack: price of a step sideways."""
        total, back = cost[0].copy(), np.zeros(cost.shape, int)
        n = cost.shape[1]
        step = np.abs(np.arange(n)[:, None] - np.arange(n)[None])
        move = slack * (.6 * step + .25 * step ** 2)        # long steps look like stairs
        for k in range(1, len(cost)):
            ways = total[:, None] + move
            back[k] = ways.argmin(0)
            total = ways.min(0) + cost[k]
        line = [int(total.argmin())]
        for k in range(len(cost) - 1, 0, -1):
            line.append(back[k][line[-1]])
        return np.array(line[::-1])

    def cut(self, left, right, rock_left, rock_right, grass_left):
        """Column of the first pixel of the right part, for each row."""
        edge = np.round(self.edge).astype(int)
        if not rock_left and not rock_right:
            tufts = np.array(self.TUFTS)[self.away % len(self.TUFTS)] * (self.away > 0)
            return edge + (tufts if grass_left else -tufts)
        reach = np.arange(-self.REACH, self.REACH + 1)
        at = np.clip(edge[:, None] + reach + 100, 1, 398)
        rows = np.arange(len(edge))[:, None]
        pics = self.picture(left), self.picture(right)
        rgb = [self.palette[p] for p in pics]
        if rock_left and rock_right:                        # two kinds of rock: where they look most alike
            unlike = sum(np.abs(rgb[0][rows, at + k] - rgb[1][rows, at + k]).sum(2) for k in (-1, 0)) / 300
            return edge + reach[self.seam(unlike + .02 * np.abs(reach), .12)]
        art, sign = (pics[0], 1) if rock_left else (pics[1], -1)
        colours = self.palette[art]
        rock = self.common(colours[(art > 0) & (self.rows[:, None] > self.rim) & (self.rows[:, None] < self.foot)]
                           if self.foot > self.rim else colours[art > 0]) - self.ground
        rock = np.where(art > 0, rock[art], -9)
        pad = np.pad(rock, 1)                               # judged over a few pixels
        rock = sum(pad[i:i + 500, j:j + 400] for i in range(3) for j in range(3)) / 9 > .5
        if self.wet:
            rock[self.rows > self.foot + 4] = False
        light = colours.sum(2) / 765
        inside = rock[rows, at - 1] & rock[rows, at]        # cutting through a stone costs, less so along dark cracks
        step = np.abs(light[rows, at - 1] - light[rows, at])
        own = light[rows, at - 1 if sign > 0 else at]       # the rock's last pixel
        cost = inside * (.25 + 1.6 * own - .8 * step)
        out = reach * sign                                  # how far the rock comes out
        near = rock[rows, at].any(1)[:, None]
        cost = cost + np.where(near, .02 * np.abs(out - 3), .5 * np.abs(out)) + .35 * (~rock[rows, at] & (out > 0) & near)
        k = self.seam(cost, .13)
        beside = rock[np.arange(len(edge)), at[np.arange(len(edge)), k] - (sign > 0)]
        self.dark = np.convolve(beside, np.ones(3), "same") > 0                  # rows with rock to throw a shadow
        return edge + reach[k]

    def __call__(self, left, right, rock_left, rock_right, grass_left):
        cut = self.cut(left, right, rock_left, rock_right, grass_left)
        a, b = sorted((Tmp(left), Tmp(right)), key=lambda t: -len(t.cells))     # Snow's own leave out an all-water cell
        have = [{c.index: c.height for c in Tmp(d).cells} for d in (left, right)]
        if a.w != b.w or not {c.index: c.height for c in b.cells}.items() <= {c.index: c.height for c in a.cells}.items():
            raise ValueError("the two tiles are laid out differently")
        built = None if bool(rock_left) == bool(rock_right) else 0 if rock_right else 1
        cells = []
        for c in a.cells:
            spot = c.index % a.w, c.index // a.w
            parts = [Part(d, spot) if c.index in h else None for d, h in zip((left, right), have)]
            parts = parts[0] or parts[1], parts[1] or parts[0]
            x0, y0 = c.x, c.y - HALF * c.height + 200

            def pick(rows, columns, art, side):
                """(whether pixels belong to this side, their colours); places count from the cell's corner."""
                past = columns + x0 - cut[rows + y0]        # columns right of the cut
                if side == built:
                    far = past if side else -1 - past
                    face = (rows + y0 - 200 >= self.rim - 2) & (rows + y0 - 200 <= self.foot + 2)
                    for k, light in enumerate(self.SHADE):
                        light = np.where(face, light, (1 + light) / 2)
                        art = np.where((far == k) & (art > 0) & self.dark[rows + y0], self.dim(art, light), art)
                return (past >= 0) == bool(side), art
            (m, one), (_, two) = (pick(SPOT[:, 0], SPOT[:, 1], p.pixels, k) for k, p in enumerate(parts))
            m = m if parts[0] is not parts[1] else np.ones(900, bool)
            px, z = np.where(m, one, two), np.where(m, parts[0].depth, parts[1].depth)
            hang = []
            for side, p in enumerate(parts):
                if p.extra and not (side and parts[0] is parts[1]):
                    ex, ey, art, deep = p.extra
                    mine, art = pick(*np.mgrid[ey:ey + art.shape[0], ex:ex + art.shape[1]], art, side)
                    art = np.where(mine, art, 0)
                    if art.any():
                        hang.append((ex, ey, art, deep))
            cells.append((spot, c.height, parts[0 if m.mean() > .5 else 1].head, px.astype(np.uint8),
                          z.astype(np.uint8), hang))
        return pack(cells, a.w, a.h)

    def dim(self, art, light):
        """Pixels made darker."""
        out = art.copy()
        for level in np.unique(light):
            m = light == level if np.ndim(light) else np.ones(art.shape, bool)
            used = np.unique(art[m])
            want = self.palette[used] * level
            near = ((want[:, None] - self.palette[None, 1:]) ** 2).sum(2).argmin(1) + 1
            out[m] = near[np.searchsorted(used, art[m])]
        return out
