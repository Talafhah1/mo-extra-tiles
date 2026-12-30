"""Low bridges, made of ordinary tiles: a deck two levels up that units drive over, and nothing passes under.

The art is Mental Omega's: bridge heads and piers are lowered like cliffs, and the open spans between them get the deck
of the high bridges' overlay above shaded ground or water.

A bridge is five cells across, counted b = 0..4: a covered cell, three of deck, and the cell its side hangs over. It runs
along x (b is y) or along y (b is x). Its tiles follow one another with no gap or overlap:
    head (3 long: the plateau's rim, then two of deck), any number of spans and piers, tail (2 long: deck, then rim).
Head and tail take the place of five cells of straight wall and of straight back rim.
"""
import struct

import numpy as np

from lower import SPOT, lower
from mods import THEATERS, MentalOmega, find, general, tilesets
from tmplib import CX, CY, HALF, Tmp, load_palette

KINDS = [("head", "land", 3), ("head", "water", 3), ("tail", "any", 2), ("pier", "land", 2), ("pier", "water", 2),
         ("span", "land", 1), ("span", "water", 1), ("span", "land", 2), ("span", "water", 2)]
LAYOUT = [(kind, along, ground, length) for along in "xy" for kind, ground, length in KINDS]
# Numbers of the head on land and in water, the tail and a pier in Mental Omega's sets, along x and along y.
USUAL = {"x": (1, 2, 3, 7), "y": (4, 5, 6, 12)}
NEWURBAN_WOOD = {"x": (1, None, 2, 4), "y": (None, 3, 6, 7)}

# theater: [(prefix, name, Mental Omega's tiles, its overlay, numbers, wooden)]
STYLES = {
    "tem": [("lbc", "Low Concrete Bridges", "ovrps", "bridge", USUAL, False),
            ("lbw", "Low Wood Bridges", "ovrpsb", "bridgb", USUAL, True)],
    "sno": [("lbc", "Low Concrete Bridges", "ovrps", "bridge", USUAL, False),
            ("lbw", "Low Wood Bridges", "ovrpsb", "bridgb", USUAL, True)],
    "urb": [("lbc", "Low Pavement Concrete Bridges", "ovrps", "bridge", USUAL, False),
            ("lbw", "Low Pavement Wood Bridges", "ovrpsb", "bridgb", USUAL, True)],
    "ubn": [("lbc", "Low Pavement Concrete Bridges", "ovrps", "bridge", USUAL, False),
            ("lbg", "Low Grass Concrete Bridges", "ovrpsx", "bridge", USUAL, False),
            ("lbw", "Low Pavement Wood Bridges", "ovrpsb", "bridgb", NEWURBAN_WOOD, True)],
    "des": [("lbc", "Low Sand Concrete Bridges", "ovrps", "bridge", USUAL, False),
            ("lbp", "Low Pavement Concrete Bridges", "dovrps", "bridge", USUAL, False),
            ("lbw", "Low Sand Wood Bridges", "ovrpsb", "bridgb", USUAL, True)],
    "lun": [],                                              # only leftovers in other palettes
}
BRIDGE_SETS = {ext: [(s[0], s[1], len(LAYOUT)) for s in styles] for ext, styles in STYLES.items()}

GENERIC = {"tem": "temperat", "sno": "snow", "urb": "urban", "ubn": "urbann", "des": "desert"}
OX, OY, SIZE = 330, 150, (520, 760)                         # where cell 0,0 at level 0 goes on a canvas
GROUND, STRIP, SOLID = 1, 2, 3                              # what a pixel shows
FRONT = 4.47                                                # how far out the deck's front edge hangs
FOOT = {False: (1.05, 4.48), True: (1.1, 4.25)}             # the piers' footprint: along, across


def shp_frame(data, n):
    """One frame of an SHP as an array."""
    w, h = struct.unpack_from("<2H", data, 2)
    x, y, cx, cy, flags, _, _, at = struct.unpack_from("<4H4I", data, 8 + 24 * n)
    out = np.zeros((h, w), np.uint8)
    if not flags & 2:
        out[y:y + cy, x:x + cx] = np.frombuffer(data, np.uint8, cx * cy, at).reshape(cy, cx)
        return out
    for r in range(y, y + cy):
        q, end, k = at + 2, at + struct.unpack_from("<H", data, at)[0], x
        while q < end:
            if data[q]:
                out[r, k] = data[q]
                q, k = q + 1, k + 1
            else:
                q, k = q + 2, k + data[q + 1]
        at = end
    return out


def everywhere(ext, mixes):
    """The theater's mixes, with the ones that hold overlays and the wood bridges."""
    mo = MentalOmega()
    names = [f"{stem}{tail}.mix" for stem in (GENERIC[ext], ext) for tail in ("md", "")]
    return mixes + [pack.sub(name) for pack in (mo.md, mo.ra2) for name in names if name in pack]


def spots(x, y, h):
    return SPOT[:, 0] + HALF * (x + y - h) + OY, SPOT[:, 1] + CX // 2 * (x - y) + OX


class Canvas:
    """A picture with, per pixel, its depth, what it shows and the cell whose overhang it came from (-1: ground)."""

    def __init__(self):
        self.pic, self.z, self.kind = (np.zeros(SIZE, np.uint8) for _ in range(3))
        self.own = np.full(SIZE, -1)

    def ground(self, x, y, h, pixels, depth, kind):
        at = spots(x, y, h)
        ok = pixels > 0
        rr, cc = at[0][ok], at[1][ok]
        self.pic[rr, cc], self.z[rr, cc], self.kind[rr, cc], self.own[rr, cc] = pixels[ok], depth[ok], kind, -1

    def hang(self, c, art, depth, w, keep=None):
        ys, xs = np.nonzero(art)
        rr, cc = ys + c.ey - c.height * HALF + OY, xs + c.ex + OX
        if keep is not None:
            ok = keep[rr, cc]
            ys, xs, rr, cc = ys[ok], xs[ok], rr[ok], cc[ok]
        self.pic[rr, cc], self.z[rr, cc], self.kind[rr, cc] = art[ys, xs], depth[ys, xs], SOLID
        self.own[rr, cc] = c.index % w + 100 * (c.index // w)


def depths(data, c):
    zo, ez = struct.unpack_from("<2i", data, c.pos + 12)
    flat = np.frombuffer(data, np.uint8, 900, c.pos + zo) if c.flags & 2 else np.full(900, 15, np.uint8)
    if c.extra is None:
        return flat, None
    return flat, np.frombuffer(data, np.uint8, c.ew * c.eh, c.pos + ez).reshape(c.eh, c.ew) if ez and c.flags & 2 else \
        np.where(c.extra > 0, 22, 0).astype(np.uint8)


class Bridge:
    """The tiles of one style."""

    def __init__(self, ext, mixes, palette, tiles, over, numbers, wooden):
        self.palette, self.wooden, self.numbers = palette, wooden, numbers
        self.mixes, self.ext, self.name = mixes, ext, tiles
        sets = tilesets(find(mixes, THEATERS[ext][0]).decode("latin-1"))
        first = next(n for n in numbers["x"] if n)          # the plain ground most like that under the bridge head
        want = self.mean(next(c for c in Tmp(self.get(first)).cells if c.index == 4 * 3 + 2).pixels)
        plain = [s[1] for s in sets if s[2] == 1 and find(mixes, f"{s[1]}01a.{ext}")]
        looks = [Tmp(find(mixes, f"{n}01.{ext}") or find(mixes, f"{n}01a.{ext}")).cells[0].pixels for n in plain]
        self.land = min((p for p in looks if p.any()), key=lambda p: abs(self.mean(p) - want).sum())
        name = sets[general(find(mixes, THEATERS[ext][0]).decode("latin-1"), "WaterSet")][1]
        self.water = {c.index: c.pixels for c in Tmp(find(mixes, f"{name}01.{ext}")).cells}
        rgb = palette * .5
        self.shade = ((rgb[:, None] - palette[None, 1:]) ** 2).sum(2).argmin(1).astype(np.uint8) + 1
        shp, lut = find(mixes, f"{over}.{ext}"), np.arange(256)
        if ext == "ubn" and wooden:                         # its wood bridge is drawn as a concrete one; Urban's is wood
            others = everywhere("urb", MentalOmega().theater("urb"))
            shp, colours = find(others, f"{over}.urb"), load_palette(find(others, "isourb.pal"))
            lut = ((colours[:, None] - palette[None, 1:]) ** 2).sum(2).argmin(1) + 1
            lut[0] = 0
        self.frames = {k: [lut[shp_frame(shp, n + i)] for i in range(4)] for k, n in (("x", 0), ("y", 9))}
        rr, cc = np.mgrid[:SIZE[0], :SIZE[1]]
        u, v = (cc - OX - 29.5) / 30, (rr - OY + .5) / HALF
        self.flat = {"x": ((v + u) / 2, (v - u) / 2), "y": ((v - u) / 2, (v + u) / 2)}      # (along, across) at level 0
        self.pier = {a: self.lowered(numbers[a][3]) for a in "xy"}
        self.strip = {a: self.register(a) for a in "xy"}

    def mean(self, pixels):
        return self.palette[pixels[pixels > 0]].mean(0)

    def get(self, n):
        data = find(self.mixes, f"{self.name}{n:02d}.{self.ext}")
        if data is None:
            raise SystemExit(f"missing {self.name}{n:02d}.{self.ext}")
        return data

    def lowered(self, n):
        return lower(self.get(n), self.palette)

    def floor(self, ground, x, y):
        return self.water[x % 2 + 2 * (y % 2)] if ground == "water" else self.land

    def draw(self, canvas, data, along, at=0, ground=None, footprint=None):
        """Draw a lowered tile. ground: put this under it instead; footprint: and cut its walls off there."""
        t = Tmp(data)
        keep = None
        if footprint:
            a, b = self.flat[along]
            keep = (a <= footprint[0]) & (b <= footprint[1])
        for c in t.cells:
            x, y = c.index % t.w, c.index // t.w
            px = c.pixels
            if ground and not c.height or len(np.unique(px)) == 1:      # some of its cells were never painted
                px = self.floor(ground or "land", x, y)
            canvas.ground(x, y, c.height, px, depths(data, c)[0], GROUND if not c.height else STRIP)
        for c in t.cells:
            if c.extra is not None:
                canvas.hang(c, c.extra, depths(data, c)[1], t.w, keep)

    def register(self, along):
        """Where the overlay's frames go: matched to the same deck on a pier. Returns (row, column, pier canvas)."""
        canvas = Canvas()
        self.draw(canvas, self.pier[along], along)
        frame = self.frames[along][0]
        ys, xs = np.nonzero(frame)
        want = self.palette[frame[ys, xs]].astype(int)
        r0, c0 = OY - 60, OX - 120
        best = None
        for dy in range(r0 - 60, r0 + 90):
            for dx in range(c0 - 60, c0 + 150):
                some = slice(0, None, 37)
                e = abs(self.palette[canvas.pic[ys[some] + dy, xs[some] + dx]] - want[some]).sum()
                if best is None or e < best[0]:
                    best = e, dy, dx
        _, dy, dx = best
        return dy, dx, canvas

    def deck(self, canvas, along, a, frame):
        """Draw one cell's length of open deck at position a."""
        dy, dx, pier = self.strip[along]
        art = self.frames[along][frame]
        ys, xs = np.nonzero(art)
        r, c = ys + dy, xs + dx
        mr, mc = r + HALF * a, c + CX // 2 * a * (1 if along == "x" else -1)
        own = pier.own[r, c]
        step = a if along == "x" else 100 * a
        canvas.pic[mr, mc], canvas.kind[mr, mc] = art[ys, xs], STRIP
        inside = pier.pic[r, c] > 0
        canvas.z[mr, mc] = np.where(inside, pier.z[r, c], 22)
        canvas.own[mr, mc] = np.where(own >= 0, own + step, np.where(inside, -1, -2))

    def cell(self, along, a, b):
        return (a, b) if along == "x" else (b, a)

    def tile(self, kind, along, ground, length):
        """(TMP bytes, framework twin)"""
        canvas, land, water = Canvas(), *self.numbers[along][:2]
        tail, pier = self.numbers[along][2:]
        heads, source = {}, {}
        if kind == "head":
            n = land if ground == "land" else water
            data = self.lowered(n or land or water)
            self.draw(canvas, data, along, ground=None if n else ground)
            added, high = [2], [0]
        elif kind == "tail":
            data = self.lowered(tail)
            self.draw(canvas, data, along)
            added, high = [], [1]
        elif kind == "pier":
            data = self.pier[along]
            self.draw(canvas, data, along, ground=ground if ground == "land" else None,
                      footprint=FOOT[self.wooden] if ground == "land" else None)
            added, high = [1], []
        else:
            data = self.pier[along]
            for a in range(length):
                for b in range(5):
                    x, y = self.cell(along, a, b)
                    canvas.ground(x, y, 0, self.floor(ground, x, y), np.full(900, 15, np.uint8), GROUND)
            added, high = list(range(length)), []
        pt = Tmp(self.pier[along])
        for c in pt.cells:
            x, y = c.index % pt.w, c.index // pt.w
            if (x if along == "x" else y) == 0:
                heads[y if along == "x" else x] = c
        t = Tmp(data)
        if kind != "span":
            source = {(c.index % t.w, c.index // t.w): c for c in t.cells}

        # What lies under open deck is in its shadow.
        a, b = self.flat[along]
        if added:
            dark = (canvas.kind == GROUND) & (b < FRONT) & (a > added[0])
            if self.wooden:                                 # the wood bridges' own shadows are streaky
                for k in added:
                    for j in range(5):
                        rr, cc = spots(*self.cell(along, k, j), 0)
                        ok = dark[rr, cc]
                        canvas.pic[rr[ok], cc[ok]] = self.floor(ground, *self.cell(along, k, j))[ok]
            canvas.pic[dark] = self.shade[canvas.pic[dark]]
        under = canvas.pic.copy()
        for k in added:
            self.deck(canvas, along, k, 0 if kind != "span" else k + length)

        # Cut it into cells.
        w, h = (length, 5) if along == "x" else (5, length)
        cells = {}
        for k in range(length):
            for j in range(5):
                x, y = self.cell(along, k, j)
                level = 2 if k in high or 0 < j < 4 else 0
                if (x, y) in source and k not in added:
                    c, raw = source[x, y], data
                    px, z = c.pixels, depths(raw, c)[0]
                    if not level:
                        seen = under[spots(x, y, 0)]
                        px = np.where((canvas.kind[spots(x, y, 0)] == GROUND) & (seen > 0), seen, px)
                        if ground == "land" and kind == "pier" or kind == "head" and \
                                not (land if ground == "land" else water):
                            px = self.floor(ground, x, y)
                    elif len(np.unique(px)) == 1:
                        px = self.land
                else:
                    c, raw = heads[j], self.pier[along]
                    z = depths(raw, c)[0]
                    px = c.pixels if level else self.floor(ground, x, y)
                    if not level:
                        i, m = self.flat[along][1][spots(x, y, 0)] < FRONT, self.shade[px]
                        px = np.where(i, m, px)
                    elif kind == "span":                    # other frames have other stains
                        seen, own = canvas.pic[spots(x, y, 2)], canvas.own[spots(x, y, 2)]
                        px = np.where(own == -1, seen, px)
                full = np.flatnonzero(px)                   # close pinholes with the pixel before them
                px = px[full[np.maximum(np.searchsorted(full, np.arange(900), "right") - 1, 0)]]
                cells[x, y] = dict(level=level, head=raw[c.pos:c.pos + 52], px=px.astype(np.uint8), z=z,
                                   kind=GROUND if not level else SOLID if k in high else STRIP)
        cover = np.zeros(SIZE, np.uint8)
        for (x, y), c in sorted(cells.items(), key=lambda i: sum(i[0])):
            cover[spots(x, y, c["level"])] = c["px"]
        rest = (canvas.pic > 0) & ((canvas.own != -1) | (cover == 0))
        if kind == "tail":                                  # the plateau stands in front of what is lower
            rest &= canvas.own >= 0
        if added:                                           # the next tile's deck hides this, or shows it itself
            beyond = np.arange(SIZE[1]) - OX
            beyond = beyond >= CX // 2 * (length - 2) if along == "x" else beyond < CX // 2 * (5 - length)
            over = (a + 1 >= length) & (b + 1 > 1) & (b + 1 < FRONT)
            rest &= (canvas.kind == STRIP) | ~(beyond & (b + 1 > 2.5)) & ~over
            rest &= (canvas.kind != GROUND) | (b + 1 > 4)
        # Overhangs keep their cell; what showed on cells that are deck now goes to the cell below the side.
        first = min(k for k in range(length) if k not in high)
        last = max(k for k in range(length) if k not in high)
        columns = (np.arange(SIZE[1]) - OX) // (CX // 2)
        k = np.clip(columns + 3 if along == "x" else 4 - columns, first, last)
        foot = k + 400 if along == "x" else 4 + 100 * k
        owner = np.where(canvas.own >= 0, canvas.own, foot[None])
        for name in np.unique(owner[rest]):
            x, y = name % 100, name // 100
            raised = (x, y) in cells and (x if along == "x" else y) in added and cells[x, y]["level"] and kind != "span"
            lost = rest & (owner == name) & ((canvas.kind != STRIP) if raised else (x, y) not in cells)
            owner = np.where(lost, foot[None], owner)
            canvas.z[lost] = np.minimum(canvas.z[lost], 22)
        for (x, y), c in cells.items():
            c["hang"] = rest & (owner == x + 100 * y)
        assert sum(c["hang"].sum() for c in cells.values()) == rest.sum(), (kind, along, ground)
        # In the framework the deck's overlay outline marks what belongs to the deck, on lowered tiles too.
        for k in (1, 0) if kind == "head" else (0,) if kind in ("tail", "pier") else ():
            if k in high:
                continue
            dy, dx, _ = self.strip[along]
            ys, xs = np.nonzero(self.frames[along][0])
            canvas.kind[ys + dy + HALF * k, xs + dx + CX // 2 * k * (1 if along == "x" else -1)] = STRIP
        return self.write(w, h, cells, canvas.pic, canvas.z), self.twin(w, h, cells, canvas, along, ground)

    def write(self, w, h, cells, pic, deep):
        out = bytearray(struct.pack("<4i", w, h, CX, CY) + bytes(4 * w * h))
        for (x, y), c in sorted(cells.items(), key=lambda i: (i[0][1], i[0][0])):
            head, level, m = bytearray(c["head"]), c["level"], c["hang"]
            body, rect, eo, ez, flags = c["px"].tobytes() + c["z"].tobytes(), (0, 0, 0, 0), 0, 0, 2
            if m.any():
                r0, r1 = np.flatnonzero(m.any(1))[[0, -1]]
                q0, q1 = np.flatnonzero(m.any(0))[[0, -1]]
                cut = np.s_[r0:r1 + 1, q0:q1 + 1]
                eo, ez, flags = 52 + len(body), 52 + len(body) + m[cut].size, 3
                rect = int(q0) - OX, int(r0) - OY + level * HALF, int(q1 - q0 + 1), int(r1 - r0 + 1)
                body += np.where(m[cut], pic[cut], 0).astype(np.uint8).tobytes()
                body += np.where(m[cut], deep[cut], 0).astype(np.uint8).tobytes()
            struct.pack_into("<9iI", head, 0, CX // 2 * (x - y), HALF * (x + y), eo, 52 + 900, ez, *rect, flags)
            head[40] = level
            for k, side in enumerate((SPOT[:, 1] < CX // 2, SPOT[:, 1] >= CX // 2)):
                head[43 + 3 * k:46 + 3 * k] = self.palette[c["px"][side]].mean(0).round().astype(np.uint8).tobytes()
            struct.pack_into("<i", out, 16 + 4 * (x + w * y), len(out))
            out += head + body
        return bytes(out)

    def twin(self, w, h, cells, canvas, along, ground):
        """The same tile in plain colours: red ground, blue water, a pale deck and magenta edges."""
        near = lambda *rgb: int(((self.palette[1:] - rgb) ** 2).sum(1).argmin()) + 1
        red, edge, blue, deck, line, white, dark = (near(*c) for c in (
            (255, 0, 0), (110, 0, 0), (0, 0, 255), (190, 190, 190), (255, 0, 255), (240, 240, 240), (60, 60, 60)))
        floor = blue if ground == "water" else red
        rim = np.abs(SPOT[:, 1] - 29.5) / 2 + np.abs(SPOT[:, 0] - 14) > 13
        plain = {}
        for at, c in cells.items():
            fill = {GROUND: floor, STRIP: deck, SOLID: red}[c["kind"]]
            plain[at] = dict(c, px=np.where(rim, dark if c["kind"] == STRIP else edge, fill).astype(np.uint8))
        a, b = self.flat[along]
        across = b + 1                                      # on the deck's level
        front = canvas.kind == STRIP
        pic = np.select([canvas.kind == GROUND, front & (across > 4.05) & (across < 4.4), front & (across < 4.6), front],
                        [edge, deck, line, white], white)
        pic = np.where((canvas.kind == SOLID) & ((np.arange(SIZE[1]) - OX) % 30 == 0), dark, pic)
        return self.write(w, h, plain, pic, canvas.z)


def bridge_sets(ext, mixes, palette):
    """[(prefix, set name, tiles, framework twins, [(kind, along, ground, length)])]"""
    out = []
    if STYLES[ext]:
        mixes = everywhere(ext, mixes)
    for prefix, name, tiles, over, numbers, wooden in STYLES[ext]:
        bridge = Bridge(ext, mixes, palette, tiles, over, numbers, wooden)
        made = [bridge.tile(*what) for what in LAYOUT]
        out.append((prefix, name, [m[0] for m in made], [m[1] for m in made], LAYOUT))
    assert [(p, n, len(t)) for p, n, t, _, _ in out] == BRIDGE_SETS[ext], ext
    return out
