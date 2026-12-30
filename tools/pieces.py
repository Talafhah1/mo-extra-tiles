"""How every cliff piece connects: the line its rim follows, in cell-corner coordinates.

Paths run with the high ground on the left, so round a plateau they go front-left (+x),
front-right (-y), back-right (-x), back-left (+y). Pieces sharing a path are interchangeable.
"""
from math import gcd

# Walls seen from the front, by their number in Mental Omega's 40-tile cliff sets and in its water cliff sets.
_FRONT = {
    1: "00 01 12 22", 2: "00 01 11", (3, 4): "01 22", (5, 6, 7): "01 21", 8: "01 11", (9, 10, 11): "02 20",
    (12, 13, 14): "01 10", (15, 16, 17): "12 10", 18: "11 10", (19, 20): "22 10", 21: "22 21 10 00",
    22: "11 10 00"}
_MORE_WATER = {23: "00 01 12 22", (24, 25, 26, 27): "01 10", 28: "22 21 10 00"}
# Rims seen from behind. 41 and up only exist for pavement.
_BACK = {(23, 24, 25): "20 00", 26: "10 00", 27: "20 00 02", 28: "20 10 11 01 02", (29, 30, 31): "10 00 01",
         32: "10 11 01", (35, 36, 37): "00 02", 38: "00 01", 41: "20 02", 43: "21 00", 44: "00 12"}
# Snow and Lunar pavement cliffs come in this order, each shape two or three times.
_PAVED = ("00 01 12 22", "00 01 11", "01 22", "01 21", "01 11", "02 20", "01 10", "01 11 10", "12 10", "11 10",
          "22 10", "11 10 00", "22 21 10 00")
_LUNAR_SPACE = {(1, 2): _PAVED[0], (3, 4): _PAVED[1], (5, 6): _PAVED[2], (7, 8): _PAVED[3], (9, 10): _PAVED[4],
                11: "02 11", 12: "01 10", (13, 14): "01 11 10", 15: "12 10", (16, 17): "11 10", 18: "22 10",
                (19, 20): "11 10 00", (21, 22): "22 21 10 00", (23, 24): "12 11 21"}
_FRONT_COUNT = 22

E, N, W, S = (1, 0), (0, -1), (-1, 0), (0, 1)               # headings along +x, -y, -x, +y
# Plain cells whose one corner touches a concave bend of the rim: (corner, into the bend, out of it) -> number.
TIPS = {("N", S, W): 33, ("S", N, E): 34, ("W", E, S): 39, ("E", W, N): 40, ("N", (-1, 1), (-1, 1)): 42}


def _flat(table, shift=0):
    return {n + shift: p for keys, p in table.items() for n in (keys if isinstance(keys, tuple) else (keys,))}


def rims(copies, wet, every=False):
    """{tile number: path} of the walls of a set. copies: 0 for the 40-tile order, else how often each
    paved shape is repeated. every: with the water tiles that repeat others."""
    if not copies:
        return _flat(_FRONT) | (_flat(_MORE_WATER) if wet and every else {})
    if wet and copies == 2:
        return _flat(_LUNAR_SPACE)
    out = {copies * k + i + 1: p for k, p in enumerate(_PAVED) for i in range(copies)}
    if not wet and copies == 2:
        out |= {49: "12 11 21", 50: "12 11 21"}
    return out


def braced(copies, n):
    """Whether a pavement wall is drawn with steel braces."""
    return n in (7, 11, 14, 17) if not copies else copies == 3 and n <= 3 * len(_PAVED) and n % 3 == 0


def back_shift(copies):
    """What to add to a rim's or tip's number in the 40-tile order."""
    return copies * len(_PAVED) - _FRONT_COUNT if copies else 0


def corner_list(path):
    return [tuple(map(int, p)) for p in path.split()]


def steps(path):
    """Corner list to unit steps."""
    out = []
    for a, b in zip(path, path[1:]):
        d = b[0] - a[0], b[1] - a[1]
        n = gcd(*map(abs, d))
        out += [(d[0] // n, d[1] // n)] * n
    return tuple(out)


class Piece:
    """One tile, or several that only work together (ramps)."""

    def __init__(self, tiles, path, kind):
        self.tiles = tiles                                  # [(set, number, x, y)]
        path = corner_list(path) if isinstance(path, str) else path
        self.start, self.steps, self.kind = path[0], steps(path), kind

    def __repr__(self):
        return "+".join(f"{s}{n:02d}" for s, n, _, _ in self.tiles)


def numbered(files):
    """[(set, number in it)] for sets that are counted on from one another."""
    return [(name, i) for name, count in files for i in range(1, count + 1)]


def wall_pieces(land, water, copies):
    """Pieces of one kind of cliff. land, water: [(set, number)] from numbered(); water None for dry walls."""
    front = rims(copies, bool(water))
    out = [Piece([(*(water or land)[n - 1], 0, 0)], p, "wet" if water else "dry") for n, p in front.items()]
    return out + [Piece([(*land[n - 1], 0, 0)], p, "any")
                  for n, p in _flat(_BACK, back_shift(copies)).items() if n <= len(land) and (copies or n <= 40)]


def _front_paths(wet):
    """{number in the 40-tile (or water) order: path} of walls seen from the front."""
    return _flat(_FRONT) | (_flat(_MORE_WATER) if wet else {})
