---
name: making-characters-talk
description: Turns one image into a 3D animated film of about 8 to 30 seconds in which its characters talk with people's own recordings. What the image shows, place, light, people and animals, is built with Blender, and each character speaks with the recording of its own person. The mouth follows every syllable, characters wave, bow or hold hands, and letters appear as they are said. Use when somebody has an image and voice files and wants the figures in it to speak, for a New Year or birthday greeting, an invitation, a thank-you, a congratulation or a farewell, or when a company mascot should say something. Also without an image, with a ready-made robot or soft-toy animal. Not for explaining a topic, not for recording software, not for copying the face or voice of a real person. Korean triggers - 이미지로 3D 영상, 말하는 캐릭터 영상, 캐릭터 영상, 새해 인사 영상, 감사 영상, 초대 영상, 축하 영상, 생일 영상, 내 목소리로 인사 영상, 마스코트가 말하게 해줘.
---

# Making Characters Talk

## Overview

The film starts from **one image** and **one recording for each person who speaks**. What the image shows is built in 3D, one thing after the other; then its characters come alive and speak.

The image makes the decisions: who stands where, which things belong to the occasion, colors, light. You write Python files beside it: the figures, the world, and a `scene.py` that says what happens at which word. The scripts do the exact work: camera, times of every syllable, mouths, comparing, drawing.

The film works when somebody who sees it on a phone without sound still knows who tells whom what.

## What you need from the person

| | They bring | When they have none |
|---|---|---|
| Image | one image that they may use: from their image tool, a drawing, a poster | write the prompt for their image tool, let them choose: `references/from-image.md` |
| Voices | for each character that speaks one recording, a phone is good enough, and its text word for word | a guide to record, sentences for each occasion, example voices: `references/voice.md` |
| Cast | which character speaks with which recording, who speaks first | propose one |

Ask only what the film cannot do without. The voices may come after the still.

**No image, little time:** a ready-made robot or animal in a ready-made place needs 20 lines, `examples/invitation/scene.py`, and is a simpler film. Say so; begin at step 4.

## Steps

`python3 scripts/film.py` runs everything; `--help` lists its commands, `--blender` says which Blender it found or how to get one. Each film has its own folder (`--film FOLDER`, else the current one).

1. **Image.** `film.py image picture.jpg`. Look at all of it, then enlarged part by part. Write the list of everything in it from front to back: place, size, colors, material, how it could move.
2. **Still.** Build the image in 3D: camera, ground, sky and light, big forms, characters, all the rest, letters. `film.py beside` after each round. `references/from-image.md` leads through it, `references/kit.md` has forms, materials and light, `references/characters.md` people, clothes and animals.
3. **Show the still** beside the image, `out/beside.jpg`, and correct what the person names. Nothing moves before they say yes. Most of the work and of the quality lies here.
4. **Voices.** `film.py voice mina.m4a --name mina --text "word for word"` for each person writes `mina.wav` and `mina.json` and prints when every word is said. Write numbers as they are spoken. Act on each WARN: a bad recording cannot be repaired later.
5. **Motion.** Say in `scene.py` who speaks and does what at which word: `references/acting.md`. All times come from the voices, `v.word("…")`, so the scene still fits after a new recording. `film.py check` until no FAIL is left; `film.py sheet` puts twelve moments on one picture.
6. **Draft.** `film.py draft`: a small film with sound in minutes, and how long the final one takes. The person judges voices, gestures, taste. Change what they name.
7. **Final.** `film.py final` in the background. It goes on where it was cut off and draws only what changed. `--fast` needs a third of the time, with flatter light and coarser fur; say so. Keep an accepted film: `--name film-2` makes the next one. Look at `cover.jpg` in full size.
8. **Hand over** `film.mp4` and `cover.jpg` with full paths. Say what was checked and what you cannot judge: sound and tone of the voices. Upload nothing unasked.

## The scene file

```python
from acting import *
from shapes import *
from stage import lamp, sky, sun
from figures import Dog, Person                    # your own files beside scene.py

w = film(image="image.png", music="box")           # an empty world with the form of the image
image_camera(horizon=.52, feet=.10, top=.55, tall=1.7)
w.wide_ground("#b98a5c")
w.backdrop([(0, "#f7c99a"), (1, "#8d8fc4")], low=0, high=60)
sky("#d9d3ea", .7); sun((-.5, -1, -.6), 2.2, "#ffc08a"); lamp((-2.4, -4.5, 3), (0, 0, 1.2), 1.6, 250, "#fff1e0")

mina = figure(Person("mina"), at=ground(.33, .10), facing=10, hands=dict(R=at_depth(.26, .28, -.1)))
joon = figure(Person("joon", 1.76), at=ground(.66, .10), facing=-10)

a = voice("mina.json", at=1.2)                     # one recording for each person
b = voice("joon.json", at=a.stop + .5)
mina.says(a)
joon.says(b)
mina.waves(at=a.start)
joon.bows(at=b.word("thank"))
letters("See you on Friday", at=a.word("Friday"), where="top")
```

| | |
|---|---|
| Who | `figure(...)` your own; `robot(...)`, `animal("bear")` ready-made |
| Speaks | `says(v)`; the others look at the one who speaks |
| Moves | `waves` `bows` `hops` `cheers` `claps` `points` `looks` `nods` `shakes` `smiles` `is_surprised` `dances` `walks` `holds` `gives` `sends_hearts` |
| Around | `letters` `camera` `moves` `falls` `flutters` `hangs` `pinned` `hand_in_hand` `confetti` `hearts` `sparks` |

`examples/people/` is a whole one: two people, two recordings, a dog, a room above a town.

## What makes it good

- **The still decides.** As rich as the image, every thing in its place, light that makes forms. A figure before a plain wall is no film.
- **One gesture for one phrase, on the word it belongs to.** Speaking already moves head, hands and eyebrows. The bow belongs to the thanks, the jump to the good news.
- **Something happens, and the world breathes.** One small thing that fits the message; three or four things of the image that move slowly.
- **Who does not speak listens**: a look, a nod, a quiet smile. Nobody stands stiff, no moment is frozen.
- **Letters are the words to remember, not subtitles.** The occasion, the wish, the name; where and in the colors in which the image has them.
- **The camera moves for a reason.** The view of the image first and last, closer for the most personal sentence.
- **The first picture is complete**: messengers show it as the preview. The last one stands two seconds.

## Look at every sheet with these questions

1. Is a face hidden, dark, cut off, or turned away while it speaks?
2. Can the letters be read, and long enough?
3. Does a hand go through a body, does a held thing float, do two figures touch?
4. Is there a moment in which nobody would know what it is about?
5. What would a stranger call a mistake?

After several rounds you no longer see your own mistakes: let somebody, or another agent, see only the pictures and tell what they show.

## Voices and pictures of others

- Use a recording only if its owner agreed to this film, and as it is. This skill does not clone voices.
- Recordings and images are private: keep them out of repositories, uploads and services unless their owner asked for exactly that.
- The image must be theirs to use. No characters of films, games or brands without the rights, no likeness of a real person.
- Where the film is shown, say that it was made with AI. The file says so in its comment.

## Common mistakes

- **Animating before the still is accepted.** Every later correction costs hours.
- **Guessing positions.** `ground()`, `at_depth()` and `metres()` read them from the image.
- **Stopping when it is recognizable.** Work until every row of the list is there.
- **The text is not what is said.** One missing word shifts every mouth movement after it.
- **Everything at once** at the end. One after the other.
