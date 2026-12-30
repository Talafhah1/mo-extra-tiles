# Low cliffs for Mental Omega 3.3.6

2-level versions of Mental Omega's own 4-level cliffs, for all six theaters, made from its own art: walls, water walls
(space walls in Lunar), 2-to-4 level transitions and small ramps, and its decorative cliffs: red brick, steel plate,
Urban grass, snowy pavement, paved-top rock, square corners, docks and beaches, waterfalls and water caves. 2471 tiles,
each with a framework ("marble madness") twin for map editors.

![New Urban](docs/newurban.jpg)

![Lunar](docs/lunar.jpg)

![Snow](docs/snow.jpg)

![Urban](docs/urban.jpg)

Every tile, labelled: [docs/sheets](docs/sheets).

## Install

Download the zip from the releases page. Copy the mix and INI files into your Mental Omega folder, and the maps from
`maps` into `Maps/Custom`. `pictures` is only for looking at. To remove it, delete those files again. Everyone in a multiplayer game needs the same files.

The theater INIs are loose files on purpose. Higher-numbered mixes win, and Mental Omega keeps its own copies in
`expandmo99.mix`, so they would lose inside `expandmo90.mix`. The tiles have names of their own and are safe there.

## Tilesets

Appended after Mental Omega's own sets, so existing maps keep their tile numbers.

| Theater | Plain cliffs | Decorative | Framework |
|---|---|---|---|
| Temperate | 106-110 grass | 111-112 | 113-119 |
| Snow | 187-191 snow, 192-196 ice, 197-201 pavement | 202-217 | 218-233 |
| Urban | 207-211 pavement | 212-225 | 226-237 |
| New Urban | 234-238 grass, 239-243 pavement | 244-250 | 251-263 |
| Desert | 196-200 sand, 201-205 pavement | 206-211 | 212-222 |
| Lunar | 162-166 dirt, 167-171 pavement | 172-173 | 174-182 |

Each group of five is: land, water or space, low-to-high, low-to-high in water or space, small ramps. The land and water
sets are numbered like the full-height originals.

## Framework mode

Every set names its twin with `MarbleMadness=`, so low walls show up joined to each other and to the high ones:

![Framework mode](docs/framework.png)

## How they are made

`tools/lower.py` takes 30 of the 60 pixels out of each wall, along the seam where the picture above and below match best,
so rim and foot keep Mental Omega's art. Steel-braced walls are squashed instead, which keeps their crosses whole.
Transitions and ramps are put together from the same walls, rims and slopes. `tools/decor.py` lists the decorative cliffs,
and `tools/frames.py` makes the framework twins from Mental Omega's own framework cliffs.

## Test maps

`dist/maps/lowcliffs_*.map`, 2 players, revealed from the start: small showcases on top, one of every new tile below.
The black gaps around those loose tiles are expected: nothing is attached to them. Each base has ore fields that ore mines
keep refilling, radar is free, and the maps ask the lobby for 50000 credits. If the lobby ignores that, pick it in the
credits list.

## Rebuild

`dist` is not in the repository; these make it. They need Python with numpy and Pillow, and the `MO_DIR` environment
variable set to your Mental Omega folder, which is only read.

    py tools/port.py      # dist/expandmo90.mix and theater INIs
    py tools/testmap.py   # dist/maps
    py tools/preview.py   # lobby previews and pictures, drawn by MO's map renderer (required step)
    py tools/sheets.py    # docs/sheets

## Credits

Art and theater files by the Mental Omega team. Personal use: ask them before redistributing.
