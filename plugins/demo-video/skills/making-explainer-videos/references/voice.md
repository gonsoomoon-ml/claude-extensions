# Recording the author's voice

`python3 scripts/record.py` opens a page in the browser. It shows one line at a time, records it with the microphone, and says at once when a take is too loud, too soft, too noisy or cut short. The program listens only on this computer (127.0.0.1), and the takes go to `voice/raw/` and nowhere else.

Start it so that it keeps running while the author records, tell them the address, and wait until they say that they are done. Do not record or judge anything for them.

## What to tell the author

- A quiet room with curtains or a wardrobe is better than a large bare one. Switch off fans.
- One hand's width from the microphone, the same distance and loudness to the end. A headset or a phone microphone is better than a laptop across the desk.
- Read as if to a colleague. After "녹음 시작" wait half a beat, then read. Silence at both ends is cut later.
- A slip? Record only that line again. Earlier takes are kept in `voice/raw/takes/`.
- `Space` starts and stops, `P` plays, `→` and `←` change the line.
- Record all lines on one day. A voice sounds different the next morning.
- The browser asks once whether the page may use the microphone. On a Mac the browser also needs the permission in the system settings.

## After recording

| Step | What it does | What to look at |
|---|---|---|
| `voice.py` | lowers rumble and hiss by what it measures, cuts breath and silence at both ends, writes `voice/<id>.wav` | lines marked LOOK. "much longer than its words" is often a long pause: let the author decide |
| `align.py --read-back` | finds the second of every word; writes down what it hears and compares it with the script | a line "heard as" something else: a slip, or the recognizer misheard a name. Listen, or ask the author |
| `timing.py` | gives every scene its length and every word its second | `cues.txt` |

Without `align.py` the words share the time of their line by letters. That is close enough for most scenes; long pauses inside a line shift the words after them.

If a voice does not need a second take, do not ask for one. Say which lines are marked and why, once, and accept the answer.

## Another person's voice, or a made one

- Any program that writes one sound file a line works: name the files `voice/<id>.wav`, `.mp3` or `.m4a`.
- Check the license for publishing and whether the platform asks for a note that a voice is made by AI.
- Imitate a person's voice only when that person asks for it, and say in the film's description that it is imitated.
