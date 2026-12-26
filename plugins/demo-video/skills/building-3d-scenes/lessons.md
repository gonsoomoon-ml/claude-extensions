# Lessons

Each rule in [SKILL.md](SKILL.md) comes from something that went wrong, or was asked for, while real pictures were made.

## 2026-12-26: the 3D tools of one film become a skill

A film and a flat film need the same words, voice, times and checks; only the pictures under the drawing differ, and they need a large program. So this skill builds pictures and [making-explainer-videos](../making-explainer-videos/SKILL.md) builds films. The tools were written anew, shorter, and tried on a catalogue of all things, two film scenes, single pictures and scene files with mistakes in them.

| What was wrong | What was changed |
|---|---|
| In the first version of [examples/one-folder](examples/one-folder) the script went straight through the front of the folder. It is hard to see in a sheet of twelve small pictures; `--check` named it with its seconds | The check comes before the look. What may go through something is said with `allow` |
| The empty ground was yellowish and had faint spots, because the things threw light back on it | Film pictures use plain light and soft shadows. The empty ground now has the color of the page in every place that was measured |
| A label pointed at the middle of the box around a thing, for a laptop a place in the air before its screen | A label holds on to the real top of the thing |
| Labels to the right of three laptops ran over the edge of the picture | `draw.py --check` finds them on the preview, before the long rendering |
| Inside a sandbox that keeps programs away from the graphics chip Blender was stopped by the system, without a word | Drafts and single pictures go on with the processor; the full rendering stops and says what to do |
| A PNG of 1600 x 1000 had 6 MB, because Blender writes 16 bits a color | 8 bits; 0.7 MB for the same picture |
| Black stripes on the top of a calendar that a model had built, and on papers that lay over each other: two surfaces in exactly the same place. The tick of the tool's own sign had the same fault | The tool keeps such surfaces a hair apart, and what is built later is seen |
| White fronts were grey in the film and white in a single picture (220 against 240 of 255), and nothing was darker in a corner | The fast engine now gets the light that the ground throws back, and dark corners: 238 against 240, in the same time |
| Every model built its own calendar and robot, twenty lines each time | `calendar` with `field()`, `robot`, `phone(chat=True)` and `shelf` are ready-made |
| A light model showed three meeting rooms, a helper and three shelves as plain boxes. All checks had passed | The check names plain boxes |
| Its arrow to the right shelf ran through the board with the list | The check names a way that runs through something, or that is hidden for most of its length |
| Another light model left two standing pictures: nothing moved for 11 seconds, and no word stood on them. `--check` had said PASS | The check says that nothing moves, and which file with the words is still to be written |
| The same model asked the shell for a command `blender`, found none, and drew a flat picture with a projection of its own | The skill says that only its script can tell whether Blender is there, and that nothing else draws |
| Heads of arrows were cones. From behind they looked like mushrooms | Heads are flat, with the broad side up |
| `arrow` stopped with an error when its points had a height, although the reference allows it | A height is taken as it is |
| A card of the drawn layer lay over the thing that was talked about, or stood empty for a second before its words came | `draw.py --check` names both |
| A board with a list hung in the air. The check had said so and had named `air=True` as the way out; a light model took it, twice | The message gives the number to write and names no way around it. A large thing in the air is named even with `air=True` |
| It hung there again. The message had named a small card on the board, and the model took that for a mistake of the check | The message names the largest thing, because that one carries the others |
| Once more, and this time the check said PASS: the card stood in the board, and the board hung on the card | What holds a thing is followed down to the ground |
| The model took the height of a place for that of the middle each time, as other 3D programs do | `board()` with its rows is ready-made and stands on two legs |
| It drew the picture first and handed it over before it had read the check | `--still` names the faults with the picture |
| Told to lower what floats, the same model laid the slips of a calendar on the ground: the check had taken them for floating too | What touches another thing hangs there: slips, cards and pictures on a wall need no `air=True` any more |
| Arrows of 0.6 m were nothing but heads. Told "1.1 m or longer", the model made them 1.1 m long | The check names them, and says to lead them from thing to thing. A number in a message is taken as the goal, so it has to be a good one |
| An arrow ended behind a board, but not enough of it was hidden to be named | An arrow whose head cannot be seen is named when a third of it is hidden |
| A label lay on the very sign that it explains; another one ran into a tag in the last second of a scene | `draw.py --check` names both |
| A tag with the result covered the upper third of a phone that had a label, so the viewer was to look at it | Of a thing with a label a fifth may be covered, of the rest of the scene a third |
| `free="top"` had made all things small to leave room for a heading, and there was no heading | `draw.py --check` names a side that is kept free for nothing |
| A light model handed over two scenes and had not opened one picture: the check had said PASS, so it stopped there | A check that passes ends with `NEXT` and names the scenes that nobody has looked at since they changed; `--still` asks to open the picture |
| A robot that should work towards the right stood with its back to the viewer, in three of 27 films: the camera looks from the left, and nothing said so | The text says which side shows a face. The check names what has a front (robot, screen, calendar, board, sign) and turns it away for more than two seconds |
| In those pictures the top of a white table was gone on the white floor, a sign stood before the face of a robot, and two tags touched | The table is light grey. The checks name what comes or moves and is more than half hidden, and tags that touch |
| A rendering stopped after 15 seconds, at its first line of progress. The fault had come in with the change before, and no test took that long. Claude Opus 5.6 reported it with the film that it made for a test | The fault is gone, and a test runs that line |

The board, the arrows, the labels and the empty side are from the last round, in which six models worked with the same version of this text: a picture without words (a list at the entrance shows by color which shelf to go to) and a film of two scenes in about 20 seconds (meeting rooms that are booked twice), once each, nobody to ask. All twelve came out whole and passed the checks of that day.

| Model | Tool | Lines of code: picture, film | What one sees |
|---|---|---|---|
| Claude Opus 5.6 | Claude Code | 61, 91 | a room with walls and a door, goods of its own on the shelves; two persons who meet in one room |
| Claude Haiku 5.5 | Claude Code | 19, 42 | ready-made things in a clear order; an arrow in a color that means nothing, a sign before the robot |
| Gemini 4 Neon | Antigravity CLI 1.6.1 | 120, 107 | a room, goods of its own, the story with what is left to solve; things rather small |
| Gemini 4 Hydrogen | Antigravity CLI 1.6.1 | 32, 75 | ready-made things, nothing missing; signs before the persons |
| GPT-6.3 Astra | Codex CLI 0.180 | 221, 80 | shelves and goods built piece by piece, large things; nobody in the picture |
| GPT-6 Luna | Codex CLI 0.180 | 36, 47 | all parts are there; the board in the air, arrows without a line, no heading |

Large models build things of their own, light ones take the ready-made: whatever is ready-made has to be good. A check finds what is wrong, not what is thin. Limits: two subjects, one run each, judged by a Claude model.

| Measured on a MacBook Air (M5, no fan), Blender 5.3.1 | |
|---|---|
| a full-size film picture on the graphics chip | 0.4 s |
| the example, 12.7 s: 381 pictures, of which 244 differ from the one before | 104 s, 37 MB |
| the same scene as a preview; its check | 10 s; 1 s |
| the same preview on the processor alone | 52 s |
| a picture with `--engine cycles`, on the graphics chip; on the processor alone | 7 s; 18 s |

It ran as the plain Blender app with the Python 3.9 of the Mac, and as the package `bpy` with Python 3.13. Windows and Linux have not been tried.

That an agent looks at its own pictures is not enough. A test of 11 coding agents with 242 tasks in Blender ([VibePrevisBench](https://arxiv.org/abs/2611.15789), November 2026) found that they inspect their renders but fail to correct their errors; its authors ask for item-by-item verification against the brief. Hence one sentence for every scene, a check that measures, and a list to go through.

## 2026-12-26: the scripts are read by somebody else before the first release

Another agent read the scripts and tried to break them with small scenes of its own. All tests had passed until then. Every row is a test now.

| What was wrong | What was changed |
|---|---|
| A thing with a Korean name stopped the graphics chip of the Mac, because the name stood in the name of its paint. Drafts went on with the slow processor and blamed a sandbox | No word of the author goes into the name of a paint |
| `--still film.png` wrote the places of its things over `film.json`. The first rendering of a scene deleted photos that somebody had put into `under/<scene>/` | The script writes and deletes only what it made itself, and says so when something else is in its place |
| A car under an open gate was called a fault, and one that drove through a shut gate in a third of a second was not. The check knew the bar only as it was built, and looked four times a second | The check takes every surface as it is in the picture, and looks for things that go through each other in every picture. In 27 films of the tests it names two messages that fly through a robot and through a phone |
| A visitor who came, left and came again was never seen | `enter()` after `leave()` brings a thing back |
| A page inside a printer could not come, change its color or be framed by the camera, and the check said PASS | All three work. What cannot work, sending it to another thing, is an error that says what to do |
| Two moves in the wrong order sent a thing to the wrong place; `resize(…, 1)` did not bring back the first size | The order is checked. A size counts from the beginning |
| Another color in `film.json`, or another picture on a screen, left the old pictures under the film | Both count, like the scene file and the voice |

## 2026-12-25: the film of a blog post (24 scenes in 3D, 7 min 18 s, Korean)

The film for [쏟아지는 AI 에이전트, 제품을 고르기 전에 정할 네 가지](https://gonsoomoon-ml.github.io/ai-agents-four-decisions/). It compares agents with cars that come to a company. Two reviewing agents went through stills of the draft with the spoken lines; the rules on the right are what was changed after that.

| What happened | The rule now |
|---|---|
| A white car stood before a closed gate exactly when the voice said that every agent is allowed in. Seconds earlier the same picture had meant "blocked" | States are true: a closed gate says no, whatever a label says |
| "Why a car?" That one car stands for one agent was written in the smallest line of the picture | The comparison is said in large words when it is first seen |
| Two empty racks and a car with a suitcase: nobody could tell that this was a test with travel expenses | The drawn layer names the situation |
| Things that fell down were suddenly there in the air | `enter(..., "fall")` lets a thing grow in its first tenth of a second |
| The hose of the company was shut with a cap, but the cap sat right beside the visitor's car | "Not connected" needs a gap that can be seen |

## 2026-12-24: the pictures of that blog post (five figures and a post image)

| What happened | The rule now |
|---|---|
| The arrow for data crossed the wall of the company far from the gate. Access looked uncontrolled, the opposite of the message | Ways are true: they pass where the real thing would pass |
| The bar of the gate lay along the road and blocked nothing | One passes a gate to the side that it is `facing` |
| The pipe of the company ended at the nose of the visitor's car, as if the visitor got everything | Where a way ends is a statement too |
| A pause sign was read as a parking sign | A sign needs a word beside it, in the drawn layer |
| A person in the color of the company stood before a car in the same color | What touches in the picture has different colors, or a gap |
| Words that lay on the road were slanted and faint | Words are drawn, not built |
| "I am not sure if it is better to use more colors or not." One color had to say company, data and stop | Three colors with one meaning each; everything else is white and grey |
