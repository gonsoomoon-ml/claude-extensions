# Characters

From an image you build your own. Without one, or when time is short, take a ready-made one (end of this page).

## A figure of your own

A class made from `Figure` in a file beside `scene.py`; every gesture then works by itself. Copy `examples/people/figures.py` and change it: two people and a dog on four legs, 80 lines.

```python
from characters import *
from shapes import *

class Clerk(Figure):
    def __init__(self, name="clerk"):
        super().__init__(name, hip=.80, waist=.92, shoulder=(.13, 1.22), neck=1.34, head_at=1.48, head=(.12, .13, .15), arm=(.25, .235), stance=.08)
        tone = skin(name + ".skin", "#f3c8a6")
        head = self.make_head(tone)
        self.make_hair("#3a2620", fringe="right", sides=.14)
        self.make_face(head, white="#fbf6f1", eye="#4a2c20", eyes=(.41, -.05), eye_size=(.046, .027), brows=.24, brow_size=(1., .85), cheeks=(.60, -.38), mouth=-.55, mouth_size=.5)
        coat = cloth(name + ".coat", "#37507f")
        body = self.make_body([(.76, .16), (.94, .155), (1.12, .165), (1.22, .16), (1.29, .11), (1.34, .06)], coat, deep=.7)
        Surface(body).strip(name + ".belt", [(.17 * math.cos(a), .12 * math.sin(a), .06) for a in np.linspace(0, TAU, 40)], .03, "#8a5a3c", self.waist)
        self.make_arms(coat, tone, "#f4efe6", thick=.8, fingers=4, big=.8)
        self.make_legs(cloth(name + ".trousers", "#4b5066"), "#4a342a", thick=.75, big=.9)
        self.pose()                                     # always last
```

Heights are metres from the ground when the figure stands: `hip` where the legs begin, `waist` where it bows, `shoulder` (half the distance of the two, height), `neck` where the head turns, `head_at` the middle of the head, `head` its half width, half depth and half height, `arm` upper arm and forearm, `stance` half the distance of the feet.

**Measure them in the image.** Figure and head from below: height of the whole, of the chin, the shoulders, the belt, the hem. How many heads high is it? A grown-up in an animated film has 5 to 6, a child 3.5 to 4, a real person 7.5. The shoulder lies inside of the body, half a sleeve from its outline; else a ball stands out of the coat.

**Carriers.** What you fasten to `self.head`, `self.waist` (upper body, z counted from the waist) or `self.root` (skirt, hips) moves with it. `self.at(x, y, z)` is a place in the head in parts of its half sizes: `at(0, -1, 0)` the middle of the face, `at(-1, 0, 0)` the ear on the left of the picture.

### People

They should look like figures of an animated film, not like dolls and not like a photograph.

- **Eyes decide.** `white=` gives them lids and an iris; dark beads without it belong to animals. For grown-ups wide and low, `(.046, .027)`; for a child rounder and lower in the face. Look at the picture: a friendly half-open eye is better than a round one that stares. `gloss=.15`: they no longer mirror a bright sky as white spots, nearer to a drawing. `lash=1.5`: a stronger upper lid.
- **Mouth**: `full=.7` gives the lips a color of their own, `teeth=.4` shows the upper row while the mouth is open.
- **Hair**: take its edge from the image, `line=[(-1.05, -.3), (-.7, .3), (-.3, .62), (.3, .31), (.9, .04), (1.1, -.26)]`, places as in `at()` from ear to ear, and `parting=-.3` where it is parted; it is combed from there. Or by words: `fringe` None, `"straight"`, `"left"`, `"right"`; `ears="covered"` and `nape=-1.05` for a bob, `-2.4` for long hair; `sides=.15` short in front of the ears; `volume`. A knot or a tail is a part more: `self.make_hair(mat, egg(self.at(0, 1.02, -.3), self.at(.46, .4, .36)))`. A hood or a hat: `clay` with `grown(...)` around the head and a `cut(egg(...))` in front of the face.
- **Head**: `jaw`, `chin`, `cheeks`, `nose`, `ears` around 1; `corners=.7` for a jaw with corners, as many men have it; `nose_at`, `ears_at` how high they sit. A child: `cheeks=1.25`, `nose=.75` and a flatter head. An old person: grey hair, `hairline=.74`, narrower eyes.
- Everybody a little different: height, tone of the skin, hair, brows.

### Clothes

People recognize somebody by the clothes, so take them from the image piece by piece.

| | |
|---|---|
| Pullover, jacket, vest | `make_body(outline, mat)`, then collar, buttons, belt, tie with `Surface(body).strip(...)` and `band` |
| Collar that crosses on the chest: hanbok, kimono, bathrobe | `make_collar(body, [[(-.05, 1.38), (.01, 1.27)], [(.05, 1.38), (-.05, 1.22)]], [(.02, white), (.03, coat)], inside=tone)`: the inner edge of both sides as the image shows it, from the neck down in metres; the second one lies on top |
| Sleeves | `make_arms(sleeve, hand, cuff, shape=(...))`: how thick at the shoulder, upper arm, elbow, forearm, wrist; a wide sleeve is thickest at the elbow. `cuff=None` without one |
| Skirt, long coat, robe | `lathe(..., self.root, folds=22, fold=.007, deep=.8)` from the hem up into the body |
| Trousers | `make_legs(leg, foot, sole, thick, big)`; wide ones as a `lathe` with folds on `self.leg["R"]`, then `self.make_knee("R", trouser)`, and they bend in hops and steps too. Hairs do not bend: `make_legs(..., knees=False)` under fur |
| Pattern | lines with `tube(name, s.line(points), .002, gold, parent)`, or a `printed` material |
| Belt, ribbon, bag, badge | they hang on the same carrier as the cloth under them, or on `self.arm["R"]["hand"]`. What hangs down free, a tassel, a braid: `hangs()` in the scene |

Names that every figure uses itself, so call nothing of yours like them: `root` `waist` `neck` `head` `arm` `leg` `hind` `knee` `eye` `brow` `mouth` `jaw` `face` `tail` `throat` `outline` `rest` `size` `build`.

### On four legs

`Dog` in the example: the body hangs on `self.root`, `self.neck.location` is set to where the neck begins, `self.leg` are the front legs, `self.hind` the others. Without arms it can speak, look, nod, hop, walk and smile.

### Machines

`make_stiff_arms`, `make_stiff_legs` with balls as joints, `make_screen` for a face of light. `Robot` in `scripts/runtime/characters.py` shows them.

### Into the scene

```python
from acting import *
from shapes import *

film(image="image.png")
image_camera(horizon=.5, feet=.1, top=.5, tall=1.6)
clerk = figure(Clerk(), at=ground(.4, .1), facing=12, turn=-8, smile=.5,
               hands=dict(R=at_depth(.33, .27, -.15), L=at_depth(.47, .27, -.15)))
bag = empty("bag", at_depth(.33, .24, -.15))        # a thing of your own, built where the image has it
ball("bag.body", (0, 0, -.08), (.09, .06, .08), "#5a6aa8", bag)
clerk.holds(bag)                                    # from now on it goes along with the hands
```

`at` are the feet. `hands` are points of the world, `elbows=dict(R=(-1, .3, -.2))` directions to which they point. `facing` and `turn` are degrees, plus to the right of the picture. The figure stands like this when it does nothing, and every gesture comes back to it.

Look at each one alone first: `camera("face", who=clerk)` and `film.py look 1`, then from the image, `film.py beside --part`. The ten seconds decide whether somebody will like to look at this face.

## Ready-made ones

`examples/choices.jpg` shows them: 1 robot, 2 bear, 3 rabbit, 4 cat, 5 dog, 6 fox, and the places A to E. Show it and let the person answer "2 and D".

```python
animal("bear", name="panda", skin="#f7f4ec", inner="#2b2a30", ears="round", tail="ball", clothes="green")
robot(clothes="orange", shell="white", light="#8df1ff", arms="#f3d9c0", antenna=False)
```

| | |
|---|---|
| Colors | `skin` head, hands, legs; `light` snout; `inner` inside of the ears; `nose`; `eye`; `brow`; `mark` patches of cat, dog and fox |
| `ears` | `round` `long` `pointed` `floppy` `none` |
| `tail` | `ball` `short` `long` `bushy` `none` |
| `snout` | half width, depth, half height in metres, `(.112, .092, .086)` of the bear; a flat face has a depth of .05 |

A mascot is often the nearest ready one with other colors and parts, and what only this one has fastened to `mo.f.head` or `mo.f.waist`.

## What does not work

- A likeness of a real person: that needs their consent, and it is not what this kit can do. A figure in their usual pullover stands for them.
- Long loose hair and capes: nothing here moves like loose cloth. Keep them close to the body.
- Small text on clothes: nobody reads it on a phone. `letters()`.
