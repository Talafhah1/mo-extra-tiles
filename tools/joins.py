"""How one kind of cliff turns into another half way along a wall tile."""
import numpy as np

from lower import CX, HALF, SPOT, Part, pack, wobble
from tmplib import Tmp

UP, LEFT = 200, 100                                         # where a tile's corner lies in a picture


class Join:
    """Puts the left part of one wall tile and the right part of another together, both laid out alike."""
    REACH = 12                                              # how far a cut may stray from the middle, in pixels
    TUFTS = (1, 2, 4, 3, 1, 0, 2, 5, 6, 3, 2, 0, 1, 4, 3)   # grass over a pavement's edge, going away from the wall
    POST, CAP = .13, .035                                   # half a post's width and what its cap adds, in cells

    def __init__(self, t, path, drop, level, wet, seed=0):
        """drop: levels of wall that show; level: height of the ground on top."""
        self.palette, self.wet, self.ground_art, self.seed = t.palette.astype(float), wet, t.ground, seed
        self.path, self.drop, self.level = path, drop, level
        ends = sorted((CX // 2 * (x - y) + CX // 2, HALF * (x + y)) for x, y in (path[0], path[-1]))
        self.ends = ends
        self.x, foot = ((ends[0][k] + ends[1][k]) / 2 for k in (0, 1))
        dx, dy = path[-1][0] - path[0][0], path[-1][1] - path[0][1]
        self.slope = np.clip(2 * (-dy - dx) / (dx - dy), -2, 2) if dx != dy else 0      # of a line square to the wall
        self.rim, self.foot = foot - HALF * level, foot - HALF * (level - drop)
        self.rows = np.arange(-UP, 300)
        self.off = np.minimum(self.rows - self.rim, 0) + np.maximum(self.rows - self.foot, 0)
        self.edge = np.clip(np.round(self.x + self.slope * self.off), 20 - LEFT, 280).astype(int)

    # --- cuts: column of the first pixel of the right part, for each row

    def tufted(self, grass_left):
        """Two grounds that meet along the grid, square to the wall, with grass over the edge. grass_left: None for none."""
        if grass_left is None:
            return self.edge
        away = np.abs(self.off).astype(int)
        tufts = np.array(self.TUFTS)[away % len(self.TUFTS)] * (away > 0)
        return self.edge + (tufts if grass_left else -tufts)

    def ragged(self):
        """A crumbled edge straight up the screen; differs from pixel to pixel, so by row and column."""
        line = self.x + 14 * (wobble(self.seed, 500, 9) - .5) + 6 * (wobble(self.seed + 1, 500, 2) - .5)
        grain = np.random.default_rng(self.seed).random((500, 400)) * 5
        return np.arange(400)[None] - LEFT + grain >= line[:, None]

    def alike(self, left, right):
        """Where two kinds of rock look most alike."""
        reach = np.arange(-self.REACH, self.REACH + 1)
        at, rows = self.edge[:, None] + reach + LEFT, np.arange(len(self.rows))[:, None]
        a, b = (self.palette[self.picture(d)] for d in (left, right))
        unlike = sum(np.abs(a[rows, at + k] - b[rows, at + k]).sum(2) for k in (-1, 0)) / 300
        return self.edge + reach[self.seam(unlike + .02 * np.abs(reach), .12)]

    def seam(self, cost, slack):
        """The cheapest line down the rows. cost: by row and place across; slack: price of a step sideways."""
        total, back = cost[0].copy(), np.zeros(cost.shape, int)
        n = cost.shape[1]
        step = np.abs(np.arange(n)[:, None] - np.arange(n)[None])
        move = slack * (.6 * step + .25 * step ** 2)        # long steps look like stairs
        for k in range(1, len(cost)):
            ways = total[:, None] + move
            back[k] = ways.argmin(0)
            total = ways.min(0) + cost[k]
        line = [int(total.argmin())]
        for k in range(len(cost) - 1, 0, -1):
            line.append(back[k][line[-1]])
        return np.array(line[::-1])

    # --- pictures

    def picture(self, data):
        """A tile as seen: palette entries, by row and column."""
        out = np.zeros((500, 400), np.uint8)
        t = Tmp(data)
        for c in t.cells:
            keep = c.pixels > 0
            out[(SPOT[:, 0] + c.y - HALF * c.height + UP)[keep], (SPOT[:, 1] + c.x + LEFT)[keep]] = c.pixels[keep]
        for c in t.cells:
            if c.extra is not None:
                y, x = np.nonzero(c.extra)
                out[y + c.ey - HALF * c.height + UP, x + c.ex + LEFT] = c.extra[y, x]
        return out

    def open_ground(self, data):
        """The same cells without any cliff."""
        out = np.zeros((500, 400), np.uint8)
        for c in Tmp(data).cells:
            art = c.pixels if self.wet and not c.height else self.ground_art[c.index % len(self.ground_art)]
            keep = art > 0
            out[(SPOT[:, 0] + c.y - HALF * c.height + UP)[keep], (SPOT[:, 1] + c.x + LEFT)[keep]] = art[keep]
        return out

    def wall_mask(self, kerb):
        """Pixels of the wall itself, its kerb included."""
        y, x = np.mgrid[-UP:300, -LEFT:300] + .5
        (x0, y0), (x1, y1) = self.ends
        rim = y0 + (y1 - y0) * (x - x0) / (x1 - x0) - HALF * self.level
        face = (y >= rim - 1) & (y <= rim + HALF * self.drop + 1) if self.drop else np.zeros(x.shape, bool)
        a, b = x / (CX // 2) - 1, y / HALF + self.level     # place on the upper ground: a = x - y, b = x + y
        (px, py), (qx, qy) = self.path[0], self.path[-1]
        away = ((qy - py) * ((b + a) / 2 - px) - (qx - px) * ((b - a) / 2 - py)) / np.hypot(qx - px, qy - py)
        return face | (away > -.03) & (away < kerb)         # the upper ground is on the left of the path

    def nearest(self, rgb, among):
        used = np.unique(among[among > 0])
        return used[((np.asarray(rgb)[..., None, :] - self.palette[used]) ** 2).sum(-1).argmin(-1)]

    def post(self, built, kerb):
        """A picture of a plain square post that stands on the wall line, in the colours of the built wall."""
        out, paint = np.zeros((500, 400), np.uint8), {}
        art = self.picture(built)
        rim = self.palette[art[kerb & (art > 0)]]
        bright = rim.sum(1)
        stone = rim[bright >= np.percentile(bright, 60)].mean(0)
        x, y = ((self.path[0][k] + self.path[-1][k]) / 2 for k in (0, 1))
        top, foot = HALF * self.level + 5, HALF * (self.level - self.drop)
        grain = np.random.default_rng(self.seed)
        cx, cy = CX // 2 * (x - y) + CX // 2, HALF * (x + y)

        def box(r, z0, z1, lid, left, right):
            wide = 2 * r * (CX // 2)
            for col in range(int(np.floor(cx - wide)), int(np.ceil(cx + wide))):
                d = abs(col + .5 - cx)
                if d >= wide:
                    continue
                deep = (wide - d) / 2                       # half the lid's height in this column
                shade = left if col + .5 < cx else right
                for row in range(int(np.round(cy + deep - z1)), int(np.round(cy + deep - z0))):
                    light = shade * (1 + .05 * (grain.random() - .5))
                    colour = stone * light
                    if self.wet and self.drop:              # weed and damp near the water
                        damp = np.clip((14 - (cy + deep - z0 - row)) / 10, 0, 1)
                        colour = colour * (1 - .55 * damp) + np.array([48, 62, 30]) * .5 * damp
                    paint[row + UP, col + LEFT] = colour
                for row in range(int(np.round(cy - deep - z1)), int(np.round(cy + deep - z1))):
                    paint[row + UP, col + LEFT] = stone * lid * (1 + .04 * (grain.random() - .5))
        box(self.POST, foot, top - 3, 1, .80, .58)
        box(self.POST + self.CAP, top - 3, top, 1.04, .92, .68)
        out[tuple(np.array(list(paint)).T)] = self.nearest(np.array(list(paint.values())), art)
        return out

    # --- joins

    def cut(self, left, right, is_right):
        """The left part of one tile and the right part of the other. is_right: a cut, or a picture of the right part."""
        if is_right.ndim == 1:
            is_right = np.arange(400)[None] - LEFT >= is_right[:, None]
        return self.build(left, right, is_right)

    def posted(self, rock, built, rock_left, kerb=.17):
        """Rock on one side, a built wall on the other, and a post over the join. The ground is the rock's all over, so
        paving ends with the tile and stones may lie where they fall."""
        stone, wall, ground = self.picture(rock), self.picture(built), self.open_ground(rock)
        own = self.wall_mask(kerb) & (wall > 0)
        if self.wet:                                        # water keeps the built wall's shadow
            low = np.zeros(own.shape, bool)
            for c in Tmp(built).cells:
                if not c.height:
                    low[SPOT[:, 0] + c.y + UP, SPOT[:, 1] + c.x + LEFT] = True
            own |= low & (np.arange(500)[:, None] - UP > 0) & ~self.above() & (wall > 0)
        plain = np.where(own, wall, ground)
        near = lambda rgb: np.log(np.exp(-((self.palette[:, None] - rgb[None, ::7]) ** 2).sum(2) / 300).mean(1) + 1e-4)
        soil = np.concatenate([self.palette[g] for g in self.ground_art])
        inner = self.wall_mask(0) & (stone > 0) if self.drop else stone > 0
        score = np.where(stone > 0, (near(self.palette[stone[inner]]) - near(soil))[stone], -9)
        pad = np.pad(score, 1)                              # judged over a few pixels
        rocky = sum(pad[i:i + 500, j:j + 400] for i in range(3) for j in range(3)) / 9 > .5
        reach = np.arange(-self.REACH, self.REACH + 1)
        at, rows = self.edge[:, None] + reach + LEFT, np.arange(500)[:, None]
        cost = 1. * (rocky[rows, at - 1] & rocky[rows, at]) + .02 * np.abs(reach)
        hidden = (self.rows > self.rim - 6) & (self.rows < self.foot + 3)
        cost[hidden] += 5 * np.abs(reach)                   # behind the post
        cut = self.edge + reach[self.seam(cost, .2)]
        is_right = np.arange(400)[None] - LEFT >= cut[:, None]
        on_rock = is_right != rock_left
        look = np.where(on_rock, stone, plain)
        post = self.post(built, self.wall_mask(kerb) & ~self.wall_mask(0))
        look = np.where(post > 0, post, look)
        left, right = (rock, built) if rock_left else (built, rock)
        self.built_side = 1 if rock_left else 0
        return self.build(left, right, is_right, look, post, own)

    def above(self):
        """Pixels above the foot of the wall."""
        y, x = np.mgrid[-UP:300, -LEFT:300] + .5
        (x0, y0), (x1, y1) = self.ends
        return y < y0 + (y1 - y0) * (x - x0) / (x1 - x0) - HALF * (self.level - self.drop)

    def build(self, left, right, is_right, look=None, post=None, own=None):
        """TMP bytes from two tiles. look: picture to show instead of the tiles' own; own: what is wall in the built one."""
        a, b = sorted((Tmp(left), Tmp(right)), key=lambda t: -len(t.cells))     # Snow's own leave out an all-water cell
        have = [{c.index: c.height for c in Tmp(d).cells} for d in (left, right)]
        if a.w != b.w or not {c.index: c.height for c in b.cells}.items() <= {c.index: c.height for c in a.cells}.items():
            raise ValueError("the two tiles are laid out differently")
        rest = None if post is None else post > 0
        cells = []
        for c in a.cells:
            spot = c.index % a.w, c.index // a.w
            parts = [Part(d, spot) if c.index in h else None for d, h in zip((left, right), have)]
            parts = parts[0] or parts[1], parts[1] or parts[0]
            x0, y0 = c.x + LEFT, c.y - HALF * c.height + UP
            rows, cols = SPOT[:, 0] + y0, SPOT[:, 1] + x0
            m = ~is_right[rows, cols]
            px, z = np.where(m, parts[0].pixels, parts[1].pixels), np.where(m, parts[0].depth, parts[1].depth)
            if look is not None:
                px = np.where(look[rows, cols] > 0, look[rows, cols], px)
                rest[rows, cols] = False
            hang = []
            for side, p in enumerate(parts):
                if p.extra and not (side and parts[0] is parts[1]):
                    ex, ey, art, deep = p.extra
                    r, k = np.mgrid[ey:ey + art.shape[0], ex:ex + art.shape[1]] + np.array([y0, x0])[:, None, None]
                    mine = (is_right[r, k] == bool(side)) & (art > 0)
                    if look is not None:
                        built = own is not None and side == self.built_side
                        mine = mine & (own[r, k] | (post[r, k] > 0)) if built else mine
                        art = np.where(mine, look[r, k], 0)
                        rest[r[art > 0], k[art > 0]] = False
                    else:
                        art = np.where(mine, art, 0)
                    if art.any():
                        hang.append((ex, ey, art, deep))
            cells.append([spot, c.height, parts[0 if m.mean() > .5 else 1].head, px.astype(np.uint8),
                          z.astype(np.uint8), hang, (x0, y0)])
        if rest is not None and rest.any():                 # what sticks out of the tile's ground goes to the front cell
            r, k = np.nonzero(rest)
            x0, y0 = cells[-1][6]
            art = np.where(rest, post, 0)[r.min():r.max() + 1, k.min():k.max() + 1]
            cells[-1][5].append((k.min() - x0, r.min() - y0, art, np.where(art > 0, 22, 0).astype(np.uint8)))
        return pack([tuple(c[:6]) for c in cells], a.w, a.h)
