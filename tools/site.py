"""Pictures and data for the tile browser, https://github.com/Talafhah1/mo-extra-tiles-browser: one picture per tileset.

Writes to the folder in the SITE_DIR environment variable, or to mo-extra-tiles-browser next to this repository."""
import hashlib
import json
import os
import re
import shutil
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

import borders
from bridges import shp_frame
from mixlib import Mix
from mods import ROOT, THEATERS, MentalOmega, find, tilesets
from tmplib import Tmp, blit, load_palette

SITE = os.environ.get("SITE_DIR") or os.path.join(os.path.dirname(ROOT), "mo-extra-tiles-browser")
WIDTH = 1600
KINDS = (("Framework", r"^ZMM "), ("Shorelines", r"Shorelines"), ("Bridges", r"Bridges"), ("Ground transitions", r"/.* Transitions$"),
         ("Waterfalls and caves", r"Waterfalls|Caves"), ("Mixed cliffs", r"^(?!Low).* To (?!High).*Cliffs"),
         ("Decorative", r"Corners|Extras|Docks|Paved Foot|Paved Top"), ("Fixes", r"Fixes"), ("Cliffs", r"Cliff"))
UNRELEASED = {"lfxa"}                                       # prefixes that the latest release does not have yet


def kind(name):
    return next((k for k, pattern in KINDS if re.search(pattern, name)), "Second grounds")


def level(name):
    """Height of a cliff set in levels, or None where there is more than one."""
    if "Low-To-High" in name or "All Heights" in name or re.search(r"\d-To-\d", name):
        return "joins"
    m = re.match(r"(\d)-Level", name)
    return m[1] if m else "2" if name.startswith("Low ") else None


def pack(pictures):
    """[RGBA arrays] on one sheet: (sheet, [[x, y, w, h]])."""
    spots, x, y, row = [], 0, 0, 0
    for p in pictures:
        h, w = p.shape[:2]
        if x and x + w > WIDTH:
            x, y, row = 0, y + row, 0
        spots.append([x, y, w, h])
        x, row = x + w, max(row, h)
    out = np.zeros((y + row, max(x + w for x, _, w, _ in spots), 4), np.uint8)
    for p, (x, y, w, h) in zip(pictures, spots):
        out[y:y + h, x:x + w] = p
    return out, spots


def drawn(tile, palette):
    """A tile as an RGBA array, cut to what it shows."""
    t = Tmp(tile)
    x0, y0, x1, y1 = t.bounds()
    key = (1, 2, 3)                                         # no palette has it: they go in steps of four
    img = np.full((y1 - y0, x1 - x0, 3), key, np.uint8)
    blit(img, t, -x0, -y0, palette)
    seen = (img != key).any(2)
    rows, cols = np.nonzero(seen.any(1))[0], np.nonzero(seen.any(0))[0]
    if not len(rows):
        return np.zeros((1, 1, 4), np.uint8)
    out = np.dstack([np.where(seen[..., None], img, 0), seen * 255]).astype(np.uint8)
    return out[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]


def lines(mix, ext, palette):
    """{style: frames of the thin borders} on the theater's ground."""
    data, ground = mix.read(f"{borders.SLOTS[ext].lower()}.shp"), Tmp(find(MentalOmega().theater(ext), f"clear01.{ext}"))
    pad, out = borders.PAD, {}
    for s, style in enumerate(borders.STYLES):
        out[style] = []
        for k in range(s * borders.COUNT, (s + 1) * borders.COUNT):
            cell = np.zeros((borders.H + 2 * pad, borders.W + 2 * pad, 3), np.uint8)
            for i, j in [(i, j) for i in range(-2, 3) for j in range(-2, 3) if (i + j) % 2 == 0]:
                blit(cell, ground, pad + i * borders.W // 2, pad + j * borders.H // 2, palette)
            line, shade = shp_frame(data, k), shp_frame(data, k + borders.FILE)
            cell[shade > 0] //= 2
            cell[line > 0] = np.asarray(palette)[line[line > 0]]
            out[style].append(np.dstack([cell, np.full(cell.shape[:2], 255, np.uint8)]))
    return out


def theater(ext):
    mixes = MentalOmega().theater(ext)
    palette = load_palette(find(mixes, f"iso{ext}.pal"))
    mix = Mix(os.path.join(ROOT, "dist", "expandmo90.mix"))
    with open(os.path.join(ROOT, "dist", THEATERS[ext][0]), encoding="latin-1") as f:
        ini = f.read()
    first = len(tilesets(find(mixes, THEATERS[ext][0]).decode("latin-1")))
    twin = {int(a): int(b) for a, b in re.findall(r"(?s)\[TileSet(\d+)\][^\[]*?\nMarbleMadness=(\d+)", ini)}
    folder = os.path.join(SITE, "img", ext)
    os.makedirs(folder)

    def save(pictures):
        sheet, spots = pack(pictures)
        name = hashlib.sha1(sheet.tobytes() + repr(sheet.shape).encode()).hexdigest()[:10]      # new art, new address: no stale caches
        path = os.path.join(folder, name + ".webp")
        if not os.path.exists(path):
            Image.fromarray(sheet).save(path, lossless=True, quality=60, method=4)
        return name, spots

    def tiles(prefix, count):
        for i in range(1, count + 1):
            stem = f"{prefix}{i:02d}"
            yield next(d for m in (mix, *mixes) for n in (f"{stem}.{ext}", f"{stem}a.{ext}") if n in m for d in [m.read(n)])

    sets, frames = [], {}
    for n, (name, prefix, count, _) in enumerate(tilesets(ini)):
        if n < first or not count:
            continue
        image, spots = save([drawn(d, palette) for d in tiles(prefix, count)])
        if kind(name) == "Framework":
            frames[n] = [image, spots]
        else:
            sets.append(dict(set=n, name=name, file=prefix, kind=kind(name), level=level(name), image=image, tiles=spots,
                             frame=twin.get(n), next=prefix in UNRELEASED or None))
    for style, pictures in lines(mix, ext, palette).items() if borders.SLOTS[ext].lower() + ".shp" in mix else ():
        image, spots = save(pictures)
        sets.append(dict(set=borders.SLOTS[ext], name=f"Thin Borders, {style}", file=borders.SLOTS[ext], kind="Thin borders", image=image,
                         tiles=spots, start=borders.STYLES.index(style) * borders.COUNT))
    for s in sets:                                          # Mental Omega's own twin, as the shorelines have, is not shown
        if s.get("frame") not in frames:
            s["frame"] = None
    return ext, [{k: v for k, v in s.items() if v is not None} for s in sets], frames


def main():
    shutil.rmtree(os.path.join(SITE, "img"), ignore_errors=True)
    with ProcessPoolExecutor(6) as pool:
        data = {ext: dict(sets=sets, frames=frames) for ext, sets, frames in pool.map(theater, THEATERS)}
    with open(os.path.join(SITE, "data.js"), "w", encoding="utf-8", newline="\n") as f:
        f.write("const DATA = {\n" + ",\n".join(
            f'"{ext}": {{"sets": [\n' + ",\n".join(json.dumps(s, separators=(",", ":")) for s in d["sets"]) + '\n], "frames": {\n' +
            ",\n".join(f'"{n}":' + json.dumps(v, separators=(",", ":")) for n, v in d["frames"].items()) + "\n}}"
            for ext, d in data.items()) + "\n}\n")
    for ext, d in data.items():
        print(ext, len(d["sets"]), "sets", sum(len(s["tiles"]) for s in d["sets"] if s["kind"] != "Thin borders"), "tiles")


if __name__ == "__main__":
    main()
