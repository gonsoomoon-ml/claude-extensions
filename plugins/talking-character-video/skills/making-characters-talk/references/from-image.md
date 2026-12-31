# From an image to a still

The image has made the hard decisions: who stands where, which things belong to the occasion, which colors and which light. Take them over. A film that was built from a list of ideas instead looks empty beside it.

## The image

The person's own image is the best one. If there is none, write a prompt for the image tool that they use, let them make a few and choose. Fill this in with them, in their language:

> Upright picture, 9:16, for a greeting film. The occasion: [New Year in our town]. In front stand [who, and what each one wears], seen from head to feet, side by side, nobody covers another one, friendly faces to the viewer. Around them [the place where this happens, and six to ten things that belong to this occasion]. Behind them [what is far away], above [the sky at this time of the day]. The light comes [from the low sun on the right]. The upper third is calm: room for letters. In the style of [a 3D animated film with soft materials]. No text.

Good for a film: somebody who sees only the image knows what it is about. Everyone who will speak is seen from head to feet and has a mouth. There is something in front, in the middle and far away. A drawing is as good as a 3D picture. Not good: a portrait, a photo of a real person, characters of a film or a brand.

## Look, and write the list

`film.py image picture.jpg` copies it to `image.png` and makes `out/image-grid.jpg`; places are counted from 0 to 1 from the lower left. Enlarge region after region with `--part LEFT RIGHT BOTTOM TOP` and read colors with `--at x,y`.

Then write a list into a file, from the front to the back, one row for each thing: what it is, where (x, y), how big, colors, material, how it could move in the film. A rich image has 30 to 60 rows. The list is what the still is measured with: a thing that you leave out is a decision that you tell the person.

## The camera first

```python
from acting import *

w = film(image="image.png")                 # an empty world; the film takes the form of the image
image_camera(horizon=.52, feet=.09, top=.55, tall=1.72, lens=50)
```

All are parts of the height of the image, from below.

- `horizon`: where the far ground meets the sky. If something hides it: the height at which edges meet that run away from the viewer, as of walls, roofs, joints of the floor. High in the image: seen from above.
- `feet`, `top`, `tall`: of somebody who stands upright, and how many metres this one is high. So everything else gets real sizes. This one stands at y = 0; smaller y is nearer to the viewer.
- `lens`: 50 is usual; 30 for a wide view with strong perspective, 85 for a flat one, as in many drawings.

A drawing is seldom exact: take the numbers that fit the ground on which the characters stand.

Three functions turn places of the image into places of the world. Never guess a position.

| | |
|---|---|
| `ground(x, y)` | (x, y) in metres of what stands there: the feet, the foot of a wall. It also tells how far away it is |
| `at_depth(x, y, d)` | the point seen there, `d` metres behind the characters: the top of a tree whose foot `ground()` gave, a hand (d = -.2), something that hangs in front (d = -1.5) |
| `metres(wide, high, d)` | the size in metres of what fills these parts of the image, `d` metres away |

## From the big to the small

After each round `film.py beside`: `out/beside.jpg` shows both next to each other, the lines below it say where the colors differ most. A picture takes seconds, so look often.

1. **Ground, sky, light, far things.** Only colored areas; `image_sky()` takes the colors of the sky from the image itself. From a distance the two should already look related.
2. **The big forms** at their places, in their colors: walls, houses, trees, furniture. Simple ones first.
3. **The characters**: `references/characters.md`. Look at each one alone before it goes into the scene.
4. **Everything else on the list**, and what makes the big forms real: tiles, planks, joints, snow, folds, patterns.
5. **The letters of the image**, `letters("…", at=0, where=(left, right, bottom, top), color=…)`, and what lies on the picture like a frame: `pinned()`. `beside` leaves letters out; `beside --letters` compares them too.

Write one function for each kind of thing, `house(name, at, wide, high, color)`, and call it with different numbers; twelve houses are twelve calls. Put the world into a file of its own beside `scene.py`, the figures into another. A room with two people needs 300 to 600 lines; a street with a village, four figures and an ornament in every corner needed 3,000. Forty lines look like forty lines.

Forms, materials and lamps: `references/kit.md`.

## Light and air

They make the difference between toys on a table and a place.

- **Read the light off the image**: where do shadows fall, which sides are bright, which color has the light, which the shadow? `sun(direction, power, color, angle)`: the direction in which it shines. Shadows that fall towards the viewer and to the left: `(-.5, -1, -.6)`.
- **Warm light needs cool shadows, or the other way around**: a warm `sun` of 2 to 3, a bluish `sky` of .6 to .9. If everything looks flat, the sky is too strong.
- **Faces need a lamp of their own**, large and soft, in front, a little to the side and above the eyes: `lamp((-2.4, -4.5, 3), (0, 0, 1.2), 1.6, 250, "#fff1e0")`. With the sun behind them they are dark without it.
- **A small lamp from behind** draws a bright edge around hair and shoulders and lifts the figures off the background.
- **Air**: `w.haze("#f3cfa8", start=4, end=70, most=.8)`, in the color of the sky at the horizon. Far things become paler, and the depth of the image comes back.
- Around the sun, lamps and lit windows a `halo()`.

## Until it is good

Compare the whole, name the five biggest differences, correct them, begin again. Then the same for every part with `beside --part`. After some rounds you no longer see your own mistakes: give only `out/beside.jpg` to somebody else, or to another agent, and ask for the ten most visible differences, the most visible first. Two such rounds are worth more than hours of polishing alone.

It is good when

- every row of the list is there, or the person knows why not
- a stranger would say: the same scene, now in 3D. The outlines and the paper of a drawing may be gone; who is there, what they wear, the things, their places, light and colors may not
- `beside` tells about 8 or less on average, and no part above 15 without a reason. This is only a hint: a wrong face costs nothing there
- in full size nothing goes through anything, nothing floats, no face is dark, no big area is one plain color

Then show `out/beside.jpg` to the person, and ask what should change. Nothing moves before they have said yes: correcting a still takes minutes, correcting a film hours.

## The world moves too

Characters that act in front of a photograph look pasted in. Let three or four things of the list move, slowly:

```python
import math
from shapes import ball, empty, tube

lantern = empty("lantern", at_depth(.8, .9, -.4))       # where it hangs; everything fastened to it swings along
tube("string", [(0, 0, 0), (0, 0, -.3)], .004, "#5b4034", lantern)
ball("paper", (0, 0, -.42), (.10, .10, .13), "#e8584f", lantern)

@moves
def wind(t):
    lantern.rotation_euler = (0, .07 * math.sin(1.4 * t), 0)

falls([ball(f"flake{i}", (0, 0, 0), .012, "#ffffff", seg=8, rings=6) for i in range(60)], across=(-3, 3), deep=(-2, 6), top=4)
```

What flies or hangs: `flutters()` `hangs()` `along()` in `references/acting.md`. Give each thing its own beat; what swings together looks like one machine.

`camera("image")` is the view of the image; `whole`, `half` and `face` look from the same direction. Build only what these views show.

## From the still to the film

- **It begins and ends as the image.** Things that move are back near their places at the end. In between something happens that the image only promises: the bag is lifted, the child hops, all bow.
- **Going nearer changes what stands where.** Branches, birds, kites and frames that lie in front suddenly cover a face. Let them leave the picture while the camera is near, and come back: a value of `along()` for their place, or for their size when they are `pinned`.
- **In the near view everybody is seen whole, or not at all.** Half an animal at the edge looks like a mistake.
- **Look at the moments between two gestures**, at a hop at its highest point, at the deepest point of a bow: what is worn on the belly must come forward with it, hands must still hold each other.
- **Some faults only the running film shows.** A head that goes up and down with every syllable looks right in every picture. `film.py check` warns when a head trembles; the rest is seen by the person who watches the draft, so wait for them before the final film.
- **Ready music with a bell, a jingle, a drum?** Then the hop and the sparks belong on these sounds; write down their seconds first.
