# Lessons

Each rule in [SKILL.md](SKILL.md) comes from something that went wrong, or was asked for, while a real film was made.

## 2026-12-26: one text for Claude, Gemini and GPT models

Does another model need another skill? The same six notes (meeting rooms that are booked twice) and the same request (about 30 seconds in Korean, no voice yet, nobody to ask) went to six models, each in the tool of its maker. Afterwards `draw.py --check` and `check_film.py` ran again, and every film was looked at.

| Model | Tool | Films that came out whole | Nothing to fix |
|---|---|---|---|
| Claude Opus 5.6 | Claude Code | 1 of 1 | 1 of 1 |
| Claude Haiku 5.5 | Claude Code | 3 of 4 | 3 of 4 |
| Gemini 4 Neon | Antigravity CLI 1.6.1 | 2 of 2 | 2 of 2 |
| Gemini 4 Hydrogen | Antigravity CLI 1.6.1 | 3 of 3 | 2 of 3 |
| GPT-6.3 Astra | Codex CLI 0.180 | 1 of 1 | 1 of 1 |
| GPT-6 Luna | Codex CLI 0.180 | 1 of 1 | 0 of 1 |

| What was wrong | Where | What was changed for all models |
|---|---|---|
| Hours such as 14:00 were made up to show a calendar, and nobody said so | 4 of the first 5 films, from Claude and Gemini models | The rule spoke of "invented figures"; now it names times, names and messages. `draw.py --check` names every number that the script does not hold |
| A tag covered the top of two letters and the check said nothing | 1 film | `draw.py --check` finds words that are partly under a shape |
| The picture was complete early and then nothing came for 2.4 to 3.4 s, while the voice went on | 2 of the 9 films, and one scene of the example in this skill | In the film of 2026-12-25 the longest such stretch has 1.9 s. `draw.py --check` names every one above 2 s, with its words |
| Chrome could not start inside a sandbox. One model wrote its own drawing program, the other stopped and said so | the 2 Claude runs of the first round | The skill says: tell the user which command has to run outside the sandbox. `draw.py` names the sandbox as the reason |
| Two lines of words touched for 1.6 s and the check said nothing. It had measured the line, not the letters | the last scene of GPT-6 Luna | `draw.py --check` measures the letters themselves. Tried on 18 finished films, it names this place, and no place that is in order |
| Two tags touched, and nobody had seen it: the check had said PASS, so the model had not opened one picture | a later film of GPT-6 Luna, over 3D scenes | `draw.py --check` names tags that touch. When it passes, it ends with `NEXT` and the scenes that nobody has looked at since they changed |
| A tag that was meant to be red came in the accent color: `F.tag` had been given `color`, which it does not know, and said nothing | the same film | A name that the drawing does not know is an error, and the message lists the names it knows. Tried on 35 films of the tests, it names this one only |
| White letters on a yellow tag: `F.tag` wrote white on every color | three films, of Claude Haiku 5.5, Gemini 4 Hydrogen and GPT-6 Luna | Tags and numbers take dark letters on a light color. `draw.py --check` measures all words against what they stand on |
| The script held its figures in words only, so the check knew none of them and named them all. The model then wrote the words on the picture too: 백이십 건 중 스무 건 | two later films of GPT-6 Luna | The message says where each belongs: the figure in `text` and on the picture, the words in `spoken` |

After the first four changes 4 more films were made: nothing to fix in any of them, and every made-up message is called an example. The two films of the OpenAI models came after that.

What no check finds is a thin picture. At the end of a scene the films of the two lightest models (three of Claude Haiku 5.5, one of GPT-6 Luna) use 31 to 36 percent of the screen, the seven others 52 to 58 percent. Look at the sheets, and with the lightest models ask for a drawing instead of empty boxes. Limits: one subject, twelve runs, judged by a Claude model and without a voice.

## 2026-12-26: the scripts are read by somebody else before the first release

Another agent read the scripts and tried to break them. All tests had passed until then. Every row is a test now.

| What was wrong | What was changed |
|---|---|
| Two quick clicks on the first recording opened the microphone twice: a take of 3.2 s was saved with 6.5 s | It is opened once |
| When `record.py` had ended, the page said nothing, and what had been read was lost | The page says that nothing was saved, why, and that the line has to be read again |
| A word of 0.35 s was measured as silent and made 50 dB louder. In the joined film nothing else could be heard | A short voice is measured as if it were said twenty times in a row. A file in which nothing is to be heard stops the joining |
| A line that was read again kept the word times of the older, longer take | `timing.py` stops and names the command that times the words anew |
| A picture that was missing, or a word that the line does not say so often, gave an error without a name, or the wrong moment | The message names the file, or the word and the line |

## 2026-12-25: the film of a blog post (7 min 18 s, 24 scenes, 47 lines, Korean)

A film for the post [쏟아지는 AI 에이전트, 제품을 고르기 전에 정할 네 가지](https://gonsoomoon-ml.github.io/ai-agents-four-decisions/), spoken by its author. The remarks in quotation marks are the author's.

| What happened | What was measured | The rule now |
|---|---|---|
| "The video has some pausing time frames." The pictures had been drawn first and then held until the voice was done | `check_film.py` finds 55 places in that version where the picture stands still for 0.7 s or more while somebody speaks, 63 s together. In the finished film it finds none | Something that belongs to the words moves all the time; the check fails at one second |
| Title and chapter cards without a voice felt like a fault | about 5 s each | 2 to 3 s; the film uses 2.4 s |
| "The end of screen is empty." The last scene faded out, and the player stopped on an empty page | | The last picture stays, with thanks and the author's name; the check fails on an empty last picture |
| Is background sound better or not? | | Music on the cards only, never under the voice |
| Letters trembled while a picture moved slowly | a browser moves letters in whole pixels | The picture is turned by 0.03 degrees; nobody sees the turn, and the letters move evenly |
| The author read all 47 lines on the recording page and kept a few that had been marked for a second take | | The script marks a line and says why, once. The author decides |
| Scenes were written before the recording, from times estimated by letters | after the recording only the times changed, because scenes name words and not seconds | `F.cue(line, word)` instead of a number |

The scripts of this skill are a shorter version of the ones that made the film. Fed with the same script and recordings they give the same film times (every line within 0.17 s), the same 97 subtitles and recordings of the same length (within 0.01 s).

Under the drawn layer of that film lie pictures from a 3D program, in all 24 scenes. They took most of the work and need a large program, so they have their own skill: [building-3d-scenes](../building-3d-scenes/SKILL.md), with its own lessons.
