# Review with the user, scene by scene

For a person who watches the reel on a phone or in a terminal and cannot copy text back. They answer with a scene number,
a letter and a few words; you keep the notes and fix everything at the end.

## Make the stills

```bash
python3 scripts/check_demo.py review reel.mp4 --plan reel.voice.json --out review/ --lines lines.json [--marks marks.json] [--stills 3]
```

- One scene is a run of plan segments with one name (a card cut in two for two voices is one scene). A picture scene gets
  one still; a clip scene gets `--stills` of them (25 %, 60 % and 92 % of it), because a terminal clip changes as it runs.
- Each still has a yellow band under it: `S6-2 / 13   chB   0:41-0:59`.
- `--lines` is the written lines file (the one `subtitles` reads), keyed by voice file stem; the notes table quotes each
  scene's narration from it.
- Letter badges: look at a still, then write `marks.json` as `{"S06-2": {"A": [x, y], "B": [x, y]}}` (frame pixels, the
  centre of a badge) and run `review` again. Put a badge beside each thing the person may want to point at (a title, a
  row, a box, a caption), never on the text itself. A mark that matches no still is named on stderr.
- `review/notes.md` has one row a scene: time, narration, and empty columns for where, feedback, fix and state.

## Go through it

1. Send one scene: its still(s), then in text the scene number, its time, each badge letter with the words it marks, and
   the narration of the scene. Stop and wait.
2. The answer is `ok`, or a letter and a remark ("B: think over the term"). "Think over" asks for a proposal: write the
   fix you suggest into the notes and show it; a decision of the person's ("keep X") overrides your proposal.
3. Add what you see yourself, marked as yours, and ask before you count it as a change (below).
4. Next scene. A scene you return to keeps its earlier notes.
5. After the last scene, show the whole list grouped by kind of work (cards, new scenes, figures, terminal clips,
   narration, checks), fix everything, run the checks, send the new reel and a contact sheet of its scenes.

## What to look at yourself

The checks measure pixels; these need someone who reads:

- **A box encloses only what the narration talks about.** A row of the log that is not part of the claim stays outside
  the box, even when it is next to it.
- **A caption's numbers match the screen.** Count them on the still ("1 title in Korean" when three titles are Korean
  is wrong; say what was counted: "one more by the Korean words").
- **Every element of a figure is explained** by the narration or by the figure itself, or is taken out.
- **The log agrees with the narration.** "The same procedure" is a claim the log can refute: read the requests.
- **One word for one thing** across cards, narration, figures and captions; an internal word ("본문", "body") that the
  viewer has to guess gets the file or field name instead.
- **Empty space**: a figure or a terminal that fills half the frame is a smaller picture than it needs to be. Draw the
  figure at 16:9, or re-record the terminal with a larger font.

Then the measured checks, before the reel: the clip step writes `<clip>.flags.json` and prints one line for each
flagged caption and box (read the lines above the JSON line, not only the last line); the reel counts them in its
warnings; `check_demo.py audit` checks the sound.

## Builds and terminal rows

- A sequence diagram shown request by request: draw one picture a step (the current request dark, the earlier ones
  faint, the later ones hidden) and write one sentence a step; a `"steps"` segment of the reel pairs them and dissolves
  each picture into the next ([reel-manifest.md](reel-manifest.md)).
- A terminal log with a box on single rows: `openTerminal(page, url, { fontSize: 28, lineHeight: 1.55, padLeft: 30 })`,
  `rec.reset()` (no zoom: page pixels are frame pixels), then `rowBoxes(page, [["needle", 1], ...])` for each beat's
  `"box"` and `sideNotes(page, [{ needle, nth, text }])` for a number or a count beside a row. The box runs 1 px above
  and below its row, so the border sits in the gap between rows.
