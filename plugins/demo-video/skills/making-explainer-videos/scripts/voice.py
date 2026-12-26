#!/usr/bin/env python3
"""Make recorded lines ready for the film: rumble and hiss lowered, the breath before and the silence around the words cut off.

usage: python3 voice.py [line ...] [--film folder]        voice/raw/<id>.wav  ->  voice/<id>.wav

The recordings in voice/raw/ are never changed. Without names every recording is done again.
Says for each line how long it is and what to listen to: too loud, too soft, a noisy room, much slower than its letters.
Everything happens on this computer. Needs ffmpeg.
"""
import argparse, array, json, math, os, subprocess, sys, tempfile, wave

RATE = 48000
BEFORE, AFTER = .14, .12          # seconds kept before the first and after the last sound
SPEED = 7.9                       # characters a second, as in timing.py


def ffmpeg(*args):
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffmpeg stopped: " + r.stderr.strip()[-400:])


def samples(path):
    with wave.open(path) as w:
        return array.array("h", w.readframes(w.getnframes()))


def levels(a, seconds):
    """loudness of each short stretch, as a share of full scale"""
    n = int(RATE * seconds)
    return [math.sqrt(sum(x * x for x in a[i:i + n]) / n) / 32768 + 1e-6 for i in range(0, len(a) - n + 1, n)]


def share(values, part):
    return sorted(values)[min(len(values) - 1, int(len(values) * part))]


def db(v):
    return 20 * math.log10(max(v, 1e-6))


def clean(source, target):
    """(seconds, loudness of the speech, of the room, highest peak), all measured before cleaning"""
    with tempfile.TemporaryDirectory() as tmp:
        plain, better = os.path.join(tmp, "plain.wav"), os.path.join(tmp, "better.wav")
        ffmpeg("-i", source, "-ac", "1", "-ar", str(RATE), "-c:a", "pcm_s16le", plain)
        a = samples(plain)
        e = levels(a, .02)
        if not e:
            sys.exit(f"{source}: shorter than a word")
        room, speech, peak = db(share(e, .05)), db(share(e, .8)), max(map(abs, a)) / 32768
        chain = ["highpass=f=70:p=2"]
        if room > -62:                                         # a steady hiss is lowered by what was measured, never more than 14 dB
            chain.append(f"afftdn=nr={min(14, max(6, room + 66)):.0f}:nf={max(-75, min(-25, room)):.0f}")
        ffmpeg("-i", plain, "-af", ",".join(chain), "-ar", str(RATE), "-c:a", "pcm_s16le", better)
        b = samples(better)
        e = levels(b, .01)
        loud = share(e, .85)
        floor = max(loud * 10 ** (-30 / 20), share(e, .08) * 3.2)
        # sound: at least 40 of 50 ms above the floor, so that a click does not count
        sound = [i for i in range(len(e)) if sum(x > floor for x in e[max(0, i - 2):i + 3]) >= 4]
        # the first word: 90 of 120 ms near the level of speech; the breath before it is much softer
        near = loud * 10 ** (-19 / 20)
        word = next((i for i in range(len(e)) if e[i] > near and sum(x > near for x in e[i:i + 12]) >= 9), sound[0] if sound else 0)
        first = max(0, int(word * .01 * RATE - BEFORE * RATE))
        last = min(len(b), int(((sound[-1] if sound else len(e)) + 1) * .01 * RATE + AFTER * RATE))
        b = b[first:last]
        soft = int(.012 * RATE)                                # no click at either end
        for i in range(min(soft, len(b))):
            b[i] = int(b[i] * i / soft)
            b[-1 - i] = int(b[-1 - i] * i / soft)
        with wave.open(target, "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
            w.writeframes(b.tobytes())
    return len(b) / RATE, speech, room, peak


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lines", nargs="*")
    ap.add_argument("--film", default=".")
    a = ap.parse_args()
    rows = json.load(open(os.path.join(a.film, "lines.json"), encoding="utf-8"))
    unknown = set(a.lines) - {l["id"] for l in rows}
    if unknown:
        sys.exit(f"no such line: {' '.join(sorted(unknown))}")
    missing, look = [], []
    for l in rows:
        if a.lines and l["id"] not in a.lines:
            continue
        source = os.path.join(a.film, "voice", "raw", l["id"] + ".wav")
        if not os.path.exists(source):
            missing.append(l["id"])
            continue
        seconds, speech, room, peak = clean(source, os.path.join(a.film, "voice", l["id"] + ".wav"))
        said = [w for on, w in ((peak > .985, "too loud, the sound is cut at its peaks"), (speech < -42, "soft: go nearer to the microphone"),
                                (speech - room < 18, "a noisy room"), (seconds > 1.6 * len(l.get("spoken") or l["text"]) / SPEED, "much longer than its words: listen for a pause or a slip")) if on]
        print(f"{l['id']}  {seconds:.2f} s, speech {speech:.0f} dB, room {room:.0f} dB" + ("  LOOK  " + "; ".join(said) if said else ""))
        look += [l["id"]] if said else []
    print("not recorded:", " ".join(missing) or "none", "| to listen to:", " ".join(look) or "none")


if __name__ == "__main__":
    main()
