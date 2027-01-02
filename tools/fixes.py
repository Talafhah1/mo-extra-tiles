"""Mental Omega's own tiles that do not quite meet their neighbours, redrawn from its own pixels so that they do."""
import numpy as np

from features import switches
from mods import find
from tmplib import DIAMOND, DX, DY, Tmp, load_palette

# the corners of Pavement/Red Fixes B and Pavement/Grass Fixes A below asphalt: their asphalt reaches 4 rows lower than the kerb of the Asphalt Borders beside it
CORNERS = {ext: [("pavfxb01", "pavfxb05"), ("pavefx01", "pavefx05")] for ext in ("urb", "ubn")}       # (tile, the same without asphalt); only ever append
PREFIX, NAME = "lfxa", "Asphalt Corner Fixes"
KERB = "bpaved06"                                           # a straight piece of those borders, its kerb falls to the right
ROW = 5                                                     # where that kerb meets the tile's edge
SECTION = """[TileSet{n:04d}]
SetName={name}
FileName={file}
TilesInSet={count}
LowRadarColor=90,65,0
HighRadarColor=110,80,0
AllowBurrowing=true
AllowTiberium=true

"""


def fix_sets(ext):
    """[(file prefix, set name, count)] of the redrawn tiles to build."""
    return [(PREFIX, NAME, len(CORNERS[ext]))] if ext in CORNERS and switches(ext)["AsphaltFixes"] else []


def _grid(tile):
    out = np.zeros((DY.max() + 1, DX.max() + 1), np.uint8)
    out[DY, DX] = tile.cells[0].pixels
    return out


def _kerb(edge, palette):
    """Pixels of the kerb's light line and of the dark one below it, without the few that stand out."""
    light, lines = palette[edge].sum(-1), ([], [])
    for x in range(20, 44):
        ys = np.nonzero(edge[:, x])[0]
        y = next((y for y in ys[1:-2] if light[y, x] > 300 and light[y + 1, x] < 270), None)
        if y is not None:
            lines[0].append(edge[y, x])
            lines[1].append(edge[y + 1, x])
    def usual(line):
        far = np.abs(palette[line].sum(-1) - np.median(palette[line].sum(-1)))
        return [p for p, f in zip(line, far) if f <= np.median(far)]
    return [usual(line) for line in lines]


def fixes(mo, ext):
    """{file name: bytes}"""
    mixes, out = mo.theater(ext), {}
    palette = load_palette(find(mixes, f"iso{ext}.pal"))
    read = lambda name: Tmp(find(mixes, f"{name}.{ext}"))
    for i, (name, plain) in enumerate(CORNERS[ext], 1):
        tile = read(name)
        new = _grid(read(plain))
        new[:ROW] = _grid(tile)[:ROW]
        for y, line in enumerate(_kerb(_grid(read(KERB)), palette), ROW):
            xs = np.nonzero(new[y])[0]
            new[y, xs] = np.resize(line, len(xs))
        data, at = bytearray(tile.data), tile.cells[0].pos + 52
        data[at:at + DIAMOND] = new[DY, DX].tobytes()
        out[f"{PREFIX}{i:02d}.{ext}"] = Tmp(bytes(data)).recolour(np.arange(256, dtype=np.uint8), palette)
    return out
