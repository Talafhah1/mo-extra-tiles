"""Make 2-level versions of Mental Omega's own 4-level cliffs.

Each wall loses 30 of its 60 pixels along a seam through the rock (the cut where the picture above and below
match best), so rim and foot keep their art. Steel-braced walls are squashed instead, or their crosses would be cut
apart. High cells drop by two levels.
"""
import struct

import numpy as np

from tmplib import CX, CY, HALF, Tmp

CUT = 2 * HALF                                              # two levels, in pixels
EDGE = [abs(CX // 2 - 1 - x) // 2 if x < CX // 2 else (x - CX // 2) // 2 for x in range(CX)]


def diamond():
    """(row, column) of each of the 900 pixels of a cell, in file order."""
    out = []
    for r in range(CY - 1):
        n = 4 * (r + 1) if r < HALF else 4 * (CY - 1 - r)
        out += [(r, x) for x in range((CX - n) // 2, (CX + n) // 2)]
    return np.array(out)


SPOT = diamond()


def foot_line(path, x0, y0, w):
    """Per column, the row where the wall under a rim path meets the low ground (-1: no wall seen there)."""
    base = np.full(w, -1)
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        x, y = CX // 2 * (ax - ay) + CX // 2 - x0, HALF * (ax + ay) - y0
        x2, y2 = CX // 2 * (bx - by) + CX // 2 - x0, HALF * (bx + by) - y0
        for c in range(max(x, 0), min(x2, w)):              # walls that face away run right to left
            base[c] = max(base[c], round(y + (y2 - y) * (c + .5 - x) / (x2 - x)))
    return base


# Row of the full wall (0 = rim) for each row of a squashed one: all of the rim, the bottom beam, a third of the rest.
RIM, BEAM = 6, 5
_REST = CUT - RIM - BEAM
SQUASH = np.array([*range(RIM), *(RIM + (2 * k + 1) * (_REST + CUT) // (2 * _REST) for k in range(_REST)),
                   *range(2 * CUT - BEAM, 2 * CUT)])


def lower(data, palette, path=None, braced=False):
    """TMP bytes of a 4-level cliff piece -> the 2-level one (pieces that are flat come back unchanged).
    braced: a wall with steel crosses, which must stay whole."""
    t = Tmp(data)
    tall = any(c.extra is not None and c.height == 0 and c.y - c.ey > 2 * HALF for c in t.cells)
    if not tall and not any(c.height for c in t.cells):
        return data
    x0, y0, x1, y1 = t.bounds()
    w, h = x1 - x0, y1 - y0 + CUT
    pic, own, zed = np.zeros((h, w), np.uint8), np.full((h, w), -1), np.zeros((h, w), np.uint8)
    top, foot, first = np.full(w, -1), np.full(w, h), np.full(w, h)               # lowest row of high ground, highest row of low ground
    overhangs = []
    for k, c in enumerate(t.cells):
        zo, ez = struct.unpack_from("<2i", data, c.pos + 12)
        cy = c.y - c.height * HALF - y0
        rr, cc = SPOT[:, 0] + cy, SPOT[:, 1] + c.x - x0
        pic[rr, cc], own[rr, cc] = c.pixels, 2 * k
        for x in range(CX):
            col = c.x - x0 + x
            if c.height:
                top[col] = max(top[col], cy + CY - 2 - EDGE[x])
            else:
                first[col] = min(first[col], cy + EDGE[x])
                foot[col] = min(foot[col], cy + EDGE[x]) if foot[col] == h else max(foot[col], cy + EDGE[x])
        if c.extra is not None:
            ey, ex = c.ey - c.height * HALF - y0, c.ex - x0
            z = np.frombuffer(data, np.uint8, c.ew * c.eh, c.pos + ez).reshape(c.eh, c.ew) if ez and c.flags & 2 else \
                np.full((c.eh, c.ew), 22, np.uint8)
            m = c.extra > 0
            overhangs.append((k, c, ey, ex, m, z))
    for k, c, ey, ex, m, z in overhangs:                    # walls stand in front of all ground
        area = np.s_[ey:ey + c.eh, ex:ex + c.ew]
        pic[area][m], own[area][m], zed[area][m] = c.extra[m], 2 * k + 1, z[m]

    # Per column: how much to take out, and where the cut may run.
    solid = own >= 0
    take, lo, hi = np.zeros(w, int), np.zeros(w, int), np.zeros(w, int)
    line = foot_line(path, x0, y0, w) if path else np.full(w, -1)
    for x in range(w):
        rows = np.flatnonzero(solid[:, x])
        if not len(rows):
            continue
        if line[x] >= 0:
            take[x], lo[x], hi[x] = CUT, max(line[x] - 2 * CUT + 9, 1), line[x] - CUT - 2
        elif foot[x] == h:                                    # only high ground here: all of it drops
            take[x], lo[x], hi[x] = CUT, h, h
        elif path and top[x] >= 0:                          # no wall between high and low ground here
            take[x], lo[x], hi[x] = CUT, top[x] + 1, top[x] + 1
        elif top[x] >= 0:
            base = top[x] + 1 + 2 * CUT
            take[x], lo[x], hi[x] = CUT, base - 2 * CUT + 8, base - CUT - 4
        else:
            if path:
                foot[x] = first[x]
            above = foot[x] - rows[0]
            if above > 6:
                take[x] = min(CUT, above * 4 // 5)
                lo[x], hi[x] = max(foot[x] - take[x] - 14, rows[0] + 1), foot[x] - take[x]
                lo[x] = min(lo[x], hi[x])
    cost = np.full((h + 1, w), 1e9)
    rgb = palette.astype(float)[pic]
    for x in range(w):
        if not take[x] or lo[x] >= h:
            continue
        nominal = (lo[x] + hi[x]) / 2
        ends = x < 2 or x > w - 3
        for s in range(lo[x], hi[x] + 1):
            a, b = min(s, h - 1), min(s + take[x], h - 1)
            c = abs(rgb[a, x] - rgb[b, x]).sum() + abs(rgb[a - 1, x] - rgb[b - 1, x]).sum()
            c += 0 if own[a, x] >= 0 and own[b, x] >= 0 else 300
            cost[s, x] = c + abs(s - nominal) * (30 if ends else 2)
    seam = np.zeros(w, int)
    runs = np.split(np.arange(w), np.flatnonzero(np.diff(((take > 0) & (lo < h)) + 2 * (line >= 0))) + 1)
    for run in runs:
        if not take[run[0]] or lo[run[0]] >= h:
            seam[run] = np.where(take[run] > 0, h, 0)
            continue
        total, back = cost[:, run[0]].copy(), []
        for x in run[1:]:
            pad = np.pad(total, 3, constant_values=1e12)
            opts = np.stack([pad[3 + d:3 + d + h + 1] + 12 * abs(d) for d in range(-3, 4)])
            back.append(opts.argmin(0) - 3)
            total = opts.min(0) + cost[:, x]
        s = int(total.argmin())
        seam[run[-1]] = s
        for x, b in zip(run[:0:-1], back[::-1]):
            s = min(max(s + int(b[s]), 0), h)
            seam[x - 1] = s

    new, who, znew = np.zeros_like(pic), np.full((h, w), -1), np.zeros_like(zed)
    for x in range(w):
        s, r = seam[x], take[x]
        src = np.arange(h)
        src = np.where(src - r < s, src - r, src)
        if braced and line[x] >= 0:
            src = np.arange(h) - CUT * (np.arange(h) < line[x])
            src[line[x] - CUT:line[x]] = line[x] - 2 * CUT + SQUASH
        ok = src >= 0
        new[ok, x], who[ok, x], znew[ok, x] = pic[src[ok], x], own[src[ok], x], zed[src[ok], x]

    # Hand the pixels back to the cells: diamonds sample the picture, everything else goes to an overhang.
    covered = np.zeros((h, w), bool)
    place = {}
    for k, c in enumerate(t.cells):
        height = 2 if c.height == 4 else c.height
        cy = c.y - height * HALF - y0
        rr, cc = SPOT[:, 0] + cy, SPOT[:, 1] + c.x - x0
        place[k] = height, cy
        covered[rr, cc] = True
    over = who >= 0
    layer = np.where(over & (who % 2 == 1), who // 2, -1)
    stray = over & ~covered & (layer < 0)
    holders = [k for k, c in enumerate(t.cells) if c.extra is not None]
    for r, x in np.argwhere(stray):
        near = min(holders, key=lambda k: (t.cells[k].height > 0, abs(t.cells[k].x - x0 + CX // 2 - x)), default=None)
        if near is not None:
            layer[r, x] = near
            znew[r, x] = znew[max(r - 1, 0), x] or 22
    out = bytearray(data[:16 + 4 * t.w * t.h])
    for k, c in enumerate(t.cells):
        height, cy = place[k]
        rr, cc = SPOT[:, 0] + cy, SPOT[:, 1] + c.x - x0
        px = np.where(new[rr, cc] > 0, new[rr, cc], c.pixels).astype(np.uint8)
        zo = struct.unpack_from("<i", data, c.pos + 12)[0]
        body = px.tobytes() + (data[c.pos + zo:c.pos + zo + 900] if c.flags & 2 else b"")
        head = bytearray(data[c.pos:c.pos + 52])
        m = layer == k
        flags, offs = c.flags & ~1, (0, 0)
        ex = ey = ew = eh = 0
        if m.any():
            r0, r1 = np.flatnonzero(m.any(1))[[0, -1]]
            q0, q1 = np.flatnonzero(m.any(0))[[0, -1]]
            cut = np.s_[r0:r1 + 1, q0:q1 + 1]
            eh, ew = m[cut].shape
            ex, ey, flags = int(q0) + x0, int(r0) + y0 + height * HALF, flags | 1
            offs = 52 + len(body), 52 + len(body) + ew * eh if c.flags & 2 else 0
            body += np.where(m[cut], new[cut], 0).astype(np.uint8).tobytes()
            if c.flags & 2:
                body += np.where(m[cut], znew[cut], 0).astype(np.uint8).tobytes()
        struct.pack_into("<i", head, 8, offs[0])
        struct.pack_into("<i4iI", head, 16, offs[1], ex, ey, ew, eh, flags)
        head[40] = height
        struct.pack_into("<i", out, 16 + 4 * c.index, len(out))
        out += head + body
    return bytes(out)


# --- where low meets high ----------------------------------------------------------
def junction_heights():
    """The 24 ways ground, a low top and a high top can meet at one corner: heights of a 2x2 tile's cells."""
    ring = ((0, 0), (1, 0), (1, 1), (0, 1))                 # once around the corner
    out = []
    for twice in (0, 2, 4):
        a, b = (h for h in (0, 2, 4) if h != twice)
        for turn in range(4):
            for pair in ((a, b), (b, a)):
                levels = (twice, twice, *pair)
                out.append({ring[(turn + i) % 4]: levels[i] for i in range(4)})
    return out


JUNCTION_COUNT = len(junction_heights())


class Part:
    """One cell of a tile, with its overhang and depth pixels at hand."""

    def __init__(self, data, spot):
        t = Tmp(data)
        c = next(c for c in t.cells if (c.index % t.w, c.index // t.w) == spot)
        zo, ez = struct.unpack_from("<2i", data, c.pos + 12)
        deep = c.flags & 2
        self.head, self.pixels, self.extra = data[c.pos:c.pos + 52], c.pixels, None
        self.depth = np.frombuffer(data, np.uint8, 900, c.pos + zo) if deep else np.full(900, 15, np.uint8)
        if c.extra is not None:
            z = np.frombuffer(data, np.uint8, c.ew * c.eh, c.pos + ez).reshape(c.eh, c.ew) if ez and deep else \
                np.where(c.extra > 0, 22, 0).astype(np.uint8)
            self.extra = c.ex - c.x, c.ey - c.y, c.extra, z


def straight_pieces(tiles):
    """The straight walls among a set's tiles: front along x, front along y, and the two back rims."""
    shapes = [((0, 0, 4), (0, 1, 0), (1, 0, 4), (1, 1, 0)), ((0, 0, 4), (0, 1, 4), (1, 0, 0), (1, 1, 0)),
              ((0, 0, 4), (1, 0, 4)), ((0, 0, 4), (0, 1, 4))]
    out = []
    for shape in shapes:
        for d in tiles:
            t = Tmp(d)
            if tuple(sorted((c.index % t.w, c.index // t.w, c.height) for c in t.cells)) == shape:
                out.append(d)
                break
        else:
            out.append(None)
    return out


def junctions(dry, wet, palette, squash=False):
    """24 tiles joining low to high walls. dry, wet: the straight pieces to build from (wet: the ground is water).
    squash: shorten the walls like steel-braced ones."""
    front, side, back, left = dry
    paths = [(0, 1), (2, 1)], [(1, 2), (1, 0)]
    tall = [(wet or dry)[i] for i in (0, 1)]
    half = [lower(d, palette, p, squash) for d, p in zip(tall, paths)]
    step = [lower(d, palette, p, squash) for d, p in zip((front, side), paths)]
    u, v = (np.array([x for _, x in SPOT]) - 29.5) / 60, (SPOT[:, 0] - 14) / 30
    # Which edge a pixel is nearest to: towards y-1 (upper right), x+1, y+1, x-1.
    nearest = np.argmin([.5 - u + v, .5 - u - v, .5 + u - v, .5 + u + v], 0)
    out = []
    for heights in junction_heights():
        cells = []
        for (x, y), h in heights.items():
            parts = {}
            for e, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
                other = heights.get((x + dx, y + dy))
                if other is None or other == h:
                    continue
                lo = min(h, other)
                kit = step if lo == 2 else tall if abs(h - other) == 4 else half
                if other > h and e == 0:
                    parts[e] = Part(kit[0], (x, 1))
                elif other > h and e == 3:
                    parts[e] = Part(kit[1], (1, y))
                elif other < h and e == 2:
                    parts[e] = Part(kit[0], (x, 0))
                elif other < h and e == 1:
                    parts[e] = Part(kit[1], (0, y))
                elif other < h:
                    parts[e] = Part(back if e == 0 else left, (x, 0) if e == 0 else (0, y))
            plain = Part((half if h == 0 else step)[0], (x, 1 if h < 4 else 0))
            base = next(iter(parts.values()), plain)
            px, z = base.pixels.copy(), base.depth.copy()
            for e, p in parts.items():
                m = nearest == e
                px[m], z[m] = p.pixels[m], p.depth[m]
            hang = [p.extra for p in parts.values() if p.extra]
            cells.append(((x, y), h, base.head, px, z, hang))
        cells.sort(key=lambda c: (c[0][1], c[0][0]))
        out.append(pack(cells))
    return out


def pack(cells):
    """TMP bytes of a 2x2 tile from (cell, height, header, pixels, depth, overhangs)."""
    out = bytearray(struct.pack("<4i4i", 2, 2, CX, CY, 0, 0, 0, 0))
    for (x, y), h, head, px, z, hang in cells:
        head = bytearray(head)
        px_x, px_y = CX // 2 * (x - y), HALF * (x + y)
        body, eo, ez, rect, flags = px.tobytes() + z.tobytes(), 0, 0, (0, 0, 0, 0), 2
        if hang:
            x0, y0 = min(a[0] for a in hang), min(a[1] for a in hang)
            x1, y1 = max(a[0] + a[2].shape[1] for a in hang), max(a[1] + a[2].shape[0] for a in hang)
            pic, deep = np.zeros((2, y1 - y0, x1 - x0), np.uint8)
            for ax, ay, p, q in hang:
                m = p > 0
                area = np.s_[ay - y0:ay - y0 + p.shape[0], ax - x0:ax - x0 + p.shape[1]]
                pic[area][m], deep[area][m] = p[m], q[m]
            eo, ez, flags = 52 + len(body), 52 + len(body) + pic.size, 3
            rect = px_x + x0, px_y + y0, x1 - x0, y1 - y0
            body += pic.tobytes() + deep.tobytes()
        struct.pack_into("<9iI", head, 0, px_x, px_y, eo, 52 + 900, ez, *rect, flags)
        head[40] = h
        struct.pack_into("<i", out, 16 + 4 * (x + 2 * y), len(out))
        out += head + body
    return bytes(out)


# --- small ramps -------------------------------------------------------------------
# A ramp two levels up and two cells wide comes as two 2x2 tiles, each half ramp, half cliff end.
# Cell: a number is flat ground at that height, (ramp type, base height) is a slope tile.
_UP = {4: lambda x, y: 1 - y, 3: lambda x, y: 1 - x, 1: lambda x, y: x, 2: lambda x, y: y}   # corner heights


def ramp_cells():
    """The 8 tiles as {cell: ground}: up towards y-1 (left, right), x-1 (front, back), x+1 and y+1 likewise."""
    out = []
    for kind, along in ((4, "x"), (3, "y"), (1, "y"), (2, "x")):
        far = 1 if kind in (1, 2) else 0                    # row (or column) that lies at the top of the slope
        for cliff in ((0, 1) if along == "x" else (1, 0)):
            cells = {}
            for i in (0, 1):
                for j in (0, 1):
                    c = (i, j) if along == "x" else (j, i)
                    top = j == far
                    cells[c] = (2 if top else 0) if i == cliff else (kind, 1 if top else 0)
            out.append(cells)
    return out


RAMP_COUNT = 8
# The cells of Mental Omega's big natural slopes where rubble spills onto the grass:
# per small ramp tile, (big slope tile, its cell for our upper half, for our lower half).
RUBBLE = [(1, (2, 1), (2, 2)), (2, (0, 1), (0, 2)), (3, (1, 0), (2, 0)), (4, (1, 2), (2, 2)),
          (9, (2, 0), (1, 0)), (8, (2, 2), (1, 2)), (5, (2, 2), (2, 1)), (6, (0, 2), (0, 1))]


def wobble(seed, n, step):
    """n smooth random values in 0..1 with bumps about step pixels long."""
    rng = np.random.default_rng(seed)
    return np.interp(np.arange(n), np.arange(0, n + step, step), rng.random(len(np.arange(0, n + step, step))))


def small_ramps(dry, slopes, palette, big=None, squash=False):
    """8 tiles: ramps up a low wall. dry: the straight pieces; slopes: {ramp type: TMP bytes of the plain slope}.
    big: for natural cliffs, the ten tiles of the matching big slope; rock and ramp then blend raggedly."""
    front, side, back, left = dry
    paths = [(0, 1), (2, 1)], [(1, 2), (1, 0)]
    kit = [lower(d, palette, p, squash) for d, p in zip((front, side), paths)]
    u, v = (np.array([x for _, x in SPOT]) - 29.5) / 60, (SPOT[:, 0] - 14) / 30
    reach = np.array([.5 - u + v, .5 - u - v, .5 + u - v, .5 + u + v])
    if big:                                                 # fray the lines between differently covered parts
        grain = np.random.default_rng(3)
        coarse = grain.random((4, CY // 3 + 2, CX // 4 + 2)).repeat(3, 1).repeat(4, 2)
        reach += .3 * coarse[:, SPOT[:, 0], SPOT[:, 1]] + .12 * grain.random(reach.shape)
    nearest = np.argmin(reach, 0)

    def corner(ground, x, y):
        """Height of a cell's corner; x, y are 0 or 1 within the cell."""
        return ground if isinstance(ground, int) else ground[1] + _UP[ground[0]](x, y)

    def face(tile, spot, first, tops, feet, spill=None):
        """The part of a straight wall between two sloping edges. tops, feet: heights at its left and right end."""
        ex, ey, art, z = Part(tile, spot).extra
        pic = np.zeros((90, 30), np.uint8)                  # rows count from 60 above the cell's corner
        for k in range(30):
            x, t = first + k, (k + .5) / 30
            base = 15 - (x + .5) / 2 if first == 0 else (x + .5) / 2 - 15
            top = base - HALF * (tops[0] + (tops[1] - tops[0]) * t)
            foot = base - HALF * (feet[0] + (feet[1] - feet[0]) * t)
            if spill is not None:                           # rock breaks over the edge and rolls onto the ramp
                high = min(1, (foot - top) / 8)
                over, under = spill
                top, foot = top - over[k] * high, foot + under[k] * high
            for y in range(int(top // 1) - 1, int(-(-foot // 1)) + 1):   # a pixel over, so no gaps show
                row = round(base - CUT + (y - top)) - ey     # same distance below the rim as on the full wall
                row = max(row, round(base - CUT) - ey - (4 if big else 0))
                if 0 <= row < art.shape[0] and 0 <= x - ex < art.shape[1]:
                    pic[y + 60, k] = art[row, x - ex]
        return first, -60, pic, np.where(pic > 0, 22, 0).astype(np.uint8)

    out = []
    for number, grounds in enumerate(ramp_cells()):
        cells = []
        for (x, y), g in grounds.items():
            level = g if isinstance(g, int) else g[1]
            hang, parts = [], {}
            mean = lambda q: sum(corner(q, a, b) for a in (0, 1) for b in (0, 1)) / 4
            for e, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
                other = grounds.get((x + dx, y + dy))
                if other is None:
                    continue
                full = isinstance(g, int) and isinstance(other, int) and g != other
                if isinstance(g, int) and mean(other) < g:  # this cell shows a rim here
                    parts[e] = Part(*((back, (x, 0)), (kit[1], (0, y)), (kit[0], (x, 0)), (left, (0, y)))[e])
                    if big and e in (0, 3) and parts[e].extra:
                        hang.append(parts[e].extra)         # rocks that stand up along the rim
                if e in (0, 3):                             # a neighbour behind may show its wall
                    if full and other > g:
                        p = Part(kit[0], (x, 1)) if e == 0 else Part(kit[1], (1, y))
                        parts[e] = p
                        hang.append(p.extra)
                        continue
                    if e == 0:                              # shared edge: left end x=0, right end x=1
                        tops = [corner(other, 0, 1), corner(other, 1, 1)]
                        feet = [corner(g, 0, 0), corner(g, 1, 0)]
                    else:                                   # left end y=1, right end y=0
                        tops = [corner(other, 1, 1), corner(other, 1, 0)]
                        feet = [corner(g, 0, 1), corner(g, 0, 0)]
                    if sum(tops) > sum(feet):
                        spill = None
                        if big:
                            seed = 100 * number + 10 * e + 2 * x + y
                            onto = not isinstance(g, int)   # the rock stands above this ramp, or carries it
                            over = 5 * wobble(seed, 30, 5) + 2 * wobble(seed + 1, 30, 2)
                            under = 8 * wobble(seed + 2, 30, 6) + 4 * wobble(seed + 3, 30, 2)
                            spill = (0 * over, under) if onto else (over, under / 3)
                        piece = face(kit[0], (x, 1), 30, tops, feet, spill) if e == 0 else \
                            face(kit[1], (1, y), 0, tops, feet, spill)
                        hang.append((piece[0], piece[1] + level * HALF, *piece[2:]))
            if isinstance(g, int):
                base = next(iter(parts.values()), None) or Part(kit[0], (x, 0 if g else 1))
                plain = Part(kit[0], (x, 0 if g else 1))
                px, z = plain.pixels.copy(), plain.depth.copy()
                for e, p in parts.items():
                    m = nearest == e
                    px[m], z[m] = p.pixels[m], p.depth[m]
                if not any(e == 2 for e in parts) and g:    # top cell without a front rim: no kerb there
                    calm = Part(kit[1], (0, y)) if 1 not in parts else Part(back, (x, 0))
                    m = nearest == 2
                    px[m], z[m] = calm.pixels[m], calm.depth[m]
            else:
                base = Part(slopes[g[0]], (0, 0))
                if big:
                    tile, upper, lower_half = RUBBLE[number]
                    base = Part(big[tile - 1], upper if g[1] else lower_half)
                    if base.head[42] != g[0]:
                        raise ValueError(f"big slope {tile} is laid out differently")
                px, z = base.pixels.copy(), base.depth.copy()
                if base.extra:
                    hang.insert(0, base.extra)
                if big:                                     # that art is blank where its neighbours covered it
                    under = Part(slopes[g[0]], (0, 0))
                    px = np.where(px > 0, px, under.pixels)
                    if under.extra:
                        hang.insert(0, under.extra)
            cells.append(((x, y), level, base.head, px, z, hang))
        cells.sort(key=lambda c: (c[0][1], c[0][0]))
        out.append(pack([trim(c, cells) for c in cells]))
    return out


def trim(cell, cells):
    """Cut from a cell's overhang what the ground of cells in front of it hides."""
    (x, y), level, head, px, z, hang = cell
    kept = []
    for ex, ey, art, deep in hang:
        art = art.copy()
        for (i, j), other, _, theirs, _, _ in cells:
            if i + j <= x + y:
                continue
            dx, dy = CX // 2 * ((i - j) - (x - y)), HALF * ((i + j) - (x + y)) - HALF * (other - level)
            rr, cc = SPOT[:, 0] + dy - ey, SPOT[:, 1] + dx - ex
            ok = (rr >= 0) & (rr < art.shape[0]) & (cc >= 0) & (cc < art.shape[1]) & (theirs > 0)
            art[rr[ok], cc[ok]] = 0
        if art.any():
            kept.append((ex, ey, art, deep))
    return (x, y), level, head, px, z, kept
