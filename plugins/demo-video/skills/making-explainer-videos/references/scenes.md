# Writing a scene

A scene is one file, `scenes/<id>.js`, that calls `SCENE` once. The picture is 1920 × 1080; x runs to the right, y down. Everything is drawn in code, so a change is a change of text.

```js
SCENE(F => {
  F.head('스킬은 폴더 하나입니다');                                              // the message, there from the start
  const folder = F.add(F.rect(660, 330, 600, 490, 'box-yellow'));               // put a part on the picture ...
  F.enter(folder, F.cue('s02-1', '폴더') - .1, 'pop');                          // ... and say when and how it comes
  const text = F.add(F.rect(710, 430, 500, 150) + F.text(745, 520, 'SKILL.md', 42, { bold: true }));
  F.enter(text, F.cue('s02-1', '업무'), 'left');
  F.move(folder, F.cue('s02-2', '이') - .1, .9, { x: -520 });                   // later it makes room
  F.source('출처: Agent Skills 규격 (2026년 12월 25일 확인)', 1);
});
```

`cues.txt` lists every word with its second. Times are seconds from the start of the scene.

## Time

| | |
|---|---|
| `F.cue(line, word)` | when the voice begins this word; a piece of a word is enough (`'폴더'` finds `폴더를`) |
| `F.cue(line, word, 'end')`, `F.cue(line, word, 'start', 2)` | when it ends; its second time in the line |
| `F.cue(line)`, `F.cue(line, null, 'end')` | the beginning and the end of the line |
| `F.scene.seconds` | the length of the scene |

A part that comes 0.1 s before its word looks simultaneous.

## Shapes

They return SVG as text; join them with `+` and give them to `F.add(svg)`, which returns the part.

| | |
|---|---|
| `F.text(x, y, words, size, {bold, cls, anchor, max})` | y is the line under the letters; `anchor` is `start`, `middle` or `end`; `--check` reports text wider than `max` |
| `F.lines(x, y, [rows], size, {lh})` | several rows |
| `F.rect(x, y, w, h, cls, radius)`, `F.circle(x, y, r, cls)`, `F.path(d, cls)` | surfaces: `card`, `box-accent`, `box-yellow`, `white`, `grey`, `accent`, `yellow`, `red`, `ink`; lines: `line`, `line-accent`, `line-grey`, `line-red` |
| `F.arrow(x1, y1, x2, y2, 'line', 'ink')` | a line with its head |
| `F.tag(x, y, words, size, {anchor, cls})`, `F.number(x, y, n)` | words in a filled pill; a number in a circle |
| `F.image('/images/a.png', x, y, w, h)` | a picture from the film folder |
| `F.width(words, size, bold)` | how wide words will be |
| `F.head(words)`, `F.source(words, at)` | the heading; the source line at the bottom |

Sizes: heading 68, inside boxes 40 to 50, smallest 28. Colors are in `scripts/runtime/film.css`; `film.json` can change them: `"colors": {"accent": "#0b7285", "accent-fill": "#e3f4f6"}`.

## Motion

| | |
|---|---|
| `F.enter(part, at, how, seconds)` | `up`, `down`, `left`, `right`, `fade`, `pop`, `wipe` (uncovered from the left), `draw` (lines are drawn) |
| `F.leave(part, at, how)` | the same directions, or `fade` |
| `F.move(part, at, seconds, {x, y, s, o})` | to a place x, y pixels away, to scale s, to opacity o |
| `F.dim(part, at)`, `F.undim(part, at)` | step back while something else is explained |
| `F.count(part, at, seconds, from, to)`, `F.type(part, at)` | a number that runs up; letters one by one |
| `F.tween(at, seconds, p => …)`, `F.each(t => …)` | anything else; p goes from 0 to 1 |

Effects on one part add up: it can enter, move twice and leave. Every picture must follow from `t` alone: no timers, no random numbers, no CSS animation.

## Pictures below the drawing

What lies in `under/<id>/` is shown under the drawing by itself: the 3D scene that [building-3d-scenes](../../building-3d-scenes/SKILL.md) rendered from `scenes/<id>.py`. The scene file then holds the words only. The things in the picture have names, and words can hold on to them:

| | |
|---|---|
| `F.pin(name, words, at, {dx, dy, size, until})` | a label with a line to the thing; it goes along when the thing or the camera moves. `dx`, `dy`: from the thing to the middle of the label, else 100 px above it |
| `F.follow(part, name, dx, dy)` | any part goes along; draw it around 0, 0 |
| `F.point(name)` | where the thing is now: `{x, y, state}`; state 0 is seen |
| `F.cover(side, edge, at, until)` | the page color over one side (`left`, `right`, `top`, `bottom`) from the pixel `edge` on, so that words stand on calm ground |

`name` is the top of a thing; `name.middle` and `name.foot` exist too. `--check` also reports a label whose thing is hidden, outside the picture or not there, and words that are hard to read on what lies below them. It warns when a card or a label lies on a thing of the picture for longer than a moment.

## What keeps a scene alive

- One event for every thought the voice names, seldom more than 1.5 s apart: a part comes, a line is drawn to it, a number runs, a box grows, the old part steps back.
- Let one thing become the next. A page that splits into three says more than three new pages.
- A list is not a scene. Draw what the words claim: more is longer, inside is inside, blocked is a closed gate.
- Keep the lower third in use; an empty half looks unfinished.
- What is made up to show how something works (a time, a name, a message, a number) needs a line on the same picture that says so: `F.source('시간과 이름은 설명을 위한 예입니다')`.

## When something is wrong

| You see | Do |
|---|---|
| `cue: "…" is not in s01-1` | the word is searched in `spoken`, not in `text` |
| `did not call SCENE` | a syntax mistake in the file; look at the last change |
| `F.tag does not know "color"` | an option, a direction or a side that does not exist. The message lists what there is; colors are the classes in the table of shapes |
| `words on words`, `words partly under a shape` | two parts share a place: move one, or let the first leave earlier |
| `the label "…" touches "…"`, `lies on "…" itself` | lead the label to another side with `dx` and `dy` |
| `the tags "…" and "…" touch` | leave 16 px or more between them; a tag is 1.75 times as high as its letters: 74 px at size 42 |
| `NEXT … a check measures, it does not see` | no `--sheet` was drawn since the scene changed: draw it, open it and compare each moment with its line |
| `no line of the script says 14:00` | said in words: write the figure in `text`, which becomes the subtitle, and leave the words in `spoken`. Made up: say on the picture that it is an example. Taken from a source: name the source and leave it |
| `still picture … while the voice says: …` | move what these words name |
| `nothing new comes while the voice says: …` | the picture was complete too early: keep a part of it for these words, or let what they name move or change its color |
| `has no pictures in under/…`, `are older than scenes/…` | render the 3D scene (again) with `scene3d.py` of the skill building-3d-scenes |
| `points at "gate", which is hidden behind something` | let the label come later or leave earlier (`until`), or move the thing in the 3D scene |
| `points at "gate", which is not there` | the label comes before its thing or stays after it: give both the same `F.cue` |
| `hard to read on the picture below` | move the words to an empty side, put a `card` behind them, or use `F.cover` |
| `hard to read on the color behind it`, `… of the page` | `t-white` is for `accent`, `red` and `ink`; on every other surface leave `cls` out. Tags and numbers choose their letters by themselves |
| letters tremble | the scene turned the drift off with `F.drift = false` and moves text by less than a pixel a frame |
