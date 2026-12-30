"""Draw the test maps with Mental Omega's own map renderer, from a staging copy of the game.

Adds the lobby preview to dist/maps/*.map and writes full-size pictures to work/shots/.
The installed game is only read: its mixes are hardlinked into work/stage.
"""
import glob
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

from mods import MO_DIR, ROOT

STAGE = os.path.join(ROOT, "work", "stage")
SHOTS = os.path.join(ROOT, "work", "shots")


def stage():
    if not MO_DIR:
        raise SystemExit("Set the MO_DIR environment variable to your Mental Omega folder.")
    os.makedirs(STAGE, exist_ok=True)
    for f in glob.glob(os.path.join(MO_DIR, "*.mix")):
        to = os.path.join(STAGE, os.path.basename(f))
        if not os.path.exists(to):
            os.link(f, to)
    for f in glob.glob(os.path.join(ROOT, "dist", "*.*")):
        shutil.copy(f, STAGE)
    renderer = os.path.join(STAGE, "Map Renderer")
    if not os.path.isdir(renderer):
        shutil.copytree(os.path.join(MO_DIR, "Map Renderer"), renderer)
    config = os.path.join(renderer, "mo_config.xml")
    with open(config, encoding="utf-8-sig") as f:
        text = f.read()
    if "expandmo90" not in text:
        line = "<string>expandmo95.mix</string>"
        with open(config, "w", encoding="utf-8") as f:
            f.write(text.replace(line, line + "<string>expandmo90.mix</string>"))
    return renderer


def draw(renderer, f):
    name = os.path.splitext(os.path.basename(f))[0]
    copy = shutil.copy(f, SHOTS)                        # the renderer leaves backups beside its input
    r = subprocess.run([os.path.join(renderer, "CNCMaps.Renderer.exe"), "-i", copy, "-d", SHOTS, "-o", name,
                        "-Y", "-p", "-c", "1", "-M", "mo_config.xml", "-K", "--start-pos-squared"],
                       cwd=renderer, capture_output=True, text=True, timeout=100)
    if r.returncode or not os.path.exists(os.path.join(SHOTS, name + ".png")):
        raise SystemExit(f"{name}: renderer failed\n" + r.stdout[-2000:])
    # The engine only looks for the preview near the top of the file and crashes (division
    # by its height) if it is missing, but the renderer appends it at the end.
    with open(copy, encoding="latin-1") as h:
        parts = re.split(r"(?m)^(?=\[)", h.read())
    top = [p for name in ("[Header]", "[Preview]", "[PreviewPack]") for p in parts if p.startswith(name)]
    assert len(top) == 3, name
    with open(f, "w", encoding="latin-1", newline="\r\n") as h:
        h.write("\n".join(p.strip() + "\n" for p in top + [p for p in parts[1:] if p not in top]))
    bad = [x for x in r.stdout.splitlines() if "[Warn" in x or "[Error" in x or "[Fatal" in x]
    return "\n  ".join([name + " ok", *bad])


def main():
    renderer = stage()
    os.makedirs(SHOTS, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        for line in pool.map(lambda f: draw(renderer, f), glob.glob(os.path.join(ROOT, "dist", "maps", "*.map"))):
            print(line)
    for f in glob.glob(os.path.join(SHOTS, "*.bkp")):
        os.remove(f)


if __name__ == "__main__":
    main()
