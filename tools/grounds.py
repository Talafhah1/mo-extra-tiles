"""Urban's cliffs on the ground that map makers paint: LAT Pavement, LAT Urban Grass and LAT Red Pavement. A tile name such
as cliff@pvclr stands for Mental Omega's cliff tile with that ground (pvclr01) on top and at the foot.

Mental Omega draws the same walls once on pavement and once on grass, so whatever differs between the two is ground."""
import numpy as np

from lower import CX, CY, HALF, SPOT, Part, pack
from tmplib import Tmp

PAVED, GRASSY = "cliff", "gliff"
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


def _masks(get, n):
    """[(cell, mask of its ground pixels, mask of its overhang)] of a land cliff."""
    out = []
    for c, d in zip(Tmp(get(PAVED, n)).cells, Tmp(get(GRASSY, n)).cells):
        flat = _filled(_square(c.pixels != d.pixels))[SPOT[:, 0], SPOT[:, 1]]
        out.append((c, flat, None if c.extra is None else _filled(c.extra != d.extra) & (c.extra > 0)))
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


def regrounded(get, name, n, ground):
    """TMP bytes of a cliff tile of Urban with another ground. get(name, n): Mental Omega's tiles; ground: file name."""
    data, texture = get(name, n), Tmp(get(ground, 1)).cells[0].pixels
    t = Tmp(data)
    if name.startswith("w"):
        top, (r0, k0) = _picture(_masks(get, BEACH.get(n, n)))
        none = np.zeros(len(SPOT), bool)
        _, (r1, k1) = _picture([(c, none, None if c.extra is None else c.extra < 0) for c in t.cells])
        masks = []
        for c in t.cells:                                   # same place below the topmost pixel
            y, x, over = c.y - HALF * c.height + 100 + r0 - r1, c.x + 200 + k0 - k1, None
            flat = top[SPOT[:, 0] + y, SPOT[:, 1] + x] if c.height else none
            if c.extra is not None:
                r, k = np.mgrid[:c.extra.shape[0], :c.extra.shape[1]]
                over = top[r + c.ey - HALF * c.height + 100 + r0 - r1, k + c.ex + 200 + k0 - k1] & (c.extra > 0)
            masks.append((c, flat, over))
    else:
        masks = _masks(get, n)
    cells = []
    for c, flat, over in masks:
        p = Part(data, (c.index % t.w, c.index // t.w))
        hang = []
        if p.extra:
            ex, ey, art, z = p.extra
            r, k = np.nonzero(over)
            art = art.copy()                                # only ground on top of the wall shows in an overhang
            art[r, k] = texture[spots(r + c.ey - HALF * c.height, k + c.ex, 4)]
            hang = [(ex, ey, art, z)]
        cells.append(((c.index % t.w, c.index // t.w), c.height, p.head, np.where(flat, texture, p.pixels), p.depth, hang))
    return pack(cells, t.w, t.h)



def sloped(get, name, n, ground, palette):
    """A plain slope covered with another ground, as bright as it is on pavement."""
    data, texture = get(name, n), Tmp(get(ground, 1)).cells[0].pixels
    t = Tmp(data)
    c, p = t.cells[0], Part(data, (0, 0))
    bright = lambda q: palette[q[q > 0]].astype(float).mean()
    light = bright(c.pixels) / bright(Tmp(get("clear", 1)).cells[0].pixels)
    used = np.unique(texture)
    want = palette[used].astype(float) * light
    near = ((want[:, None] - palette[None, 1:].astype(float)) ** 2).sum(2).argmin(1) + 1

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
