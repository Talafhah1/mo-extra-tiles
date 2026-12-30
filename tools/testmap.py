"""Build a playable map per theater: small showcases, two bases with ore, every new tile below. Writes dist/maps/."""
import glob
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

from decor import STRUCTURES
from heights import FLOORED, kinds as cliff_kinds
from maplib import MapGrid, write_map
from mixlib import Mix
from mods import CLIFFS, ROOT, THEATERS, MentalOmega, complete, find, general, own_sets, tilesets
from pieces import back_shift
from showcase import Kit, showcases
from terraces import Terraces, scenes, show
from tmplib import Tmp, load_palette

TOP = 8
ORE, ORE_LOOKS = 102, 20


class Ground:
    """Smooth random patches."""

    def __init__(self, seed, size):
        rng = random.Random(seed)
        self.size, self.v = size, {(i, j): rng.random() for i in range(-3, 520 // size) for j in range(-3, 520 // size)}

    def __call__(self, x, y):
        i, u = divmod(x / self.size, 1)
        j, v = divmod(y / self.size, 1)
        u, v, g = u * u * (3 - 2 * u), v * v * (3 - 2 * v), lambda a, b: self.v[int(i) + a, int(j) + b]
        return (g(0, 0) * (1 - u) + g(1, 0) * u) * (1 - v) + (g(0, 1) * (1 - u) + g(1, 1) * u) * v


def sets_for(ext, version):
    """The sets of the maps for a version. A few of version 3 go with those of version 2."""
    old, new = own_sets(ext, 2), own_sets(ext, 3)
    few = old and sum(n for _, _, n in new) < 300
    return old + new * bool(few) if version == 2 else [] if few else new


def later_maps(ext):
    """[(version, part, parts)] of the maps the later tiles need: Mental Omega's map renderer runs out of memory on huge ones."""
    out = []
    for version in (2, 3):
        if tiles := sum(n for _, _, n in sets_for(ext, version)):
            out += [(version, k, 1 + tiles // 1000) for k in range(1 + tiles // 1000)]
    return out


def later_part(ext, version, k, parts):
    sets = sets_for(ext, version)
    total, out, count = sum(n for _, _, n in sets), [], 0
    for s in sets:
        if count * parts // total == k:
            out.append(s)
        count += s[2]
    return out


def file_name(ext):
    return THEATERS[ext][1].lower()


def make(job):
    """job: (theater, 0 for the map of version 1.0's tiles, 1 and up for those with what came later)"""
    ext, later = job
    ini_name, theater, _ = THEATERS[ext]
    version, part, parts = later_maps(ext)[later - 1] if later else (1, 0, 1)
    dist = os.path.join(ROOT, "dist")
    with open(os.path.join(dist, ini_name), encoding="latin-1") as h:
        ini = h.read()
    mixes, sets = [Mix(os.path.join(dist, "expandmo90.mix"))] + MentalOmega().theater(ext), tilesets(ini)
    rng, first, shapes = random.Random(11), {}, {}
    for _, name, count, start in sets:
        if count:
            first.setdefault(name, start)
    space = ext == "lun"                                    # no water there
    kits = [Kit(c) for c in (cliff_kinds(ext, version) if later else CLIFFS[ext] + STRUCTURES.get(ext, []))
            if complete(ext, c.new, None if later else 1)]
    old = own_sets(ext, 1)
    new_tiles = [(p, i) for p, _, n in (later_part(ext, version, part, parts) if later else old) for i in range(1, n + 1)]
    for name, n in [(p, i) for p, _, n in own_sets(ext) for i in range(1, n + 1)] + [t for k in kits for t in k.land + k.water] + [("shore", i) for i in range(1, 43) if not space]:
        t = Tmp(look(mixes, name, n, ext))
        shapes[name, n] = [(c.index % t.w, c.index // t.w, c.height, bool((c.pixels == 0).all())) for c in t.cells]
    f = Terraces(shapes)
    plan = scenes(ext, [k.cliffs for k in kits], version) if later else []
    plan = plan[part::parts]

    # Three showcases per kind of cliff (two without water walls); the bases take two opposite corners.
    shows = len(plan) if later else sum(3 if k.water else 2 for k in kits)
    rows = (4 if shows > 16 else 3 if shows > 6 else 2) if later else 3 if len(kits) > 2 else 2
    columns, slot = -(-(shows + 2) // rows), 90 if space else 80        # slot: half cells across, and rows down
    W = columns * slot // 2 + 8
    bases = (columns - 1, 0), (0, rows - 1)
    order = [(i, j) for j in range(rows) for i in range(columns) if (i, j) not in bases][:shows]

    # The strip of single tiles is laid out first, to know how tall the map has to be.
    strip, dx, dy, line = [], 6, TOP + rows * slot + 6, []

    def end_line():
        nonlocal dx, dy, line
        if line:
            up = max(max(h * 1 - (cx + cy) for cx, cy, h, _ in f.shapes[k]) for k, _ in line)
            deep = max(max(cx + cy for cx, cy, h, _ in f.shapes[k]) for k, _ in line)
            strip.extend((k, x, dy + max(up, 0)) for k, x in line)
            dy += max(up, 0) + deep + 3
        dx, line = 6, []

    for key in new_tiles:
        cells = f.shapes[key]
        left, right = min(cx - cy for cx, cy, _, _ in cells), max(cx - cy for cx, cy, _, _ in cells)
        if dx + right - left + 2 > 2 * W - 8:
            end_line()
        line.append((key, dx - left))
        dx += right - left + 3
    end_line()
    h = dy // 2 + 12
    assert W + h <= 512, (ext, W, h)                        # the engine's limit
    grid = MapGrid(W, h)

    def centre(place):
        x, y = 8 + place[0] * slot + slot // 2, TOP + place[1] * slot + slot // 2
        return grid.at(x, y + (x + y & 1))

    if later:
        for scene, place in zip(plan, order):
            show(f, scene, centre(place), space)
        f.finish()
    else:
        showcases(f, kits, [centre(p) for p in order], space)
    water = first["space"] if space else first[sets[general(ini, "WaterSet")][1]]
    for c, (name, n, cx, cy, level) in f.tiles.items():
        if name == "water":
            # The first three space tiles have different stars; water always uses the first.
            n = random.Random(f"{c[0] // 2},{c[1] // 2}").randrange(3) if space else 0
            grid.cells[c] = [water + n, c[0] % 2 + 2 * (c[1] % 2), level]
        else:
            grid.cells[c] = [first[name] + n - 1, index_of(mixes, name, n, ext, cx, cy), level]
    built = set(f.tiles)
    for (name, n), x, y in strip:
        gx, gy = grid.at(x, y + (x + y & 1))
        lowest = min(c[2] for c in f.shapes[name, n])
        for cx, cy, level, _ in f.shapes[name, n]:
            c = gx + cx, gy + cy
            assert grid.cells.get(c, 0) is None, (name, n, c, grid.cells.get(c))
            grid.cells[c] = [first[name] + n - 1, index_of(mixes, name, n, ext, cx, cy), level - lowest]
            built.add(c)

    # Two bases, each with ore fields that mines keep refilling.
    starts, fields = [centre(b) for b in bases], 0
    busy = set(built)
    for s in starts:
        for i, j in ((-14, 3), (3, -14), (14, 4)):
            c = s[0] + i, s[1] + j
            if any((c[0] + a, c[1] + b) in built or (c[0] + a, c[1] + b) not in grid.cells
                   for a in range(-6, 7) for b in range(-6, 7)):
                continue
            fields += 1
            grid.terrain[c] = f"TIBTRE0{1 + fields % 3}"
            for a in range(-5, 6):
                for b in range(-5, 6):
                    if 0 < a * a + b * b <= 20 + rng.random() * 9:
                        grid.overlay[c[0] + a, c[1] + b] = ORE + rng.randrange(ORE_LOOKS), 11
            busy |= {(c[0] + a, c[1] + b) for a in range(-6, 7) for b in range(-6, 7)}
        busy |= {(s[0] + a, s[1] + b) for a in range(-7, 8) for b in range(-7, 8)}
    assert fields >= 4, fields

    # Concrete cliffs and Urban's grass ones stand on whichever plain ground looks most like their own.
    floors = []
    for kit in kits:
        if kit.new in FLOORED:
            tiles = [s[3] for s in sets if s[1] == paving(mixes, sets, kit, ext)]
            tile = tiles[-1 if kit.new == "lgd" else 0]     # the second dark grass stays as it is next to other sets
            floors.append((tile, [(box, apron) for box, apron, new in f.boxes if new == kit.new]))
    ground(grid, f, ini, sets, busy, rng, floors, 0 if space else TOP + rows * slot, ext == "urb",
           bare=grid.overlay if version == 3 else ())      # rare soil under ore crashes Mental Omega's map renderer
    title = {"ubn": "New Urban"}.get(ext, theater.title())
    path = os.path.join(dist, "maps", f"lowcliffs_{file_name(ext)}{later + 1 if later else ''}.map")
    write_map(path, grid, theater, f"[2] Cliff Showcase {' BCDEFGHIJ'[later] + ' ' if later else ''}({title})", starts)
    seen = {(n, k) for n, k, *_ in f.tiles.values()} & set(new_tiles)
    return (f"{os.path.basename(path)}: {W}x{h}, {len(grid.cells)} cells, {len(new_tiles)} new tiles on show, "
            f"{len(seen)} of them in structures, {fields} ore mines, {len(grid.terrain) - fields} trees, "
            f"{os.path.getsize(path)} bytes")


def paving(mixes, sets, kit, ext="ubn"):
    """File name of the plain ground that looks most like the top of these cliffs."""
    pal = load_palette(find(mixes, f"iso{ext}.pal")).astype(float)
    colour = lambda name, n: pal[Tmp(look(mixes, name, n, ext)).cells[0].pixels].mean(0)
    if kit.cliffs.ground:
        return kit.cliffs.ground
    plain = [s for s in sets if s[2] == 1 and (s[1] == "pvclr" if ext == "lun" else find(mixes, f"{s[1]}01a.{ext}"))]
    inside = kit.land[33 + back_shift(kit.copies)]
    return min(plain, key=lambda s: abs(colour(s[1], 1) - colour(*inside)).sum())[1]


def look(mixes, name, n, ext):
    """A tile's file; some only exist as random variants."""
    return next(d for d in (find(mixes, f"{name}{n:02d}{s}.{ext}") for s in ("", "a")) if d)


_WIDTHS = {}


def index_of(mixes, name, n, ext, cx, cy):
    if (ext, name, n) not in _WIDTHS:
        _WIDTHS[ext, name, n] = Tmp(look(mixes, name, n, ext)).w
    return cy * _WIDTHS[ext, name, n] + cx


def ground(grid, f, ini, sets, busy, rng, floors, trees, urban, base=0, bare=()):
    """Fill what is left: matching ground round the walled showcases, specks of other soil with blended edges, and trees
    down to the given row. base: height of the open ground. bare: cells that get no
    specks."""
    free = {c for c, v in grid.cells.items() if v is None}
    height = {c: f.ground(c) for c in free}
    edge = Ground(5, 4)
    paved = {}
    boxes = [(box, apron, tile) for tile, some in floors for box, apron in some]
    for (x0, y0, x1, y1), apron, tile in sorted(boxes, key=lambda b: b[0][0] - b[0][2]):     # small ones on top
        for x in range(x0, x1):
            for y in range(y0, y1):
                inset = min(x - x0, y - y0, x1 - 1 - x, y1 - 1 - y)
                if (x, y) in free and (height[x, y] > base or apron and inset > 4 * edge(x, y)):
                    paved[x, y] = "concrete"
                    grid.cells[x, y] = [tile, 0, height[x, y]]
    clear = sets[general(ini, "ClearTile")][3]
    kinds, noise = {}, Ground(9, 2)                         # specks of a cell or two, never big patches
    open_ground = {c for c in free if c not in paved and height[c] == base}
    calm = {c for c in open_ground if c not in bare and all((c[0] + i, c[1] + j) in open_ground for i in (-1, 0, 1) for j in (-1, 0, 1))}
    for c in calm:
        a = noise(*c)
        kinds[c] = "Rough" if a > .82 else "Sand" if a < .16 else None
        if urban and kinds[c]:                              # its soil has hard edges; this is cracked pavement
            kinds[c] = "Sand"
    for c in list(kinds):                                   # patches of different soil keep apart
        near = {kinds.get((c[0] + i, c[1] + j)) for i in (-1, 0, 1) for j in (-1, 0, 1)} - {None, kinds[c]}
        if kinds[c] and near:
            kinds[c] = None
    for c in free - set(paved):
        kind = kinds.get(c)
        tile = clear
        if kind:
            mask = sum(bit for bit, (i, j) in ((1, (0, -1)), (2, (1, 0)), (4, (0, 1)), (8, (-1, 0)))
                       if kinds.get((c[0] + i, c[1] + j)) != kind)
            tile = sets[general(ini, f"ClearTo{kind}Lat")][3] + mask if mask else sets[general(ini, f"{kind}Tile")][3]
        grid.cells[c] = [tile, 0, height[c]]
        far = all((c[0] + i, c[1] + j) in open_ground - busy for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))\
            if rng.random() < .015 else False
        if far and grid.screen(*c)[1] // 15 < trees:
            grid.terrain[c] = f"TREE{rng.choice((5, 6, 7, 8, 10, 11, 12, 14, 15)):02d}"


def main():
    os.makedirs(os.path.join(ROOT, "dist", "maps"), exist_ok=True)
    todo = [(e, k) for e in sys.argv[1:] or THEATERS for k in range(len(later_maps(e)) + 1) if k or own_sets(e, 1)]
    for e in sys.argv[1:] or THEATERS:                      # an earlier selection may have needed more maps
        for f in glob.glob(os.path.join(ROOT, "dist", "maps", f"lowcliffs_{file_name(e)}*.map")):
            os.remove(f)
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(make, todo):
            print(line)


if __name__ == "__main__":
    main()
