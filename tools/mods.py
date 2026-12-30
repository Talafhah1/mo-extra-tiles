"""Where things live in Mental Omega, and how to read them."""
import os
import re

from mixlib import Mix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MO_DIR = os.environ.get("MO_DIR")                            # Mental Omega's folder; only ever read

# ext: (theater ini, map theater name, iso mixes)
THEATERS = {
    "tem": ("temperatmo.ini", "TEMPERATE", ("isotemmd.mix", "isotemp.mix")),
    "sno": ("snowmo.ini", "SNOW", ("isosnomd.mix", "isosnow.mix")),
    "urb": ("urbanmo.ini", "URBAN", ("isourbmd.mix", "isourb.mix")),
    "ubn": ("urbannmo.ini", "NEWURBAN", ("isoubnmd.mix", "isoubn.mix")),
    "des": ("desertmo.ini", "DESERT", ("isodesmd.mix", "isodes.mix")),
    "lun": ("lunarmo.ini", "LUNAR", ("isolunmd.mix", "isolun.mix")),
}


class Cliffs:
    """One kind of Mental Omega's cliffs. land, water: ((set, count), ...), counted on from one another; in Lunar
    the water is space. copies: see pieces.rims. new: prefix of the five sets made from it, PREFIXl (land), PREFIXw
    (water), PREFIXt and PREFIXu (where low meets high, land and water) and PREFIXr (small ramps)."""

    def __init__(self, label, new, land, water, copies=0, slopes="slope", big=None, wet="Water"):
        self.label, self.new, self.land, self.water, self.copies = label, new, land, water, copies
        self.slopes = slopes                                # plain slope tiles
        self.big = big                                      # natural big slopes, whose rubble the small ramps borrow
        self.wet = wet
        self.ground = land[0][0].partition("@")[2]          # see grounds.py


CLIFFS = {
    "tem": [Cliffs("Grass", "lcn", (("cliff", 40),), (("wcliff", 28),), big="ramp")],
    "sno": [Cliffs("Snow", "lcn", (("cliff", 40),), (("wcliff", 28),), big="rampx"),
            Cliffs("Ice", "lci", (("clifx", 40),), (("wclifx", 28),), big="rmpxx"),
            Cliffs("Pavement", "lcc", (("cliffp", 39), ("cliffq", 24)), (("wclifp", 39),), 3, "slpex")],
    "urb": [Cliffs("Pavement", "lcc", (("cliff", 40),), (("wcliff", 28),))],
    "ubn": [Cliffs("Grass", "lcn", (("cliffx", 40),), (("wclifx", 28),), big="rampx"),
            Cliffs("Pavement", "lcc", (("cliff", 40),), (("wcliff", 28),), slopes="slpex")],
    "des": [Cliffs("Sand", "lcn", (("cliff", 40),), (("wclifa", 28),), big="ramp"),
            Cliffs("Pavement", "lcc", (("wdcliff", 40),), (("dwcliff", 28),), slopes="slpex")],
    "lun": [Cliffs("Dirt", "lcn", (("cliff", 40),), (("scliff", 22),), big="ramp", wet="Space"),
            Cliffs("Pavement", "lcc", (("cliffp", 26), ("cliffq", 22), ("cliffb", 2)), (("wclifp", 22), ("wclifb", 2)),
                   2, "slpex", wet="Space")],
}
# Urban's stone cliffs on the ground that map makers paint. Mental Omega has no such cliffs, so all heights are ours.
LAT = [Cliffs("LAT Pavement", "lgp", (("cliff@clear", 40),), (("wcliff@clear", 28),)),
       Cliffs("LAT Grass", "lgg", (("cliff@green", 40),), (("wcliff@green", 28),), slopes="gslop"),
       Cliffs("Red Pavement", "lgr", (("cliff@pvclr", 40),), (("wcliff@pvclr", 28),), slopes="slope@pvclr")]
# After version 2.0: the same for other theaters, natural cliffs on dark grass, and red brick in the 40-tile order (see grounds.BRICKS).
MORE = {
    "tem": [Cliffs("Dark Grass", "lgd", (("cliff@ruff", 40),), (("wcliff@ruff", 28),), big="ramp")],
    "sno": [Cliffs("Red Pavement", "lgr", (("cliffp@pvred", 39), ("cliffq@pvred", 24)), (("wclifp@pvred", 39),), 3, "slpex@pvred")],
    "urb": [Cliffs("Red Brick Red Pavement", "lgb", (("brickp@pvclr", 40),), (("wbrick@pvclr", 22),), slopes="slope@pvclr"),
            Cliffs("Red Brick Grass", "ldb", (("brickg", 40),), (), slopes="gslop"),
            Cliffs("Red Brick Pavement", "ldp", (("brickp", 40),), (("wbrick", 22),))],
    "ubn": [Cliffs("Red Pavement", "lgr", (("cliff@pvclr", 40),), (("wcliff@pvclr", 28),), slopes="slpex@pvclr"),
            Cliffs("Urban Grass", "lgg", (("cliff@greenu", 40),), (("wcliff@greenu", 28),), slopes="slpex@greenu"),
            Cliffs("Dark Grass", "lgd", (("cliffx@ruff", 40),), (("wclifx@ruff", 28),), big="rampx")],
}
JOINTS = 24                                                 # low-to-high tiles per set
RAMPS = 8


def find(mixes, name):
    for m in mixes:
        if name in m:
            return m.read(name)
    return None


def variants(mixes, stem, ext):
    """(file name without extension, data) for a tile and its a-g random variants."""
    for suffix in ("", *"abcdefg"):
        data = find(mixes, f"{stem}{suffix}.{ext}")
        if data:
            yield stem + suffix, data


class MentalOmega:
    def __init__(self):
        if not MO_DIR:
            raise SystemExit("Set the MO_DIR environment variable to your Mental Omega folder.")
        self.ra2 = Mix(os.path.join(MO_DIR, "ra2.mix"))
        self.md = Mix(os.path.join(MO_DIR, "ra2md.mix"))
        self.expand = [Mix(os.path.join(MO_DIR, f"expandmo{n}.mix")) for n in (99, 98, 97, 96, 95)]

    def theater(self, ext):
        """Mixes to search for a theater, highest priority first."""
        iso = [(self.md if m in self.md else self.ra2).sub(m) for m in THEATERS[ext][2]]
        return self.expand + iso + [self.md.sub("isogenmd.mix"), self.md.sub("cachemd.mix"),
                                    self.ra2.sub("cache.mix")]


def tilesets(ini):
    """[(set name, file name, count, first tile index)] from theater ini text."""
    out, start = [], 0
    while True:
        m = re.search(r"(?ims)^\[TileSet%04d\]\s*$(.*?)(?=^\[|\Z)" % len(out), ini)
        if not m:
            return out
        kv = dict(re.findall(r"(?m)^(\w+)\s*=\s*([^;\r\n]*)", m[1]))
        n = int(kv.get("TilesInSet", 0))
        out.append((kv.get("SetName", "").strip(), kv.get("FileName", "").strip(), n, start))
        start += n


def general(ini, key):
    return int(re.search(r"(?m)^%s=(\d+)" % key, ini)[1])


def own_sets(ext, version=None):
    """[(file prefix, set name, count)] of what features.ini asks for, in ini order. version: 1, 2 or 3 for only what came
    with it."""
    from features import enabled
    return [s for s in all_sets(ext, version) if enabled(ext, s[0])]


def complete(ext, start, version=None):
    """Whether no tileset is left out whose name starts like this. version: only look at what came with it."""
    from features import enabled
    return all(enabled(ext, p) for p, _, _ in all_sets(ext, version) if p.startswith(start))


def all_sets(ext, version=None):
    """Every set there can be; only ever append. Version 3 follows on the ground transitions and shorelines, which came with 2."""
    from bridges import BRIDGE_SETS
    from heights import later_sets, newest_sets
    return (first_sets(ext) if version in (None, 1) else []) + \
        (later_sets(ext) + list(BRIDGE_SETS.get(ext, [])) if version in (None, 2) else []) + \
        (newest_sets(ext) if version in (None, 3) else [])


def first_sets(ext):
    from decor import DECOR, Walls
    out = []
    for c in CLIFFS[ext]:
        out += [(c.new + "l", f"Low {c.label} Cliffs", sum(n for _, n in c.land)),
                (c.new + "w", f"Low {c.label} {c.wet} Cliffs", sum(n for _, n in c.water)),
                (c.new + "t", f"{c.label} Low-To-High Cliffs", JOINTS),
                (c.new + "u", f"{c.label} {c.wet} Low-To-High Cliffs", JOINTS),
                (c.new + "r", f"Low {c.label} Cliff Ramps", RAMPS)]
    for d in DECOR[ext]:
        if isinstance(d, Walls):
            out.append((d.prefix, d.name, d.count()))
        else:
            out.append((d.prefix + "t", f"{d.name} Low-To-High Cliffs", JOINTS))
            if d.wet:
                out.append((d.prefix + "u", f"{d.name} Water Low-To-High Cliffs", JOINTS))
            out.append((d.prefix + "r", f"Low {d.name} Cliff Ramps", RAMPS))
    return out
