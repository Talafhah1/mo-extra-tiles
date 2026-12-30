"""Paving of irregular stones, such as the red pavement: finds its stones, so that a shoreline can end along them.

All versions of such a tile have the same stones, and these run on from cell to cell. Two pieces that meet therefore have to
agree on the stones they share: those go by where the shoreline usually runs there, not by the outline of either piece."""
import heapq
from collections import Counter

import numpy as np

from lower import SPOT

SIDES = (0, 1), (0, -1), (1, 0), (-1, 0)
STRAIGHT = {*range(1, 5), *range(9, 13), *range(17, 21), *range(25, 29)}      # Mental Omega's straight shorelines
SPAN = 9                                                    # cells along each side of the field that is searched


def _mean(a, ok, r):
    """Mean over a square, of the pixels that count only."""
    def total(b):
        b = np.pad(b * 1., r + 1)
        c = b.cumsum(0).cumsum(1)
        k = 2 * r + 1
        return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k])[:a.shape[0], :a.shape[1]]
    return total(np.where(ok, a, 0)) / np.maximum(total(ok), 1)


def find_stones(brightness):
    """Middle (row, column) of the stone that each of a cell's 900 pixels belongs to, seen from the cell."""
    shape = SPAN * 30 + 2, SPAN * 60
    at = lambda x, y: (SPOT[:, 0] + 15 * (x + y), SPOT[:, 1] + 30 * (x - y + SPAN - 1))
    field, ok = np.zeros(shape), np.zeros(shape, bool)
    for x in range(SPAN):
        for y in range(SPAN):
            field[at(x, y)], ok[at(x, y)] = brightness, True
    joint = ok & (field - _mean(field, ok, 5) < -3)
    far = np.where(joint, 0., 99.)                          # from the nearest joint, rows counted double
    for _ in range(8):
        for axis, step in ((0, 2), (1, 1)):
            for way in (1, -1):
                far = np.minimum(far, np.roll(far, way, axis) + step)
    far = _mean(np.minimum(far, 6), np.ones(shape, bool), 1)
    queue, middles = [], []
    for y, x in np.argwhere(ok & (far > 1.3)):
        if far[y, x] >= far[max(0, y - 2):y + 3, max(0, x - 4):x + 5].max() and \
                all(4 * (y - a) ** 2 + (x - b) ** 2 > 36 for a, b in middles[-60:]):
            middles.append((y, x))
            heapq.heappush(queue, (-far[y, x], len(queue), y, x, len(middles)))
    stone, n = np.zeros(shape, int), len(queue)
    while queue:                                            # they grow until they meet
        _, _, y, x, i = heapq.heappop(queue)
        if stone[y, x]:
            continue
        stone[y, x] = i
        for a, b in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= a < shape[0] and 0 <= b < shape[1] and ok[a, b] and not stone[a, b]:
                n += 1
                heapq.heappush(queue, (-far[a, b], n, a, b, i))
    own = stone[at(SPAN // 2, SPAN // 2)]
    corner = np.array([15 * (SPAN - 1), 30 * (SPAN - 1)])
    middle = {i: np.argwhere(stone == i).mean(0) - corner for i in set(own)}
    return np.array([middle[i] for i in own])


def usual_edge(pieces, wet, land):
    """{(whether a cell is land, side where the other kind lies): how often each pixel is dry} on straight shores."""
    seen = {}
    for k in STRAIGHT:
        for (x, y), at, _ in pieces[k - 1].cells:
            for i, j in SIDES:
                if land[k].get((x + i, y + j), land[k][x, y]) != land[k][x, y]:
                    seen.setdefault((land[k][x, y], (i, j)), []).append(~wet[k - 1][at])
    return {k: np.mean(v, 0) for k, v in seen.items()}


def _expected(land, usual, x, y):
    """How likely each pixel of a cell in or beside a piece is dry. land: {cell: whether it is land} of the piece."""
    kind = lambda a, b: land[min(land, key=lambda c: abs(c[0] - a) + abs(c[1] - b))]     # beside it things go on alike
    me = kind(x, y)
    out = np.full(len(SPOT), float(me))
    for i, j in SIDES:
        if kind(x + i, y + j) != me:
            out = (np.minimum if me else np.maximum)(out, usual[me, (i, j)])
    return out


def dry_stones(p, wet, middles, land, usual):
    """(mask of the stones that stay dry, mask of the joints, a number from 0 to 1 for each stone) of a shoreline piece."""
    def names(x, y):
        return [tuple(k) for k in np.round((middles + [15 * (x + y), 30 * (x - y)]) / 3).astype(int)]
    number, inside, picture = {}, {}, np.full(p.ok.shape, -1)
    size, dry, likely, shared = Counter(), Counter(), Counter(), set()
    for spot, at, _ in p.cells:
        inside[spot] = names(*spot)
        picture[at] = [number.setdefault(k, len(number)) for k in inside[spot]]
        size.update(inside[spot])
        dry.update(k for k, w in zip(inside[spot], wet[at]) if not w)
    for x in range(-1, p.w + 1):
        for y in range(-1, p.h + 1):
            for k, v in zip(inside.get((x, y)) or names(x, y), _expected(land, usual, x, y)):
                if k in number:
                    likely[k] += v - .5
                    if (x, y) not in inside:
                        shared.add(k)
    keep = np.array([likely[k] > 0 if k in shared else dry[k] / size[k] > .5 for k in number])
    chance = np.array([(a % 5 * 7919 + b % 10 * 104729) % 97 / 97 for a, b in number])
    joint = np.zeros_like(p.ok)
    for axis in (0, 1):
        before = np.roll(picture, 1, axis)
        joint |= p.ok & (before >= 0) & (before != picture)
    return keep[picture] & p.ok, joint, chance[picture]
