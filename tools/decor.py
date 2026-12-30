"""Mental Omega's decorative cliffs: which tiles there are, what shape each has and what is built from them.

A shape is a tile's number in Mental Omega's 40-tile cliff order, or
41-46   back pieces only pavement has         "o", "i"  square corners, outer and inner
"w23"+  walls that meet a shore               None      walls seen edge-on
"""
from mods import Cliffs
from pieces import _PAVED, _front_paths

OUTER, INNER = "01 11 10", "12 11 21"
ALL = list(range(1, 41))
BACKS = list(range(23, 47))
SMALL = [1, 1, 2, 2, 3, 8, 8, 18, 18, 19, 21, 21, 22, 22]   # concrete and steel by turns; one more steel diagonal
SMALL_STEEL = (2, 4, 5, 7, 9, 10, 12, 14)
SMALL_WET, SMALL_WET_STEEL = SMALL[::-1], (1, 3, 5, 6, 8, 10, 11, 13)
SQUARE, SQUARE_STEEL = ["o"] * 3 + ["i"] * 3, (3, 6)
BRICK = [1, 2, 3, 5, 8, 10, 12, 15, 18, 19, 21, 22, "o", "i"]
DOCK = [8, 8, 18, 18]
BEACH = [f"w{n}" for n in (23, 23, 28, 28, 24, 24, 25, 25, 26, 26, 27, 27)]
BEACH_STEEL = (1, 3, 5, 8, 9, 11)
PAVED = [n for n in (1, 2, 3, 5, 8, 10, 12, "o", 15, 18, 19, 22, 21) for _ in range(3)]
THIRDS = tuple(range(3, 40, 3))
CAVE, CAVE_B = [5, 5, 8, 5], [15, 15, 18, 15]
EDGE_ON = [41, 42, 43, 44, 45, 46]


def path_of(shape):
    """The rim's line for a shape seen from the front, else None."""
    if isinstance(shape, str):
        return {"o": OUTER, "i": INNER}.get(shape) or _front_paths(True)[int(shape[1:])]
    return _front_paths(False).get(shape)


class Walls:
    """One new tile set of lowered walls. parts: (Mental Omega's set, shapes, numbers of the steel-braced ones) or,
    for waterfalls and caves, (set, shapes or how many, numbers to squash, (theater, framework set))."""

    def __init__(self, prefix, name, *parts, wet=False):
        self.prefix, self.name, self.parts, self.wet = prefix, name, parts, wet

    def count(self):
        return sum(p[1] if isinstance(p[1], int) else sum(s is not False for s in p[1]) for p in self.parts)


class Joints:
    """Low-to-high pieces and small ramps of one style. dry: (set, first, last) whose straight walls and back rims
    to build with; wet: the same for walls in water; slopes: plain slope tiles."""

    def __init__(self, prefix, name, dry, wet=None, slopes=None, plain_back=False):
        self.prefix, self.name, self.dry, self.wet, self.slopes = prefix, name, dry, wet, slopes
        self.plain_back = plain_back                        # no kerb: the back rims are plain ground


def falls(a, b, fa, fb, na=4, nb=4):
    return (a, na, (), fa), (b, nb, (), fb)


_PAVED_EXTRA = (("cliffa", SMALL, SMALL_STEEL), ("cliffc", EDGE_ON, ()), ("cliffz", SQUARE, SQUARE_STEEL))
_PAVED_WET = (("wclifa", SMALL_WET, SMALL_WET_STEEL), ("wclifb", BEACH, BEACH_STEEL), ("wclifc", DOCK, ()),
              ("wclifz", SQUARE, SQUARE_STEEL), ("wcliwt", DOCK, ()))
SNOW_BEACH = BEACH + [f"w{n}" for n in (23, 28, 24, 25, 26, 27)]

DECOR = {
    "tem": [
        Walls("ldnf", "Low Grass Waterfalls", *falls("w-a-", "w-b-", ("des", "mwa-"), ("des", "mwb-")), wet=True),
        Walls("ldnc", "Low Grass Water Caves", ("wcave", CAVE, (), ("des", "mwcave")),
              ("wcavee", CAVE_B, (), ("des", "mwcavd")), wet=True)],
    "sno": [
        Walls("ldsl", "Low Steel Plate Cliffs",
              ("stiff", [1, 2, 3, 5, 8, 10, 12, 12, 15, 18, 19, 22, 21, "o", "i", 42, 41, None, None], ())),
        Joints("lds", "Steel Plate", [("stiff", 1, 19)], slopes="slpex", plain_back=True),
        Walls("ldwl", "Low Snowy Pavement Cliffs", ("cliffh", PAVED, THIRDS), ("cliffg", BACKS, ())),
        Walls("ldww", "Low Snowy Pavement Water Cliffs", ("wclifh", PAVED, THIRDS), wet=True),
        Joints("ldw", "Snowy Pavement", [("cliffh", 1, 39), ("cliffg", 1, 24)], [("wclifh", 1, 39)], "slope"),
        Walls("ldwm", "Low Snowy Pavement Cliffs, Paved Foot", ("cliffm", PAVED, THIRDS)),
        Walls("ldwn", "Low Snowy Pavement Cliffs, Paved Top", ("cliffn", PAVED, THIRDS)),
        Walls("ldxl", "Low Pavement Cliff Corners", ("cliffz", ["i"] * 12, (3, 6, 9, 12))),
        Walls("ldxw", "Low Pavement Water Cliff Extras", ("wclifi", SNOW_BEACH, BEACH_STEEL),
              ("wclifq", SNOW_BEACH, BEACH_STEEL), ("wclifr", (DOCK * 2 + DOCK[::-1] * 2), ()),
              ("wclifz", ["i"] * 6, (3, 6)), wet=True),
        Walls("ldnf", "Low Snow Waterfalls", *falls("w-a-", "w-b-", ("des", "mwa-"), ("des", "mwb-")), wet=True),
        Walls("ldcf", "Low Pavement Waterfalls", *falls("w-e-", "w-g-", ("sno", "mwe-"), ("sno", "mwg-"), 20, 20), wet=True),
        Walls("ldnc", "Low Snow And Ice Water Caves", *(
            (f, s, (), ("des", m)) for f, s, m in (("wcave", CAVE, "mwcave"), ("wcavee", CAVE_B, "mwcavd"),
                                                   ("wcavex", CAVE, "mwcave"), ("wcavlx", CAVE_B, "mwcavd"))), wet=True),
        Walls("ldcc", "Low Pavement Water Caves", ("wcavep", CAVE * 2, range(1, 9), ("sno", "mwcavw")),
              ("wcveep", CAVE_B * 2, range(1, 9), ("sno", "mwcavy")), wet=True)],
    "urb": [
        Walls("ldbl", "Low Red Brick Cliffs", ("rgiff", BRICK * 2, ())),
        Walls("ldbw", "Low Red Brick Water Cliffs", ("wrgiff", BRICK + DOCK, ()), wet=True),
        Joints("ldb", "Red Brick Grass", [("rgiff", 1, 14), ("gliff", 23, 40)], slopes="gslop"),
        Joints("ldp", "Red Brick Pavement", [("rgiff", 15, 28), ("cliff", 23, 40)], [("wrgiff", 1, 14)], "slope"),
        Walls("ldgl", "Low Urban Grass Cliffs", ("gliff", ALL, (7, 11, 14, 17)), ("gliffa", SMALL, SMALL_STEEL),
              ("gliffc", EDGE_ON, ()), ("gliffz", SQUARE, SQUARE_STEEL)),
        Joints("ldg", "Urban Grass", [("gliff", 1, 40)], slopes="gslop"),
        Walls("ldxl", "Low Pavement Cliff Extras", *_PAVED_EXTRA, ("vclif", [None] * 10, ())),
        Walls("ldxw", "Low Pavement Water Cliff Extras", *_PAVED_WET, wet=True),
        Walls("ldcf", "Low Pavement Waterfalls", *falls("w-a-", "w-b-", ("des", "mwa-"), ("des", "mwb-")),
              *falls("w-e-", "w-g-", ("urb", "mwe-"), ("urb", "mwg-"), 12), wet=True),
        Walls("ldcc", "Low Pavement Water Caves", ("wcave", CAVE, range(1, 5), ("urb", "mwcave")),
              ("wcavee", CAVE_B, range(1, 5), ("urb", "mwcavd")), wet=True)],
    "ubn": [
        Walls("ldrl", "Low Paved Top Grass Cliffs",
              ("gcpav", [2, 3, 3, 4, 1, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 18, 15, 16, 17, 21, 19, 19, 20, 22], ())),
        Walls("ldxl", "Low Pavement Cliff Extras", *_PAVED_EXTRA, ("vcliw", [None] * 6, ())),
        Walls("ldxw", "Low Pavement Water Cliff Extras", *_PAVED_WET, ("wclibn", BEACH, BEACH_STEEL),
              ("wclifn", [f"w{n}" for n in range(23, 29)], ()), wet=True),
        Walls("ldnf", "Low Grass Waterfalls", *falls("w-a-", "w-b-", ("des", "mwa-"), ("des", "mwb-")), wet=True),
        Walls("ldcf", "Low Pavement Waterfalls", *falls("w-e-", "w-g-", ("ubn", "mwe-"), ("ubn", "mwg-"), 20), wet=True),
        Walls("ldnc", "Low Grass Water Caves", ("wcave", CAVE, (), ("des", "mwcave")),
              ("wcavee", CAVE_B, (), ("des", "mwcavd")), wet=True),
        Walls("ldcc", "Low Pavement Water Caves", ("wcavep", CAVE + CAVE_B, range(1, 9), ("ubn", "mwcavp")), wet=True)],
    "des": [
        Walls("ldxl", "Low Pavement Cliff Extras", ("dcliffa", SMALL, SMALL_STEEL), ("dcliffc", EDGE_ON, ()),
              ("cliffz", SQUARE, SQUARE_STEEL)),
        Walls("ldxw", "Low Pavement Water Cliff Extras", ("dwclifa", SMALL_WET, SMALL_WET_STEEL),
              ("dwclifb", BEACH, BEACH_STEEL), ("dwclifc", DOCK, ()), ("wclifz", SQUARE, SQUARE_STEEL), wet=True),
        Walls("ldnf", "Low Sand Waterfalls", *falls("w-a-d", "w-b-d", ("des", "mwa-"), ("des", "mwb-")), wet=True),
        Walls("ldcf", "Low Pavement Waterfalls", *falls("w-e-", "w-g-", ("ubn", "mwe-"), ("ubn", "mwg-"), 20), wet=True),
        Walls("ldnc", "Low Sand Water Caves", ("wcaved", CAVE, (), ("des", "mwcave")),
              ("wcavee", CAVE_B, (), ("des", "mwcavd")), wet=True),
        Walls("ldcc", "Low Pavement Water Caves", ("dwcavep", CAVE + CAVE_B, range(1, 9), ("ubn", "mwcavp")), wet=True)],
    "lun": [
        Walls("ldxw", "Low Pavement Space Cliff Extras", ("wclifr", DOCK, ()), wet=True),
        Walls("ldnc", "Low Space Caves", ("scave", CAVE, (), ("lun", "mscv")), wet=True)],
}

_ENDS, _ALL = [1, 4], [1, 2, 3, 4]
# Waterfalls and caves for the walls of mods.LAT and mods.MORE: {(theater, natural, "f"alls or "c"aves): [(set, numbers,
# numbers to squash, framework set)]}. Only the ends of falls show any ground.
_WILD = {"f": [("w-a-", _ENDS, (), ("des", "mwa-")), ("w-b-", _ENDS, (), ("des", "mwb-"))],
         "c": [("wcave", _ALL, (), ("des", "mwcave")), ("wcavee", _ALL, (), ("des", "mwcavd"))]}
FEATURES = {
    ("urb", False, "f"): [*_WILD["f"], ("w-e-", _ALL, (), ("urb", "mwe-"))],
    ("urb", False, "c"): [("wcave", _ALL, _ALL, ("urb", "mwcave")), ("wcavee", _ALL, _ALL, ("urb", "mwcavd"))],
    ("ubn", False, "f"): [("w-e-", [17, 18, 19, 20, 1, 4, 5, 8], (), ("ubn", "mwe-"))],
    ("ubn", False, "c"): [("wcavep", [*range(1, 9)], range(1, 9), ("ubn", "mwcavp"))],
    ("sno", False, "f"): [("w-e-", [1, 4, 5, 8], (), ("sno", "mwe-"))],
    ("sno", False, "c"): [("wcavep", [5, 6, 7, 8], range(1, 9), ("sno", "mwcavw")),
                          ("wcveep", [5, 6, 7, 8], range(1, 9), ("sno", "mwcavy"))],
    **{(e, True, k): v for e in ("tem", "ubn") for k, v in _WILD.items()}}


# Decorative styles complete enough to build structures from, laid out like mods.CLIFFS.
STRUCTURES = {
    "sno": [Cliffs("Snowy Pavement", "ldw", (("cliffh", 39), ("cliffg", 24)), (("wclifh", 39),), 3)],
    "urb": [Cliffs("Urban Grass", "ldg", (("gliff", 40),), (), slopes="gslop")],
}


def shapes_of(copies, wet, count):
    """Shapes of the tiles of a plain cliff set (see mods.Cliffs)."""
    if not copies:
        return [f"w{n}" if wet and n > 22 else n for n in range(1, count + 1)]
    by_path = {p: n for n, p in _front_paths(False).items() if n in (1, 2, 3, 5, 8, 10, 12, 15, 18, 19, 21, 22)}
    by_path |= {OUTER: "o", INNER: "i", "02 11": 9}
    if wet and copies == 2:
        from pieces import rims
        return [by_path[p] for _, p in sorted(rims(2, True).items())]
    front = [by_path[p] for p in _PAVED for _ in range(copies)]
    return (front + ([] if wet else BACKS + ["i", "i"]))[:count] if copies == 3 else \
        front + ([] if wet else BACKS[:22] + ["i", "i"])
