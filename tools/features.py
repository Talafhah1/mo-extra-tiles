"""Reads features.ini: which tilesets to build."""
import configparser
import os
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.environ.get("FEATURES", os.path.join(ROOT, "features.ini"))
SECTIONS = {"tem": "Temperate", "sno": "Snow", "urb": "Urban", "ubn": "NewUrban", "des": "Desert", "lun": "Lunar"}
KINDS = {"lcn": "Natural", "lci": "Ice", "lcc": "Pavement", "ldw": "SnowyPavement", "ldg": "UrbanGrass", "lgp": "LatPavement",
         "lgg": "LatGrass", "lgr": "RedPavement", "ldb": "RedBrick", "ldp": "RedBrick", "lds": "SteelPlate",
         "ldx": "Extras", "ldr": "Extras", "lgd": "DarkGrass", "lgb": "RedBrick RedPavement"}
WHOLE = {"ldnf": "Waterfalls", "ldcf": "Waterfalls", "ldnc": "Caves", "ldcc": "Caves"}
PARTS = {"l": "Level2", "w": "Level2 Water", "m": "Level2", "n": "Level2", "t": "Level2 Transitions",
         "u": "Level2 Transitions Water", "r": "Level2 Ramps", "a": "Level1", "b": "Level1 Water", "c": "Level3",
         "d": "Level3 Water", "e": "Level1 Level2 Transitions", "f": "Level2 Level3 Transitions", "g": "Level3 Transitions",
         "h": "Ramps", "x": "Level4", "y": "Level4 Water"}


@lru_cache(None)
def switches(ext):
    """{feature: on or off} for a theater."""
    ini = configparser.ConfigParser(inline_comment_prefixes=(";",))
    ini.optionxform = str
    with open(FILE, encoding="utf-8") as f:
        ini.read_file(f)
    known = {p for v in (*KINDS.values(), *WHOLE.values(), *PARTS.values()) for p in v.split()} | \
        {"Mixed", "MixedRagged", "Bridges", "GroundTransitions", "Shorelines", "AutomaticGround", "Borders", "AsphaltFixes"}
    out = dict.fromkeys(known, True) | {"AutomaticGround": False}
    for section in ini.sections():
        if section not in ("All", *SECTIONS.values()):
            raise SystemExit(f"{FILE}: there is no theater called {section}")
        for key in ini[section]:
            if key not in known:
                raise SystemExit(f"{FILE}: there is no feature called {key}")
    for section in ("All", SECTIONS[ext]):
        if ini.has_section(section):
            out |= {key: ini.getboolean(section, key) for key in ini[section]}
    return out


def needs(ext, prefix):
    """The features that all have to be on for a tileset."""
    from heights import GRID, MIXED
    if prefix.startswith("lb"):
        return ["Bridges"]
    if prefix.startswith("lx"):
        pair = next(p for p in MIXED[ext] if p[0] == prefix)
        ragged = ["MixedRagged"] if ext == "urb" and (ext, prefix) not in GRID else []
        return ["Mixed", *ragged, *(f for k in pair[1:] for f in KINDS[k].split())]
    if prefix[1] in "13" and prefix[3] not in "fc":         # decorative walls: level, kind, part
        return ["Level" + prefix[1], KINDS["ld" + prefix[2]], *["Water"] * (prefix[3] == "w")]
    if prefix[1] in "1234":                                 # waterfalls and caves of any height: level, kind, which
        own = KINDS["lg" + prefix[2]].split() if prefix[2] not in "nc" else []
        return ["Level" + prefix[1], *own, {"f": "Waterfalls", "c": "Caves"}[prefix[3]]]
    return [WHOLE[prefix]] if prefix in WHOLE else [*KINDS[prefix[:3]].split(), *PARTS[prefix[3:]].split()]


def enabled(ext, prefix):
    on = switches(ext)
    return all(on[f] for f in needs(ext, prefix))
