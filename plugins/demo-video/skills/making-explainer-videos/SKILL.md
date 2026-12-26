---
name: making-explainer-videos
description: Make a narrated explainer film (1920x1080 MP4 with a subtitle file) from a script, with the author's own recorded voice and drawn pictures that move with the spoken words. Scripts open a recording page, clean the recordings, time every word, draw the scenes in Chrome, join picture, voice, music and subtitles, and find the places where the picture stands still while somebody speaks. For a film in 3D it works together with building-3d-scenes. Use when an idea, a blog post or a report should become a video, when the author wants to speak it themselves, or when a finished explainer feels static or out of step with its voice. Do not use to film a web page or a terminal (recording-demo-videos), for slides, or to cut camera footage. Korean triggers - 설명 영상 만들어줘, 블로그 글을 영상으로 만들어줘, 내 목소리로 영상 만들기, 내레이션 영상, 녹음 화면 열어줘, 영상이 멈춰 보여.
---

# Making Explainer Videos

**The voice leads and the picture follows, word by word.** Settle the words, time the voice, then let every part of a picture come at the word that names it. Pictures that are drawn first and stretched to the voice stand still while somebody speaks; viewers notice that before anything else.

A scene names words, not seconds: `F.cue('s01-2', '폴더')`. So the pictures can be drawn from estimated times before anybody has recorded, and after every new recording the film times itself again.

The pictures are flat drawings (2D). A scene about a place, a way or a thing with parts can have 3D pictures under its drawing. [building-3d-scenes](../building-3d-scenes/SKILL.md) renders them with Blender, a large program that a flat film does not need. Words, labels, times and checks stay here and work the same way.

## The film folder

```
my-film/
  film.json      the scenes in order; a scene without a voice has "seconds"; "colors" and "fonts" if wanted
  lines.json     the script, one entry a line: id, scene, text (as written), spoken (as read aloud)
  scenes/        one <scene>.js each: what is on the picture and when it comes; <scene>.py beside it if the scene is in 3D
  voice/raw/     the recordings; no script changes them
  voice/ clips/ look/ out/ under/ timeline.json cues.txt      made by the scripts
```

[examples/one-skill](examples/one-skill) is a whole film of 33 seconds without its voice. Copy it and change it.

## Pipeline

Run the commands in the film folder; `scripts/` stands for the scripts folder of this skill.

| # | Step | Command | Stop if |
|---|---|---|---|
| 1 | Words | write `lines.json` and `film.json`; one message a scene | the author has not approved every line |
| 2 | Length | `python3 scripts/timing.py` | the film is longer than the author wants: cut lines, not pauses |
| 3 | Pictures | write `scenes/<id>.js` ([references/scenes.md](references/scenes.md)), then `python3 scripts/draw.py <id> --sheet 12` and open the picture | two moments in a row show the same while the voice goes on |
| 4 | Faults | `python3 scripts/draw.py --check` | any FAIL. Read every WARN |
| 5 | Voice | `python3 scripts/record.py`; the author reads every line ([references/voice.md](references/voice.md)) | a line is missing |
| 6 | Clean | `python3 scripts/voice.py` | a line is marked LOOK and the author wants to read it again |
| 7 | Words to seconds | `python3 scripts/align.py --read-back` (Mac with an Apple chip; elsewhere skip it), then `python3 scripts/timing.py` | a line was read differently from the script |
| 8 | Film | `python3 scripts/draw.py`, then `python3 scripts/join.py` | a clip does not fit the timeline |
| 9 | Whole film | `python3 scripts/check_film.py` | any FAIL. Read every WARN |
| 10 | Watch | the author watches it once with sound, from the first to the last second | they stop anywhere: ask for the time and look at that second with `--at` |

After a change of words or voice, go on from step 7. `draw.py` draws only the clips that are out of date. Scenes do not depend on each other, so they can be written side by side.

## Rules that save a second round

- **Write for the ear.** One thought a sentence, one number a sentence. `spoken` holds numbers and foreign names the way they are said; `text`, the subtitle, and the picture keep the figures.
- **Something that belongs to the words moves all the time.** The thing that is named comes, grows, is pointed at or leaves. The slow drift of the picture only keeps it from freezing; it explains nothing.
- **A card without a voice is short**: 2 to 3 seconds. Five seconds feel like a fault.
- **Music only where nobody speaks** (`join.py --music`). Under a voice it costs attention. The license must allow the use.
- **The last picture stays.** Thanks, the author's name if they want it, and where the links are; `F.close = 0` in that scene. If it says that the links are in the description, put them there.
- **One color, one meaning**, through the whole film.
- **A claim from outside has its source on the picture**, small, at the bottom (`F.source`), with the date.
- **Companies and products come in one neutral order**, without logos.

## The author's voice

- The recordings stay on the author's computer. The recording page, the cleaning and the timing work there. Do not send them to any service, and do not put them into a repository, unless the author says so for that one case.
- Do not imitate a voice unless its owner asks for it.
- A voice from a speech program works too: save each line as `voice/<id>.wav` and skip steps 5 and 6. Read its license first. Built-in system voices are for tests on this computer, not for publishing.

## What the scripts cannot see or hear

- whether the voice sounds natural and the volume of the music feels right: say plainly that you cannot hear it
- whether a picture shows what the words mean: go through `--sheet` with the line beside it
- whether small words can be read on a phone: open one frame at a width of 400 px

## Environment

Python 3.9 or later and `ffmpeg` with libx264. Steps 3, 4 and 8 also need `playwright`, `pillow` and Chrome (`python3 -m pip install playwright pillow`; without Chrome `python3 -m playwright install chromium`), step 9 needs `pillow`, step 7 `mlx-audio` and `soundfile`. `draw.py` starts Chrome and a server that only this computer can reach. Where a sandbox refuses that, tell the user which command has to run outside it; do not write another drawing program. Korean text needs a Korean font: macOS and Windows have one; on Linux install Noto Sans CJK, or name font files in `film.json`: `"fonts": {"400": "fonts/Regular.ttf", "700": "fonts/Bold.ttf"}`.

The film that these rules come from: [lessons.md](lessons.md).
