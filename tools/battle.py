"""Build dist/maps/lowcliffs_rivercrossing.map: a 2v2 for New Urban made with the low cliffs. The river splits the teams, low
bridges cross it, and everything is laid out twice, turned by half a circle."""
import os
import random

from heights import pairs
from maplib import MapGrid, write_map
from mixlib import Mix
from mods import CLIFFS, ROOT, THEATERS, MentalOmega, complete, general, own_sets, tilesets
from pieces import E, N, S, W
from terraces import LevelKit, Terraces, change
from testmap import ORE, ORE_LOOKS, ground, index_of, look, paving
from tmplib import Tmp
from walls import sample_height

EXT, NAME = "ubn", "River Crossing"
SIZE = 116, 112
BANK = 2                                                    # height of the land above the river
RIVER = 5                                                   # half its width
BRIDGES = {-34: "lbw", 0: "lbc", 34: "lbw"}                  # row: tile set of the bridge there


def turned(box):
    return -box[2], -box[3], -box[0], -box[1]


BACK = {E: W, W: E, N: S, S: N}


def layout(f, centre, grass, stone):
    """Everything on the map. Positions count from the centre; the second team gets the first one's turned round."""
    cx, cy = centre
    far = 160
    # Two banks; the river widens in the middle.
    f.regions += [([(cx - far, cy + far), (cx - RIVER, cy + far), (cx - RIVER, cy - far), (cx - far, cy - far)], BANK),
                  ([(cx + RIVER, cy + far), (cx + far, cy + far), (cx + far, cy - far), (cx + RIVER, cy - far)], BANK)]
    f.water = {(x, y) for x in range(cx - RIVER, cx + RIVER) for y in range(cy - far, cy + far)}

    def both(kit, box, ramps):
        for turn in (False, True):
            b = turned(box) if turn else box
            x0, y0, x1, y1 = b[0] + cx, b[1] + cy, b[2] + cx, b[3] + cy
            here = []
            for way, at, width in ramps:                    # at: cells from the side's low end in x or y
                span = (b[2] - b[0]) if way in (E, W) else (b[3] - b[1])
                w, low = (BACK[way], span - at - width - 2) if turn else (way, at)
                # Turn a position along the axis into steps from where the walk round the block enters the side.
                here.append((w, {E: low - 1, N: span - 2 - low - width - 2, W: span - low - width - 2, S: low}[w], width))
            f.block(kit, (x0, y0, x1, y1), BANK, here)

    both(grass[2], (-58, -46, -28, -20), [(E, 12, 6), (N, 8, 6)])          # upper base
    both(grass[2], (-58, 20, -28, 46), [(N, 9, 6), (W, 12, 6)])            # lower base
    both(grass[3], (-24, -18, -12, -6), [(N, 3, 4)])                       # overlooks the middle bridge
    both(stone[1], (-25, 8, -10, 19), [(N, 3, 4), (W, 4, 4)])              # a kerbed square by the river
    both(stone[1], (-60, -12, -38, 12), [(N, 8, 6)])                       # shared expansion
    starts = [(-44, -34), (-44, 33), (43, 33), (43, -34)]
    mines = [(-52, -28), (-34, -40), (-52, 40), (-34, 26), (-54, 0), (-46, -6), (-18, -28), (-18, 28), (-17, 13)]
    return starts, mines


def main():
    ini_name, theater, _ = THEATERS[EXT]
    dist = os.path.join(ROOT, "dist")
    if not all(complete(EXT, p) for p in ("lcn", "lcc", "lxa", "lb")):
        path = os.path.join(dist, "maps", "lowcliffs_rivercrossing.map")
        if os.path.exists(path):                            # its tile numbers would be wrong
            os.remove(path)
        raise SystemExit("River Crossing needs grass and pavement cliffs, mixed pieces and bridges; some are off in features.ini")
    with open(os.path.join(dist, ini_name), encoding="latin-1") as h:
        ini = h.read()
    mixes, sets = [Mix(os.path.join(dist, "expandmo90.mix"))] + MentalOmega().theater(EXT), tilesets(ini)
    first = {}
    for _, name, count, start in sets:
        if count:
            first.setdefault(name, start)
    shapes = {}
    for name, _, count in own_sets(EXT):
        for i in range(1, count + 1):
            t = Tmp(look(mixes, name, i, EXT))
            shapes[name, i] = [(c.index % t.w, c.index // t.w, c.height, bool((c.pixels == 0).all())) for c in t.cells]
    f = Terraces(shapes)
    f.grid = grid = MapGrid(*SIZE)
    cx, cy = grid.at(SIZE[0], SIZE[1] + (SIZE[0] + SIZE[1] & 1))
    grass, stone = ({n: LevelKit(c, n) for n in (1, 2, 3)} for c in CLIFFS[EXT])
    starts, mines = layout(f, (cx, cy), grass, stone)
    f.heights = sample_height(f.regions)

    # The river's walls, pavement round each bridge.
    top = min(y for x, y in grid.cells if x == cx - RIVER - 1) - 2, min(y for x, y in grid.cells if x == cx + RIVER) - 2
    end = max(y for x, y in grid.cells if x == cx - RIVER) + 3, max(y for x, y in grid.cells if x == cx + RIVER) + 3
    for row, name in BRIDGES.items():
        x, y = cx - RIVER - 1, cy + row - 2
        f.boxes.append(((x - 13, y - 3, cx + RIVER + 14, y + 8), True, "lcc"))
        f.bridge(name, x, y, "water")
    for x, way, a, b in ((cx - RIVER, N, end[0], top[0]), (cx + RIVER, S, top[1], end[1])):
        kits, fixed, pair = [(0, grass[2])], {}, pairs(EXT)[0]
        for row in sorted(BRIDGES, reverse=way is N):       # five rows are the bridge's; its walls are pavement
            low = cy + row - 2
            s = a - low - 5 if way is N else low - a
            fixed[s - 6], fixed[s + 9] = change(pair, 2, way, 0, True), change(pair, 2, way, 1, True)
            kits += [(s - 4, stone[2]), (s, None), (s + 5, stone[2]), (s + 9, grass[2])]
        f.run([(x, a), (x, b)], 0, kits, fixed, True, False)
    f.finish()

    water = first[sets[general(ini, "WaterSet")][1]]
    for c, (name, n, x, y, level) in f.tiles.items():
        if c in grid.cells:
            grid.cells[c] = [water, c[0] % 2 + 2 * (c[1] % 2), level] if name == "water" else \
                [first[name] + n - 1, index_of(mixes, name, n, EXT, x, y), level]
    starts = [(cx + x, cy + y) for x, y in starts]
    mines = [(cx + s * x - (s < 0), cy + s * y - (s < 0)) for x, y in mines for s in (1, -1)]
    rng, busy = random.Random(4), set(f.tiles)
    for k, (x, y) in enumerate(mines):
        around = [(x + a, y + b, a * a + b * b) for a in range(-6, 7) for b in range(-6, 7)]
        level = f.ground((x, y))
        assert (x, y) not in f.tiles, (x - cx, y - cy)
        grid.terrain[x, y] = f"TIBTRE0{1 + k % 3}"
        for a, b, d in around:
            if 0 < d <= 18 + rng.random() * 9 and (a, b) in grid.cells and (a, b) not in f.tiles and f.ground((a, b)) == level:
                grid.overlay[a, b] = ORE + rng.randrange(ORE_LOOKS), 11
        busy |= {(a, b) for a, b, _ in around}
    for x, y in starts:
        assert all((x + a, y + b) in grid.cells and (x + a, y + b) not in f.tiles for a in range(-4, 5) for b in range(-4, 5))
        busy |= {(x + a, y + b) for a in range(-8, 9) for b in range(-8, 9)}
    pavement = next(s[3] for s in sets if s[1] == paving(mixes, sets, stone[2]))
    ground(grid, f, ini, sets, busy, rng, [(pavement, [(b, a) for b, a, _ in f.boxes])], 2 * SIZE[1], False, BANK)
    path = os.path.join(dist, "maps", "lowcliffs_rivercrossing.map")
    write_map(path, grid, theater, f"[4] {NAME} (Low Cliffs)", starts, False)
    print(f"{os.path.basename(path)}: {SIZE[0]}x{SIZE[1]}, {len(starts)} players, {len(mines)} ore mines, "
          f"{len({v[:2] for v in f.tiles.values()})} different tiles")


if __name__ == "__main__":
    main()
