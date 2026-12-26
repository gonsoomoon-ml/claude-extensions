# Things, colors, shapes

## Places

- `(x, y)` is where the middle of a thing's foot stands: x to the right, y away from the viewer, in metres. A person is 1.75 high, a car 4 long, a building 4.2 wide. What stands in front of another thing has the smaller y.
- With two numbers a thing stands on the ground, or on the plate or road that lies there; so build plates and roads first. `(x, y, z)` puts its foot at that height. `on="desk"` puts it on top of another thing.
- `facing` is the side to which its front looks: `"front"` (to the viewer), `"left"`, `"right"`, `"back"`, or degrees: 90 is right, -90 left. The camera looks a little from the left unless `side=` says otherwise, so a robot shows its face with `"left"` and its back with `"right"`.
- Every thing has its own name. It is moved, shown, turned and labelled by that name.

The ready-made things and the shapes take `at`, `facing=`, `on=`, `scale=` (1.5 = half as large again), `air=True` (it may fly) and `color=`.

## Ready-made

| | |
|---|---|
| `person(name, at, color)` | a round figure; `sits=True` puts it on a chair |
| `robot(name, at, color)` | a small helper, 1.5 high: an AI agent, an automatic answer, a program that does something on its own |
| `building(name, at, floors=3, width=4.2, depth=2.2, color, trim)` | `trim` is the color of roof and door |
| `car(name, at, color)` | drives to the side that it is `facing` |
| `gate(name, at, width=2.6, color)` | a barrier. `at` is the middle of the passage; `facing="right"`: one passes from left to right. Opens with `swing()` |
| `sign(name, at, kind)` | `"no entry"`, `"ok"` (a tick) or `"pause"` |
| `flag(name, at, color)`, `tree(name, at)` | |
| `table(name, at, width=2.4, depth=1.2, h=.8, color="line")`, `chair(name, at, color)` | one looks down on a table, so its top is not white: on a white floor it would be gone |
| `shelf(name, at, color, width=1.6, goods=True)` | 1.9 high, open to the front: a store, a library, an archive. Its boards are at .09, .69 and 1.29; `goods=False` leaves them empty for things of your own |
| `laptop(name, at, picture=None)` | 1 wide. `picture="images/app.png"` (16:10, from the film folder) shows on its screen. The lid moves with `swing()` |
| `phone(name, at, picture=None, chat=False)` | 2 high, stands; picture 9:19; `chat=True` shows a conversation: a messenger |
| `calendar(name, at, color)` | 2 wide, stands, with 5 x 3 fields. `field("calendar", 3, 2)` is the place of a slip in its third column and second row, for `at` and for `move()`: `box("slip", field("calendar", 3, 2), (.28, .04, .24), "yellow")` |
| `board(name, at, rows=("accent", "yellow", "mid"), picked=None, color)` | a list on two legs, 1.5 wide: a notice at an entrance, a menu, a checklist. `rows` are the colors of its marks: exactly those of the things that they stand for, `rows=("#2878c8", "red")`. `picked=2` frames the second row |
| `paper(name, at, color, lying=False)`, `stack(name, at, sheets=6)`, `folder(name, at, color)` | a page 1.3 high, papers on a pile, an open folder |
| `database(name, at, color)`, `drop(name, at, color, h=1.2)` | three discs; a drop for data, fuel, water |

Laptops, papers and folders are small beside a car or a building: give them `scale=1.5` to `2.5` when they carry the meaning.

## Ground and ways

| | |
|---|---|
| `plate(name, (x, y), (x, y), color="white", h=.08)` | a piece of ground from its left front to its right back corner: a yard, a room, a stage. On another plate it is a step higher |
| `road(name, [(x, y), ...], width=2.2)` | a road along points; its first or last point may lie far outside the picture |
| `pipe(name, [(x, y), ...], r=.09, color)`, `arrow(name, [...], color)` | a line on the ground, or in the air with `(x, y, z)`; it bends at the points in between. `draw()` lets it run |

A room is a plate with a wall at its back, open to the viewer: `plate("room", (-2.4, -2), (2.4, 2), "grey")`, `box("wall", (0, 1.9), (4.6, .1, 1.8), "white")`, then a table and chairs.

## Own shapes

| | |
|---|---|
| `box(name, at, size=(width, depth, height), color, round=.05)` | |
| `cylinder(name, at, r, h, color, top=None)` | `top=0` makes a cone |
| `ball(name, at, r, color)`, `ring(name, at, r, thick, color, standing=False)` | |
| `cutout(name, at, outline, depth, color, lying=False)` | any flat form: `outline=[(x, z), ...]` as seen from the front, or `(x, y)` from above when lying |
| `letters(name, words, at, size, color, lying=False)` | words as an object, for a name on a roof or a floor |

Several shapes become one thing with `thing`; places inside count from its foot, and `color=` names the color that `recolor()` changes:

```python
with thing("printer", (3, 0), color="accent"):
    box("body", (0, 0), (1.2, .9, .7), "accent", round=.08)
    box("tray", (0, -.5, .2), (.9, .3, .05), "grey")
    paper("page", (0, .3, .7), scale=.5)
```

Look at a new thing alone first: `python3 scripts/scene3d.py printer.py --still printer.png --quick`. Build it from few large parts with round edges; one typical part makes it recognisable (the tray of a printer, the slot of a letter box).

## Colors

`white`, `grey`, `line` (light grey), `mid`, `ink` (black), `accent`, `accent-fill`, `yellow`, `yellow-fill`, `red`, or any `"#0b7285"`. They are the colors of the drawn layer, and `film.json` changes them for both: `"colors": {"accent": "#0b7285", "bg": "#ffffff"}`. The ground always gets the color of the page, `bg`, so the picture has no edge. For a single picture put such a `film.json` beside it: `{"colors": {"accent": "#0b7285"}}`.
