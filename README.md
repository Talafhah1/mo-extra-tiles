# Low cliffs for Mental Omega 3.3.6

1-, 2- and 3-level versions of Mental Omega's own 4-level cliffs, for all six theaters, made from its own art. 9359 tiles,
each with a framework ("marble madness") twin for map editors:

- walls and water walls (space walls in Lunar), with transitions between all heights
- ramps of any width: two ends, and as many middle pieces between them as you like
- pieces where one kind of cliff turns into another, at every height
- Urban cliffs that match the ground you paint: LAT pavement, LAT grass and red pavement, 1 to 4 levels high
- low bridges in concrete and wood, 2 levels up (not for Lunar)
- decorative cliffs, 2 levels high: red brick, steel plate, Urban grass, snowy pavement, paved-top rock, square corners,
  docks and beaches, waterfalls and water caves. Urban grass and snowy pavement also come in the other heights.

![All heights, ramps, mixed cliffs and bridges](docs/heights.jpg)

![New Urban](docs/newurban.jpg)

![Lunar](docs/lunar.jpg)

![Snow](docs/snow.jpg)

![Urban](docs/urban.jpg)

![Urban on LAT pavement, LAT grass and red pavement](docs/urbanlat.jpg)

Every tile, labelled: [docs/sheets](docs/sheets).

## Install

Download the zip from the releases page. Copy the mix and INI files into your Mental Omega folder, and the maps from
`maps` into `Maps/Custom`. `pictures` is only for looking at and `editor` is for map makers, see below. To remove it,
delete those files again. Everyone in a multiplayer game needs the same files.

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

Each group of five is: land, water or space, low-to-high, low-to-high in water or space, small ramps, all 2 levels high.
The land and water sets are numbered like the full-height originals.

New since 1.0. Nothing from 1.0 moved, so maps made with it still work:

| Theater | Other heights | Mixed | Bridges | Framework |
|---|---|---|---|---|
| Temperate | 120-127 grass | | 128-129 | 130-139 |
| Snow | 234-241 snow, 242-249 ice, 250-257 pavement, 258-265 snowy pavement | 266-269 | 270-271 | 272-289 |
| Urban | 238-245 pavement, 246-251 Urban grass, 252-266 LAT pavement, 267-281 LAT grass, 282-296 red pavement | 297-302 | 303-304 | 305-326 |
| New Urban | 264-271 grass, 272-279 pavement | 280 | 281-283 | 284-297 |
| Desert | 223-230 sand, 231-238 pavement | 239 | 240-242 | 243-254 |
| Lunar | 183-190 dirt, 191-198 pavement | 199 | | 200-212 |

Each group of six or eight is: 1 level on land and in water, 3 levels on land and in water, 1-to-2, 2-to-3 and 3-to-4 level
transitions, ramps. Urban grass has no water sets. Of the 28 ramps, 1-8 are ends for 1 level, 9-16 ends for 3 levels, and
17-20, 21-24 and 25-28 middle pieces for 1, 2 and 3 levels. The ends for 2 levels are in the small ramp sets above. Use these
middle pieces to widen natural ramps: Mental Omega's plain slopes do not match the ends.

Each of Urban's groups of fifteen is: 2 levels on land and in water, 4 levels on land and in water, low-to-high on land and
in water, small ramps, and then the same eight as above. Their mixed sets are:

| Set | Where | Edge |
|---|---|---|
| 297, 298 | pavement and Urban grass | along the grid, ragged |
| 299, 300 | LAT pavement and LAT grass | along the grid, ragged |
| 301 | LAT pavement and red pavement | along the grid |
| 302 | red pavement and LAT grass | along the grid |

The mixed sets of the other theaters have ragged edges, which may need some cleaning up by hand.

## Bridges

Units drive over them, nothing passes under them: they are ground tiles, not real bridges, so they cannot be destroyed
either. A bridge is five cells across and is built from a head, any number of spans and piers, and a tail, on land or
water. Tiles 1-9 of a set run one way: head on land and in water, tail, pier on land and in water, two spans on land and in
water. Tiles 10-18 are the same for the other way.

## Framework mode

Every set names its twin with `MarbleMadness=`, so low walls show up joined to each other and to the high ones:

![Framework mode](docs/framework.png)

## Map editor

For the World-Altering Editor, tested with 1.9.7. Copy `editor/ConnectedTileDrawer.ini` into its `Config` folder to draw the
low cliffs of all heights, and Mental Omega's own ones, as connected tiles. If your editor is not set up for Mental Omega
yet, copy the three files from `editor/mo-setup` there too. If you have changed any of these files yourself, merge them
instead of overwriting.

Snow and Lunar crash that editor on Mental Omega's own files, with or without this mod: Snow on the overlay
`TRTUNN03.sno`, Lunar on the overlay `ICE01`, which shares its file name with a tile.

## How they are made

`tools/lower.py` takes 15, 30 or 45 of the 60 pixels out of each wall, along the seam where the picture above and below
match best, so rim and foot keep Mental Omega's art. Steel-braced walls are squashed instead, which keeps their crosses
whole. Transitions and ramps are put together from the same walls, rims and slopes. Natural slopes are redrawn with the
open ground's texture, so they fade into it. `tools/decor.py` lists the decorative cliffs, and `tools/frames.py` makes
the framework twins from Mental Omega's own framework cliffs. `tools/heights.py` says which heights, ramps and mixed
pieces there are, `tools/joins.py` joins the mixed ones, `tools/grounds.py` puts Urban's cliffs on other ground, and
`tools/bridges.py` turns Mental Omega's bridge overlays into tiles.

## Maps

`lowcliffs_rivercrossing.map` is a 2v2 for New Urban made with the new pieces, meant for playing:

![River Crossing](docs/rivercrossing.jpg)

The other `dist/maps/lowcliffs_*.map` are showcases; those with a number show what is new since 1.0. 2 players,
revealed from the start: small showcases on top, one of every new tile below.
The black gaps around those loose tiles are expected: nothing is attached to them. Each base has ore fields that ore mines
keep refilling, radar is free, and the maps ask the lobby for 50000 credits. If the lobby ignores that, pick it in the
credits list.

## Choosing what to build

`features.ini` turns heights, parts (water, transitions, ramps, mixed pieces, bridges) and kinds of cliffs on or off, for all
theaters or for one. Whatever is off is left out of the mix, the theater INIs and the line drawing list, so there is less to
scroll past in the editor. Set it, then rebuild.

This moves the tile numbers of the sets that remain. A map only works with the selection it was made with, and the
tables above are for everything switched on. Showcases leave out what they have no tiles for.

## Rebuild

`dist` is not in the repository; these make it. They need Python with numpy and Pillow, and the `MO_DIR` environment
variable set to your Mental Omega folder, which is only read.

    py tools/port.py      # dist/expandmo90.mix and theater INIs
    py tools/editor.py    # dist/editor
    py tools/testmap.py   # dist/maps, showcases
    py tools/battle.py    # dist/maps, River Crossing
    py tools/preview.py   # lobby previews and pictures, drawn by MO's map renderer (required step)
    py tools/sheets.py    # docs/sheets

## Credits

Art and theater files by the Mental Omega team. Personal use: ask them before redistributing.
