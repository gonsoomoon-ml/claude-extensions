# Reel manifest (`edit_demo.py reel`)

```json
{"fade": 0.4, "segments": [
 {"file": "clips/replay-normal.mp4",   "start": 0,  "end": 16},
 {"file": "clips/replay-escalation.mp4", "start": 0, "end": 46},
 {"file": "clips/live-move_object.mp4", "start": 0,  "end": 42},
 {"file": "clips/live-move_object.mp4", "start": 76, "end": 90},
 {"file": "clips/lab-slippery.mp4",     "start": 343, "end": 372},
 {"file": "clips/replay-results.mp4",   "start": 0,  "end": 30}
]}
```

- `file`: a finished clip (already has title card and captions). Paths relative to the cwd where `edit_demo.py` runs.
- `start`/`end`: seconds inside that clip; `end` null or omitted = to the end. The same clip may appear several times (intro window, then the payoff later).
- `fade`: video and audio fade in/out per segment, seconds. 0.4 reads as a clean cut with no flash.
- Each segment is re-encoded with the same x264 settings and concatenated; the join is then re-encoded once more into one uniform stream (High 4.1, CRF 23, 3 Mbit/s cap, keyframe every 2 s, faststart). 1.2.0 stopped at the stream-copied concat, whose two-entry edit list made QuickTime freeze on a mid-video frame while the time kept running; `--copy` restores that output if you need it.
- Deliver that one file. If a viewer reports a freeze, compare their copy's byte size and md5 with yours: a download cut short plays up to the missing bytes and then sticks.

Choosing windows: open `raw/<stem>.camlog.json` and take `t` of the shots you want; clip time = camlog `t` minus the clip's trimmed lead-in (`edit_demo.py clip` prints `seconds` and starts 0.4 s before the first shot unless `--start` was given). Keep the title card (first 4 s of a clip) only for the first appearance of that clip.

Two reels usually cover a post: a **short** (3–6 min, one window per scene, ends on the results scene) and a **full** (every clip whole, with the slowest scene's dead time cut out).

Per-segment `fade_in` / `fade_out` (seconds, `0` = hard cut) override `fade` for that segment. Use them when one scene was cut into several clips at different `speed` values; only the outer edges of the scene fade:

```json
{"fade": 0.4, "segments": [
 {"file": "clips/04a-lab-start.mp4",  "fade_out": 0},
 {"file": "clips/04b-lab-agent.mp4",  "fade_in": 0, "fade_out": 0},
 {"file": "clips/04c-lab-result.mp4", "fade_in": 0}
]}
```

`04b` was clipped with `"speed": 4`, so its 17.5 s of agent turns play in 4.4 s; the viewer sees one continuous scene. Every segment must have the same resolution; the tool aborts before encoding if two files differ.

## Narrated reel: voices and picture segments

A segment may carry a voice, and a segment may be a picture instead of a clip. A manifest with a `voice` or an `image` anywhere is a narrated reel; one with neither runs exactly as described above.

```json
{"fade": 0.4, "voice_gap": 0.6, "voice_tail": 1.0, "loudness": -16, "segments": [
 {"image": "clips/card-intro.png", "seconds": 3, "voice": "voice/intro.mp3", "voice_at": 0.3},
 {"file": "clips/take.1.mp4", "start": 0, "end": 4.5, "voice": "voice/log.mp3", "voice_at": 0.3, "group": "a", "fade_out": 0},
 {"file": "clips/take.1.mp4", "start": 4.5, "end": 9.9, "group": "a", "fade_in": 0}
]}
```

| Field | Where | Meaning |
|---|---|---|
| `image`, `seconds` | segment | a picture drawn for `seconds` (above 0; longer when its voice needs it), scaled to fit the clips' frame and letterboxed; `start` and `end` are ignored. Use it for a card under narration: a card clip has its fade baked in and would hold black. |
| `voice` | segment | one audio file (any format ffmpeg reads) per segment |
| `voice_at` | segment | seconds into the segment where the voice starts; default 0, must lie inside the segment |
| `group` | segment | a voice runs on over the following segments with an equal, non-empty `group`; without it a voice's range is its own segment |
| `voice_gap` | top level | least silence between two voices; default 0.6 s |
| `voice_tail` | top level | how long the reel runs after the last voice; default 1.0 s |
| `loudness` | top level | integrated loudness of the voice track in LUFS; default -16, true peak at most -1.5 dBTP |

- The reel holds a segment's last frame until its voice has ended, mixes the voices into the reel's only sound (the clips' own audio is dropped) and places each voice by the measured length of the parts before it, not by the lengths the manifest states.
- It writes `<reel stem>.voice.json` beside the reel: each segment's measured `start`, `seconds` and `hold`, each clip segment's `"window"` (the seconds of its clip it shows), each voice's measured `start` and `end`, and `warnings` (a hold over 6 s, holds over 30 % of the reel, a voice over 14 s, a voice track that one gain brings only near the target, with the level reached, and one that has to be compressed; none of them stops the reel). `check_demo.py audit` and `sheet` read that file.
- The voice track is brought to `loudness` with one gain when that reaches it under the true-peak ceiling; else with the largest gain the ceiling allows when that lands within 1.5 LU of it; else loudnorm compresses, which changes the voices' levels against each other. The three ways are in [voice-and-highlight.md](voice-and-highlight.md).
- `fade`, `fade_in` and `fade_out` apply to a narrated reel as to any other. Pieces of one `group` are one scene: `fade_out: 0` on the earlier and `fade_in: 0` on the later, as in the example, or the picture dips to black while the voice runs on.
- The plan file holds the absolute paths of the voice files.
- `--copy` is refused for a narrated reel.
- A voice track shorter than about 3 s that has to be compressed comes out quieter than the target, with a warning.

The schedule's rules, the checks and their limits are in [voice-and-highlight.md](voice-and-highlight.md).

## Builds: a diagram step by step (1.8.0)

A sequence diagram whose requests appear one by one, each with its sentence, is one `"steps"` segment. Draw one picture a
step (the current request dark, the earlier ones faint, the later ones hidden; cloud-diagram's `build.py` draws them
from one spec, one picture a step) and synthesize one voice a step.

```json
{"steps": ["fig/flow-step1.png", "fig/flow-step2.png", "fig/flow-step3.png"],
 "voices": ["voice/flow1.mp3", "voice/flow2.mp3", "voice/flow3.mp3"],
 "seconds": 1, "voice_at": 0.3, "dissolve": 0.25}
```

| Field | Meaning |
|---|---|
| `steps` | two or more pictures, in order |
| `voices` | one voice a step (or none): each picture is held until its voice has ended, and the next voice starts after `voice_gap` |
| `seconds` | each picture's least length, before its hold (default 1) |
| `voice_at` | where the first voice starts in the first picture; the others start with their picture |
| `dissolve` | seconds each picture takes to dissolve in from the one before it (default 0.25; 0 is a hard cut) |

The build is written out as picture segments before anything is checked: no fade between its steps, its own `fade_in` and
`fade_out` on its first and last pictures, and each step a scene of its own in the plan (`check_demo.py review` gives each
its still). One sentence a step reads better than one long voice cut at the commas: each sentence ends as a sentence.
