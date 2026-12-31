# The kit

`from shapes import *` brings forms and materials, `from stage import lamp, sky, sun` the light. Everything is in metres: x to the right, y away from the viewer, z up. Angles are radians here.

Every thing has a name of its own (`f"tile{i}"` in a loop). `mat` is a material or simply a color. `parent` is what carries the thing along, an `empty` or a part of a character; `at` is then counted from there.

## Forms

| | |
|---|---|
| `ball(name, at, r, mat, parent)` | a ball; r with three half sizes: an egg, a disc, a cushion |
| `rounded_box(name, at, size, r, mat, parent, bulge=0., turn=(0, 0, 0))` | boards, beams, houses, books. `r`: how round the edges are; an edge that is not round looks like a computer |
| `lathe(name, [(height, radius), ...], mat, parent, at=None, deep=1., folds=0, fold=.01)` | round things: vases, trunks, lamps; with folds: skirts, curtains, tents |
| `tube(name, points, r, mat, parent, closed=False)` | lines: branches (r is a list, thick to thin), handles, cords, seams, frames |
| `band(name, points, widths, thick, mat, parent, across=(1, 0, 0))` | ribbons, tails of a bow, leaves |
| `sheet(name, f, mat, parent, at=None, n=(24, 24), thick=0.)` | bent areas: f(u, v) gives a point for u, v from 0 to 1. Roofs, walls that turn, sails, flags, paths |
| `ruled(name, A, B, mat, parent, thick=.005, bulge=.002)` | cloth between two edges, each a list of points: a lapel, a cape, an awning, a sail |
| `flat(name, outline, depth, mat, parent, at)` `puffy(...)` | cut out along (x, z) points, sharp or as a cushion; `star_line()`, `heart_line()` |
| `written(name, "text", high, mat, parent, at)` | letters on a sign, a door, a cup; `font=` a font file |
| `clay(name, parts, mat, parent, soft=.02, fine=None)` | one soft form pressed together from parts, see below |
| `empty(name, at, parent)` | nothing to see: a hinge, or what holds a group together |
| `copy_of(o, at=(x, y, z), turn=None, scale=None)` | another one with everything that it carries. It costs nothing: a hundred trees, windows, blossoms |

Parts of `clay`: `egg(at, r, turn)`, `limb(a, b, ra, rb)` a stick, `rope(points, r)` a line, `slab(at, size, r)` a box. `soft`: how far they flow into each other. `cut(part)` takes away what it touches. `grown(moulded(parts), .01)` is a cover over other parts, a hood over a head. `*lumps(part, size)` lays round lumps all over a part: a tree, a cloud, a heap of snow. Wool with curls: small ones close together, `clay(name, lumps(part, .05, sink=.38, gap=1.15), mat, soft=.01, fine=.006)`.

Something soft that has a way of its own to move: `k = bends(o, blown=D)`, D: how far each point of its mesh goes; then `k["blown"].value = .5` in a function of `moves()`. For flags and ribbons `flutters()` does it, for trouser legs `make_knee()`.

Laying things on a form: `s = Surface(o)`, then `s.front(x, z, .01)` is the point that a viewer sees there, `s.near(point, .01)` the nearest one, `s.line(points, .002)` a line of them for a seam, and `s.strip(name, points, width, mat, parent)` a strip of cloth that follows the form: a collar, a belt, a stripe.

| On top | |
|---|---|
| `layer(o, mat, thick=.02, up=.45, ragged=.5)` | what lies on everything that looks up: snow, moss, icing, dust |
| `hairs(o, fur("name", color), n=8000, length=.02, keep=None)` | fur, grass; curls of wool with `curl=.008, r=(.003, .0016)` |
| `halo(name, at, r, color, strength=.7, glow=1.)` | a glow that fades: sun, lamps, windows; steam with little strength |

## Materials

| | |
|---|---|
| `plain(name, color, rough=.55, shine=.4, glow=0., metal=0., coat=0.)` | plastic, lacquer (`coat=1`), metal (`metal=1`), lamp (`glow=2`), paper (`rough=.9`) |
| `cloth(name, color, vary=.05, scale=70., bump=.12, sheen=.35)` `knit(name, color)` | woven, felt; knitted, for `lathe`, `tube` and `band` |
| `skin(name, color)` `fur(name, color)` | lets a little light in; only for `hairs` |
| `wood(name, color, along="X")` | with grain along one axis of the thing |
| `paved(name, colors, size=.3, gap=.05, between="#8d8478", rows=None, flat_=True)` | stones side by side: streets, walls of field stones; `rows=(.24, .08)` bricks or boards. `flat_=False` for a wall that stands. Several colors take turns |
| `ground_cover(name, color, scale=2.2, bump=.35)` | grass, sand, earth, snow (`soft=.25`) |
| `printed(name, picture, wide=None, glow=0.)` | a picture file, or an array (rows from the top, columns, 3) of numbers from 0 to 1, on a `sheet`: patterns, signs, posters, screens. `wide=.3`: on the front of any form, so many metres wide |
| `pane(name)` | window glass; `mirror=0` where a lamp shines back from it |
| `painted(name, stops, low, high, axis="Z")` | shines in its own colors from low to high: evening skies, far hills |
| `shining(name, picture)` | for a `sheet`: an array (rows from the top, columns, 3) of linear light that comes out in exactly these colors |

A lit color comes out a little darker than you write it, a very bright one also paler: that is the curve of the camera. Compare with `beside`, then change the number. Lines thinner than one and a half pixels break up into dots: make them thicker, or leave them away.

## Around

`w = film(...)` returns the place.

| | |
|---|---|
| `w.wide_ground(mat, far=60.)` | the ground to the horizon |
| `image_sky(low=None, without=[(0, .3, .5, .75)])` | the sky of the image itself, from `acting`: its colors, big clouds, the glow around the sun, without what stands in front of it. `without`: parts that something big covers, a tree, a roof. Sun, birds and kites are things of their own |
| `w.backdrop([(0, color), (.4, color), (1, color)], low, high)` | the sky, 130 m away. What it shows between two heights of the image: `low=at_depth(.5, .45, 130).z, high=at_depth(.5, 1, 130).z` |
| `w.far_hills([(distance, height, low_color, high_color), ...])` | rows of hills, the far ones paler |
| `w.haze(color, start=3., end=60., most=.7)` | air |
| `sky(color, power)` | light from all sides, .5 to 1 |
| `sun(direction, power, color, angle=3.)` | parallel light, 1.5 to 4; a larger angle has softer shadows |
| `lamp(at, to, size, power, color, only=None, but=None, shadow=True)` | a round soft light; 4 metres away and 1.6 wide: 150 to 350. `only=("wall", "roof")`: lights only what is called so, `but=` everything else, as the light for the faces that should not whiten the wall beside them |

## Four ways that save work

**Thousands of small forms as one thing.** Tiles, stones, bricks, leaves, windows of a far town, each in a color of its own. This is what makes a wall out of an area, and it costs as little as one form:

```python
from heap import Heap, colored

h = Heap()
for row in range(8):
    x = -1.6
    while x < 1.6:
        wide = h.g.uniform(.18, .34)                     # h.g: numbers by chance, the same ones every time
        h.box((x + wide / 2, 0, .11 + .22 * row), (wide - .02, .16, .20), h.vary("#b9a892", .16), e=.03)
        x += wide
h.make("wall", colored("wall", bump=.3), at=(0, 3, 0))
```

Also `h.ball(at, r, c)`, `h.tube(points, r, c)`, `h.beam(a, b, wide, high, c)`, `h.sweep(line, outline, c)` for ridges and boards, `h.grid(rows, c)` for bent areas.

**Two things from one function.** What lies on a bent area is made with the same function as the area:

```python
def roof(name, at, wide, deep, color, rows):
    e = empty(name, at)
    f = lambda u, v: (wide * (u - .5), deep * v, .55 * deep * v + .18 * (1 - v) ** 3)        # hangs through a little
    area = sheet(name + ".area", f, color, e, n=(30, 20), thick=.05)
    for i in range(rows):
        u = (i + .5) / rows
        tube(f"{name}.row{i}", [f(u, v) for v in np.linspace(0, 1, 10)], .035, color, e)
    return area

layer(roof("roof", (0, 4, 2.2), 3.4, 1.3, "#56606f", 16), "#f4f7fd", thick=.07, up=.6)
```

**A pattern from numbers**, for cloth, tiles, paper, screens:

```python
g = np.zeros((60, 60, 3)) + (.18, .29, .50)              # "#2e4a80", each part divided by 255
for y in range(60):
    for x in range(60):
        if abs(math.hypot(x - 30, y - 30) - 18) < 2:
            g[y, x] = (.85, .70, .38)
sheet("curtain", lambda u, v: (2 * u, .05 * math.sin(30 * u), 2 * v), printed("rings", g, repeat=(8, 8)), n=(120, 4))
```

**One made well, then copies**: a blossom of five petals on an `empty`, then `copy_of(blossom, at=p, turn=(0, 0, a), scale=k)` along the branch. Turn and size differ a little each time, else it looks like wallpaper.
