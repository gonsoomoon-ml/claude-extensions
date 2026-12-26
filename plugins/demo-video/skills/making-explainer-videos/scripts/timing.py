#!/usr/bin/env python3
"""Work out when every line and every word is said, from the voice files. Run it after every change of voice or script.

usage: python3 timing.py [--film folder]

reads   film.json    the scenes in order; a scene without lines (title, chapter card, end) needs "seconds"
        lines.json   [{"id": "s01-1", "scene": "s01", "text": "as written", "spoken": "as read aloud"}, ...]
        voice/<id>.wav (.mp3, .m4a)   one file a line. A line without a file gets a length from its letters, so the
                     film can be planned and drawn before anybody has recorded
        voice/words.json   word times from align.py; without it the words share the time of their line by letters
writes  timeline.json   what the scenes, the film and the checks use
        cues.txt        the same for people: every word with its second, to write F.cue('s01-1', 'word') from
"""
import argparse, json, os, re, subprocess, sys

DEFAULTS = {
    "fps": 30,
    "lead": .4,       # seconds of a scene before its first voice
    "gap": .65,       # between two lines
    "tail": .5,       # after the last voice
    "speed": 7.9,     # characters a second, spaces included, for a line that has no voice yet (measured on read Korean)
}


def voice_file(folder, line_id):
    for ending in (".wav", ".mp3", ".m4a"):
        path = os.path.join("voice", line_id + ending)
        if os.path.exists(os.path.join(folder, path)):
            return path


def seconds(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(r.stdout)


def shared_by_letters(spoken, length):
    """[word, start, end] when nobody has measured the words: each gets its share of the letters"""
    words = spoken.split()
    total, done, out = sum(map(len, words)), 0, []
    for w in words:
        out.append([w, done / total * length, (done + len(w)) / total * length])
        done += len(w)
    return out


def load(folder):
    """(settings, scenes, lines), or a message that says what to put right"""
    film = json.load(open(os.path.join(folder, "film.json"), encoding="utf-8"))
    lines = json.load(open(os.path.join(folder, "lines.json"), encoding="utf-8"))
    ids = [s["id"] for s in film["scenes"]]
    wrong = [f"scene {i} stands twice in film.json" for i in sorted(set(ids)) if ids.count(i) > 1]
    names = [l["id"] for l in lines]
    wrong += [f"{i!r} cannot be the name of a file: an id has letters, digits, - _ and dots only" for i in sorted(set(ids + names)) if not re.fullmatch(r"\w[\w.-]*", i)]
    wrong += [f"line {i} stands twice in lines.json" for i in sorted(set(names)) if names.count(i) > 1]
    wrong += [f"line {l['id']}: there is no scene {l['scene']!r} in film.json" for l in lines if l["scene"] not in ids]
    spoken = {l["scene"] for l in lines}
    wrong += [f"scene {s['id']} has no line and no \"seconds\"" for s in film["scenes"] if s["id"] not in spoken and not s.get("seconds")]
    if wrong:
        sys.exit("\n".join(wrong))
    return {**DEFAULTS, **{k: film[k] for k in DEFAULTS if k in film}}, film["scenes"], lines


def timeline(folder):
    settings, scenes, lines = load(folder)
    fps, path = settings["fps"], os.path.join(folder, "voice", "words.json")
    measured = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    on_frame = lambda t: round(t * fps) / fps
    out, film_time = {}, 0.0
    for scene in scenes:
        rows, t = [], settings["lead"]
        for l in (l for l in lines if l["scene"] == scene["id"]):
            spoken, file = l.get("spoken") or l["text"], voice_file(folder, l["id"])
            length = seconds(os.path.join(folder, file)) if file else len(spoken) / settings["speed"]
            t = on_frame(t)
            words = measured.get(l["id"]) if file else None
            if words and [w[0] for w in words] != spoken.split():
                sys.exit(f"line {l['id']}: voice/words.json was made for other words; run align.py {l['id']} again")
            if words and words[-1][2] > length + .3:
                sys.exit(f"line {l['id']}: voice/words.json was made for another take (its last word ends at {words[-1][2]:.1f} s, this voice is {length:.1f} s long); run align.py {l['id']} again")
            rows.append({"id": l["id"], "start": round(t, 3), "end": round(t + length, 3), "voice": file, "text": l["text"], "spoken": spoken,
                         "words": [[w, round(t + a, 3), round(t + b, 3)] for w, a, b in words or shared_by_letters(spoken, length)]})
            t += length + settings["gap"]
        last = t - settings["gap"] + settings["tail"] if rows else 0
        length = on_frame(max(last, scene.get("seconds", 0)))
        out[scene["id"]] = {"start": round(film_time, 3), "seconds": round(length, 3), "lines": rows}
        film_time += length
    return {"fps": fps, "total": round(film_time, 3), "order": [s["id"] for s in scenes], "scenes": out}


def clock(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--film", default=".")
    folder = ap.parse_args().film
    t = timeline(folder)
    with open(os.path.join(folder, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(t, f, ensure_ascii=False, indent=1)
    with open(os.path.join(folder, "cues.txt"), "w", encoding="utf-8") as f:
        for name in t["order"]:
            s = t["scenes"][name]
            f.write(f"{name}  {s['seconds']:.2f} s, in the film from {clock(s['start'])}\n")
            for l in s["lines"]:
                f.write(f"  {l['id']}  {l['start']:.2f}-{l['end']:.2f}  " + " ".join(f"{w}[{a:.2f}]" for w, a, _ in l["words"]) + "\n")
            f.write("\n")
    lines = [l for s in t["scenes"].values() for l in s["lines"]]
    missing = [l["id"] for l in lines if not l["voice"]]
    timed = os.path.exists(os.path.join(folder, "voice", "words.json"))
    print(f"film {clock(t['total'])}, {len(t['order'])} scenes, {len(lines)} lines; words " + ("measured (align.py)" if timed else "shared out by letters"))
    if missing:
        print(f"no voice yet, length estimated: {' '.join(missing)}")
    early = [l["id"] for l in lines if l["voice"] and l["end"] - l["words"][-1][2] > 1.5]
    if early:
        print(f"the last word ends long before the voice does, look whether voice/words.json was made for another take (align.py): {' '.join(early)}")
    bare = [n for n in t["order"] if not os.path.exists(os.path.join(folder, "scenes", n + ".js"))]
    if bare:
        print(f"nothing drawn yet: {' '.join(bare)}; every scene needs its scenes/<id>.js, one with 3D pictures too")


if __name__ == "__main__":
    main()
