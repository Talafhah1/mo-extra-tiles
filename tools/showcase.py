"""Builds the small structures of the test map: plateaus, stepped hills and islands. Cells are (x, y); see pieces.py
for how walls run."""
from collections import Counter

from grounds import BRICKS, bricks
from lower import junction_heights
from pieces import TIPS, E, N, Piece, S, W, back_shift, numbered, wall_pieces
from walls import Cover, corners, problems, sample_height

V, H = (1, 1), (1, -1)


class Kit:
    """The sets of one kind of cliff, high and low."""

    def __init__(self, cliffs):
        self.cliffs, self.new, self.copies = cliffs, cliffs.new, cliffs.copies
        self.land, self.water = numbered(cliffs.land), numbered(cliffs.water)
        if self.land[0][0] in BRICKS:                       # those of Mental Omega's that it is made of
            self.land, self.water = ([bricks(*t) for t in tiles] for tiles in (self.land, self.water))
        if cliffs.ground:                                   # full height ones of our own
            self.land = [(cliffs.new + "x", i + 1) for i in range(len(self.land))]
            self.water = [(cliffs.new + "y", i + 1) for i in range(len(self.water))]
        self.low_land = [(cliffs.new + "l", i + 1) for i in range(len(self.land))]
        self.low_water = [(cliffs.new + "w", i + 1) for i in range(len(self.water))]

    def pieces(self, low, wet):
        land, water = (self.low_land, self.low_water) if low else (self.land, self.water)
        return wall_pieces(land, water if wet else None, self.copies)


class Site:
    def __init__(self, shapes):
        self.shapes = shapes                                # (set, number) -> [(cx, cy, height, blank)]
        self.cover, self.used = Cover(shapes), Counter()
        self.regions, self.walls, self.rims, self.water, self.tiles = [], [], [], set(), {}
        self.shore, self.turn, self.mesas = [], 0, []
        self.boxes = []                                     # ((x0, y0, x1, y1), paved round it, cliff prefix)

    def region(self, path, delta):
        self.regions.append((list(path), delta))

    def wall(self, level, plan, at=(0, 0)):
        plan = [(p, (c[0] + at[0], c[1] + at[1])) for p, c in plan]
        self.walls.append((level, plan))
        self.used.update(repr(p) for p, _ in plan)

    def tile(self, name, n, x, y, level):
        for cx, cy, h, _ in self.shapes[name, n]:
            c = x + cx, y + cy
            if c in self.tiles:
                raise RuntimeError(f"{name}{n:02d} lands on {self.tiles[c]} at {c}")
            self.tiles[c] = name, n, cx, cy, level + h

    def chain(self, pts, level, pieces, height, taken, rim):
        """A wall between two junctions, which cover its first and last step."""
        steps = [d for a, b in zip(pts, pts[1:]) if a != b for d in line(a, b)]
        path = corners(pts[0], steps)
        steps, start = steps[1:-1], path[1]
        if not steps:
            return
        self.rims.append((path, rim, False))
        plan = self.cover.run(start, steps, level, pieces, height, taken, self.water, self.used)
        if not plan:
            raise RuntimeError(f"no cover for {pieces[0]} wall from {start}, stuck at {self.cover.stuck}")
        self.wall(level, plan)
        taken |= {c for p, o in plan for c, _, _ in self.cover.cells(p, o)}

    def ground(self, c):
        """Height of a cell; if a wall clips it, of the low side."""
        h = self.height(c)
        if h is None:
            near = (self.height((c[0] + i, c[1] + j)) for i in (-1, 0, 1) for j in (-1, 0, 1))
            h = min(v for v in near if v is not None)
        return h

    def finish(self):
        """Resolve heights, tile what depends on them, and fill in water and rim tips."""
        height = self.height = sample_height(self.regions)
        self.water = {c for c in self.water if height(c) in (0, None)}
        finish_mesas(self, height)
        _, bad = problems(self.walls, height, self.shapes)
        if bad:
            raise RuntimeError(f"{len(bad)} faults: {bad[:5]}")
        for level, plan in self.walls:
            for p, at in plan:
                for name, n, x, y in p.tiles:
                    self.tile(name, n, at[0] - p.start[0] + x, at[1] - p.start[1] + y, level)
        for name, n, x, y in self.shore:
            self.tile(name, n, x, y, self.ground((x, y)))
        self.tips()
        for c in self.water:
            if c not in self.tiles:
                self.tiles[c] = "water", 0, 0, 0, self.ground(c)

    def tips(self):
        """Where a rim bends inwards it shows on the plain cell behind the bend."""
        square = {"N": (S, W), "S": (N, E), "W": (E, S), "E": (W, N)}
        half = {"N": (-1, 1), "S": H, "W": V, "E": (-1, -1)}
        for path, (land, shift), closed in self.rims:
            for k, v in enumerate(path):
                if not closed and k in (0, len(path) - 1):
                    continue
                a, b = path[k - 1], path[(k + 1) % len(path)]
                into, out = (v[0] - a[0], v[1] - a[1]), (b[0] - v[0], b[1] - v[1])
                for corner, c in (("N", v), ("S", (v[0] - 1, v[1] - 1)), ("W", (v[0], v[1] - 1)), ("E", (v[0] - 1, v[1]))):
                    n = TIPS.get((corner, into, out))
                    first, last = square[corner]
                    if n is None and (into, out) in ((first, half[corner]), (half[corner], last)):
                        n = TIPS[corner, first, last]       # the same edge at half the bend
                    if n is None or n > 40 and not shift or c in self.tiles or c in self.water or self.height(c) is None:
                        continue
                    name, n = land[n + shift - 1]
                    self.tile(name, n, *c, self.height(c) - self.shapes[name, n][0][2])

    def coast(self, name, spots):
        """spots: (kind, x, y, length); kind is the side of the water the land is on, or a pond corner."""
        two = {"top": (1, 2, 3), "left": (9, 10, 11), "bottom": (17, 18, 19), "right": (25, 26)}
        one = {"top": 4, "left": 12, "bottom": 20, "right": 28}
        corner = {"n": (33, 34), "w": (35, 36), "s": (37, 38), "e": (39, 40)}
        for kind, x, y, length in spots:
            if kind in corner:
                self.shore.append((name, self.pick(corner[kind]), x, y))
                continue
            dx, dy = (1, 0) if kind in ("top", "bottom") else (0, 1)
            while length > 0:
                step = 2 if length > 1 else 1
                self.shore.append((name, self.pick(two[kind]) if step == 2 else one[kind], x, y))
                x, y, length = x + dx * step, y + dy * step, length - step

    def pick(self, options):
        self.turn += 1
        return options[self.turn % len(options)]


def line(a, b):
    n = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
    d = (b[0] - a[0]) // n, (b[1] - a[1]) // n
    assert (a[0] + d[0] * n, a[1] + d[1] * n) == b, (a, b)
    return [d] * n


def lake(f, box, shore="shore"):
    """A rectangular lake with a natural shore; box is its water."""
    x0, y0, x1, y1 = box
    f.coast(shore, [("n", x0 - 1, y0 - 1, 0), ("top", x0 + 1, y0 - 1, x1 - x0 - 2), ("e", x1 - 1, y0 - 1, 0),
                    ("left", x0 - 1, y0 + 1, y1 - y0 - 2), ("right", x1 - 1, y0 + 1, y1 - y0 - 2),
                    ("w", x0 - 1, y1 - 1, 0), ("bottom", x0 + 1, y1 - 1, x1 - x0 - 2), ("s", x1 - 1, y1 - 1, 0)])
    f.water |= {(x, y) for x in range(x0, x1) for y in range(y0, y1)}


def mesa(f, kit, at, wet, low=None, high=None):
    """A high block with two low terraces. low, high: kits for their walls, else two levels and four."""
    lo, hi = (low.level, high.level) if low else (2, 4)
    x, y = at
    n, m, d = 17, 8, 6
    J = [(m - 4, n), (m + 3, n), (n, 7), (n - 5, 0)]        # where low walls run into high ones
    front = [(m - 4, n), (m - 4, n + d - 1), (m - 3, n + d), (m + 1, n + d), (m + 3, n + d - 2), (m + 3, n)]
    right = [(n, 7), (n + 3, 7), (n + d, 4), (n + d, -4), (n - 5, -4), (n - 5, 0)]
    arc1 = [(m + 3, n), (n - 3, n), (n, n - 3), (n, 7)]
    arc2 = [(n - 5, 0), (0, 0), (0, n - 1), (1, n), (m - 4, n)]
    cut1, cut2 = [front[0], front[-1]], [right[0], (n, 0), right[-1]]
    shift = lambda pts: [(p[0] + x, p[1] + y) for p in pts]
    outer = front[:-1] + arc1[:-1] + right[:-1] + arc2[:-1]
    inner = [(m - 4, n), *arc1[:-1], (n, 7), (n, 0), (n - 5, 0), *arc2[1:-1]]
    f.region(shift(outer), lo)
    f.region(shift(inner), hi - lo)
    f.mesas.append(dict(kit=kit, wet=wet, kits=(low, high), levels=(lo, hi), joints=shift(J), low=[shift(front), shift(right)],
                        high=[shift(arc1), shift(arc2)], cuts=[shift(cut1), shift(cut2)]))


def finish_mesas(f, height):
    for m in f.mesas:
        kit, wet = m["kit"], m["wet"]
        taken = {c for _, pl in f.walls for p, o in pl for c, _, _ in f.cover.cells(p, o)}
        for jx, jy in m["joints"]:
            around = {(i, j): height((jx - 1 + i, jy - 1 + j)) for i in (0, 1) for j in (0, 1)}
            lo, hi = m["levels"]
            n = junction_heights(lo, hi).index(around) + 1
            name = kit.new + ("u" if wet else "t")
            if hi - lo == 1:                                # those in water follow the dry ones in the same set
                name, n = kit.new + {1: "e", 2: "f", 3: "g"}[lo], n + (24 if wet else 0)
            piece = Piece([(name, n, 0, 0)], [(0, 0), (1, 0)], "ramp")
            f.wall(0, [(piece, (jx - 1, jy - 1))])
            taken |= {c for c, _, _ in f.cover.cells(piece, (jx - 1, jy - 1))}
        shift = back_shift(kit.copies)
        walls = (("low", 0, kit.pieces(True, wet), kit.low_land), ("high", 0, kit.pieces(False, wet), kit.land),
                 ("cuts", 2, kit.pieces(True, False), kit.low_land))
        if m["kits"][0]:
            low, high = m["kits"]
            step = type(low)(low.cliffs, high.level - low.level)
            walls = (("low", 0, low.pieces(True, wet), low.low_land), ("high", 0, high.pieces(True, wet), high.low_land),
                     ("cuts", low.level, step.pieces(True, False), step.low_land))
        for key, level, pieces, land in walls:
            for pts in m[key]:
                f.chain(pts, level, pieces, height, taken, (land, shift))


def knoll(f, kit, at, level=0, more=0):
    """A low block with a small ramp up each side; more: extra length of its sides."""
    r, (x, y) = kit.new + "r", at
    ramps = {E: Piece([(r, 1, 0, 0), (r, 2, 2, 0)], "01 41", "ramp"),
             N: Piece([(r, 4, 0, 0), (r, 3, 0, 2)], "14 10", "ramp"),
             W: Piece([(r, 7, 0, 0), (r, 8, 2, 0)], "41 01", "ramp"),
             S: Piece([(r, 6, 0, 0), (r, 5, 0, 2)], "10 14", "ramp")}
    steps, fixed, before = [], {}, more // 2
    for h in (E, N, W, S):
        steps += [h] * ((2 if h in (E, N) else 3) + before)     # the front corner is always cut off
        fixed[len(steps)] = ramps[h]
        steps += [h] * ((6 if h == E else 7) + more - before)
        steps += [H] if h == E else []
    steps.append(E)                                         # begun one cell in, so no piece spans the start
    start = 1, 10 + more
    path, pieces = corners(start, steps), kit.pieces(True, False)
    plan = f.cover.run(start, steps, 0, pieces, sample_height([(path[:-1], 2)]), (), (), f.used, fixed)
    if not plan:
        raise RuntimeError(f"no cover for the {kit.new} knoll, stuck at {f.cover.stuck}")
    f.wall(level, plan, at)
    path = [(a + x, b + y) for a, b in path[:-1]]
    f.region(path, 2)
    f.rims.append((path, (kit.low_land, back_shift(kit.copies)), True))


def pit(f, kit, box, rim=4):
    """A low plateau with a hole in it, whose bottom is space; box is the hole. Water sets have no shore for that."""
    x0, y0, x1, y1 = box
    ground = [(x0 - rim, y1 + rim - 1), (x0 - rim + 1, y1 + rim), (x1 + rim - 1, y1 + rim), (x1 + rim, y1 + rim - 1),
              (x1 + rim, y0 - rim), (x0 - rim, y0 - rim)]
    hole = [(x0 + 1, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0 + 1)]
    f.water |= {(x, y) for x in range(x0, x1) for y in range(y0, y1)}
    for path, delta, wet in ((ground, 2, False), (hole, -2, True)):
        steps = [d for a, b in zip(path, path[1:] + path[:1]) for d in line(a, b)]
        start = path[0]
        for k in range(len(steps)):                         # begin where no piece has to span the start
            turned, at = steps[k:] + steps[:k], corners(start, steps)[k]
            high = [(ground, 2)] if not wet else [(ground, 2), (hole, -2)]
            pieces = kit.pieces(True, wet)
            plan = f.cover.run(at, turned, 0, pieces, sample_height(high), (), f.water, f.used)
            if plan:
                break
        else:
            raise RuntimeError(f"no cover for the {kit.new} pit")
        f.wall(0, plan)
        f.region(path, delta)
        f.rims.append((path_points(path), (kit.low_land, back_shift(kit.copies)), True))


def path_points(path):
    return corners(path[0], [d for a, b in zip(path, path[1:] + path[:1]) for d in line(a, b)])[:-1]


def showcases(f, kits, slots, space):
    """Three small structures per kind of cliff, each round a slot's centre cell."""
    where = iter(slots)
    for kit in kits:
        x, y = next(where)                                  # a high plateau with low terraces
        mesa(f, kit, (x - 12, y - 10), False)
        f.boxes.append(((x - 19, y - 19, x + 19, y + 19), True, kit.new))
        x, y = next(where)                                  # a hill in two steps, with ramps all the way up
        knoll(f, kit, (x - 11, y - 11), 0, 10)
        knoll(f, kit, (x - 6, y - 6), 2)
        f.boxes.append(((x - 19, y - 19, x + 19, y + 19), True, kit.new))
        if not kit.water:
            continue
        x, y = next(where)                                  # the same plateau as an island
        if space:
            pit(f, kit, (x - 14, y - 16, x + 14, y + 16))
        else:
            lake(f, (x - 15, y - 17, x + 15, y + 17))
        mesa(f, kit, (x - 11, y - 9), True)
        f.boxes.append(((x - 19, y - 21, x + 19, y + 21), False, kit.new))
    f.finish()
