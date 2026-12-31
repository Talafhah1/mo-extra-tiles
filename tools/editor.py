"""Connected tile types for the World-Altering Editor (WAE), so it can draw low cliffs as lines, and borders that join up
by themselves. Writes dist/editor/, whose files go into the editor's Config folder."""
import os
import re
import shutil

import borders
from decor import DECOR, INNER, OUTER, Walls, shapes_of
from features import switches
from frames import Frames
from heights import extras, kinds
from mods import CLIFFS, ROOT, THEATERS, MentalOmega, find, own_sets, tilesets
from pieces import _BACK, TIPS, _flat, _front_paths, corner_list
from shores import OWN, shore_sets

SCRIPT = "Keep Borders Joined.cs"
FIRST = 100                                                 # number of our first type, well past the editor's own
# Bits of a direction mask, first to last: -y, then clockwise by eighths.
WAYS = {"n": (0, -1), "e": (1, 0), "s": (0, 1), "w": (-1, 0)}
MASK = {(0, -1): "10000000", (1, 0): "00100000", (0, 1): "00001000", (-1, 0): "00000010"}
FRONT = (1, 0), (0, -1)                                     # headings of a rim whose wall faces the viewer
PATHS = {s: p for s, p in (_front_paths(False) | _flat(_BACK) | {"o": OUTER, "i": INNER, "half": "02 11"}).items()}
TIP = {n: (into, out) for (_, into, out), n in TIPS.items()}
DIAGONAL_TIP = 42                                           # only fits between the diagonal back rims, shape 41
PEAK = 31                                                   # a back corner with a tip on either side
# Small ramps, first tiles of a pair on the left: (number, open end of the wall, heading there, wall leads into it).
RAMPS = [(1, (0, 1), (1, 0), True), (2, (2, 1), (1, 0), False), (3, (1, 2), (0, -1), True), (4, (1, 0), (0, -1), False),
         (8, (2, 1), (-1, 0), True), (7, (0, 1), (-1, 0), False), (6, (1, 0), (0, 1), True), (5, (1, 2), (0, 1), False)]
# Shorelines, all numbered alike: pieces, then for both ends cell, direction out and side.
SHORE = [([int(n) for n in numbers.split(",")], tuple(((int(p[0]), int(p[1])), MASK[WAYS[p[2]]], {"f": "Front", "b": "Back"}[p[3]])
                                                 for p in ends))
         for numbers, *ends in (s.split() for s in """1,2,3 00wf 10ef; 4 00wf 00ef; 5 00wf 11ef; 6 01wf 10ef; 7,8 00wf 00nf;
    9,10,11 00nf 01sf; 12 00nf 00sf; 13 10nf 01sf; 14 00nf 11sf; 15,16 01sf 01wb; 17,18,19 01wb 11eb; 20 01wb 01eb;
    21 02wb 11eb; 22 01wb 12eb; 23,24 11eb 11sb; 25,26,27 10nb 11sb; 28 10nb 10sb; 29 10nb 21sb; 30 20nb 11sb; 31,32 10nb 10ef;
    33,34 01sf 10ef; 35,36 00nf 11eb; 37,38 01wb 10nb; 39,40 00wf 11sb""".split(";"))]


def side(heading):
    return "Front" if heading in FRONT else "Back"


def heading(a, b, end):
    """Which way a rim runs at one end of a step from a to b; diagonals start and end along their kind's axes."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    if dx and dy:
        if abs(dx) == abs(dy):                              # a corner cut off: turns from one axis to the other
            first = (dx // abs(dx), 0)
            return ((0, dy // abs(dy)) if end else first) if (dx > 0) != (dy > 0) else first
        return (dx // abs(dx), 0) if abs(dx) > abs(dy) else (0, dy // abs(dy))
    return (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)


def point(corner, way, incoming):
    """Where a rim with this heading crosses a corner: (the high cell beside it, direction out of the tile, side)."""
    high = {(1, 0): (0, -1), (0, -1): (-1, -1), (-1, 0): (-1, 0), (0, 1): (0, 0)}[way]  # left of the step after it
    if not incoming:                                        # left of the step before it
        high = high[0] - way[0], high[1] - way[1]
    out = (-way[0], -way[1]) if incoming else way
    return (corner[0] + high[0], corner[1] + high[1]), MASK[out], side(way)


def points(shape):
    """Both ends of a wall or rim tile, or None for shapes no line can use."""
    if shape in TIP:
        into, out = TIP[shape] if shape != DIAGONAL_TIP else TIP[33]
        return ((0, 0), MASK[-into[0], -into[1]], side(into)), ((0, 0), MASK[out], side(out))
    if shape == PEAK:
        return ((1, 0), MASK[0, -1], "Back"), ((0, 1), MASK[-1, 0], "Back")
    if shape not in PATHS:
        return None
    path = corner_list(PATHS[shape])
    return point(path[0], heading(*path[:2], False), True), point(path[-1], heading(*path[-2:], True), False)


def types_for(ext, prefix, set_name, shapes, keep=lambda shape: True, shifts={}):
    """The connected tiles of one tile set: [(set name, [indices], ends, shape)]. shapes: see decor.py.
    shifts: {index: (dx, dy)} of tiles whose cells do not begin where the shape's do."""
    groups = {}
    for i, s in enumerate(shapes if set_name else ()):      # a set may be switched off
        if keep(s) and points(s):
            groups.setdefault((PATHS.get(s, s), shifts.get(i, (0, 0))), (s, []))[1].append(i)
    return [(set_name, numbers, tuple(((x + dx, y + dy), *rest) for (x, y), *rest in points(s)), s)
            for (_, (dx, dy)), (s, numbers) in groups.items()]


def ramps_for(set_name, level=2, first=0):
    """first: number of tiles before the ramps of this level. The feet of 3-level front walls are a cell further out."""
    out = []
    for n, (x, y), way, incoming in RAMPS if set_name else ():
        if level == 3 and way in FRONT:
            x, y = (x, y + 1) if way[0] else (x + 1, y)
        out.append((set_name, [first + n - 1], (point((x, y), way, incoming),), None))
    return out


def plain_shapes(c, files, wet):
    """Shapes of a plain cliff set. Lunar's pavement draws only half of the wide corner in space."""
    shapes = shapes_of(c.copies, wet, sum(n for _, n in files))
    return ["half" if s == 9 else s for s in shapes] if wet and c.copies == 2 else shapes


def backs(shape):
    """Rims seen from behind and all tips: what a set of front walls borrows from another set."""
    return isinstance(shape, int) and shape > 22


def shifts_of(ext, frames):
    """{prefix: {index: (dx, dy)}} for the decorative walls."""
    out = {}
    for d in DECOR[ext]:
        if isinstance(d, Walls):
            tiles = [(name, i, s) for name, shapes, *_ in d.parts if not isinstance(shapes, int)
                     for i, s in enumerate(shapes, 1)]
            out[d.prefix] = {k: frames.shift(find(frames.mixes[ext], f"{name}{i:02d}.{ext}"), s, d.wet)
                             for k, (name, i, s) in enumerate(tiles) if s}
    return out


def sets_with_shapes(ext, frames):
    """[(type's name, seen from the front only, tiles)] for every kind of cliff that makes whole lines."""
    names, out, shifts = {p: n for p, n, _ in own_sets(ext)}, [], shifts_of(ext, frames)
    part = lambda prefix, shapes, keep=lambda s: True: types_for(ext, prefix, names.get(prefix), shapes, keep,
                                                                shifts.get(prefix, {}))

    def plain(c, land, water, ramps, *which):
        dry = plain_shapes(c, c.land, False)
        if c.new + land in names:
            out.append((names[c.new + land], False, part(c.new + land, dry) +
                        (ramps_for(names.get(c.new + ramps), *which) if ramps else [])))
        if c.new + water in names:
            wet = plain_shapes(c, c.water, True)
            out.append((names[c.new + water], False, part(c.new + water, wet, lambda s: not str(s).startswith("w")) +
                        part(c.new + land, dry, backs)))

    for c in CLIFFS[ext]:
        plain(c, "l", "w", "r")

    walls = {d.prefix: [s for p in d.parts for s in (p[1] if not isinstance(p[1], int) else [None] * p[1])]
             for d in DECOR[ext] if isinstance(d, Walls)}
    paved = next((plain_shapes(c, c.land, False) for c in CLIFFS[ext] if c.new == "lcc"), None)

    def first(prefix, a, b):                                # tiles a to b of a decorative set, all others blanked
        return [s if a <= i <= b else None for i, s in enumerate(walls[prefix], 1)]

    def add(main, name, tiles, ramps=None, front=False):    # main: the set it is for, the others only lend tiles
        if any(t[0] == names.get(main) for t in tiles):
            out.append((name, front, tiles + (ramps_for(names.get(ramps)) if ramps else [])))

    if ext == "sno":
        add("ldsl", "Low Steel Plate Cliffs", part("ldsl", first("ldsl", 1, 15)), "ldsr", True)
        rim = part("ldwl", walls["ldwl"], backs)
        add("ldwl", "Low Snowy Pavement Cliffs", part("ldwl", walls["ldwl"]), "ldwr")
        add("ldww", "Low Snowy Pavement Water Cliffs", part("ldww", walls["ldww"]) + rim)
        add("ldwm", "Low Snowy Pavement Cliffs, Paved Foot", part("ldwm", walls["ldwm"]) + rim)
        add("ldwn", "Low Snowy Pavement Cliffs, Paved Top", part("ldwn", walls["ldwn"]) + part("lccl", paved, backs))
    if ext == "urb":
        grass, stone = part("ldgl", first("ldgl", 1, 40), backs), part("lccl", paved, backs)
        add("ldgl", "Low Urban Grass Cliffs", part("ldgl", first("ldgl", 1, 40)), "ldgr")
        add("ldbl", "Low Red Brick Grass Cliffs", part("ldbl", first("ldbl", 1, 14)) + grass, "ldbr")
        add("ldbl", "Low Red Brick Pavement Cliffs", part("ldbl", first("ldbl", 15, 28)) + stone, "ldpr")
        add("ldbw", "Low Red Brick Water Cliffs", part("ldbw", first("ldbw", 1, 14)) + stone)
    if ext == "ubn":
        add("ldrl", "Low Paved Top Grass Cliffs", part("ldrl", walls["ldrl"]) + part("lccl", paved, backs))
    # At 1 and 3 levels: the walls that make whole lines, with the back rims of the plain kind that has the same top.
    rims = {"ldwm": "ldw", "ldwn": "lcc", "ldrl": "lcc"}
    for prefix, name, d, level in extras(ext):
        if d.prefix in rims:
            kind = next(c for c in kinds(ext) if c.new == rims[d.prefix])
            back = kind.new + {1: "a", 3: "c"}[level]
            own = types_for(ext, prefix, names.get(prefix), walls[d.prefix], shifts=shifts[d.prefix])
            add(prefix, name, own + part(back, plain_shapes(kind, kind.land, False), backs))
    for c in kinds(ext):
        if c.ground:
            plain(c, "l", "w", "r")
            plain(c, "x", "y", None)
        plain(c, "a", "b", "h", 1)
        plain(c, "c", "d", "h", 3, 8)
    return out


def full_height(ext, mo):
    """Mental Omega's own cliffs, whose sets the editor's stock types do not know by name."""
    sets = {f.lower(): n for n, f, c, _ in tilesets(find(mo.theater(ext), THEATERS[ext][0]).decode("latin-1")) if c}
    out = []
    for c in CLIFFS[ext]:
        def part(files, wet, keep):
            shapes, tiles = plain_shapes(c, files, wet), []
            for name, count in files:
                tiles += types_for(ext, name, sets[name.lower()], shapes[:count], keep)
                shapes = shapes[count:]
            return tiles
        plain = lambda s: not str(s).startswith("w")
        out.append((f"MO {c.label} Cliffs", False, part(c.land, False, plain)))
        out.append((f"MO {c.label} {c.wet} Cliffs", False, part(c.water, True, plain) + part(c.land, False, backs)))
    return out


def coasts(ext, mo):
    """Our shorelines and Mental Omega's natural ones."""
    sets = tilesets(find(mo.theater(ext), THEATERS[ext][0]).decode("latin-1"))
    names = [n for n, f, c, _ in sets if f in (OWN, "pshvr") and c] + [n for _, n, _ in shore_sets(ext)]
    return [(n, False, [(n, [i - 1 for i in numbers], ends, None) for numbers, ends in SHORE]) for n in names]


def merged(theaters):
    """{(name, front only, tiles as text): [theaters]}: one type for theaters that need the same one."""
    out = {}
    for ext, types in theaters.items():
        for name, front, tiles in types:
            tiles = tuple((s, tuple(numbers), ends, shape) for s, numbers, ends, shape in tiles)
            out.setdefault((name, front, tiles), []).append(ext)
    return out


def ini(types):
    names, body, used = [], [], set()
    for (name, front, tiles), theaters in types.items():
        key = re.sub(r"\W", "", name)
        if key in used:
            key += theaters[0].title()
        used.add(key)
        names.append(key)
        allowed = ",".join({"ubn": "NewUrban"}.get(e, THEATERS[e][1].title()) for e in theaters)
        body.append(f"[{key}]\nName={name}\nAllowedTheaters={allowed}\n" + ("FrontOnly=yes\n" if front else ""))
        diagonal = [i for i, t in enumerate(tiles) if t[3] == 41]
        for i, (tile_set, numbers, ends, shape) in enumerate(tiles):
            text = f"[{key}.{i}]\nTileSet={tile_set}\nTileIndices={','.join(map(str, numbers))}\n"
            for k, ((x, y), mask, way) in enumerate(ends):
                text += "ConnectionPoint{0}={1},{2}\nConnectionPoint{0}.Directions={3}\nConnectionPoint{0}.Side={4}\n" \
                    .format(k, x, y, mask, way)
                if shape == DIAGONAL_TIP and diagonal:
                    text += f"ConnectionPoint{k}.RequiredTiles={','.join(map(str, diagonal))}\n"
            body.append(text)
    head = ("; Low cliffs for Mental Omega. Made by tools/editor.py. Goes into the editor's Config folder.\n"
            "[INISystem]\nBasedOn=Default/ConnectedTileDrawer.ini\n\n[ConnectedTiles]\n")
    return head + "".join(f"{FIRST + i}={n}\n" for i, n in enumerate(names)) + "\n" + "\n".join(body)


def border_types():
    """{file: text} for the thin borders: painted areas that outline themselves, and new maps that describe them."""
    theaters = [e for e in borders.SLOTS if switches(e)["Borders"]]
    if not theaters:
        return {}
    names, body, note = [], [], "; Thin borders for Mental Omega. Made by tools/editor.py. Goes into the editor's Config folder.\n"
    joins = [[mask >> 7 - k & 1 for k in range(8)] for mask in range(256)]
    looks = [("".join(map(str, j)), borders.around(j)) for j in joins]
    for ext in theaters:
        where = "New Urban" if ext == "ubn" else THEATERS[ext][1].title()
        for s, style in enumerate(borders.STYLES):
            names.append(f"MOBORDER_{ext.upper()}_{style.upper()}")
            body.append(f"[{names[-1]}]\nUIName={where} Border, {style.title()}\nConnectionMask=11111111\nFrames={len(looks)}\n" + "".join(
                f"Frame{i}.Overlay={borders.SLOTS[ext]}\nFrame{i}.FrameIndex={borders.number(s, k)}\nFrame{i}.ConnectsTo={mask}\n"
                for i, (mask, k) in enumerate(looks)))
    head = note + "[INISystem]\nBasedOn=Default/{}\n\n"
    return {"ConnectedOverlays.ini": head.format("ConnectedOverlays.ini") + "[ConnectedOverlays]\n" + "".join(
                f"{FIRST + i}={n}\n" for i, n in enumerate(names)) + "\n" + "\n".join(body),
            "EditorRules.ini": head.format("EditorRules.ini") + "[IgnoreTypes]\n" + "".join(
                f"{borders.SLOTS[e]}=false\n" for e in theaters),      # the stock file hides these slots
            "BaseMap.ini": head.format("BaseMap.ini") + "\n".join(map(borders.rules, theaters))}


def panel():
    """Room for a button per automatic ground: the editor's own panel has one row, and more would cover its tools."""
    return ("; Two rows of ground buttons, for automatic ground transitions. Made by tools/editor.py. Goes into Config/UI.\n"
            "[INISystem]\nBasedOn=../Default/UI/EditorControlsPanel.ini\n\n"
            "[LATPanel]\n$Width=656\n$Height=CELL_HEIGHT + 39\n")


def setup():
    """{file: text} that point the editor at Mental Omega's files, for people whose editor is not set up for it."""
    based = "[INISystem]\nBasedOn=Default/{}\n\n"
    mixes = ["WAECache.mix", *(f"expandmo{n}.mix" for n in range(99, 9, -1)), "langmd.mix,1", "language.mix,1",
             "ra2md.mix,1", "ra2.mix,1", "cachemd.mix,1", "cache.mix,1", "localmd.mix,1", "local.mix,1",
             "conqmd.mix,1", "genermd.mix,1", "generic.mix,1", "isogenmd.mix,1", "isogen.mix,1", "conquer.mix,1",
             "marble.mix"]
    return {
        "Theaters.ini": based.format("Theaters.ini") + "\n".join(
            f"[{name}]\nConfigINIPath={file}\n" for file, name, _ in THEATERS.values()),
        "Constants.ini": based.format("Constants.ini") + "[Constants]\nExpectedClientExecutableName=gamemd.exe\n\n"
        "[FilePaths]\n" + "".join(f"{k}={k.lower()}mo.ini\n" for k in ("Rules", "Art", "AI", "Theme", "Sound", "EVA")),
        "FileManagerConfig.ini": "[SearchDirectories]\n0=.\n1=Map Editor\n\n[MIXFiles]\n" + "".join(
            f"{i}={m}\n" for i, m in enumerate(mixes)) + "\n[StringTables]\n0=ra2.csf\n1=ra2md.csf\n"}


def main():
    mo = MentalOmega()
    frames = Frames(mo)
    types = merged({e: sets_with_shapes(e, frames) for e in THEATERS}) | \
        merged({e: full_height(e, mo) for e in THEATERS}) | merged({e: coasts(e, mo) for e in THEATERS})
    out = os.path.join(ROOT, "dist", "editor")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "ConnectedTileDrawer.ini"), "w", encoding="ascii", newline="\r\n") as f:
        f.write(ini(types))
    own = border_types()
    for name in ("ConnectedOverlays.ini", "EditorRules.ini", "BaseMap.ini"):
        path = os.path.join(out, name)
        if name in own:
            with open(path, "w", encoding="ascii", newline="\r\n") as f:
                f.write(own[name])
        elif os.path.exists(path):                          # borders may have been on before
            os.remove(path)
    for folder in ("Scripts", "UI"):
        shutil.rmtree(os.path.join(out, folder), ignore_errors=True)
    if any(switches(e)["AutomaticGround"] and switches(e)["GroundTransitions"] for e in THEATERS):
        os.makedirs(os.path.join(out, "UI"))
        with open(os.path.join(out, "UI", "EditorControlsPanel.ini"), "w", encoding="ascii", newline="\r\n") as f:
            f.write(panel())
    if own:
        os.makedirs(os.path.join(out, "Scripts"))
        shutil.copy(os.path.join(ROOT, "tools", SCRIPT), os.path.join(out, "Scripts"))
    os.makedirs(os.path.join(out, "mo-setup"), exist_ok=True)
    for name, text in setup().items():
        with open(os.path.join(out, "mo-setup", name), "w", encoding="ascii", newline="\r\n") as f:
            f.write(text)
    print(f"ConnectedTileDrawer.ini: {len(types)} types, {sum(len(t) for _, _, t in types)} pieces")


if __name__ == "__main__":
    main()
