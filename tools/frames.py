"""Framework ("marble madness") twins of the low tiles, which map editors show in framework mode. They are made from
Mental Omega's own framework cliffs, lowered the same way as the real ones."""
import struct

import numpy as np

from decor import path_of
from lower import junctions, lower, small_ramps, straight_pieces
from mods import THEATERS, find
from pieces import corner_list
from tmplib import CX, CY, DY, DX, HALF, Tmp, load_palette

HOME = "des"                                                # the theater whose framework cliffs are complete


def palette_map(source, target):
    """Index table to the nearest colours of another palette; snow's cyan ground turns red as elsewhere."""
    rgb = source.copy()
    cyan = (rgb[:, 0] < 60) & (rgb[:, 1] > 150) & (rgb[:, 2] > 150)
    rgb[cyan] = 255, 0, 0
    lut = ((rgb[:, None] - target[None, 1:]) ** 2).sum(2).argmin(1) + 1
    lut[0] = 0
    return lut.astype(np.uint8)


def unletter(data, palette):
    """Paint over the big black letters on a wall: they name Mental Omega's stone, concrete and steel."""
    t, out = Tmp(data), bytearray(data)
    dark = palette.sum(1) < 200
    for c in t.cells:
        if c.extra is None:
            continue
        art = c.extra.copy()
        for y, x in np.argwhere((art > 0) & dark[art]):
            for row in (art[y, :x][::-1], c.extra[y, x:]):
                ok = np.flatnonzero((row > 0) & ~dark[row])
                if len(ok):
                    art[y, x] = row[ok[0]]
                    break
        out[c.extra_pos:c.extra_pos + art.size] = art.tobytes()
    return bytes(out)


def plain(data, palette):
    """A framework tile without numbers and labels."""
    data = unletter(data, palette)
    t, out = Tmp(data), bytearray(data)
    inner = np.abs(DX - CX / 2 + .5) / CX * 2 + np.abs(DY - HALF + 1) / HALF < .88
    r, g, b = palette.T
    keep = ((r > 120) | (b > 120)) & (g < 90)               # red, blue and magenta
    for c in t.cells:
        common = np.bincount(c.pixels[inner]).argmax()
        out[c.pos + 52:c.pos + 952] = np.where(inner & ~keep[c.pixels], common, c.pixels).astype(np.uint8).tobytes()
    return bytes(out)


def layout(data):
    t = Tmp(data)
    return t.w, t.h, [(c.index, c.height) for c in t.cells]


def fit(kit, real):
    """A framework tile rearranged to the cells of a real one: (bytes, how far it moved), or None."""
    a, b = Tmp(kit), Tmp(real)
    have = {(c.index % a.w, c.index // a.w): c for c in a.cells}
    want = {(c.index % b.w, c.index // b.w): c for c in b.cells}
    moves = sorted(((i, j) for i in range(-2, 3) for j in range(-2, 3)), key=lambda s: abs(s[0]) + abs(s[1]))
    for (dx, dy), strict in [(m, True) for m in moves] + [((0, 0), False)]:   # some sets store a hidden cell's height
        if all((x - dx, y - dy) in have and (not strict or have[x - dx, y - dy].height == c.height)
               for (x, y), c in want.items()):                                # differently
            break
    else:
        return None
    hangs = {}                                              # per cell of the real tile: [(x, y, art, depth)]
    for (x, y), k in have.items():
        spot = (x + dx, y + dy)
        owner = spot if spot in want else min((c for c in want if not want[c].height), default=None,
                                              key=lambda c: abs(c[0] - spot[0]) + abs(c[1] - spot[1]))
        if owner is None:
            continue
        mx, my = CX // 2 * (dx - dy), HALF * (dx + dy) - HALF * k.height
        if spot in want and want[spot].height != k.height:  # its ground stays where it was
            low = np.zeros((CY, CX), np.uint8)
            low[DY, DX] = k.pixels
            hangs.setdefault(owner, []).append((k.x + mx, k.y + my, low, np.where(low > 0, 15, 0)))
        if k.extra is not None:
            depth = struct.unpack_from("<i", kit, k.pos + 16)[0]
            z = np.frombuffer(kit, np.uint8, k.extra.size, k.pos + depth).reshape(k.extra.shape) if depth and k.flags & 2 \
                else np.where(k.extra > 0, 22, 0)
            hangs.setdefault(owner, []).append((k.ex + mx, k.ey + my, k.extra, z))
    out = bytearray(real[:16 + 4 * b.w * b.h])
    for (x, y), c in want.items():
        k = have[x - dx, y - dy]
        zo = struct.unpack_from("<i", kit, k.pos + 12)[0]
        depth = kit[k.pos + zo:k.pos + zo + 900] if k.flags & 2 else bytes([15]) * 900
        head, body = bytearray(kit[k.pos:k.pos + 52]), k.pixels.tobytes() + depth
        eo, ez, rect, flags = 0, 0, (0, 0, 0, 0), 2
        if hang := hangs.get((x, y)):
            x0, y0 = min(h[0] for h in hang), min(h[1] for h in hang)
            x1, y1 = max(h[0] + h[2].shape[1] for h in hang), max(h[1] + h[2].shape[0] for h in hang)
            both = np.zeros((2, y1 - y0, x1 - x0), np.uint8)
            for hx, hy, art, z in hang:
                area = np.s_[:, hy - y0:hy - y0 + art.shape[0], hx - x0:hx - x0 + art.shape[1]]
                both[area] = np.where(art > 0, [art, z], both[area])
            eo, ez, flags = 52 + len(body), 52 + len(body) + both[0].size, 3
            rect = x0, y0 + HALF * c.height, x1 - x0, y1 - y0
            body += both.tobytes()
        struct.pack_into("<9iI", head, 0, c.x, c.y, eo, 52 + 900, ez, *rect, flags)
        head[40] = c.height
        struct.pack_into("<i", out, 16 + 4 * c.index, len(out))
        out += head + body
    return bytes(out), (dx, dy)


def painted(data, palette):
    """For walls seen edge-on, which have no framework twin: the tile itself in the framework's plain colours."""
    t, out = Tmp(data), bytearray(data)
    red, blue, edge = (int(((palette[1:] - c) ** 2).sum(1).argmin()) + 1 for c in ((255, 0, 0), (0, 0, 255), (90, 0, 0)))
    rim = (np.abs(DX - CX / 2 + .5) / 2 + np.abs(DY - HALF + 1)) > 13
    for c in t.cells:
        seen = c.pixels[c.pixels > 0]
        r, g, b = palette[seen].mean(0) if len(seen) else (1, 0, 0)
        px = np.where(rim, edge, blue if b > 1.15 * max(r, g) else red)
        out[c.pos + 52:c.pos + 952] = np.where(c.pixels > 0, px, 0).astype(np.uint8).tobytes()
        if c.extra is not None:
            out[c.extra_pos:c.extra_pos + c.extra.size] = np.where(c.extra > 0, red, 0).astype(np.uint8).tobytes()
    return bytes(out)


class Frames:
    def __init__(self, mo):
        self.mixes = {e: mo.theater(e) for e in THEATERS}
        self.palettes = {e: load_palette(find(m, f"iso{e}.pal")) for e, m in self.mixes.items()}
        self.palette = self.palettes[HOME]
        self.dry = {n: self.get("des", "mclif", n) for n in range(1, 41)}
        self.dry |= {n: self.get("sno", "mclifq", n - 22) for n in range(41, 47)}
        self.dry |= {k: unletter(self.get("urb", "mcliffz", n), self.palette) for k, n in (("o", 1), ("i", 4))}
        self.wet = self.dry | {n if n < 23 else f"w{n}": self.get("des", "mwclif", n) for n in range(1, 29)}
        self.wet |= {k: unletter(self.get("urb", "mwclifz", n), self.palette) for k, n in (("o", 1), ("i", 4))}
        dry, wet = ([kit[n] for n in range(1, 41)] for kit in (self.dry, self.wet))
        dry, wet = ([plain(d, self.palette) for d in straight_pieces(kit)] for kit in (dry, wet))
        self.plain = dry, wet
        self.slopes = {k: self.get("des", "mslop", k) for k in (1, 2, 3, 4)}
        self.tables = {e: palette_map(self.palette, p) for e, p in self.palettes.items()}

    def get(self, theater, name, n):
        """A framework tile of Mental Omega's in the home theater's colours."""
        data = find(self.mixes[theater], f"{name}{n:02d}.{theater}")
        if data is None:
            raise SystemExit(f"missing {name}{n:02d}.{theater}")
        if theater == HOME:
            return data
        return Tmp(data).recolour(palette_map(self.palettes[theater], self.palette), self.palette)

    def finish(self, data, ext):
        return Tmp(data).recolour(self.tables[ext], self.palettes[ext])

    def wall(self, ext, real, low, shape, wet, levels=2):
        """The low framework tile for a wall. real, low: the tile before and after lowering."""
        if shape is None:
            return painted(low, self.palettes[ext])
        made = fit((self.wet if wet else self.dry)[shape], real)
        if made is None:
            raise SystemExit(f"{ext}: a tile is not laid out like shape {shape}")
        data, (dx, dy) = made
        path = path_of(shape)
        path = [(x + dx, y + dy) for x, y in corner_list(path)] if path else None
        return self.finish(lower(data, self.palette, path, bool(path), levels), ext)

    def feature(self, ext, source, n, real, path, levels=2):
        """The low twin of a waterfall or cave: the framework tile of its number, or else the next of its size."""
        for k in (n, n + 1):
            made = fit(self.get(*source, k), real)
            if made and made[1] == (0, 0):
                return self.finish(lower(made[0], self.palette, path, True, levels), ext)
        raise SystemExit(f"{ext}: no {source[1]} tile is laid out like number {n}")

    def shift(self, real, shape, wet):
        made = fit((self.wet if wet else self.dry)[shape], real)
        return made[1] if made else (0, 0)

    def junctions(self, ext, wet, low=2, high=4):
        dry, sea = self.plain
        return [self.finish(d, ext) for d in junctions(dry, sea if wet else None, self.palette, True, low, high)]

    def ramps(self, ext, levels=2, middle=False):
        made = small_ramps(self.plain[0], self.slopes, self.palette, None, True, levels, middle)
        return [self.finish(d, ext) for d in made]
