"""Make low versions of Mental Omega's own cliffs, for all its theaters. Writes dist/."""
import os
import re
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import borders
import edges
import fixes
import shores
from bridges import BRIDGE_SETS, bridge_sets
from decor import DECOR, Walls, path_of, shapes_of
from features import switches
from frames import Frames, layout
from grounds import BRICKS, PLAIN, bricks, regrounded, sloped
from heights import STONE, build_features, build_kind, build_pair, kinds, pairs
from lower import junctions, lower, small_ramps, straight_pieces
from mixlib import write_mix
from mods import CLIFFS, ROOT, THEATERS, MentalOmega, find, own_sets, tilesets, variants
from pieces import braced, corner_list, numbered, rims
from tmplib import Tmp, load_palette

MIX_NAME = "expandmo90.mix"
FLAT = "ground", "shore"
SECTION = """[TileSet{n:04d}]
SetName={name}
FileName={file}
TilesInSet={count}
MarbleMadness={frame}
Morphable=false
LowRadarColor=90,90,90
HighRadarColor=120,120,120
AllowBurrowing=false
AllowTiberium=false

"""
FRAME_SECTION = """[TileSet{n:04d}]
SetName=ZMM {name}
FileName={file}
TilesInSet={count}
NonMarbleMadness={real}
AllowToPlace=no

"""


def across(tile):
    """The line of a straight wall that runs right across a waterfall tile."""
    t = Tmp(tile)
    high = {(c.index % t.w, c.index // t.w) for c in t.cells if c.height}
    if not high:                                            # only the foot: the wall stands along the back edge
        c = next(c for c in t.cells if c.extra is not None)
        columns = [np_top(c.extra[:, k]) for k in (0, -1)]
        return [(0, 0), (t.w, 0)] if columns[0] < columns[1] else [(0, t.h), (0, 0)]
    x, y = 1 + max(x for x, _ in high), 1 + max(y for _, y in high)
    return [(0, y), (t.w, y)] if y < t.h else [(x, t.h), (x, 0)]


def np_top(column):
    return int((column > 0).argmax())


def tinted(slopes, wall, palette):
    """Slopes in the shade of the ground at a wall's foot."""
    mean = lambda cells: palette[np.concatenate([c.pixels[c.pixels > 0] for c in cells])].mean(0)
    want = mean([c for c in Tmp(wall).cells if not c.height])
    shift = want - mean([Tmp(d).cells[0] for d in slopes.values()])
    rgb = palette + shift
    lut = ((rgb[:, None] - palette[None, 1:]) ** 2).sum(2).argmin(1) + 1
    lut[0] = 0
    return {k: Tmp(d).recolour(lut.astype(np.uint8), palette) for k, d in slopes.items()}


class Theater:
    def __init__(self, mo, ext):
        self.ext, self.mixes = ext, mo.theater(ext)
        self.palette = load_palette(find(self.mixes, f"iso{ext}.pal"))
        self.frames, self.out, self.twins, self.made = Frames(mo), {}, {}, {}
        self.home = mo.theater("urb")
        self.ground = self.open_ground()

    def open_ground(self, c=None):
        """Pixels of the ground round a kind of natural cliff, in all its variants."""
        return [Tmp(d).cells[0].pixels for _, d in variants(self.mixes, (c and c.ground or "clear") + "01", self.ext)]

    def urban(self, name, n):
        return find(self.home, f"{name}{n:02d}.urb")

    def get(self, name, n):
        name, _, ground = name.partition("@")
        if ground:
            if (name, n, ground) not in self.made:
                self.made[name, n, ground] = sloped(self.get, name, n, ground, self.palette, PLAIN[self.ext]) \
                    if name in ("slope", "slpex") else regrounded(self, name, n, ground)
            return self.made[name, n, ground]
        if name in BRICKS:
            name, n = bricks(name, n)
        data = find(self.mixes, f"{name}{n:02d}.{self.ext}")
        if data is None:
            raise SystemExit(f"missing {name}{n:02d}.{self.ext}")
        return data

    def add(self, prefix, tiles, twins):
        for i, d in enumerate(tiles, 1):
            self.out[f"{prefix}{i:02d}.{self.ext}"] = d
        self.twins[prefix] = twins
        for i, (d, m) in enumerate(zip(tiles, twins), 1):   # editors swap them cell by cell
            if layout(d) != layout(m):
                raise SystemExit(f"{self.ext}: the framework twin of {prefix}{i:02d} has other cells")

    def cliffs(self, c):
        """The five sets of one kind of plain cliff."""
        straight = []
        for files, kind in ((c.land, "l"), (c.water, "w")):
            wet, paths = kind == "w", rims(c.copies, kind == "w", True)
            real = [self.get(*t) for t in numbered(files)]
            low = [lower(d, self.palette, corner_list(paths[i]) if i in paths else None,
                         c.new in STONE and braced(c.copies, i)) for i, d in enumerate(real, 1)]
            shapes = shapes_of(c.copies, wet, len(real))
            assert len(shapes) == len(real), (self.ext, c.new, kind, len(shapes), len(real))
            self.add(c.new + kind, low, [self.frames.wall(self.ext, r, d, s, wet) for r, d, s in zip(real, low, shapes)])
            straight.append(straight_pieces(real))
        big = [self.get(c.big, i) for i in range(1, 11)] if c.big else None
        self.joints(c.new, straight[0], straight[1], {k: self.get(c.slopes, k) for k in (1, 2, 3, 4)}, big, ground=self.open_ground(c))

    def joints(self, prefix, dry, wet, slopes, big=None, ground=None):
        def add(kind, tiles):
            self.add(prefix + kind, tiles, self.frames.ramps(self.ext) if kind == "r" else
                     self.frames.junctions(self.ext, kind == "u"))
        add("t", junctions(dry, None, self.palette))
        if wet:
            add("u", junctions(dry, wet, self.palette))
        add("r", small_ramps(dry, slopes, self.palette, big, ground=ground, usual=self.ground))

    def walls(self, d, prefix=None, level=2):
        """One set of decorative cliffs."""
        low, twins = [], []
        for name, shapes, steel, *source in d.parts:
            count = shapes if isinstance(shapes, int) else len(shapes)
            for i in range(1, count + 1):
                real, shape = self.get(name, i), None if isinstance(shapes, int) else shapes[i - 1]
                if shape is False:                          # left out
                    continue
                path = path_of(shape) if shape else None
                if isinstance(shapes, int):
                    path = across(real)
                elif path:
                    dx, dy = self.frames.shift(real, shape, d.wet)
                    path = [(x + dx, y + dy) for x, y in corner_list(path)]
                low.append(lower(real, self.palette, path, i in steel, level))
                twins.append(self.frames.feature(self.ext, source[0], i, real, path, level) if source else
                             self.frames.wall(self.ext, real, low[-1], shape, d.wet, level))
        self.add(prefix or d.prefix, low, twins)

    def features(self, prefix, parts, level):
        """Waterfalls and caves of any height, see heights.features."""
        low, twins = [], []
        for name, numbers, squash, source in parts:
            for n in numbers:
                real = self.get(name, n)
                path = across(real)
                low.append(real if level == 4 else lower(real, self.palette, path, n in squash, level))
                twins.append(self.frames.feature(self.ext, source, n, real, path, level))
        self.add(prefix, low, twins)

    def straights(self, d):
        """What the joints of a decorative cliff are made of: straight walls on land and in water, slopes."""
        tiles = lambda spec: [self.get(name, i) for name, a, b in spec for i in range(a, b + 1)]
        dry, slopes = straight_pieces(tiles(d.dry)), {k: self.get(d.slopes, k) for k in (1, 2, 3, 4)}
        if d.plain_back:
            dry[2:] = dry[:2]
            slopes = tinted(slopes, dry[0], self.palette)
        return dry, straight_pieces(tiles(d.wet)) if d.wet else None, slopes

    def style(self, d):
        """Low-to-high pieces and ramps of a decorative cliff."""
        dry, wet, slopes = self.straights(d)
        self.joints(d.prefix, dry, wet, slopes)


def build(job):
    """({file name: bytes}, {prefix: framework twins}) of one part of a theater."""
    ext, part, i = job
    if part == "ground":
        return edges.transitions(MentalOmega(), ext), {}
    if part == "shore":
        return shores.shoreline(MentalOmega(), ext, i), {}
    t = Theater(MentalOmega(), ext)
    if part == "first":                                     # all of version 1.0
        for c in CLIFFS[ext]:
            t.cliffs(c)
        for d in DECOR[ext]:
            (t.walls if isinstance(d, Walls) else t.style)(d)
    elif part == "kind":
        c = kinds(ext)[i]
        if c.ground:
            t.cliffs(c)
        build_kind(t, c)
    elif part == "pair":
        build_pair(t, *pairs(ext)[i])
    elif part == "features":
        build_features(t)
    else:
        for prefix, _, tiles, twins, _ in bridge_sets(ext, t.mixes, t.palette):
            t.add(prefix, tiles, twins)
    return t.out, t.twins


def jobs(ext):
    return [(ext, "first", 0)] + [(ext, "kind", i) for i in range(len(kinds(ext)))] + \
        [(ext, "pair", i) for i in range(len(pairs(ext)))] + [(ext, "bridges", 0)] * bool(BRIDGE_SETS.get(ext)) + \
        [(ext, "features", 0)] + \
        [(ext, "ground", 0)] * bool(edges.ground_sets(ext)) + \
        [(ext, "shore", i) for i in range(len(shores.shore_sets(ext)))]


def assemble(ext, parts, ground):
    """(files, ini text, summary) of a theater. Adds the framework tiles to its files. ground: files of the ground transitions
    and shorelines."""
    files, twins = {}, {}
    for out, more in parts:
        files |= out
        twins |= more
    wanted = {p for p, _, _ in own_sets(ext)}
    twins = {p: t for p, t in twins.items() if p in wanted}
    files = {f: d for f, d in files.items() if f.split(".")[0][:-2] in wanted}
    mixes = MentalOmega().theater(ext)
    ini = find(mixes, THEATERS[ext][0]).decode("latin-1")
    n, total = len(tilesets(ini)), 0
    text = ini.rstrip() + "\n\n;;;LOW CLIFFS;;;\n\n".replace("\n", "\r\n")
    seen, notes = [], []

    def cliffs(sets):
        """One version's sets, then its framework twins: maps keep their tile numbers."""
        nonlocal n, text, seen
        shared, frames = {}, []                             # sets that look alike in framework mode share a twin
        for k, (prefix, name, count) in enumerate(sets, n):
            assert len(twins[prefix]) == count < 100, (ext, prefix, count, len(twins[prefix]))
            key = tuple(twins[prefix])
            if key not in shared:
                shared[key] = n + len(sets) + len(frames)
                frames.append(("m" + prefix, name, count, k))
                for i, d in enumerate(key, 1):
                    files[f"m{prefix}{i:02d}.{ext}"] = d
        for k, (prefix, name, count) in enumerate(sets, n):
            text += SECTION.format(n=k, name=name, file=prefix, count=count,
                                   frame=shared[tuple(twins[prefix])]).replace("\n", "\r\n")
        for k, (prefix, name, count, real) in enumerate(frames, n + len(sets)):
            text += FRAME_SECTION.format(n=k, name=name, file=prefix, count=count, real=real).replace("\n", "\r\n")
        notes.append(f"{sum(c for _, _, c in sets)} in sets {n}-{n + len(sets) - 1}, framework to {n + len(sets) + len(frames) - 1}")
        seen += [p for p, _, _ in sets]
        n += len(sets) + len(frames)
    cliffs(own_sets(ext, 1))
    cliffs(own_sets(ext, 2))
    if ground:                                              # flat, so they look the same in framework mode
        files |= ground
        sets, coasts = edges.ground_sets(ext), shores.shore_sets(ext)
        more = edges.second_sets(ext, ini)
        for k, (name, file, count) in enumerate([(name, p, c) for p, name, c in sets] + more, n):
            text += edges.SECTION.format(n=k, name=name, file=file, count=count).replace("\n", "\r\n")
        if sets:
            notes.append(f"{sum(c for _, _, c in sets)} ground transitions in sets {n}-{n + len(sets) - 1}")
        n += len(sets)
        if more:
            notes.append(f"second grounds in {n}-{n + len(more) - 1}")
        n += len(more)
        twin = next((i for i, s in enumerate(tilesets(ini)) if s[1] == "mshore" and s[2]), None)     # Mental Omega's own
        for k, (prefix, name, count) in enumerate(coasts, n):
            assert name not in {s[0] for s in tilesets(ini)}, (ext, name)
            text += shores.SECTION.format(n=k, name=name, file=prefix, count=count, frame=twin).replace("\n", "\r\n")
        if coasts:
            notes.append(f"{sum(c for _, _, c in coasts)} shoreline pieces in sets {n}-{n + len(coasts) - 1}")
        n += len(coasts)
        on = [(p, ground) for p, ground, _, _ in shores.SHORES[ext]] if coasts else []
        if sets and switches(ext)["AutomaticGround"]:
            text = re.sub(r"(?m)^\[General\][^\n]*\n", lambda m: m[0] + "\r\n".join(edges.automatic(ext, text, on)) + "\r\n", text, count=1)
    if more := own_sets(ext, 3):
        cliffs(more)
    for prefix, name, count in fixes.fix_sets(ext):         # last, so maps keep their tile numbers
        files |= fixes.fixes(MentalOmega(), ext)
        text += fixes.SECTION.format(n=n, name=name, file=prefix, count=count).replace("\n", "\r\n")
        notes.append(f"{count} redrawn in set {n}")
        n += 1
    assert sorted(seen) == sorted(twins), (ext, set(seen) ^ set(twins))
    for name in files:
        if find(mixes, name):
            raise SystemExit(f"{name} is already a Mental Omega tile")
    return files, text, f"{ext}: " + "; ".join(notes)


def main():
    dist = os.path.join(ROOT, "dist")
    os.makedirs(dist, exist_ok=True)
    everything, todo = {}, [j for ext in THEATERS for j in jobs(ext)]
    with ProcessPoolExecutor(min(12, os.cpu_count() or 1)) as pool:
        done = dict(zip(todo, pool.map(build, todo)))
    for ext in THEATERS:
        files, text, summary = assemble(ext, [done[j] for j in jobs(ext) if j[1] not in FLAT],
                                        {f: d for j in jobs(ext) if j[1] in FLAT for f, d in done[j][0].items()})
        with open(os.path.join(dist, THEATERS[ext][0]), "wb") as f:
            f.write(text.encode("latin-1"))
        print(summary)
        everything.update(files)
    everything |= borders.build_all()
    write_mix(os.path.join(dist, MIX_NAME), everything)
    print(MIX_NAME, len(everything), "files", os.path.getsize(os.path.join(dist, MIX_NAME)), "bytes")


if __name__ == "__main__":
    main()
