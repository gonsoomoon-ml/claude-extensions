#!/usr/bin/env python3
"""Measure when every syllable of voice.json is said, instead of the estimate that `film.py voice` makes.

usage: python3 align.py voice.json [--models folder] [--language Korean] [--read-back]

  --read-back   also let speech recognition write down what it hears, to find a slip of the tongue or a wrong text

Optional, only for Macs with an Apple chip: python3 -m pip install mlx-audio soundfile. The first run loads the model from Hugging Face
(aligner 1.2 GB, recognizer 2.3 GB): ask before. Afterwards nothing leaves the computer. Without it the estimate is good enough for most films.
"""
import argparse
import json
import os
import re
import sys

ALIGNER, RECOGNIZER = "mlx-community/Qwen3-ForcedAligner-0.6B-8bit", "mlx-community/Qwen3-ASR-1.7B-8bit"
KOREAN = re.compile("[가-힣]")
plain = lambda s: re.sub(r"[\W_]", "", s).lower()


def tokens(data):
    """[(what the aligner gets, [numbers of the units in it])]: a Korean syllable alone, any other word whole"""
    out, words = [], data["text"].split()
    for i, (u, _, _, w) in enumerate(data["units"]):
        if KOREAN.match(u):
            out.append((u, [i]))
        elif out and not KOREAN.match(out[-1][0]) and data["units"][out[-1][1][-1]][3] == w:
            out[-1][1].append(i)
        else:
            out.append((re.sub("[가-힣]", "", plain(words[w])) or plain(u), [i]))
    return out


def put(data, found, given):
    """writes the measured times into the units; units inside of one word share its time as before"""
    U = data["units"]
    for (a, b), (_, k) in zip(found, given):
        lo, hi = U[k[0]][1], U[k[-1]][2]
        f = lambda t: a + (t - lo) / max(hi - lo, 1e-6) * (b - a)
        for i in k:
            U[i][1], U[i][2] = f(U[i][1]), f(U[i][2])
    share(U, data.get("loud") or [])
    data["times"] = "measured"


def share(U, loud):
    """the aligner counts in steps of 0.08 seconds and gives many a short syllable no length at all: such a syllable gets its part of the one before it. The last one of a word lasts as long as it is heard"""
    top, i = max(loud, default=0), 0
    while i < len(U):
        j = i + 1
        while j < len(U) and U[j][3] == U[i][3]:
            j += 1
        word, free = U[i:j], U[j][1] if j < len(U) else len(loud) / 100          # free: until the next word begins
        end = max(u[2] for u in word)
        limit = min(free, end + .30)
        while end < limit and int(end * 100) < len(loud) and loud[int(end * 100)] > .06 * top:
            end += .01
        none = [u[2] - u[1] < .035 for u in word]
        word[-1][2] = max(end, word[-1][2])
        k = 0
        while k < len(word):
            m = k + 1
            while m < len(word) and none[m]:
                m += 1
            a, step = word[k][1], (max(u[2] for u in word[k:m]) - word[k][1]) / (m - k)
            for n in range(k, m):
                word[n][1], word[n][2] = round(a + step * (n - k), 3), round(a + step * (n - k + 1), 3)
            k = m
        i = j


def believable(found):
    """whether the aligner understood the voice. With an unusual voice (a child, a robot, an effect) it gives many syllables no length at all"""
    none = sum(b - a < .035 for a, b in found)
    return none <= max(3, .15 * len(found)) and max(b - a for a, b in found) < .9


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("voice")
    ap.add_argument("--models", help="folder that already holds the models, by the last part of their names")
    ap.add_argument("--language", default="Korean")
    ap.add_argument("--read-back", action="store_true")
    a = ap.parse_args()
    try:
        from mlx_audio.stt.utils import load
    except ImportError:
        sys.exit("mlx-audio is not installed for this python3 (Macs with an Apple chip only). The estimated times stay as they are.")
    data = json.load(open(a.voice, encoding="utf-8"))
    sound = os.path.join(os.path.dirname(a.voice), data["sound"])
    where = lambda name: os.path.join(a.models, name.split("/")[1]) if a.models else name
    given, before = tokens(data), [list(u) for u in data["units"]]
    aligner = load(where(ALIGNER))
    aligner.aligner_processor.tokenize_korean = lambda s: s.split()          # a unit is what stands between two blanks
    found = [(float(x.start_time), float(x.end_time)) for x in aligner.generate(sound, text=" ".join(t for t, _ in given), language=a.language).items]
    if len(found) != len(given):
        sys.exit(f"FAIL  the aligner timed {len(found)} parts, the text has {len(given)}: the estimated times stay as they are")
    if believable(found):
        put(data, found, given)
        json.dump(data, open(a.voice, "w", encoding="utf-8"), ensure_ascii=False)
        off = [abs(x[1] - y[1]) for x, y in zip(before, data["units"])]
        print(f"{a.voice}: {len(off)} syllables measured; the estimate was off by {1000 * sum(off) / len(off):.0f} ms on average, {1000 * max(off):.0f} ms at most")
    else:
        print(f"{a.voice}: the aligner does not understand this voice, {sum(y - x < .035 for x, y in found)} of {len(found)} syllables have no length. The estimated times stay as they are.")
    if a.read_back:
        heard = load(where(RECOGNIZER)).generate(sound, language=a.language).text.strip()
        print(f"  heard: {heard}\n  text:  {data['text']}\n  {'the same words' if plain(heard) == plain(data['text']) else 'NOT the same: listen to it'}")


if __name__ == "__main__":
    main()
