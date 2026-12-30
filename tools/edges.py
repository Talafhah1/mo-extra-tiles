"""Transition tiles between grounds that Mental Omega has none for: 16 tiles per pair, in two versions each.

They are numbered like Mental Omega's own: tile 1 + the sum of the sides where the other ground is, north-east 1, south-east 2,
south-west 4, north-west 8. Tile 1 is a hole in the ground. The outlines come from two of Mental Omega's own sets."""
import re

import numpy as np

from features import switches
from lower import SPOT, Part, pack
from mods import MentalOmega, find, tilesets, variants
from tmplib import CX, DIAMOND, Tmp, load_palette

COUNT = 16
# Outlines to borrow: (theater, transitions, ground around, ground inside, smallest speck to keep)
HARD = ("tem", "plat", "clear", "pvclr", 12)
SOFT = ("sno", "clat", "clear", "ruff", 70)
# (file prefix, ground around, ground inside, its outline, names of both); only ever append
_PAIRS = {
    "tem": """ruff green soft Dark Grass/Sand; ruff pvclr hard Dark Grass/Pavement; green pvclr hard Sand/Pavement;
        sandy pvclr hard Ground/Pavement; sandy green soft Ground/Sand; ruff sandy soft Dark Grass/Ground""",
    "sno": """clear pvred hard Snow/Red Pavement; ruff pvclr hard Grass/Pavement; ruff pvred hard Grass/Red Pavement;
        ruff sandy soft Grass/Dirt; green pvclr hard Ice/Pavement; green pvred hard Ice/Red Pavement;
        green ruff soft Ice/Grass; sandy pvclr hard Dirt/Pavement; green sandy soft Ice/Dirt""",
    "urb": """clear green hard Pavement/Urban Grass; clear ruff soft Pavement/Soil; clear pvclr hard Pavement/Red Pavement;
        clear altgr soft Pavement/Dry Grass; clear clay soft Pavement/Clay; clear pvdrk hard Pavement/Dark Pavement;
        clear talgr soft Pavement/Tall Grass; green ruff soft Urban Grass/Soil; green pvclr hard Urban Grass/Red Pavement;
        green pvdrk hard Urban Grass/Dark Pavement; green clay soft Urban Grass/Clay; ruff pvclr hard Soil/Red Pavement;
        ruff pvdrk hard Soil/Dark Pavement; pvclr pvdrk hard Red Pavement/Dark Pavement; clay pvclr hard Clay/Red Pavement;
        green altgr soft Urban Grass/Dry Grass; green dirt soft Urban Grass/Rough Grass; ruff sston soft Soil/Soil Stones""",
    "ubn": """clear greenu soft Grass/Urban Grass; clear dirt soft Grass/Soil; clear pvclr hard Grass/Red Pavement;
        clear pvdrk hard Grass/Dark Pavement; clear pvclrx hard Grass/Alt Pavement; clear altgr soft Grass/Alt Grass;
        greenu green soft Urban Grass/Sand; greenu clerx hard Urban Grass/Pavement; greenu pvclr hard Urban Grass/Red Pavement;
        greenu dirt soft Urban Grass/Soil; green clerx hard Sand/Pavement; green pvclr hard Sand/Red Pavement;
        dirt green soft Soil/Sand; ruff green soft Dark Grass/Sand; ruff clerx hard Dark Grass/Pavement;
        ruff dirt soft Dark Grass/Soil; sandy clerx hard Ground/Pavement; pvclr pvdrk hard Red Pavement/Dark Pavement;
        pvclr pvclrx hard Red Pavement/Alt Pavement; pvclrx pvdrk hard Alt Pavement/Dark Pavement;
        ruff sandy soft Dark Grass/Ground""",
    "des": """clear dirt soft Dune Sand/Soil; clear xruff soft Dune Sand/Grass; clear wpvclr hard Dune Sand/Dark Pavement;
        clear clerx hard Dune Sand/Pavement C; green clerx hard Bright Sand/Pavement C;
        green wpvclr hard Bright Sand/Dark Pavement; green dirt soft Bright Sand/Soil; green ruff soft Bright Sand/Dark Grass;
        sandy clerx hard Ground/Pavement C; sandy ruff soft Ground/Dark Grass; sandy dirt soft Ground/Soil""",
    "lun": """clear ice soft Dirt/Ice; ruff sand soft Dark Dirt/Sand; ruff ice soft Dark Dirt/Ice; sandy sand soft Rough Dirt/Sand;
        green sand soft Cracked Dirt/Sand; ruff pvclr hard Dark Dirt/Pavement; sand pvclr hard Sand/Pavement""",
}
PAIRS = {ext: [(f"lt{'abcdefghijklmnopqrstuvwxyz'[i]}", *p.split(None, 3)) for i, p in enumerate(text.split(";"))]
         for ext, text in _PAIRS.items()}
SECTION = """[TileSet{n:04d}]
SetName={name}
FileName={file}
TilesInSet={count}
Morphable=true
LowRadarColor=90,90,90
HighRadarColor=120,120,120
AllowTiberium=true
AllowBurrowing=true

"""
_AT = np.full((36, 66), -1)
_AT[SPOT[:, 0] + 3, SPOT[:, 1] + 3] = np.arange(len(SPOT))


def ground_sets(ext):
    """[(file prefix, set name, count)] of the transitions to build."""
    return [(p, f"{name} Transitions", COUNT) for p, _, _, _, name in PAIRS[ext]] if switches(ext)["GroundTransitions"] else []


def _near(down, right):
    """Number of the pixel this far from each pixel, -1 past the tile's edge."""
    return _AT[SPOT[:, 0] + 3 + down, SPOT[:, 1] + 3 + right]


def _despeckled(m, least):
    """A mask without islands and holes of fewer pixels than this."""
    m, seen, near = m.copy(), np.zeros(len(m), bool), [_near(*d) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    for s in range(len(m)):
        if seen[s]:
            continue
        seen[s], some = True, [s]
        for i in some:
            for n in near:
                j = n[i]
                if j >= 0 and not seen[j] and m[j] == m[s]:
                    seen[j] = True
                    some.append(j)
        if len(some) < least:
            m[some] = ~m[some]
    return m


def outlines(mo, shape):
    """[[mask of the ground around, for both versions] for all 16 tiles] of one of Mental Omega's transitions."""
    ext, name, around, inside, least = shape
    mixes = mo.theater(ext)
    pal = load_palette(find(mixes, f"iso{ext}.pal")).astype(float)
    alike = np.exp(-((pal[:, None] - pal[None]) ** 2).sum(2) / 200)
    score = []
    for ground in (inside, around):
        px = np.concatenate([Tmp(d).cells[0].pixels for _, d in variants(mixes, f"{ground}01", ext)])
        score.append(np.log(alike @ (np.bincount(px, minlength=256) / DIAMOND) + 1e-3))
    near = [_near(i, j) for i in (-1, 0, 1) for j in (-2, -1, 0, 1, 2)]
    out = []
    for k in range(1, COUNT + 1):
        masks = []
        for _, d in variants(mixes, f"{name}{k:02d}", ext):
            s = (score[0] - score[1])[Tmp(d).cells[0].pixels]
            masks.append(_despeckled(sum(np.where(n >= 0, s[n], s) for n in near) < 0, least))
        assert len(masks) == 2, (name, k)
        out.append(masks)
    return out


def _rim(pixels, around, palette):
    """Lights the upper edge of a hard ground and throws a shadow below its lower one, as on Mental Omega's pavement."""
    f = np.ones(len(pixels))
    for step, light, dark in ((1, 1.22, .58), (2, 1.1, .75)):
        up = _near(-step, 0)
        f[(f == 1) & ~around & (up >= 0) & around[up]] = light
        f[(f == 1) & around & (up >= 0) & ~around[up]] = dark
    m, out = f != 1, pixels.copy()
    want = np.clip(palette[pixels[m]] * f[m, None], 0, 255)
    out[m] = ((palette[None, 1:] - want[:, None]) ** 2).sum(2).argmin(1) + 1
    return out


def transitions(mo, ext):
    """{file name: bytes} of all transitions of a theater."""
    mixes, out = mo.theater(ext), {}
    palette = load_palette(find(mixes, f"iso{ext}.pal")).astype(float)
    shapes = {"hard": outlines(mo, HARD), "soft": outlines(mo, SOFT)}
    for prefix, around, inside, kind, _ in PAIRS[ext]:
        a, b = ([Part(d, (0, 0)) for _, d in variants(mixes, f"{g}01", ext)] for g in (around, inside))
        for k, masks in enumerate(shapes[kind]):
            for v, m in enumerate(masks):
                i = 2 * k + v
                p, q = a[(5 * i + 1) % len(a)], b[(3 * i + v) % len(b)]
                px = np.where(m, p.pixels, q.pixels)
                if kind == "hard":
                    px = _rim(px, m, palette)
                main = p if m.mean() > .5 else q            # units move as on the larger part
                head = bytearray(main.head)
                for side, half in enumerate((SPOT[:, 1] < CX // 2, SPOT[:, 1] >= CX // 2)):         # radar colours
                    head[43 + 3 * side:46 + 3 * side] = palette[px[half]].mean(0).round().astype(np.uint8).tobytes()
                out[f"{prefix}{k + 1:02d}{'a' * v}.{ext}"] = \
                    pack([((0, 0), 0, head, px.astype(np.uint8), main.depth, [])], 1, 1)
    return out


LATS = "Rough", "Sand", "Green", "Pave"


def _keys(ini):
    """{ground set: its transitions to clear ground} of the grounds [General] names."""
    keys = dict(re.findall(r"(?m)^(\w+)=(\d+)", re.search(r"(?ms)^\[General\](.*?)^\[", ini)[1]))
    return {int(keys[f"{k}Tile"]): int(keys[f"ClearTo{k}Lat"]) for k in LATS if f"ClearTo{k}Lat" in keys}


def plain_sets(ext, ini):
    """{file name: (set to paint a ground with, its transitions to clear ground or None)} for the grounds of the pairs.

    When a map is loaded, every cell of a ground that [General] names gets a transition to clear ground if it touches anything
    else, our transitions too. Mental Omega has second sets with the same tiles that stay as they are, so those are used.
    In Urban the first ones do, as their transitions show no clear ground."""
    sets, keys, out = tilesets(ini), _keys(ini), {}
    hidden = {int(n) for n, text in re.findall(r"(?ms)^\[TileSet(\d{4})\](.*?)(?=^\[|\Z)", ini)
              if re.search(r"(?mi)^AllowToPlace\s*=\s*(no|false)", text)}
    again = lambda file, but: next((i for i, s in enumerate(sets) if s[1] == file and i != but and i not in hidden), None)
    for file in dict.fromkeys(g for p in PAIRS[ext] for g in p[1:3]):
        first = min((i for i, s in enumerate(sets) if s[1] == file and s[0].startswith("LAT ")), key=lambda i: (i not in keys, i))
        if first in keys and ext != "urb":
            out[file] = again(file, first), again(sets[keys[first]][1], keys[first])
        else:
            out[file] = first, keys.get(first)
    return out


def second_sets(ext, ini):
    """[(set name, file name, count)] of the second sets that Mental Omega lacks. Their tiles are its own.
    Meant for the transitions and for the shorelines."""
    sets, keys, out = tilesets(ini), _keys(ini), []
    names = {s[0] for s in sets}
    for file, (plain, lat) in plain_sets(ext, ini).items():
        first = next(i for i, s in enumerate(sets) if s[1] == file)
        name = next(n for n in (f"{sets[first][0]} {c}" for c in "BCDEF") if n not in names)
        if plain is None:
            out.append((name, file, sets[first][2]))
        if lat is None and first in keys:
            out.append((name[4:] + " Transitions", sets[keys[first]][1], COUNT))
    assert not names & {n for n, _, _ in out}, ext
    return out


def automatic(ext, ini, coasts=()):
    """Keys for [General] that let the World-Altering Editor place the transitions by itself. ini: with our sets in it.
    coasts: (file prefix, ground) of the shorelines."""
    sets, plain = tilesets(ini), plain_sets(ext, ini)
    number = {f: i for i, (_, f, _, _) in enumerate(sets)}
    rules = [(plain[inside][0], number[p], plain[around][0]) for p, around, inside, _, _ in PAIRS[ext]]
    known = {(a, c) for a, _, c in rules}
    rules += [(a, b, 0) for a, b in plain.values() if b and (a, 0) not in known]
    out = []
    for i, (tile, lat, base) in enumerate(sorted(rules, key=lambda r: r[2] > 0), 1):
        joins = sorted({n for a, b, c in rules if c == tile for n in (a, b)}                     # these blend with it
                       | {number[p] for p, ground in coasts if plain.get(ground, (None,))[0] == tile})
        out += [f"Ground{i}Tile={tile}", f"Ground{i}Lat={lat}", f"Ground{i}Base={base}",
                f"Ground{i}Name={sets[tile][0].removeprefix('LAT ')}"]
        out += [f"Ground{i}ConnectTo={','.join(map(str, joins))}"] if joins else []
    return out
