"""Isometric TMP (RA2/YR terrain tile) decoding, recolouring and drawing."""
import struct

import numpy as np

CX, CY = 60, 30      # cell size in pixels
HALF = CY // 2       # pixels per height level

# Pixel coordinates of the 900 bytes of a cell's diamond.
_ys, _xs = [], []
for _y in range(CY - 1):
    _w = 4 * (_y + 1) if _y < HALF else 4 * (CY - 1 - _y)
    _x0 = (CX - _w) // 2
    _ys += [_y] * _w
    _xs += range(_x0, _x0 + _w)
DY, DX = np.array(_ys), np.array(_xs)
DIAMOND = len(DY)    # 900


class Cell:
    """One diamond of a tile; offsets are absolute positions in the file."""
    __slots__ = ("index", "pos", "x", "y", "ex", "ey", "ew", "eh", "flags",
                 "height", "terrain", "ramp", "pixels", "extra", "extra_pos")


class Tmp:
    def __init__(self, data):
        self.data = data
        self.w, self.h, cx, cy = struct.unpack_from("<4i", data)
        if (cx, cy) != (CX, CY) or not 0 < self.w * self.h < 1024:
            raise ValueError("not an RA2 TMP")
        self.cells = []
        for i, o in enumerate(struct.unpack_from(f"<{self.w * self.h}i", data, 16)):
            if not o:
                continue
            c = Cell()
            c.index, c.pos = i, o
            (c.x, c.y, eo, _zo, _ez, c.ex, c.ey, c.ew, c.eh, c.flags,
             c.height, c.terrain, c.ramp) = struct.unpack_from("<9iI3B", data, o)
            c.pixels = np.frombuffer(data, np.uint8, DIAMOND, o + 52)
            c.extra, c.extra_pos = None, None
            if c.flags & 1:
                c.extra_pos = o + eo
                c.extra = np.frombuffer(data, np.uint8, c.ew * c.eh, o + eo).reshape(c.eh, c.ew)
            self.cells.append(c)

    def bounds(self):
        b = [10 ** 9, 10 ** 9, -10 ** 9, -10 ** 9]
        for c in self.cells:
            y = c.y - c.height * HALF
            rects = [(c.x, y, c.x + CX, y + CY)]
            if c.extra is not None:
                ey = c.ey - c.height * HALF
                rects.append((c.ex, ey, c.ex + c.ew, ey + c.eh))
            for r in rects:
                b = [min(b[0], r[0]), min(b[1], r[1]), max(b[2], r[2]), max(b[3], r[3])]
        return b

    def recolour(self, lut, palette):
        """Return file bytes with every pixel mapped through lut and radar colours refreshed."""
        out = bytearray(self.data)
        for c in self.cells:
            px = lut[c.pixels]
            out[c.pos + 52:c.pos + 52 + DIAMOND] = px.tobytes()
            if c.extra is not None:
                out[c.extra_pos:c.extra_pos + c.extra.size] = lut[c.extra].tobytes()
            for k, side in enumerate((DX < CX // 2, DX >= CX // 2)):
                rgb = palette[px[side]].mean(axis=0).round().astype(np.uint8)
                out[c.pos + 43 + 3 * k:c.pos + 46 + 3 * k] = rgb.tobytes()
        return bytes(out)


def load_palette(data):
    """6-bit VGA palette to 8-bit RGB."""
    p = np.frombuffer(data, np.uint8, 768).reshape(256, 3).astype(np.int32)
    return (p & 63) * 255 // 63


def blit(canvas, tmp, ox, oy, palette):
    """Draw tmp on an RGB array with its (0,0) cell's top-left corner at ox,oy."""
    H, W = canvas.shape[:2]
    for c in tmp.cells:
        y = oy + c.y - c.height * HALF + DY
        x = ox + c.x + DX
        ok = (y >= 0) & (y < H) & (x >= 0) & (x < W) & (c.pixels != 0)
        canvas[y[ok], x[ok]] = palette[c.pixels[ok]]
    for c in tmp.cells:
        if c.extra is None:
            continue
        ys, xs = np.nonzero(c.extra)
        y, x = ys + oy + c.ey - c.height * HALF, xs + ox + c.ex
        ok = (y >= 0) & (y < H) & (x >= 0) & (x < W)
        canvas[y[ok], x[ok]] = palette[c.extra[ys[ok], xs[ok]]]
