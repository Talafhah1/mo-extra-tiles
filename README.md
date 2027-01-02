# Extra tiles for Mental Omega 3.3.6

More terrain for map makers, in all six theaters, made from Mental Omega's own art. 17237 tiles:

- **Low cliffs**: Mental Omega's 4-level cliffs at 1, 2 and 3 levels, on land and in water, with ramps and with pieces that
  join heights and kinds
- **The same cliffs on other grounds**: LAT pavement, LAT grass, red pavement and dark grass, 1 to 4 levels high
- **Ground transitions**: soft edges for 72 pairs of grounds that Mental Omega has none for
- **Shorelines** for 32 grounds that could not meet water until now
- **Low bridges** in concrete and wood (not for Lunar)
- **Waterfalls and water caves** at every height and for those other grounds
- **Decorative cliffs** at 1, 2 and 3 levels: brick, steel plate, docks, beaches, square corners

![Ground transitions](docs/ground.jpg)

![Shorelines](docs/shores.jpg)

![All heights, ramps, mixed cliffs and bridges](docs/heights.jpg)

![Urban on LAT pavement, LAT grass and red pavement](docs/urbanlat.jpg)

More pictures: [New Urban](docs/newurban.jpg), [Lunar](docs/lunar.jpg), [Snow](docs/snow.jpg), [Urban](docs/urban.jpg).
Every tile, labelled, sorted by what it is: [cliffs](docs/sheets/cliffs), [decorative cliffs](docs/sheets/decorative),
[mixed cliffs](docs/sheets/mixed), [waterfalls and caves](docs/sheets/waterfalls), [bridges](docs/sheets/bridges),
[grounds](docs/sheets/ground), [shorelines](docs/sheets/shorelines), [asphalt corners](docs/sheets/fixes), [thin borders](docs/sheets/borders) and
[framework mode](docs/sheets/framework).

## Install

Download the zip from the [releases page](https://github.com/Talafhah1/mo-extra-tiles/releases).

1. Copy the mix and INI files into your Mental Omega folder.
2. Copy the maps from `maps` into `Maps/Custom`.

`editor` is for [map makers](#map-editor). To remove it all, delete those files again.
Everyone in a multiplayer game needs the same files.

The theater INIs are loose files on purpose: Mental Omega keeps its own in `expandmo99.mix`, which wins over
`expandmo90.mix`.

## Ground transitions

Each pair is a tileset such as `Pavement/Soil Transitions`: first the ground around, then the one inside. Its 16 tiles are
numbered like Mental Omega's own. Add up the sides where the ground around is, and add 1:

| North-east | South-east | South-west | North-west |
|---|---|---|---|
| 1 | 2 | 4 | 8 |

So tile 4 has it on the north-east and south-east. Tile 1 is a hole. Every tile comes in two versions, picked at random.

**Use the second set of a ground if there is one.** Some grounds get a transition to the theater's basic ground by themselves
wherever they touch anything else, which would leave an outline around these tiles. The second set of such a ground looks
the same but stays as you place it:

| Theater | Second sets to use |
|---|---|
| Temperate | LAT Dark Grass B, LAT Sand B, LAT Pavement B, LAT Ground B |
| Snow | LAT Grass B, LAT Pavement B, LAT Dirt B, LAT Ice B |
| Urban | none needed |
| New Urban | LAT Sand C, LAT Pavement B, LAT Dark Grass B, LAT Ground B |
| Desert | LAT Bright Sand B, LAT Dark Grass B, LAT Ground B |
| Lunar | LAT Dark Dirt B, LAT Sand B, LAT Cracked Dirt B, LAT Pavement B |

**Automatic placement**: with `AutomaticGround=yes` in `features.ini`, the World-Altering Editor picks the right tile while you
paint. Then also copy `editor/UI` into its `Config` folder, to make room for the extra ground buttons. It is off by default,
because in Urban it also softens edges on existing maps wherever you paint next to them. Where
three grounds meet in one spot, check the result.

## Shorelines

Each ground meets the water in its own way: paving runs down to it and ends in whole slabs, or along its
own stones where it is red, soil turns to wet mud, grass keeps a thin earth bank, and snow breaks up into ice. They are called `Red Pavement Shorelines` and so on, and
their 40 pieces are numbered like Mental Omega's own. Lunar has none, as it has no water.

Behind them, paint with the same sets as for the ground transitions, so the second ones where there are any.

## Asphalt corners

`Asphalt Corner Fixes` (set 455 in Urban, 462 in New Urban) has tile 1 of Mental Omega's `Pavement/Red Fixes B` and of its
`Pavement/Grass Fixes A`, with the kerb moved up to meet the `Asphalt Borders` beside it. Keep using the originals next to
straight paved roads: they line up with those.

## Thin borders

A thin line with a small shadow along the edges of a cell, for marking out areas on any ground. It comes in grey, like the
outline of Urban's `Misc Pavements`, and as warning stripes, red, yellow and white. Each theater has its
own overlay, in a slot that is empty in Mental Omega:

| Temperate | Snow | Urban | New Urban | Desert | Lunar |
|---|---|---|---|---|---|
| `DUMMY2` | `DUMMY3` | `DUMMY4` | `DUMMY5` | `DUMMY6` | `DUMMY7` |

**In the World-Altering Editor**, with the files from [Map editor](#map-editor):

- **Areas**: pick for example `Urban Border, Red` among the connected overlays and paint. The line follows the outline, and
  areas of the same colour merge.
- **After opening a map, run the script `Keep Borders Joined` once.** The editor by itself does not redraw a border when you
  delete part of it.
- **Long lines, or squares side by side that stay separate**: pick `Thin Borders (Urban)` among the normal overlays and choose
  a frame, such as 0-3 for a line or 14 for a square. Painting an area of the same colour right next to them can change them.

**Your map has to describe the overlay**, or it does not show. New maps made with those files do so already. For any other
map, add this to the map file, with the name for your theater:

    [DUMMY4]
    Name=Thin Borders (Urban)
    LegalTarget=false
    NoUseTileLandType=false

A cell can hold only one overlay, so borders are not stacked but come in every combination:

| Frames | Borders |
|---|---|
| 0-3 | north-east, south-east, south-west, north-west |
| 4-9 | two edges |
| 10-14 | three edges, then all four |
| 15-30 | the same with dots, for corners that turn inwards |
| 31-45 | only dots |

These are the grey ones. The other colours follow in the same order: add 46 for warning stripes, 92 for red, 138 for yellow
and 184 for white. 230-234 are empty: they mark the inside of a painted area, one per colour.

All of them, numbered: [docs/sheets/borders](docs/sheets/borders). The `border_*.map` files show them on a map.

## Low cliffs

The land and water sets are numbered like Mental Omega's full-height originals. In Lunar, water is space.

- **Ramps** have two ends and any number of middle pieces. The 2-level ends are in the small ramp sets. Of the 28 tiles in the
  sets with all heights, 1-8 are ends for 1 level, 9-16 ends for 3 levels, and 17-20, 21-24 and 25-28 middle pieces for 1, 2
  and 3 levels. Widen natural ramps with these: Mental Omega's plain slopes do not match the ends.
- **Mixed pieces** turn one kind of cliff into another. Urban has them along the grid and ragged. The ragged ones of the other
  theaters may need some cleaning up by hand.
- **Other grounds**: some cliffs also come on ground that you paint, 1 to 4 levels high. Urban has LAT pavement, LAT grass, red
  pavement, and red brick on red pavement. New Urban has red pavement, Urban grass and dark grass, Snow has red pavement,
  Temperate has dark grass.
  Paint round the dark grass ones with `LAT Dark Grass B`; the first set gets a pale outline next to them.
- **Waterfalls** for those grounds are only the ends, first with planks along the bank, then with an earth bank where there is
  one. The water between them is the same for all grounds: take it from the theater's other waterfalls.
- **Framework mode** works: every cliff names its twin, so low walls show up joined to each other and to the high ones.

![Framework mode](docs/framework.png)

## Low bridges

Units drive over them, nothing passes under them. They are ground tiles, not real bridges, so they cannot be destroyed either.
A bridge is five cells across: a head, any number of spans and piers, and a tail. Tiles 1-9 of a set run one way: head on land
and in water, tail, pier on land and in water, two spans on land and in water. Tiles 10-18 are the same for the other way.

## Map editor

For the World-Altering Editor, tested with 1.9.7. Copy `editor/ConnectedTileDrawer.ini` into its `Config` folder to draw the
cliffs and shorelines as connected lines, Mental Omega's natural shorelines too. For the [thin borders](#thin-borders), copy
`ConnectedOverlays.ini`, `EditorRules.ini`, `BaseMap.ini` and the `Scripts` folder there as well. If your editor is not set up for Mental Omega
yet, copy the three files from `editor/mo-setup` there too. If you have changed any of these files yourself, merge them
instead of overwriting.

That editor can crash on Mental Omega's own files, with or without this: in Snow on the overlay `TRTUNN03.sno`, in Lunar on the
overlay `ICE01`, which shares its file name with a tile.

## Set numbers

Everything comes after Mental Omega's own sets, and nothing from earlier versions has moved, so older maps keep working.

| Theater | Cliffs, 2 levels | Decorative | Other heights | Mixed | Bridges | Ground transitions | Second grounds | Shorelines |
|---|---|---|---|---|---|---|---|---|
| Temperate | 106-110 grass | 111-112 | 120-127 | | 128-129 | 140-145 | 146-151 | 152-155 |
| Snow | 187-191 snow, 192-196 ice, 197-201 pavement | 202-217 | 234-241 snow, 242-249 ice, 250-257 pavement, 258-265 snowy pavement | 266-269 | 270-271 | 290-298 | 299-302 | 303-307 |
| Urban | 207-211 pavement | 212-225 | 238-245 pavement, 246-251 Urban grass, 252-266 LAT pavement, 267-281 LAT grass, 282-296 red pavement | 297-302 | 303-304 | 327-344 | | 345-351 |
| New Urban | 234-238 grass, 239-243 pavement | 244-250 | 264-271 grass, 272-279 pavement | 280 | 281-283 | 298-318 | 319-324 | 325-333 |
| Desert | 196-200 sand, 201-205 pavement | 206-211 | 223-230 sand, 231-238 pavement | 239 | 240-242 | 255-265 | 266-271 | 272-278 |
| Lunar | 162-166 dirt, 167-171 pavement | 172-173 | 183-190 dirt, 191-198 pavement | 199 | | 213-219 | 220-227 | |

New since 2.0, behind all of those:

| Theater | Cliffs on other grounds | Brick and steel | Waterfalls and caves, 1 and 3 levels | Waterfalls and caves on other grounds | Decorative, 1 and 3 levels |
|---|---|---|---|---|---|
| Temperate | 156-170 dark grass | | 171-174 | 175-182 dark grass | |
| Snow | 308-322 red pavement | 339-344 steel plate | 323-330 | 331-338 red pavement | 345-352 |
| Urban | 352-366 red brick on red pavement | 367-372 red brick on grass, 373-380 on pavement | 381-384 | 385-392 LAT pavement, 393-400 LAT grass, 401-408 red pavement | 409-418 |
| New Urban | 334-348 red pavement, 349-363 Urban grass, 364-378 dark grass | | 379-386 | 387-394 red pavement, 395-402 Urban grass, 403-410 dark grass | 411-416 |
| Desert | | | 279-286 | | 287-290 |
| Lunar | | | 228-229 | | 230-231 |

The numbers left out are framework twins. The order inside the groups:

- **2 levels**: land, water, low-to-high, low-to-high in water, small ramps
- **Other heights**: 1 level on land and in water, 3 levels on land and in water, 1-to-2, 2-to-3 and 3-to-4 level joints, ramps.
  Urban grass has no water sets.
- **LAT, red pavement and dark grass**: 2 levels on land and in water, 4 levels on land and in water, low-to-high on land and in water, small
  ramps, then the same eight
- **Urban's mixed sets**: 297 and 298 pavement and Urban grass, 299 and 300 LAT pavement and LAT grass (each along the grid, then
  ragged), 301 LAT pavement and red pavement, 302 red pavement and LAT grass

## Maps

- `ground_*.map` show the ground transitions of each theater.
- `shore_*.map` have a lake in each ground with a new shoreline.
- `lowcliffs_*.map` show the cliffs and bridges; those with a number have what is new since 1.0, the highest ones what is new
  since 2.0.
- `lowcliffs_rivercrossing.map` is a 2v2 for New Urban, meant for playing:

![River Crossing](docs/rivercrossing.jpg)

The showcases are for 2 players: examples on top, one of every new tile below. The map is revealed, radar is free, ore mines keep
the fields filled, and the lobby is asked for 50000 credits. If it ignores that, pick it in the credits list. The black gaps
around loose cliff tiles are expected.

## Choose what you need

`features.ini` turns heights, parts, kinds of cliffs, ground transitions and shorelines on or off, for all theaters or for
one. What is off is left out completely, so there is less to scroll past. Set it, then build.

This changes the numbers of the sets after it. A map only works with the selection it was made with, and the table above is for
everything switched on.

## Build

`dist` is not in the repository; these make it. They need Python with numpy and Pillow, and the `MO_DIR` environment variable set
to your Mental Omega folder, which is only read.

    py tools/port.py        # dist/expandmo90.mix and theater INIs
    py tools/editor.py      # dist/editor
    py tools/testmap.py     # dist/maps, cliffs
    py tools/groundmap.py   # dist/maps, ground transitions
    py tools/shoremap.py    # dist/maps, shorelines
    py tools/bordermap.py   # dist/maps, thin borders
    py tools/battle.py      # dist/maps, River Crossing
    py tools/preview.py     # lobby previews, drawn by Mental Omega's map renderer (required: maps crash without)
    py tools/sheets.py      # docs/sheets

How it works:

- `lower.py` takes 15, 30 or 45 of the 60 pixels out of each wall, along the seam where the picture above and below match best.
  Steel-braced walls are squashed instead, which keeps their crosses whole. Ramps and joints are put together from the same walls.
- `heights.py`, `joins.py`, `grounds.py` and `decor.py` say which cliffs there are, join the mixed ones, and put cliffs on other
  ground. `frames.py` makes the framework twins, `bridges.py` turns bridge overlays into tiles.
- `edges.py` fills the outlines of two of Mental Omega's own transition sets with other grounds. Paved ones get a lit and a shaded
  rim.
- `shores.py` takes the outlines of Mental Omega's shorelines and gives each ground its own edge. `stones.py` finds the
  stones of the red paving.
- `fixes.py` redraws the asphalt corners.

## Credits

Art and theater files by the Mental Omega team. Personal use: ask them before redistributing.
