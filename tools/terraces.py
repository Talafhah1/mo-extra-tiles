"""Plateaus 1, 2 or 3 levels high with wide ramps, for the test maps. Cells are (x, y); see pieces.py for how walls run."""
from decor import path_of
from bridges import BRIDGE_SETS, LAYOUT
from heights import FLOORED, meetings, pairs
from mods import complete
from pieces import E, N, Piece, S, W, back_shift, corner_list
from showcase import Kit, Site, lake, line, mesa, pit
from walls import corners, sample_height

SIDES = {E: 4, N: 3, W: 2, S: 1}                            # ramp type on the side of a plateau that runs this way
REAR = {23: "20 00", 35: "00 02"}


class LevelKit(Kit):
    """One kind of cliff at 1, 2 or 3 levels."""
    LETTERS = {1: "ab", 2: "lw", 3: "cd", 4: None}

    def __init__(self, cliffs, level):
        super().__init__(cliffs)
        self.level = level
        if level == 4:                                      # Mental Omega's own
            self.low_land, self.low_water = self.land, self.water
            return
        land, water = self.LETTERS[level]
        self.low_land = [(cliffs.new + land, i + 1) for i in range(len(self.land))]
        self.low_water = [(cliffs.new + water, i + 1) for i in range(len(self.water))]

    def ramp(self, way, width):
        """A ramp for the side of a plateau that runs this way: its two halves with middle pieces between."""
        kind = SIDES[way]
        k, along = (4, 3, 1, 2).index(kind), way in (E, W)
        name, first = {1: ("h", 1), 2: ("r", 1), 3: ("h", 9)}[self.level]
        halves = [2 * k, 2 * k + 1] if along else [2 * k + 1, 2 * k]
        parts = [(name, first + halves[0], 0), *(("h", 17 + 4 * (self.level - 1) + k, i) for i in range(2, width)),
                 (name, first + halves[1], width)]
        long, at = width + 2, 2 if self.level == 3 and kind in (3, 4) else 1
        path = {E: [(0, at), (long, at)], N: [(at, long), (at, 0)], W: [(long, at), (0, at)], S: [(at, 0), (at, long)]}
        return Piece([(self.new + f, n, *((i, 0) if along else (0, i))) for f, n, i in parts], path[way], "ramp")


def change(pair, level, way, first, wet):
    """The straight piece where a wall turns from the first kind of cliff of a pair (see heights.pairs) into the second
    (first: 0) or back (first: 1)."""
    prefix, a, b = pair
    spots, shape = meetings(a, b), {E: 5, N: 15, W: 23, S: 35}[way]
    k = spots.index((shape, wet and shape < 23))
    leftmost_first = way in (E, N)                          # these run from left to right on the screen
    n = 2 * len(spots) * (level - 1) + 2 * k + (first if leftmost_first else 1 - first) + 1
    return Piece([(prefix, n, 0, 0)], corner_list(REAR.get(shape) or path_of(shape)), "ramp")


class Terraces(Site):
    """Plateaus of any height, with ramps and gaps in their walls."""

    def __init__(self, shapes):
        super().__init__(shapes)
        self.jobs = []

    def finish(self):
        self.heights = sample_height(self.regions)
        for job in self.jobs:
            self.run(*job)
        super().finish()

    def run(self, path, level, kits, fixed=(), wet=False, closed=True):
        """Wall along a path. kits: [(step it starts at, kit)]; fixed: {step: piece}."""
        steps = [d for a, b in zip(path, path[1:]) for d in line(a, b)]
        points = corners(path[0], steps)
        taken = set(self.tiles) | {c for _, pl in self.walls for p, o in pl for c, _, _ in self.cover.cells(p, o)}
        cuts = [k for k, _ in kits] + [len(steps)]
        for (first, kit), last in zip(kits, cuts[1:]):
            if kit is None:
                continue
            pieces = kit.pieces(True, wet)
            some = {k - first: p for k, p in fixed.items() if first <= k < last}
            plan = self.cover.run(points[first], steps[first:last], level, pieces, self.heights, taken, self.water, self.used, some)
            if not plan:
                raise RuntimeError(f"no cover for a {kit.new} wall, stuck at {self.cover.stuck}")
            self.wall(level, plan)
            taken |= {c for p, o in plan for c, _, _ in self.cover.cells(p, o)}
            part = points[first:last + 1]
            self.rims.append((points[:-1] if closed and len(kits) == 1 else part, (kit.low_land, back_shift(kit.copies)),
                              closed and len(kits) == 1))

    def block(self, kit, box, base, ramps, gaps=(), pair=None):
        """A plateau with its front corner cut off. ramps: [(way of the side, steps along it, width)]; gaps: [(way, steps along
        it, length)] left open, for bridges. pair: the front corner is of the second kind of these, the rest of the first."""
        x0, y0, x1, y1 = box
        path = [(x0 + 1, y1), (x1 - 2, y1), (x1, y1 - 2), (x1, y0), (x0, y0), (x0, y1), (x0 + 1, y1)]
        steps = [d for a, b in zip(path, path[1:]) for d in line(a, b)]
        begin = {E: 0, N: x1 - x0 - 1}                      # begun one cell in, so no piece spans the start
        begin[W] = begin[N] + (y1 - 2 - y0)
        begin[S] = begin[W] + (x1 - x0)
        fixed = {begin[way] + at: kit.ramp(way, width) for way, at, width in ramps}
        self.regions.append((corners(path[0], steps)[:-1], kit.level))
        kits = [(0, kit)]
        for way, at, length in sorted(gaps, key=lambda g: begin[g[0]]):
            kits += [(begin[way] + at, None), (begin[way] + at + length, kit)]
        if pair:
            one, two = begin[N] - 9, begin[N] + 5
            fixed |= {one: change(pair, kit.level, E, 0, False), two: change(pair, kit.level, N, 1, False)}
            kits = [(0, kit), (one + 2, LevelKit(pair[2], kit.level)), (two, kit)]
            if pair[2].new in FLOORED:
                self.boxes.append(((x1 - 9, y1 - 9, x1 + 5, y1 + 5), True, pair[2].new))
        self.jobs.append((path, base, kits, fixed))
        if kit.new in FLOORED:
            self.boxes.append(((x0 - 4, y0 - 4, x1 + 4, y1 + 4), True, kit.new))

    def bridge(self, name, x, y, ground):
        """A bridge along x over ten cells of land or water; x, y: the rim cell it starts on, first of its five rows."""
        for kind, length in (("head", 3), ("span", 1), ("pier", 2), ("span", 1), ("pier", 2), ("span", 1), ("tail", 2)):
            self.tile(name, LAYOUT.index((kind, "x", "any" if kind == "tail" else ground, length)) + 1, x, y, 0)
            x += length


def scenes(ext, cliffs, version):
    """What the test maps for later versions show: [(kind of scene, its arguments)]."""
    out = []
    for i, c in enumerate(cliffs):
        steps = [(1, 2, 0), (2, 3, 0), (3, 4, 1)] if len(cliffs) == 1 else \
            ([(1, 2, 0), (3, 4, 1)], [(2, 3, 0), (1, 2, 1)])[i % 2]
        if c.ground or version == 2:                        # the others lack rims at 2 levels
            out += [("mesa", c, lo, hi, bool(wet and c.water)) for lo, hi, wet in steps]
        out.append(("hill", c))
    if version == 3:
        return out
    out += [("mix", pair, 2 + i % 2) for i, pair in enumerate(pairs(ext)[:2 if ext == "sno" else None])
            if complete(ext, pair[0]) and pair[1] in cliffs and pair[2] in cliffs]
    for name, title, _ in BRIDGE_SETS.get(ext, []) if cliffs and complete(ext, "lb") else ():
        paved = [c for c in cliffs if c.new == "lcc"]
        out.append(("bridge", name, paved[0] if paved and "Pavement" in title else cliffs[0]))
    return out


def show(f, scene, at, space):
    """Build one scene round a cell."""
    kind, (x, y) = scene[0], at
    if kind == "mesa":
        _, c, lo, hi, wet = scene
        if wet and space:
            pit(f, Kit(c), (x - 14, y - 16, x + 14, y + 16))
        elif wet:
            lake(f, (x - 15, y - 17, x + 15, y + 17))
        mesa(f, Kit(c), (x - 11, y - 9) if wet else (x - 12, y - 10), wet, LevelKit(c, lo), LevelKit(c, hi))
        f.boxes.append(((x - 19, y - 19 - 2 * wet, x + 19, y + 19 + 2 * wet), not wet, c.new))
    elif kind == "hill":                                    # one level, then three more, with wide ramps
        f.block(LevelKit(scene[1], 1), (x - 14, y - 14, x + 13, y + 13), 0, [(E, 8, 6), (N, 8, 6), (W, 8, 4), (S, 8, 4)])
        f.block(LevelKit(scene[1], 3), (x - 9, y - 9, x + 7, y + 7), 1, [(E, 4, 4), (N, 4, 4)])
    elif kind == "mix":
        _, pair, level = scene
        f.block(LevelKit(pair[1], level), (x - 11, y - 11, x + 11, y + 11), 0, [(W, 7, 6)], pair=pair)
    else:
        _, name, c = scene
        f.block(LevelKit(c, 2), (x - 17, y - 7, x - 5, y + 8), 0, [(S, 4, 4)], [(N, 3, 5)])
        f.block(LevelKit(c, 2), (x + 5, y - 7, x + 17, y + 8), 0, [(N, 4, 4)], [(S, 5, 5)])
        f.bridge(name, x - 6, y - 2, "land")
