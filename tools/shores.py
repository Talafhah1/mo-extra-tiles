"""Natural shorelines for the grounds that Mental Omega has none for: 40 pieces each, numbered like its own.

Every ground meets the water in its own way. Grass keeps a thin earth bank, paving runs down to the water and ends in whole
slabs or stones, soil turns to wet mud, sand to shallows, snow to broken ice. The outlines
come from Mental Omega's own shorelines."""
import numpy as np

from features import switches
from lower import SPOT, Part, pack
from mods import find, variants
from stones import dry_stones, find_stones, usual_edge
from tmplib import Tmp, load_palette

COUNT = 40                                                  # its last two are big ready-made ones
OWN = "shore"                                               # Mental Omega's set in every theater
LAYOUT = "tem"                                              # Urban has two water cells of piece 13 down as land
# (ground, kind of edge, name); only ever append
_SHORES = {
    "tem": "clear bank Grass; ruff bank Dark Grass; sandy mud Ground; pvclr paved Pavement",
    "sno": "clear ice Snow; ruff bank Grass; sandy ice Dirt; pvclr paved Pavement; pvred stones Red Pavement",
    "urb": "clear paved Pavement; ruff mud Soil; pvclr stones Red Pavement; pvdrk paved Dark Pavement; clay mud Clay; "
           "altgr bank Dry Grass; talgr bank Tall Grass",
    "ubn": "clear bank Grass; ruff bank Dark Grass; sandy mud Ground; dirt mud Soil; pvclr stones Red Pavement; "
           "clerx paved Pavement; pvdrk paved Dark Pavement; pvclrx paved Alt Pavement; altgr bank Alt Grass",
    "des": "clear beach Dune Sand; ruff bank Dark Grass; sandy beach Ground; dirt mud Soil; xruff bank Grass; "
           "clerx paved Pavement C; wpvclr paved Dark Pavement",
    "lun": "",
}
SHORES = {ext: [(f"ls{'abcdefghijklmnopqrstuvwxyz'[i]}", *s.split(None, 2)) for i, s in enumerate(text.split(";")) if s.strip()]
          for ext, text in _SHORES.items()}
SECTION = """[TileSet{n:04d}]
SetName={name}
FileName={file}
TilesInSet={count}
MarbleMadness={frame}
LowRadarColor=30,30,40
HighRadarColor=30,30,40
AllowBurrowing=false
AllowTiberium=false

"""
SLABS = 4                                                   # along each side of a cell
EARTH = np.array([92, 66, 44.])
ROUGH = 14                                                  # how units move on the land of Mental Omega's shorelines


def shore_sets(ext):
    """[(file prefix, set name, count)] of the shorelines to build."""
    return [(p, f"{name} Shorelines", COUNT) for p, _, _, name in SHORES[ext]] if switches(ext)["Shorelines"] else []


def _box(a, r):
    """Mean over a square around each pixel."""
    k = 2 * r + 1
    p = np.pad(a, r, mode="edge").astype(float)
    c = np.pad(p.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / k / k


def _despeckled(m, ok, least):
    """A mask without islands and holes of fewer pixels than this."""
    m, seen, (h, w) = m.copy(), ~ok, m.shape
    for y, x in np.argwhere(ok):
        if seen[y, x]:
            continue
        seen[y, x], some = True, [(y, x)]
        for a, b in some:
            for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if 0 <= c < h and 0 <= d < w and not seen[c, d] and m[c, d] == m[y, x]:
                    seen[c, d] = True
                    some.append((c, d))
        if len(some) < least:
            for a, b in some:
                m[a, b] = ~m[a, b]
    return m


def _distance(m, ok):
    """Pixels to the edge of a mask, rows counted double; negative inside it."""
    edge = np.zeros_like(m)
    for a, b in ((0, 1), (1, 0)):
        s, t = np.s_[:m.shape[0] - a, :m.shape[1] - b], np.s_[a:, b:]
        d = (m[s] != m[t]) & ok[s] & ok[t]
        edge[s] |= d
        edge[t] |= d
    p, q, out = np.argwhere(edge), np.argwhere(ok), np.full(m.shape, 99.)
    if len(p):
        gap = (q[:, None] - p[None]) * np.array([2, 1])
        out[q[:, 0], q[:, 1]] = np.sqrt((gap ** 2).sum(2).min(1))
    return np.where(m, -out, out)


def _cell_noise():
    """0 to 1 for the pixels of a cell; repeats from cell to cell, so pieces join."""
    rng, out = np.random.default_rng(7), 0
    a, b = (SPOT[:, 1] + .5) / 30, (SPOT[:, 0] + .5) / 15
    u, v = (b + a) / 2 % 1, (b - a) / 2 % 1
    for n, weight in ((3, .45), (6, .35), (12, .2)):
        g = rng.random((n, n))
        i, j = (u * n).astype(int), (v * n).astype(int)
        f, h = u * n - i, v * n - j
        at = lambda p, q: g[p % n, q % n]
        out = out + weight * ((at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - h) +
                              (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * h)
    return np.clip((out - .5) * 1.7 + .5, 0, 1)


def _slab_grid():
    """(row, column, whether it is a joint) for the pixels of a cell, along its paving."""
    a, b = (SPOT[:, 1] + .5) / 30, (SPOT[:, 0] + .5) / 15
    u, v = (np.clip(w / 2 * SLABS, 0, SLABS - .01) for w in (b + a - 1, b - a + 1))
    return u.astype(int), v.astype(int), (u % 1 < .13) | (v % 1 < .13)


NOISE, (ROW, COLUMN, JOINT) = _cell_noise(), _slab_grid()


class Piece:
    """One of Mental Omega's shoreline tiles as a picture."""

    def __init__(self, data):
        t = Tmp(data)
        self.w, self.h = t.w, t.h
        shape = (t.w + t.h) * 15 + 2, (t.w + t.h) * 30
        self.pixels, self.ok, self.cells = np.zeros(shape, int), np.zeros(shape, bool), []
        for c in t.cells:
            x, y = c.index % t.w, c.index // t.w
            at = SPOT[:, 0] + 15 * (x + y), SPOT[:, 1] + 30 * (x - y + t.h - 1)
            self.pixels[at], self.ok[at] = c.pixels, True
            self.cells.append(((x, y), at, Part(data, (x, y))))

    def smooth(self, a, r):
        """Mean over a square, of the tile's own pixels only."""
        return _box(a * self.ok, r) / np.maximum(_box(self.ok * 1., r), .05)

    def spread(self, per_cell):
        """A picture from the 900 values of each cell."""
        first = per_cell[0]
        out = np.zeros(self.ok.shape, first.dtype)
        for (_, at, _), v in zip(self.cells, per_cell):
            out[at] = v
        return out


def grounds(mixes, ext, name):
    return [Part(d, (0, 0)) for _, d in variants(mixes, f"{name}01", ext)]


def waters(mixes, ext):
    """[{cell: pixels}] of the plain water tiles."""
    tiles = [Tmp(d) for d in (find(mixes, f"water{i:02d}.{ext}") for i in range(1, 5)) if d]
    return [{(c.index % t.w, c.index // t.w): c.pixels for c in t.cells} for t in tiles]


class Source:
    """The shorelines of one theater, and its colours."""

    def __init__(self, mo, ext):
        self.ext, self.mixes = ext, mo.theater(ext)
        self.palette = load_palette(find(self.mixes, f"iso{ext}.pal")).astype(float)
        self.pieces = [Piece(find(self.mixes, f"{OWN}{i:02d}.{ext}")) for i in range(1, COUNT + 1)]
        self.water = waters(self.mixes, ext)

    def outlines(self):
        """[(grass, water)] masks; between them lies the earth bank. For Urban, whose shorelines are of grass."""
        rgb = self.palette
        alike = np.exp(-((rgb[:, None] - rgb[None]) ** 2).sum(2) / 160)
        score = lambda px: np.log(alike @ (np.bincount(px, minlength=256) / len(px)) + 1e-3)
        diff = score(np.concatenate([p.pixels for p in grounds(self.mixes, self.ext, "green")])) - \
            score(np.concatenate([px for w in self.water for px in w.values()]))
        brown = (rgb[:, 0] > rgb[:, 1] + 4) & (rgb[:, 0] > rgb[:, 2])
        out = []
        for p in self.pieces:
            d, b = diff[p.pixels] * p.ok, brown[p.pixels] * p.ok
            land = _despeckled((p.smooth(d - 3 * b, 2) > 0) & p.ok, p.ok, 120)
            wet = _despeckled((p.smooth(-d - 4 * b, 1) > 1.5) & p.ok & ~land, p.ok, 60) & ~land
            out.append((land, wet))
        return out


def _slabs(p, wet):
    """(mask of the square slabs that stay dry, mask of the joints, a number from 0 to 1 for each slab) of a piece."""
    dry, level = ~wet & p.ok, np.random.default_rng(11).random((SLABS, SLABS))
    out = np.zeros_like(dry)
    for _, (ys, xs), _ in p.cells:
        slab = ROW * SLABS + COLUMN
        kept = np.bincount(slab, dry[ys, xs], SLABS ** 2) / np.maximum(np.bincount(slab, minlength=SLABS ** 2), 1) > .5
        out[ys, xs] = kept[slab]
    return out, p.spread([JOINT] * len(p.cells)), p.spread([level[ROW, COLUMN]] * len(p.cells))


def _paved(p, out, joint, level, g, w, dark_joints, side):
    """Whole slabs or stones down to the water, their dark side, and sunken ones that fade out. side: shades of the dark side,
    a row of pixels each, from the top down."""
    d, face = _distance(out, p.ok), np.zeros(out.shape)
    for step, dark in reversed(list(enumerate(side, 1))):
        up = np.zeros_like(out)
        up[step:] = out[:-step]
        face = np.where(up & ~out, dark, face)
    sunk = np.where(joint, .1, .3 + .3 * level) * np.clip(1.15 - d / 26, 0, 1)
    sunk = np.where(d > 26, 0, sunk)[..., None]
    top = g * np.where((d > -dark_joints) & joint, .72, 1.)[..., None]
    return np.where(out[..., None], top, np.where(face[..., None] > 0, g * face[..., None], g * .7 * sunk + w * (1 - sunk)))


def _mud(p, land, wet, g, w):
    n = p.spread([NOISE] * len(p.cells))
    dry = _despeckled(land | (~wet & (n > .35) & p.ok), p.ok, 60)
    d = _distance(dry, p.ok)
    damp = np.clip(1 + (d + (n - .5) * 8) / 16, 0, 1)[..., None]
    sunk = np.clip(.75 - d / 20 + (n - .5) * .4, 0, .8)[..., None]
    return np.where(dry[..., None], g * (1 - .42 * damp), g * .5 * sunk + w * (1 - sunk))


def _bank(p, land, wet, g, w, own):
    d = _distance(wet, p.ok)
    bank, cloud = np.clip(.35 + d / 6, .35, 1)[..., None], np.clip(.4 + d / 9, 0, .4)[..., None]
    return np.where(land[..., None], g, np.where(wet[..., None], w * (1 - cloud) + EARTH * cloud * .9, own * bank + w * (1 - bank)))


def _borrowed(p, g, own, ice, plain):
    """Mental Omega's own shallows or broken ice, out to a ragged line on the new ground."""
    n, blue = p.spread([NOISE] * len(p.cells)), own[..., 2] - own[..., 0]
    sea = _despeckled((p.smooth(blue, 2) > (70 if ice else 4)) & p.ok, p.ok, 150 if ice else 25)
    d = _distance(sea, p.ok)
    keep = np.clip(((13 + n * 20 - d) / 5) if ice else ((11 + n * 13 - d) / 6), 0, 1)
    if ice:                                                 # only the cracks and floes, not the plain ice between them
        keep = np.where(np.abs(own - plain).max(-1) < 26, 0, keep)
    return own * keep[..., None] + g * (1 - keep[..., None])


def shoreline(mo, ext, number):
    """{file name: bytes} of one shoreline."""
    prefix, name, kind, _ = SHORES[ext][number]
    borrowed = kind in ("beach", "ice")
    src = Source(mo, ext if borrowed else "urb")
    mixes = mo.theater(ext)
    palette = load_palette(find(mixes, f"iso{ext}.pal")).astype(float)
    parts, water, rng = grounds(mixes, ext, name), waters(mixes, ext)[0], np.random.default_rng(3)
    wide, high = (1 + max(c[i] for c in water) for i in (0, 1))
    plain = src.palette[np.concatenate([q.pixels for q in grounds(src.mixes, src.ext, "green")])].mean(0)
    kinds = [{spot: part.head for spot, _, part in p.cells} for p in Source(mo, LAYOUT).pieces]
    if kind == "stones":
        middles = find_stones(np.mean([palette[q.pixels] @ [.3, .59, .11] for q in parts], 0))
        land = {k: spots for k, (_, _, spots) in shapes(mo).items()}
        usual = usual_edge(src.pieces, [wet for _, wet in src.outlines()], land)
    masks, out = [None] * COUNT if borrowed else src.outlines(), {}
    for k, (p, mask) in enumerate(zip(src.pieces, masks), 1):
        looks = [parts[i] for i in rng.integers(len(parts), size=len(p.cells))]
        ground = p.spread([q.pixels for q in looks])
        sea = p.spread([water[x % wide, y % high] for (x, y), _, _ in p.cells])
        g, w, own = palette[ground], palette[sea], src.palette[p.pixels]
        if borrowed:
            rgb = _borrowed(p, g, own, kind == "ice", plain)
        elif kind == "paved":
            rgb = _paved(p, *_slabs(p, mask[1]), g, w, 6, (.33, .36, .4, .45, .5))
        elif kind == "stones":
            rgb = _paved(p, *dry_stones(p, mask[1], middles, land[k], usual), g, w, 3, (.35, .41, .48))
        else:
            rgb = _mud(p, *mask, g, w) if kind == "mud" else _bank(p, *mask, g, w, own)
        px, spots = np.zeros(p.ok.shape, int), np.nonzero(p.ok)
        noisy = np.clip(rgb[spots] + np.random.default_rng(k).normal(0, 3, (len(spots[0]), 1)), 0, 255)
        px[spots] = ((palette[None, 1:] - noisy[:, None]) ** 2).sum(2).argmin(1) + 1
        for art, look in ((ground, g), (sea, w)):           # what is not changed stays exactly as it is
            same = p.ok & (np.abs(rgb - look).sum(-1) < .01)
            px[same] = art[same]
        cells = []
        for (at, where, own_part), look in zip(p.cells, looks):
            head = kinds[k - 1][at]
            head = bytearray(look.head if head[41] == ROUGH else head)                      # on land units move as on this ground
            some = px[where].astype(np.uint8)
            for side, half in enumerate((SPOT[:, 1] < 30, SPOT[:, 1] >= 30)):               # radar colours
                head[43 + 3 * side:46 + 3 * side] = palette[some[half]].mean(0).round().astype(np.uint8).tobytes()
            cells.append((at, 0, head, some, own_part.depth, []))
        out[f"{prefix}{k:02d}.{ext}"] = pack(cells, p.w, p.h)
    return out


def shapes(mo):
    """{number: (width, height, {cell: whether it is land})} of the pieces."""
    out = {}
    for i in range(1, COUNT + 1):
        t = Tmp(find(mo.theater(LAYOUT), f"{OWN}{i:02d}.{LAYOUT}"))
        out[i] = t.w, t.h, {(c.index % t.w, c.index // t.w): c.terrain == ROUGH for c in t.cells}
    return out
