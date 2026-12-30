"""How one kind of cliff turns into another half way along a wall tile."""
import numpy as np

from lower import CX, HALF, SPOT, Part, pack, wobble
from tmplib import Tmp

TUFTS = (1, 2, 4, 3, 1, 0, 2, 5, 6, 3, 2, 0, 1, 4, 3)       # grass over a pavement's edge, going away from the wall


def ragged(path, seed, top):
    """A crumbled edge straight up the screen. top: the tile's topmost row, less some room.
    Returns a test for whether pixels, by row and column on the screen, belong to the left tile."""
    middle = sum(CX // 2 * (x - y) + CX // 2 for x, y in (path[0], path[-1])) / 2
    line = middle + 14 * (wobble(seed, 400, 9) - .5) + 6 * (wobble(seed + 1, 400, 2) - .5)
    grain = np.random.default_rng(seed).random((400, 400)) * 5
    return lambda y, x: x + grain[(y - top) % 400, x % 400] < line[y - top]


def along_grid(path, drop, level, grass_left):
    """Two grounds that meet along the grid, square to the wall, so there is as much of each above as below.
    drop: levels of wall that show; level: height of the ground on top; grass_left: which side's grass grows over the edge,
    None if there is none."""
    x, foot = (sum(v) / 2 for v in zip(*((CX // 2 * (x - y) + CX // 2, HALF * (x + y)) for x, y in (path[0], path[-1]))))
    dx, dy = path[-1][0] - path[0][0], path[-1][1] - path[0][1]
    slope = np.clip(2 * (-dy - dx) / (dx - dy), -2, 2) if dx != dy else 0       # of a line square to the wall
    rows = np.arange(-200, 300)
    off = np.minimum(rows - (foot - HALF * level), 0) + np.maximum(rows - (foot - HALF * (level - drop)), 0)
    edge = np.round(x + slope * off).astype(int)
    if grass_left is not None:
        away = np.abs(off).astype(int)
        tufts = np.array(TUFTS)[away % len(TUFTS)] * (away > 0)
        edge += tufts if grass_left else -tufts
    return lambda y, x: x < edge[y + 200]


def top_of(*tiles):
    """Topmost row of the more complete of two tiles, less some room."""
    return max(map(Tmp, tiles), key=lambda t: len(t.cells)).bounds()[1] - 90


def join(left, right, is_left):
    """One wall tile whose left part comes from one tile and its right part from another of the same layout."""
    a, b = sorted((Tmp(left), Tmp(right)), key=lambda t: -len(t.cells))         # Snow's own leave out an all-water cell
    have = [{c.index: c.height for c in Tmp(d).cells} for d in (left, right)]
    if a.w != b.w or not {c.index: c.height for c in b.cells}.items() <= {c.index: c.height for c in a.cells}.items():
        raise ValueError("the two tiles are laid out differently")
    cells = []
    for c in a.cells:
        spot = c.index % a.w, c.index // a.w
        parts = [Part(d, spot) if c.index in h else None for d, h in zip((left, right), have)]
        parts = parts[0] or parts[1], parts[1] or parts[0]
        x0, y0 = c.x, c.y - HALF * c.height
        m = is_left(SPOT[:, 0] + y0, SPOT[:, 1] + x0)
        px, z = np.where(m, parts[0].pixels, parts[1].pixels), np.where(m, parts[0].depth, parts[1].depth)
        hang = []
        for p, mine in zip(parts, (True, False)):
            if p.extra:
                ex, ey, art, deep = p.extra
                rows, columns = np.mgrid[ey:ey + art.shape[0], ex:ex + art.shape[1]]
                art = np.where(is_left(rows + y0, columns + x0) == mine, art, 0)
                if art.any():
                    hang.append((ex, ey, art, deep))
        cells.append((spot, c.height, parts[0 if m.mean() > .5 else 1].head, px.astype(np.uint8), z.astype(np.uint8), hang))
    return pack(cells, a.w, a.h)
