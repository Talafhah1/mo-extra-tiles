"""Cliffs on the ground that map makers paint. A tile name such as cliff@pvclr stands for Mental Omega's cliff tile with that
ground (pvclr01) on top and at the foot.

Urban has the same walls once on pavement and once on grass, so whatever differs between the two is ground. All other stone and
brick walls are shaped like these, in every theater. On natural cliffs whatever is green is ground."""
import numpy as np

from decor import BRICK, CAVE, CAVE_B, shapes_of
from lower import CX, CY, HALF, SPOT, Part, pack
from tmplib import Tmp

PAVED, GRASSY = "cliff", "gliff"
LEVEL_LIPS, MISSING = range(9, 15), 2                        # see _whole_lip
BEACH = {23: 1, 24: 12, 25: 12, 26: 12, 27: 12, 28: 21}     # water tiles past the 22nd: the land tile with the same top
AT = np.full((CY, CX), -1)                                  # number of the diamond's pixel nearest to a place in its box
AT[SPOT[:, 0], SPOT[:, 1]] = np.arange(len(SPOT))
for _y, _x in np.argwhere(AT < 0):
    AT[_y, _x] = ((SPOT - (_y, _x)) ** 2).sum(1).argmin()


def spots(rows, cols, level=0):
    """Pixels of a ground tile for places on the screen, counted from a tile's corner, on ground of some height."""
    a, b = (cols + .5) / (CX // 2) - 1, (rows + .5) / HALF + level
    u, v = ((b + a) / 2) % 1, ((b - a) / 2) % 1
    return AT[np.clip(HALF * (u + v), 0, CY - 1).astype(int), np.clip(CX / 2 * (1 + u - v), 0, CX - 1).astype(int)]


def _filled(m):
    """A mask with the few pixels added that happen to have one colour on both grounds."""
    pad = np.pad(m, 1).astype(int)
    near = sum(pad[i:i + m.shape[0], j:j + m.shape[1]] for i in range(3) for j in range(3))
    return m | (near >= 5)


def _square(pixels):
    out = np.zeros((CY, CX), pixels.dtype)
    out[SPOT[:, 0], SPOT[:, 1]] = pixels
    return out


def _masks(get, shape):
    """[(cell, mask of its ground pixels, mask of its overhang)] of Urban's land cliff of a shape, see decor.py."""
    letter, n = ("", shape) if isinstance(shape, int) and shape <= 40 else ("z", "oxxi".index(shape) + 1) \
        if isinstance(shape, str) else ("c", shape - 40)
    out = []
    for c, d in zip(Tmp(get(PAVED + letter, n)).cells, Tmp(get(GRASSY + letter, n)).cells):
        flat = _filled(_square(c.pixels != d.pixels))[SPOT[:, 0], SPOT[:, 1]]
        out.append((c, flat, None if c.extra is None else _filled(c.extra != d.extra) & (c.extra > 0)))
    return _whole_lip(out) if n in LEVEL_LIPS and not letter else out


def _whole_lip(cells):
    """The walls that face straight down have a thinner lip on grass: the rows it lacks are no ground."""
    first = {}                                              # per column, where the lip on grass begins
    places = []
    for c, flat, over in cells:
        y, x = c.y - HALF * c.height, c.x
        places.append((SPOT[:, 0] + y, SPOT[:, 1] + x, flat, np.full(len(SPOT), c.height > 0)))
        if over is not None:
            r, k = np.nonzero(c.extra)
            places.append((r + c.ey - HALF * c.height, k + c.ex, over[r, k], np.ones(len(r), bool)))
    for ys, xs, ground, top in places:
        for y, x in zip(ys[top & ~ground], xs[top & ~ground]):
            first[x] = min(first.get(x, y), y)
    rim, out = int(np.median(list(first.values()))), []
    lip = lambda y: (y >= rim - MISSING) & (y < rim)
    for c, flat, over in cells:
        y = c.y - HALF * c.height
        if over is not None:
            over = over & ~lip(np.arange(over.shape[0]) + c.ey - HALF * c.height)[:, None]
        out.append((c, flat & ~lip(SPOT[:, 0] + y), over))
    return out


def _picture(cells):
    """What is ground in a tile, as a picture from its topmost pixel on. cells: from _masks."""
    is_ground, shown = np.zeros((2, 400, 600), bool)
    for c, flat, over in cells:
        y, x = c.y - HALF * c.height + 100, c.x + 200
        if c.height:
            is_ground[SPOT[flat, 0] + y, SPOT[flat, 1] + x] = shown[SPOT[:, 0] + y, SPOT[:, 1] + x] = True
        if over is not None:
            area = np.s_[c.ey - HALF * c.height + 100:, c.ex + 200:]
            r, k = np.nonzero(c.extra)
            shown[area][r, k] = True
            if not c.height:                                # below the wall lies the foot, not the top
                wall = (c.extra > 0) & ~over
                over = over & (np.cumsum(wall[::-1], 0)[::-1] > 0)
            is_ground[area][over.nonzero()] = True
    r = int(shown.any(1).argmax())
    return is_ground, (r, int(shown[r].argmax()))


# Tiles shaped like Urban's cliffs. {(theater, set): shapes of its tiles, or for caves of the wall they are in}
_SNOW = shapes_of(3, False, 63)
SHAPES = {("sno", "cliffp"): _SNOW[:39], ("sno", "cliffq"): _SNOW[39:], ("sno", "wclifp"): _SNOW[:39],
          ("sno", "wcavep"): CAVE * 2, ("sno", "wcveep"): CAVE_B * 2, ("urb", "rgiff"): BRICK * 2, ("urb", "wrgiff"): BRICK,
          ("urb", "wcave"): CAVE, ("urb", "wcavee"): CAVE_B, ("ubn", "wcavep"): CAVE + CAVE_B}
# Ends of waterfalls laid out like Urban's: {(theater, set): {number: Urban's (set, number)}}
_PLANKS = [("w-a-", 1), ("w-a-", 4), ("w-b-", 1), ("w-b-", 4)]
_BANKS = [("w-e-", n) for n in (1, 2, 3, 4)]
FALLS = {("urb", f): {n: (f, n) for n in (1, 2, 3, 4)} for f in ("w-a-", "w-b-", "w-e-")} | {
    ("ubn", "w-e-"): dict(zip((17, 18, 19, 20, 1, 4, 5, 8), _PLANKS + _BANKS)),
    ("sno", "w-e-"): dict(zip((1, 4, 5, 8), _PLANKS))}
NATURAL = {("tem", "cliff"), ("tem", "wcliff"), ("ubn", "cliffx"), ("ubn", "wclifx")} | {
    (e, f) for e in ("tem", "ubn") for f in ("w-a-", "w-b-", "wcave", "wcavee")}
BRICKS = {"brickg": (0, "gliff"), "brickp": (14, "cliff"), "wbrick": (0, None)}     # red brick in the order of the 40-tile sets
PLAIN = {"urb": "clear", "ubn": "clerx", "sno": "pvclr"}    # the pavement that plain slopes are made of


def bricks(name, n):
    """(set, number) of a tile of the red brick sets above."""
    shift, backs = BRICKS[name]
    if n > 22:
        return backs, n
    alike = {4: 3, 6: 5, 7: 5, 9: 10, 11: 10, 13: 12, 14: 12, 16: 15, 17: 15, 20: 19}
    return "wrgiff" if name == "wbrick" else "rgiff", BRICK.index(alike.get(n, n)) + 1 + shift


def _moved(cells, masks):
    """Masks of Urban's tile handed to the cells of another one that is laid out the same."""
    source, out = {(c.x, c.y, c.height > 0): m for m in masks for c in m[:1]}, []
    for c in cells:
        d, flat, over = source[c.x, c.y, c.height > 0]
        mine = None if c.extra is None else np.zeros(c.extra.shape, bool)
        if mine is not None and over is not None:
            r, k = np.nonzero(over)
            r, k = r + d.ey - c.ey, k + d.ex - c.ex
            ok = (r >= 0) & (k >= 0) & (r < mine.shape[0]) & (k < mine.shape[1])
            mine[r[ok], k[ok]] = True
            mine &= c.extra > 0
        out.append((c, flat, mine))
    return out


def _on_top(cells, shape, urban):
    """Masks for walls in water, where only the top is ground: that of the land wall, laid over the tile's topmost pixel."""
    top, (r0, k0) = _picture(_masks(urban, shape))
    none = np.zeros(len(SPOT), bool)
    _, (r1, k1) = _picture([(c, none, None if c.extra is None else c.extra < 0) for c in cells])
    out = []
    for c in cells:
        y, x, over = c.y - HALF * c.height + 100 + r0 - r1, c.x + 200 + k0 - k1, None
        flat = top[SPOT[:, 0] + y, SPOT[:, 1] + x] if c.height else none
        if c.extra is not None:
            r, k = np.mgrid[:c.extra.shape[0], :c.extra.shape[1]]
            over = top[r + c.ey - HALF * c.height + 100 + r0 - r1, k + c.ex + 200 + k0 - k1] & (c.extra > 0)
        out.append((c, flat, over))
    return out


def _most(m):
    pad = np.pad(m, 1).astype(int)
    return sum(pad[i:i + m.shape[0], j:j + m.shape[1]] for i in range(3) for j in range(3)) >= 5


def _green(cells, palette, banks=False):
    """Masks for natural cliffs. banks: the sand along a river is ground as well. Moss on a wall is green too, but lies lower than the grass on top."""
    rgb = palette.astype(float)
    grass, out = (rgb[:, 1] >= rgb[:, 0] * .93) & (rgb[:, 1] > rgb[:, 2] * 1.15), []
    flat = grass | banks & (rgb[:, 1] > rgb[:, 0] * .77) & (rgb.mean(1) > 125) & (rgb[:, 0] >= rgb[:, 2])
    for c in cells:
        over = None
        if c.extra is not None:
            low = np.arange(c.extra.shape[0]) + c.ey - c.y >= -40
            over = _most(grass[c.extra] & (c.extra > 0)) & (c.extra > 0)
            if not c.height:
                over[low] = False
        out.append((c, _most(_square(flat[c.pixels]))[SPOT[:, 0], SPOT[:, 1]], over))
    return out


def _by_colour(cells, palette, planked=None):
    """Masks for the ends of Urban's waterfalls: pavement is a little yellow, unlike kerbs, and lighter than planks.
    planked: cells of the same end with planks. It has no kerb between grass and pavement, so that one becomes ground."""
    y0, x0 = min(c.y for c in cells) - 2, min(c.x for c in cells) - 4
    shape = max(c.y for c in cells) - y0 + CY + 2, max(c.x for c in cells) - x0 + CX + 4
    pic, seen = np.zeros((*shape, 3)), np.zeros((*shape, 1))
    for c in cells:
        pic[c.y - y0 + SPOT[:, 0], c.x - x0 + SPOT[:, 1]] = palette[c.pixels]
        seen[c.y - y0 + SPOT[:, 0], c.x - x0 + SPOT[:, 1]] = 1
    moves = [(i, j) for i in (-1, 0, 1) for j in range(-2, 3)]
    r, g, b = np.moveaxis(sum(np.roll(pic, m, (0, 1)) for m in moves) /
                          np.maximum(sum(np.roll(seen, m, (0, 1)) for m in moves), 1), 2, 0)
    plank = (pic[..., 0] - pic[..., 2] > 45) | (pic.mean(2) < 90)
    ground = (g > r * 1.04) & (g > b * 1.35) | (r - b > 9) & (r - b < 48) & ((r + g + b) / 3 > 95) & ~plank
    for _ in range(2):                                      # dark specks in the pavement; gaps between planks stay
        pad = np.pad(ground, 1).astype(int)
        ground = ground | (sum(pad[i:i + shape[0], j:j + shape[1]] for i in range(3) for j in range(3)) >= 7)
    out = [(c, ground[c.y - y0 + SPOT[:, 0], c.x - x0 + SPOT[:, 1]], None if c.extra is None else c.extra < 0) for c in cells]
    if not planked:
        return out
    done = []
    for (c, flat, over), (d, other, _) in zip(out, _by_colour(planked, palette)):
        assert (c.x, c.y, c.height) == (d.x, d.y, d.height)
        a, b = palette[c.pixels].astype(float), palette[d.pixels].astype(float)
        kerb = (np.abs(a[:, 0] - a[:, 2]) < 25) & (a.mean(1) > 110)
        done.append((c, flat | kerb & (other | (b[:, 0] - b[:, 2] > 25)), over))
    return done


def _ground_of(ext, name, n, cells, urban, palettes):
    if (ext, name) in NATURAL:
        masks = _green(cells, palettes[ext], name[1] == "-")
        return masks if name[0] != "w" or name[1] == "-" else [(c, f & (c.height > 0), o) for c, f, o in masks]
    if (ext, name) in FALLS:
        name, n = FALLS[ext, name][n]
        planked = Tmp(urban(*_PLANKS[n - 1])).cells if name == "w-e-" else None
        return _moved(cells, _by_colour(Tmp(urban(name, n)).cells, palettes["urb"], planked))
    shape = SHAPES[ext, name][n - 1] if (ext, name) in SHAPES else BEACH.get(n, n) if name[0] == "w" else n
    return _on_top(cells, shape, urban) if name[0] == "w" else _moved(cells, _masks(urban, shape))


def regrounded(t, name, n, ground):
    """TMP bytes of a cliff tile with another ground. t: port.Theater; ground: file name."""
    data, texture = t.get(name, n), Tmp(t.get(ground, 1)).cells[0].pixels
    if name in BRICKS:
        name, n = bricks(name, n)
    tile = Tmp(data)
    cells = []
    for c, flat, over in _ground_of(t.ext, name, n, tile.cells, t.urban, t.frames.palettes):
        spot = c.index % tile.w, c.index // tile.w
        p, hang = Part(data, spot), []
        if p.extra:
            ex, ey, art, z = p.extra
            r, k = np.nonzero(over)
            art = art.copy()                                # only ground on top of the wall shows in an overhang
            art[r, k] = texture[spots(r + c.ey - HALF * c.height, k + c.ex, 4)]
            hang = [(ex, ey, art, z)]
        cells.append((spot, c.height, p.head, np.where(flat, texture, p.pixels), p.depth, hang))
    return pack(cells, tile.w, tile.h)


def sloped(get, name, n, ground, palette, plain="clear"):
    """A plain slope covered with another ground, as bright as it is on pavement."""
    data, texture = get(name, n), Tmp(get(ground, 1)).cells[0].pixels
    t = Tmp(data)
    c, p = t.cells[0], Part(data, (0, 0))
    bright = lambda q: palette[q[q > 0]].astype(float).mean()
    light = bright(c.pixels) / bright(Tmp(get(plain, 1)).cells[0].pixels)
    used = np.unique(texture)
    want = palette[used].astype(float) * light
    miss = ((want[:, None] - palette[None, 1:].astype(float)) ** 2).sum(2)
    if plain != "clear":                                    # these palettes lack some shades: rather miss the light than the hue
        tone = lambda rgb: rgb / np.maximum(rgb.sum(-1, keepdims=True), 1)
        miss += 1e6 * ((tone(want)[:, None] - tone(palette[None, 1:].astype(float))) ** 2).sum(2)
    near = miss.argmin(1) + 1

    def paint(art, x0, y0):
        r, k = np.nonzero(art)
        a, b, out = (k + x0 + .5) / (CX // 2) - 1, (r + y0 + .5) / HALF, art.copy()
        if c.ramp == 4:                                     # the point of the slope that shows there
            y = (b + 1 - a) / 3
            x = y + a
        elif c.ramp == 3:
            x = (b + 1 + a) / 3
            y = x - a
        elif c.ramp == 1:
            y = b
            x = y + a
        else:
            x = b
            y = x - a
        spot = spots(HALF * (x % 1 + y % 1) - .5, CX / 2 * (1 + x % 1 - y % 1) - .5)
        out[r, k] = near[np.searchsorted(used, texture[spot])]
        return out
    px = paint(_square(p.pixels), 0, 0)[SPOT[:, 0], SPOT[:, 1]]
    hang = [(p.extra[0], p.extra[1], paint(p.extra[2], p.extra[0], p.extra[1]), p.extra[3])] if p.extra else []
    return pack([((0, 0), c.height, p.head, px, p.depth, hang)], 1, 1)
