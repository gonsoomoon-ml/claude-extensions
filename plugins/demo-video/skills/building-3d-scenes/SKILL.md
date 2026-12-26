---
name: building-3d-scenes
description: Build a simple 3D scene from a short Python file and render it with Blender, as moving pictures under the drawn words of an explainer film or as one still picture for a blog post, a slide or a social post. Brings ready-made things (people, robots, buildings, cars, gates, signs, tables, shelves, laptops, phones, calendars, papers, pipes), motions that start at spoken words, a camera that frames things by their names, and a check that finds what floats, sinks, jumps, runs through something else or hides behind it. Use when a film, a blog figure or a post image should be in 3D, when an idea is a place, a way or a thing with parts, or when a rendered scene looks wrong. Do not use for charts, numbers, words and flat diagrams, for real people or real products, or for parts to print or build (CAD). Korean triggers - 3D로 만들어줘, 3D 장면, 입체 그림, 3D 그림 만들어줘, 블렌더로 그려줘, 영상에 3D 넣어줘.
---

# Building 3D Scenes

**A scene is a claim that can be walked through.** Somebody comes to a gate, a drop runs through a pipe, three laptops read one folder. Say in one sentence what happens in the picture; if there is no place, no way and no thing with parts in that sentence, a flat drawing says it better.

This skill makes the pictures only. Voice, times, words on the picture, joining and checking of a film belong to [making-explainer-videos](../making-explainer-videos/SKILL.md); its drawn layer lies over the 3D pictures.

| Wanted | Scene file | Result |
|---|---|---|
| a scene of a film | `scenes/s02.py`, beside its words in `scenes/s02.js` | `under/s02/`, one picture a frame, found by the drawn layer on its own |
| one picture | any `gate.py` | `gate.png`, and `gate.json` with the place of every thing for labels |

**Only `scripts/scene3d.py` draws.** It finds Blender by itself, also where there is no command `blender`: whether Blender is there, only `python3 scripts/scene3d.py --blender` can tell. Do not draw the picture with another program or a projection of your own. If Blender is missing, say so and ask.

## A scene file

```python
from stage import *

plate("yard", (1.5, -4), (12, 5))                          # a piece of ground, from its left front to its right back corner
building("company", (7, 2.4))                              # name, then the place on the ground: x to the right, y away from the viewer
gate("gate", (0, 0), facing="right")
car("visitor", (-5, 0), facing="right")

enter("visitor", cue("s02-1", "방문자") - .2, "left")        # what happens, and at which word
swing("gate", cue("s02-1", "허가"))
move("visitor", cue("s02-1", "들어옵니다"), (4, 0), 2)

camera(0, view(["visitor", "gate"], free="right"))         # what the picture shows; the right side stays empty for words
camera(cue("s02-1", "들어옵니다"), view("all"))
```

There are no frames and no loops: say what is there, what happens and when. Everything that exists is in [references/objects.md](references/objects.md) (things, colors, own shapes) and [references/motion.md](references/motion.md) (time, motion, camera, points for labels, troubles). Read both before the first scene. Examples: [examples/one-folder](examples/one-folder), a film scene with its words, and [examples/gate.py](examples/gate.py), a single picture ([this one](examples/gate.jpg)).

## Pipeline

Run the commands in the film folder, or beside the file of a single picture. `scripts/` stands for the scripts folder of this skill.

| # | Step | Command | Stop if |
|---|---|---|---|
| 1 | Choose | for every scene one sentence: what stands there, what happens, at which word | the sentence has no place, way or thing with parts: leave that scene flat |
| 2 | Blender | `python3 scripts/scene3d.py --blender` | it is not found: show the user the lines that it prints and ask before installing |
| 3 | Build | write `scenes/<id>.py`; for a film run its `timing.py` first, so that `cue()` knows the words | |
| 4 | Faults | `python3 scripts/scene3d.py <id> --check` | any FAIL. Read every WARN |
| 5 | Look | `python3 scripts/scene3d.py <id> --sheet 12`, open the picture and go through the list below | anything on the list |
| 6 | Words | `python3 scripts/scene3d.py <id> --preview`, then write `scenes/<id>.js` and run the `--sheet` and `--check` of the drawn layer. A film scene is not done without it, not even as a draft | a label is hidden, or points at nothing |
| 7 | Render | `python3 scripts/scene3d.py`: every 3D scene that is out of date, in full size | |
| 8 | Film | go on with the drawn layer: its `draw.py`, `join.py` and `check_film.py` | |

A single picture needs steps 1 to 5, then `python3 scripts/scene3d.py gate.py --still gate.png --size 1600x1000`. It also names the faults, as `--check` does. `--clear` leaves the background transparent, `--quick` renders a draft.

A full-size picture takes about half a second on a laptop with a graphics chip, a scene of ten seconds about two minutes. If the command is cut off, run it again: it goes on where it stopped. After a new recording or a changed scene file render again; the drawn layer refuses old pictures.

## Look at every picture

The check finds what can be measured. These need eyes, so look at the sheet, name what you see, compare it with the sentence of step 1, and change the file until they agree:

- [ ] What the voice names is the first thing that the eye finds: large enough, not behind anything, not at the edge.
- [ ] Every thing is recognised without its label. A box called "server" is a box; a server has slots, a shelf has boards.
- [ ] States are true: a closed gate says no, whatever a label says. So are ways: an arrow through a wall says that the wall is open; let it pass through the gate.
- [ ] Two moments in a row differ while the voice goes on.
- [ ] The side that `free=` keeps empty is empty, no other side is, and the heading has its place at the top.

## Rules that save a second round

- **Few things.** Up to about seven that matter; each comes when it is named. Trees and people without a task are left out.
- **One color, one meaning**, the same as in the drawn layer. Color marks the things that matter; the rest is white and grey. A light grey thing on the light ground gets lost.
- **One comparison through all pictures**, said in large words when it is first seen: one car is one assistant. What it stands for in the first picture, it stands for in the last.
- **Words are drawn, not built.** Labels, names and numbers belong to the drawn layer (`F.pin`), where they stay sharp and can be checked. `letters()` is for a name on a roof.
- **What matters stands in front, what is tall stands behind.** A sign in front of the gate hides the gate.
- **The camera moves once or twice a scene**, at a word, for a reason: nearer to the thing that is explained, back to see the whole.
- **Keep the side from which the camera looks** in all scenes of one place, so that viewers know where they are.
- **Real makers, logos and people stay out.** Things are plain models.

## Environment

Python 3.9 or later and Blender 5 (free, https://www.blender.org/download/). Nothing has to be set up: `scene3d.py` finds the installed program and runs it without a window. Without a screen, a Python with the package `bpy` does the same; `--blender` prints the two lines that install it. Film pictures need a graphics chip. Where there is none, or a sandbox keeps programs away from it, drafts are made on the processor without asking; the full rendering stops and says so. Then run it outside of the sandbox, or add `--engine cycles` and expect 20 seconds a picture. A scene file is a program that runs on this computer: read it before running one that somebody else wrote.

Where the rules come from, and on which computer and with which AI models this was tried: [lessons.md](lessons.md).
