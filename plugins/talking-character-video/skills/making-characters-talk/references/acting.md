# Acting

Everything a `scene.py` can say. All times are seconds of the film. `film()` comes first.

## Film and voice

```python
film(image="image.png", place=None, size=None, seconds=None, color=None, music=None, cover=None, blur=.6)
```
- `image`: the world is empty and the film has the form of the image; its short side becomes 1080. How to go on: `references/from-image.md`. Without it:
- `place`: `studio` (one color, nothing distracts), `meadow` (clear day), `snow` (morning, it snows), `party` (flags, balloons), `night` (stars, moon, lamps).
- `place="empty"`: nothing but what you build. Every place is returned: `w = film(...)`.
- `size`: `upright` 1080x1920 for phones, `square` 1080x1080, `wide` 1920x1080.
- `seconds`: None ends 2.2 seconds after the voice. `color`: the studio, the wall of the party, the ground of meadow and night. `cover`: the second of `cover.jpg`, else nearly the last. `blur`: 0 makes the background sharp.

```python
v = voice("voice.json", at=1.0)
v.word("again")        # when it begins; v.word("again", 2) the second time; a part of a word or several words work too
v.end("again")         # when it ends; v.end() the end of the voice; v.start, v.stop
```

One recording for each person who speaks: `a = voice("mina.json", at=1)`, then `b = voice("joon.json", at=a.stop + .5)`. Half a second between two people sounds natural, a full one like a pause.

## Characters

```python
figure(Person("mina"), at=(0, 0), facing=0, wears=None, hands=None, elbows=None, ...)
robot(name="robot", at=(0, 0), facing=0, wears=None, clothes="blue", shell="white", light="#8df1ff", arms=None, size=1., antenna=True)
animal("bear", at=(0, 0), facing=0, wears=None, name=None, clothes="red", trousers=None, size=1., ...)
```
- `figure`: your own, see `references/characters.md`. `hands=dict(R=point, L=point)` are places of the world. How it stands when it does nothing: `turn` `nod` `roll` (head), `twist` `tilt` `bow` `lean` in degrees, `smile` `glad` `brows` `gripR` `gripL` from 0 to 1.
- `at`: metres, x to the right of the picture, y away from the viewer. A ready-made character is 1.4 high and 0.7 wide; two stand well at x -0.5 and 0.5, a third at y 0.3 behind. `size=.7` is a child.
- `facing`: degrees, plus turns to the right of the picture. Two who talk to each other: 18 and -18.
- `wears`: `"scarf"`, `"bow_tie"`, `"wool_hat"`, `"party_hat"`, `("scarf", "yellow")` with a color, or a list of them.
- Colors: `"#e0483e"` or white cream sand brown dark black grey red coral orange yellow green mint teal sky blue navy violet pink gold.

## What they do

Each begins at `at`. Several at once are fine if they use different parts of the body. After each the character goes back to rest by itself.

| | |
|---|---|
| `says(v, quote=None, hands=True)` | speaks the voice or the quoted part; smiles when it has finished. `hands=False` keeps the hands down |
| `waves(at, seconds=1.7, hand="R")` | `R` is its right hand, on the left of the picture |
| `bows(at, seconds=1.7, deep=30)` | hands together, eyes shut; `deep=45` is very formal |
| `hops(at, times=1, high=.12)` | takes 0.6 seconds for each jump |
| `cheers(at, seconds=1.6)` `claps(...)` `dances(at, seconds=2.4)` | |
| `points(at, seconds=1.4, to="up")` | `up` to the letters, `left`, `right`, `viewer`, or another character |
| `looks(at, seconds=1.4, to="left")` | `left`, `right`, `up`, `down`, or another character |
| `nods(at, times=2)` `shakes(at, times=2)` | |
| `smiles(at, seconds=1.5)` `is_surprised(at, seconds=1.2)` | eyes shut with joy; eyes and mouth wide |
| `walks(at, seconds, start=(-1.8, .2))` | comes from `start` to its place; begin outside of the picture |
| `holds("gift", start=0, stop=None)` | `gift`, `flowers`, `card`, `heart`, in both hands; `c="red"` its color. `waves` and `points` let one hand go. A thing of your own: `holds(bag, hand="R")` in one hand, `holds(cake)` in both; build it where it is held |
| `gives(at, seconds=1.8)` | holds it out to the viewer |
| `sends_hearts(at, seconds=2.0)` | hands open until the end of `seconds`: for the last picture, let it last until the film ends |

`hand_in_hand(mina, joon)`: they hold hands whatever they do; who waves with this hand, claps or cheers lets go. Give both the same point with `hands=`: there the palms meet, the bigger hand in front.

`mina.plays(turn=[(0, 0), (1.2, -12), (3, 5)], smile=[(0, .1), (4, .6)])`: what one part of the body does all through the film, each value with its second, softly from one to the next. For everybody who does not speak: the eyes go from one to the other, the head tilts, the smile grows. Angles and `lift` are added to the gestures; `smile` `glad` `wide` `brows` `oh` are the values themselves; `R` and `L` are metres by which a hand leaves its place.

A character without arms or on four legs speaks, looks, nods, shakes, hops, walks, dances and smiles.

## Letters

`letters("text", at=None, until=None, where="top", color=None, edge=None, size=1., font=None, accent=None, bold=0., hops=None)`

- The voice says these words: leave `at` away, every letter comes when it is spoken. Otherwise give `at`. If the voice says them within 1.2 seconds of `at`, they follow the voice. `at=0`: complete from the first picture on. A list: the second of every sign, without the blanks.
- `at=0, hops="said"`: the letters of the image stand there from the beginning and hop when the voice says exactly these words. If it says them differently ("2027", but "two thousand twenty-seven"): `hops=v.word("two")`, or a list with a second for every sign.
- They stand until the next letters at the same place, or `until`.
- `where`: `top`, `middle`, `bottom`; in a wide film also `left` and `right`; or four numbers from 0 to 1, `(left, right, bottom, top)`. Lines break by themselves, `\n` breaks them where you want.
- `letters(v)` shows every sentence while it is said. Use it when the film will mostly be seen without sound.
- `accent=("word", "red")`: a part of it in another color. `edge`: the thin rim, a color or `"none"`. `font`: a font file; signs that the font of the skill does not have come from a font of the computer, and the check says so. `bold=.01`: thicker lines.
- `size=.6` for a name or a date; at the bottom it fits below the feet. The color comes from the place and is readable there.

## Camera, and what else moves

- `camera("image")` shows what the image shows; with an image the film begins there. `camera("whole")`, then `camera("face", at=v.word("you"), who=bear, move=1.3)`. `wide` shows more of the place, `half` from the hips up. A bow belongs into `whole`: closer, one sees the top of the head. `move`: how many seconds the way takes, 0 cuts; the next view begins after that. Without `who` everybody is in the picture.
- `camera((left, right, bottom, top), at=..., move=2.5)` goes closer until this part of the image fills the picture; letters and `pinned` things stay where they are. Begin and end with `image`, and leave the letters their room: whatever comes close to them, a kite or a branch, moves aside with `moves`.
- `confetti(at, seconds=3.5)`, `hearts(at, seconds=2.0, who=bear)`, `sparks(at, source, seconds=1.)` rise from a thing that is opened or lifted; `up=0` all at once around it. Snow, paper, hearts and sparks keep away from faces and letters by themselves.
- `moves(fn)`: fn(t) is called for every picture, for a lantern, a cloud, a kite. It sets places and angles of an `empty` from t alone; nothing may depend on the picture before. `way = along((0, 0), (4, 1), (11, 1), (13, 0))` is such a value that goes softly from one second to the next, also with points instead of numbers.
- `flutters(o, at, far=.10)`: wind in a flag, a curtain, a ribbon, the tail of a kite; `at` is the point where it is fastened, or two points for an edge, as of a flag at its pole.
- `hangs(things, at)`: tassels, ribbons, a braid, earrings on `f.waist` or `f.head`. They stay plumb when the body bends, and swing a little with every movement.
- `falls(things, across=(-2.5, 2.5), deep=(-2.5, 8), top=4, speed=(.3, .6), turn=False)`: snow, leaves, petals.
- `pinned(thing, x, y, high)`: stays at this place of the picture wherever the camera goes, as a frame or an ornament in a corner. One metre of it becomes `high` parts of the height of the picture.

## A gesture of your own

```python
def shrugs(t, S):
    k = there(t, 3.0, 4.2)                  # 0, then 1 from 3.0 to 4.2, then 0, with soft ends
    bear.arm(S, "R", (-.30, -.20, .30), k)  # brings the right hand there; metres from the middle of the waist: x, y, z
    bear.arm(S, "L", (.30, -.20, .30), k)
    S["roll"] += 8 * k
    S["brows"] += .8 * k
bear.does(3.0, shrugs)
```
`from acting import there, ease` first. In `S`: angles `bow` `twist` `tilt` (upper body), `nod` `turn` `roll` (head), `facing` `lean` (all of it); `lift` in metres; `squash`; from 0 to 1 `glad` (eyes shut with joy) `wide` `smile` `brows`; `gaze` where the eyes look, (x, y) from -1 to 1. `bear.legs(S, 13 * k)` bends hips and knees in the air. Add to a value, do not replace it. A hand reaches 0.40 from the shoulder at (±0.17, 0, 0.32); it never sinks into belly or head.

## Several characters

Each has the recording of its own person. The others look at the one who speaks and react afterwards: `rabbit.claps(at=v.stop + .2)`. `rabbit.listens = False`: it looks only where you say. Put a wave or a nod of the listener into the pauses. All together at the end, "Happy New Year!": every person records it alone, and the voices begin at the same time; the check mentions it, that is right here. One recording can also be shared out with `says(v, "…")`. More than four figures become small on a phone.

## When something looks wrong

| You see | Do |
|---|---|
| Letters small or in four lines | fewer words, or two `letters()` one after the other |
| A gesture begins too late | it needs 0.3 seconds to arrive: `at=v.word("thank") - .3` |
| Arms jump between two gestures | leave 0.3 seconds between them, or drop one |
| The mouth hardly moves | the recording is quiet or full of noise: see the WARN of `film.py voice` |
| The mouth moves in the wrong places | the text does not match the recording |
| The figure stands stiff for long | give the pause a `looks`, `nods` or `smiles`, not another big gesture; for who does not speak, `plays` |
| Who does not speak laughs with an open mouth for seconds | `smile` .1 to .3 at rest; a big smile belongs to a moment |
| Fur looks grey or dirty | too dark a place color; choose lighter clothes and place |
| Drawing is very slow | `check` says who draws. The processor needs minutes for each picture: use a computer with a graphics chip, or `size="square"` |
