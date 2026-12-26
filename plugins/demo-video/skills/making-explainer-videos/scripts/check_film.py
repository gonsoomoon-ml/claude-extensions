#!/usr/bin/env python3
"""Look at every frame of the finished film and listen for silence: the faults that a still picture does not show.

usage: python3 check_film.py [--film folder] [--video out/film.mp4]

FAIL (exit 1): the picture stands still for a second or more while the voice speaks; the last picture is empty;
               picture and sound differ in length; a voice is missing or not where the timeline puts it;
               a scene lies on pictures that are only a preview, or older than their 3D scene
WARN: it stands still for 0.7 s or more; a silence of 1.5 s or more in a spoken scene; a frame that jumps
A frame stands still when no field of 40 x 40 px changes. The words that are said meanwhile are printed: move what they name.
What it cannot tell: whether the voice sounds right, whether the picture shows what the words mean. Watch the film once with sound.
Needs ffmpeg and Pillow. Takes about 5 s for a minute of film.
"""
import argparse, array, json, os, subprocess, sys

W, H, FIELD = 480, 270, 10                # the film at a quarter of its size; a field of 10 px is 40 px of the film
STILL_FAIL, STILL_WARN, SILENCE, STEP = 1.0, .7, 1.5, .02      # seconds
JUMP = 4                                  # grey levels, mean of the whole picture


def changes(path):
    """for every frame, how much the most changed field and the whole picture differ from the frame before (grey levels); and the last picture"""
    from PIL import Image, ImageChops, ImageStat
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-an", "-vf", f"scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, bufsize=W * H * 32)
    before, out = None, []
    while True:
        b = ff.stdout.read(W * H)
        if len(b) < W * H:
            return out, before
        now = Image.frombytes("L", (W, H), b)
        fields = ImageChops.difference(before, now).reduce(FIELD) if before else None
        out.append((fields.getextrema()[1], ImageStat.Stat(fields).mean[0]) if fields else (255, 0))
        before = now


def runs(flags):
    """[(first, after last)] of every run of true values"""
    out, start = [], None
    for i, on in enumerate(list(flags) + [False]):
        if on and start is None:
            start = i
        elif not on and start is not None:
            out.append((start, i))
            start = None
    return out


def loudness(path):
    """how loud each step of the sound is (0 to 32768)"""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
    a, n = array.array("h", raw[:len(raw) // 2 * 2]), int(8000 * STEP)
    return [(sum(x * x for x in a[i:i + n]) / n) ** .5 for i in range(0, len(a) - n + 1, n)]


def likeness(a, b):
    """how alike two curves of the same length are: 1 the same shape, 0 nothing in common"""
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    top = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return top / ((sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** .5 or 1)


def place(voice, film, start):
    """(likeness, seconds late) of the best place for this voice within 0.4 s of its planned start"""
    at, best = round(start / STEP), (0, 0)
    for shift in range(-20, 21):
        part = film[max(0, at + shift):at + shift + len(voice)]
        if len(part) == len(voice):
            best = max(best, (likeness(voice, part), shift * STEP))
    return best


def length(path, kind):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", kind, "-show_entries", "stream=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip().strip(",") or 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--film", default=".")
    ap.add_argument("--video")
    a = ap.parse_args()
    video = a.video or os.path.join(a.film, "out", "film.mp4")
    t = json.load(open(os.path.join(a.film, "timeline.json"), encoding="utf-8"))
    fps, rows = t["fps"], []
    words = [(s["start"] + w[1], w[0]) for s in t["scenes"].values() for l in s["lines"] for w in l["words"]]
    speech = [(s["start"] + l["start"], s["start"] + l["end"]) for s in t["scenes"].values() for l in s["lines"]]
    scene = lambda x: [n for n in t["order"] if t["scenes"][n]["start"] <= x + .001][-1]
    at = lambda x: f"{int(x // 60)}:{x % 60:04.1f} ({scene(x)}, {x - t['scenes'][scene(x)]['start']:.1f} s)"
    spoken = lambda x, y: sum(max(0, min(y, e) - max(x, s)) for s, e in speech)
    change, last = changes(video)

    for i, j in runs(field == 0 for field, _ in change):
        x, y = i / fps, j / fps
        if spoken(x, y) >= STILL_WARN:
            said = " ".join(w for s, w in words if x - .2 <= s < y)
            rows.append(("FAIL" if spoken(x, y) >= STILL_FAIL else "WARN", "still picture", f"{at(x)} for {y - x:.1f} s while the voice says: {said}"))
    whole = [w for _, w in change]
    around = lambda n: sorted(whole[n - 4:n - 1] + whole[n + 2:n + 5])
    starts = {round(s["start"] * fps) for s in t["scenes"].values()}
    for n in range(4, len(change) - 5):
        if whole[n] > JUMP and whole[n] > 5 * (around(n)[3] + .2) and not any(abs(n - s) < 3 for s in starts):
            rows.append(("WARN", "sudden jump", f"{at(n / fps)}: the whole picture changes within one frame"))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from draw import below
    rows += [("FAIL", "pictures below", what[1]) for what in (below(a.film, n, t) for n in t["order"]) if what]
    low, high = last.getextrema()
    if high - low < 24:
        rows.append(("FAIL", "last picture", "it is empty; a player stops there. Let the end card stay: F.close = 0"))
    sound = length(video, "a")
    if sound:
        if abs(sound - length(video, "v")) > .1:
            rows.append(("FAIL", "length", f"picture {length(video, 'v'):.2f} s, sound {sound:.2f} s"))
        heard = loudness(video)
        for s in t["scenes"].values():
            for l in s["lines"]:
                if l["voice"]:
                    alike, late = place(loudness(os.path.join(a.film, l["voice"])), heard, s["start"] + l["start"])
                    if alike < .8:
                        rows.append(("FAIL", "voice", f"{l['id']} is not heard at {at(s['start'] + l['start'])}"))
                    elif abs(late) > .05:
                        rows.append(("FAIL", "voice", f"{l['id']} comes {abs(late):.2f} s too {'late' if late > 0 else 'early'}"))
        cards = [(s["start"], s["start"] + s["seconds"]) for s in t["scenes"].values() if not s["lines"]]
        for i, j in runs(v < 130 for v in heard):
            x, y = i * STEP, min(j * STEP, t["total"])
            if y - x >= SILENCE and not any(x < e and y > s for s, e in cards):
                rows.append(("WARN", "silence", f"{at(x)} for {y - x:.1f} s"))
    else:
        rows.append(("WARN", "sound", "this film has none"))
    for level, name, detail in rows:
        print(f"{level}  {name:<14} {detail}")
    fails = sum(r[0] == "FAIL" for r in rows)
    print("FAIL" if fails else "PASS", f"{fails} to fix, {len(rows) - fails} to look at; {len(change)} frames, {len(change) / fps:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
