#!/usr/bin/env python3
"""Measure when every word is said, on this computer, so that the picture can follow the voice word by word.

usage: python3 align.py [line ...] [--film folder] [--read-back] [--language Korean] [--models folder]

reads  voice/<id>.wav and lines.json      writes  voice/words.json   {"s01-1": [["word", start, end], ...]}
  --read-back   also let speech recognition write down every line and compare it with the script: finds a slip of the tongue

Only for Macs with an Apple chip: python3 -m pip install mlx-audio soundfile. The first run loads the model from Hugging Face
(aligner 1.2 GB, recognizer 2.3 GB); ask the author before. Afterwards nothing leaves the computer and no network is needed.
On other computers leave this step out: timing.py then shares the words out by their letters, which is close enough for most scenes.
Any other aligner works too, when it writes the same words.json.
"""
import argparse, json, os, re, sys

ALIGNER = "mlx-community/Qwen3-ForcedAligner-0.6B-8bit"
RECOGNIZER = "mlx-community/Qwen3-ASR-1.7B-8bit"
letters = lambda s: re.sub(r"[^0-9a-zA-Z\u3131-\u318e\uac00-\ud7a3\u00c0-\u024f]", "", s)


def words_of(items, spoken):
    """[[word, start, end]] for the words between spaces, from what the aligner timed; None when its letters do not agree"""
    times = []
    for unit in items:
        n = len(letters(unit.text))
        step = (unit.end_time - unit.start_time) / max(1, n)
        times += [(unit.start_time + step * k, unit.start_time + step * (k + 1)) for k in range(n)]
    if len(times) != len(letters(spoken)):
        return None
    out, p = [], 0
    for w in spoken.split():
        n = len(letters(w))
        start = times[p][0] if n else (out[-1][2] if out else 0)
        end = times[p + n - 1][1] if n else start
        out.append([w, round(float(start), 3), round(float(end), 3)])
        p += n
    return out


def difference(a, b):
    """share of letters that differ between two texts"""
    a, b = letters(a).lower(), letters(b).lower()
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(row[j] + 1, new[-1] + 1, row[j - 1] + (x != y)))
        row = new
    return row[-1] / max(1, len(a))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lines", nargs="*")
    ap.add_argument("--film", default=".")
    ap.add_argument("--read-back", action="store_true")
    ap.add_argument("--language", default="Korean")
    ap.add_argument("--models", help="folder that already holds the models, by the last part of their names")
    a = ap.parse_args()
    try:
        import soundfile
        from mlx_audio.stt.utils import load
    except ImportError:
        sys.exit("mlx-audio is not installed for this python3 (Macs with an Apple chip only). Leave this step out: timing.py shares the words out by letters.")
    where = lambda name: os.path.join(a.models, name.split("/")[1]) if a.models else name
    rows = json.load(open(os.path.join(a.film, "lines.json"), encoding="utf-8"))
    path = os.path.join(a.film, "voice", "words.json")
    out = json.load(open(path, encoding="utf-8")) if a.lines and os.path.exists(path) else {}
    aligner, look = load(where(ALIGNER)), []
    split = aligner.aligner_processor
    split.tokenize_korean = lambda s: [w for w in (split.clean_token(w) for w in s.split()) if w]      # units are the words between spaces
    recognizer = load(where(RECOGNIZER)) if a.read_back else None
    for l in rows:
        if a.lines and l["id"] not in a.lines:
            continue
        spoken, sound = l.get("spoken") or l["text"], os.path.join(a.film, "voice", l["id"] + ".wav")
        if not os.path.exists(sound):
            look.append(f"{l['id']}: no voice file")
            continue
        length, r = soundfile.info(sound).duration, aligner.generate(sound, text=spoken, language=a.language)
        words = words_of(r.items if hasattr(r, "items") and not callable(r.items) else list(r), spoken)
        if not words:
            look.append(f"{l['id']}: could not be timed; its words are shared out by letters")
            continue
        out[l["id"]] = words
        if words[0][1] > .5 or abs(length - words[-1][2]) > .6 or any(b[1] < x[1] for x, b in zip(words, words[1:])):
            look.append(f"{l['id']}: the times look odd (first word at {words[0][1]}, last ends at {words[-1][2]} of {length:.2f} s)")
        if recognizer:
            heard = recognizer.generate(sound, language=a.language).text.strip()
            wrong = min(difference(spoken, heard), difference(l["text"], heard))
            if wrong > .04:
                look.append(f"{l['id']}: heard as: {heard}")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"{path}: {len(out)} lines timed; {len(look)} to look at", *look, sep="\n  ")


if __name__ == "__main__":
    main()
