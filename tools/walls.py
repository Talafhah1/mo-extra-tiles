"""Lay cliff pieces along a wall line."""
import random
from collections import Counter, defaultdict


class Cover:
    """Tile a run of steps with pieces, unused ones first."""

    def __init__(self, shapes, rng=None):
        self.shapes = shapes                                # (set, number) -> [(cx, cy, height, blank)]
        self.rng = rng or random.Random(1)

    def cells(self, piece, at):
        ox, oy = at[0] - piece.start[0], at[1] - piece.start[1]
        for name, n, x, y in piece.tiles:
            for cx, cy, h, blank in self.shapes[name, n]:
                yield (ox + x + cx, oy + y + cy), h, blank

    def fits(self, piece, at, level, height, taken, water):
        got = set()
        for c, h, blank in self.cells(piece, at):
            if c in taken or c in got:
                return None
            got.add(c)
            if piece.kind == "ramp":
                continue
            want = height(c)
            # The rim may cross a cell that counts as high or low; anywhere else heights must agree.
            if want is not None and want != level + h:
                return None
            if h == 0 and not blank and piece.kind != "any" and (c in water) != (piece.kind == "wet"):
                return None
        return got

    def run(self, start, steps, level, pieces, height, taken, water=(), used=(), fixed=None):
        """[(piece, corner)] or None. fixed: {step index: piece} that must go there."""
        by_step = defaultdict(list)
        for p in pieces:
            by_step[p.steps[0]].append(p)
        fixed = fixed or {}
        at = [start]
        for d in steps:
            at.append((at[-1][0] + d[0], at[-1][1] + d[1]))
        taken, used, plan = set(taken), Counter(used), []
        state = []                                          # per placed piece: remaining options, cells
        budget = [8000 + 40 * len(steps)]

        def options(i):
            if i in fixed:
                cands = [fixed[i]]
            else:
                nxt = min((k for k in fixed if k > i), default=len(steps))
                cands = [p for p in by_step[steps[i]] if i + len(p.steps) <= nxt]
            out = []
            for p in cands:
                if tuple(steps[i:i + len(p.steps)]) == p.steps:
                    cells = self.fits(p, at[i], level, height, taken, water)
                    if cells:
                        bends = len(set(p.steps)) > 1
                        out.append((used[repr(p)] > 0, used[repr(p)], -bends, -len(p.steps), self.rng.random(), p, cells))
            out.sort(key=lambda o: o[:5], reverse=True)
            return out

        i = 0
        stack = [options(0)]
        self.stuck = (0, at[0])
        while True:
            budget[0] -= 1
            if budget[0] < 0:
                return None
            if stack[-1]:
                o = stack[-1].pop()
                p, cells = o[5], o[6]
                plan.append((p, at[i]))
                state.append(cells)
                taken |= cells
                used[repr(p)] += 1
                i += len(p.steps)
                if i > self.stuck[0]:
                    self.stuck = (i, at[i])
                if i == len(steps):
                    return plan
                stack.append(options(i))
            else:
                stack.pop()
                if not plan:
                    return None
                p, _ = plan.pop()
                taken -= state.pop()
                used[repr(p)] -= 1
                i -= len(p.steps)


def sample_height(regions):
    """Ground height per cell from [(polygon, delta)]; None where a rim cuts the cell."""
    import numpy as np
    grids = []
    for poly, delta in regions:
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
        q = (np.arange(4) + .5) / 4 + .003                  # off the diagonals
        X = (np.arange(x0, x1)[:, None] + q[None]).ravel()
        Y = (np.arange(y0, y1)[:, None] + q[None] * .97 + .011).ravel()
        X, Y = np.meshgrid(X, Y, indexing="ij")
        inside = np.zeros(X.shape, bool)
        for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
            if ay != by:
                cross = (ay > Y) != (by > Y)
                inside ^= cross & (X < (bx - ax) * (Y - ay) / (by - ay) + ax)
        n = inside.reshape(x1 - x0, 4, y1 - y0, 4).sum((1, 3))
        grids.append((x0, y0, n, delta))

    def height(c):
        total = 0
        for x0, y0, n, delta in grids:
            i, j = c[0] - x0, c[1] - y0
            if 0 <= i < n.shape[0] and 0 <= j < n.shape[1] and n[i, j]:
                if n[i, j] < 16:
                    return None
                total += delta
        return total

    return height


def corners(start, steps):
    out = [start]
    for d in steps:
        out.append((out[-1][0] + d[0], out[-1][1] + d[1]))
    return out


def problems(chains, height, shapes):
    """Check finished walls cell by cell: overlaps and wrong heights."""
    seen, bad = {}, []
    cover = Cover(shapes)
    for level, plan in chains:
        for p, at in plan:
            for c, h, _ in cover.cells(p, at):
                if c in seen:
                    bad.append(f"{p} and {seen[c]} overlap at {c}")
                seen[c] = p
                want = height(c)
                if p.kind != "ramp" and want is not None and want != level + h:
                    bad.append(f"{p} has {level + h} at {c}, ground is {want}")
    return seen, bad
