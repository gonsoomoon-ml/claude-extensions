# Time, motion, camera, points

Every call takes the second at which it begins. Calls add up: a thing can enter, move twice, leave and enter again. Between two calls it stays as it is. Write what happens to one thing in the order of time.

## Time

| | |
|---|---|
| `cue("s01-2", "폴더")` | when the voice begins this word; a piece of the word is enough. The same as `F.cue` in the drawn layer |
| `cue(line, word, "end")`, `cue(line, word, "start", 2)`, `cue(line)` | when it ends; its second time in the line; the beginning of the line |
| `seconds()` | the length of the scene |

A thing that comes 0.1 to 0.2 s before its word looks simultaneous. A single picture has no words: leave the times out, or give plain seconds and render with `--at`.

## Motion

| | |
|---|---|
| `enter(name, at, how, seconds)` | `"pop"` (grows from its foot), `"fall"`, `"rise"` (out of the ground), `"left"`, `"right"`, `"front"`, `"back"` (comes in from this side). Before that second it is not there |
| `leave(name, at, how, seconds)` | `"pop"`, `"sink"`, or a side |
| `move(name, at, (x, y), seconds)`, `move(name, at, on="desk", seconds=.8, arc=1.2)` | to a place, or onto another thing, where the calls above have brought that one; `arc` lets it fly there in a bow, 1.2 m high. A car drives in a curve and ends with its front in its direction; sent straight back, it goes in reverse, so `turn()` it first |
| `travel(name, at, "pipe", seconds, start=0, end=1)` | along a pipe, an arrow or a road |
| `turn(name, at, facing, seconds)` | |
| `swing(name, at, 1)` | opens a gate or the lid of a laptop; 0 shuts it |
| `draw(name, at, seconds)` | a pipe or an arrow runs from its first point to its last |
| `recolor(name, at, color)`, `resize(name, at, scale)` | `scale` counts from the size at the beginning: 2, and later 1 to go back |
| `hop(name, at)`, `shake(name, at)` | a small jump: look here; from side to side: not allowed |
| `tween(at, seconds, fn)`, `each(fn)` | anything else: `fn(p)` with p from 0 to 1, or `fn(t)`; inside, set a thing with `pose(name, place=, turn=, scale=, lift=)` |

What a thing does is meant for the word that is spoken: comes, goes to, is stopped, opens. `hop` and `shake` are for a word that names something already there.

What was built inside `with thing("printer", ...)` goes along with the printer. It can come, leave, turn and change its color on its own, and its places count from the foot of the printer. To go to another thing it has to be built outside, for example with `on="printer"`.

## Camera

`camera(at, view(...), seconds=1.4)`: from this second on the picture changes to this view. The first call is the picture with which the scene begins.

| `view(` | |
|---|---|
| `"all"`, `"gate"`, `["gate", "visitor"]` | what has to be on the picture; it is fitted in by itself. A view of a thing that moves goes along with it; `"all"` shows the places where things were built |
| `side=-24` | from where: 0 straight from the front, -24 a little from the left, 24 from the right |
| `height=30` | 12 low, 30 usual, 60 almost a map |
| `free="right"` | this side stays empty for words: `left`, `right`, `top`, `bottom` |
| `room=1.0` | 1.5 leaves half as much space again around |

The upper fifth of the picture stays free for the heading. `view((x, y, z), width=12)` looks at a point instead, 12 m across, and leaves nothing free unless `free=` says so.

## Points for labels

Every thing has three points without asking: `"gate"` (its top), `"gate.middle"`, `"gate.foot"` (in front of it, on the ground). `mark("door", (0, -1.1, .9), of="company")` adds one, counted from the foot of the thing.

In the drawn layer of a film (`scenes/<id>.js`, [all its functions](../../making-explainer-videos/references/scenes.md)):

```js
F.pin('gate', '정문', F.cue('s02-1', '정문'));                       // a label over the gate, with a line to it; it goes along with the camera
F.pin('visitor', '방문자', 2, { dx: 240, dy: -40, until: 6 });      // to the right of the thing, until second 6
F.follow(part, 'gate.foot', 0, 60);                               // any drawn part, 60 px under the foot of the gate
F.cover('right', 1000);                                           // the page color over the right side, when a road runs under the words
```

For a single picture, `<name>.json` holds the same points in pixels; put the words on in the page or image that shows the picture.

## Troubles

| You see | Do |
|---|---|
| `"a" and "b" go through each other` | move one, or let one leave first. Somebody who sits in a car, a paper that goes into a folder: `allow("car", "driver")`. Of two papers on the same place the one built later lies on top |
| `"way" runs through "wall"` | lead it past or through an opening, or let it end there; `allow("way", "wall")` when it is meant |
| `"a" floats ... m above what is under it, and hangs on nothing`, `"a" stays ... m up in the air` | lower it: the third number of a place is the height of the foot, not of the middle. Or put it against what should hold it: a slip on a calendar, a card on a board and a picture on a wall hang there and are in order. For a table `on="table"` does it. `air=True` is only for what really flies, a cloud or a slip that is passed on: it leaves the thing in the air |
| `"a" is hidden behind "b"`, `more than half of "a"` (of what comes or moves, half is enough) | give the hidden thing the smaller y, move one to the side, look from higher (`height=45`), or turn `side` |
| `"bot" turns its back to the viewer` | `facing=` or `turn()` to the side that the line names. It may look away for two seconds, not for the whole scene |
| `"way" is 0.6 m long, and its head takes 0.6 m of that` | an arrow of less than a metre is a triangle: let it run from thing to thing, about two metres, or make it thinner (`r=.05`) |
| `"a" is cut off by the ... edge`, `"a" went out of the picture` | name it in the view, or build it further away from what the view shows; let it `leave()` when it is meant to go |
| `"a" is never there` | its `enter()` lies behind the end of the scene |
| `"a" jumps` | two calls want different places at the same second, or `travel()` begins far from where the thing stands |
| things look small | the view names something far away; name only what matters, or build things nearer to each other |
| `there is no thing called ...` | the call stands before the thing is built, or the name differs |
| `... stands below ...: write what happens to one thing in the order of time` | a second move begins where the first one ended, so the earlier one has to stand first |
| `nobody recognises a plain box: ...`, or you do not recognise a thing | take a ready-made one, or build it from parts and make the typical part large: the boards of a shelf, the slots of a server |
| `nothing moves in this scene` | let things come (`enter`) and do what the voice says (`move`, `swing`, `turn`, `draw`), each at its word with `cue()` |
| `NEXT ... write scenes/<id>.js` | these are pictures without a word. Labels, numbers and the heading are drawn over them; a scene without that file is not in the film |
| `"a" of the picture below lies under what is drawn over it`, `the label "..." lies on "a" itself` | move the label with `dx` and `dy`; put a card on the side that `free=` keeps empty |
| `the top of the picture is kept free for words` | `free="top"` makes the things small to leave room for a heading or a number: write one, or leave `free` out |
| `NEXT ... a check measures, it does not see` | draw the sheet, open it and say for each moment what a viewer sees. A white thing on a white floor, or a sign that means nothing, passes every check |
| the pictures under a scene are older | the voice, the scene file, a color of the film or a picture on a screen changed: run `scene3d.py` again |
| `... holds pictures that this script did not make` | `under/<id>/` is where it puts its own; move yours to `images/` |
