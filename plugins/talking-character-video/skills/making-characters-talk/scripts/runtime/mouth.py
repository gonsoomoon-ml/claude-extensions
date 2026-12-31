"""From a voice to a mouth: which sound is made when, how loud, and where the lips close. Needs numpy only.

A unit is one movement of the mouth: a Korean syllable, a Japanese kana, or in Latin letters a vowel with the consonants around it.
"""
import re
import unicodedata

import numpy as np

RATE = 100                      # values a second
KEYS = "AOEUM"                  # wide open, round, broad, small and round, closed
FIRST = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
VOWELS = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
LAST = " ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ"
OPEN, AE, EO, YEO, OH, UH, EU, EE = dict(A=1.), dict(E=.75, A=.3), dict(A=.55, O=.3), dict(A=.5, E=.25), dict(O=1.), dict(U=1.), dict(U=.45, E=.35), dict(E=.75)
# most Korean vowels are one shape, some glide from one to another
KOREAN = {"ㅏ": [OPEN], "ㅑ": [EE, OPEN], "ㅐ": [AE], "ㅒ": [EE, AE], "ㅔ": [AE], "ㅖ": [EE, AE], "ㅓ": [EO], "ㅕ": [YEO], "ㅗ": [OH], "ㅛ": [EE, OH], "ㅜ": [UH], "ㅠ": [EE, UH],
          "ㅡ": [EU], "ㅣ": [EE], "ㅘ": [OH, OPEN], "ㅙ": [OH, AE], "ㅚ": [OH, AE], "ㅝ": [UH, EO], "ㅞ": [UH, AE], "ㅟ": [UH, EE], "ㅢ": [EU, EE]}
LATIN = {"a": [OPEN], "e": [AE], "i": [EE], "o": [OH], "u": [UH], "y": [EE], "ee": [EE], "ea": [EE], "oo": [UH], "ou": [OH, UH], "ow": [OH, UH], "ai": [AE, EE], "ay": [AE, EE], "oi": [OH, EE]}
KANA = {"A": [OPEN], "I": [EE], "U": [EU], "E": [AE], "O": [OH]}


def hangul(c):
    return "가" <= c <= "힣"


def parts(c):
    """(first consonant, vowel, last consonant) of a Korean syllable; no last consonant is a blank"""
    n = ord(c) - 0xAC00
    return FIRST[n // 588], VOWELS[n % 588 // 28], LAST[n % 28]


def letters(word):
    """the word without the signs around it"""
    return "".join(c for c in word if unicodedata.category(c)[0] in "LN")


def units(word):
    """the movements of the mouth in a word: "반가워" -> 반 가 워, "wonderful" -> won der ful"""
    out = []
    for piece in re.findall(r"[A-Za-zÀ-ɏ']+|.", unicodedata.normalize("NFC", word)):
        if re.match(r"[A-Za-zÀ-ɏ]", piece):
            plain = unicodedata.normalize("NFD", piece)
            plain = "".join(c for c in plain if not unicodedata.combining(c)).replace("'", "")
            low = re.sub(r"(?<=[^aeiouy])e$", "", plain.lower()) if len(re.findall(r"[aeiouy]+", plain.lower())) > 1 else plain.lower()     # the last e of "wave" is silent
            groups = [m.span() for m in re.finditer(r"[aeiouy]+", low)]
            if not groups:
                out.append(plain)
                continue
            start = 0
            for (a, b), after in zip(groups, groups[1:] + [None]):
                end = b + (after[0] - b) // 2 if after else len(plain)      # the consonants between two vowels are shared
                out.append(plain[start:end])
                start = end
        elif letters(piece):
            out.append(piece)
    return out


def shape(unit):
    """(lips closed at its beginning, [mouth shapes one after the other], lips closed at its end)"""
    c = unit[0]
    if hangul(c):
        i, v, z = parts(c)
        return i in "ㅁㅂㅃㅍ", KOREAN[v], z in "ㅁㅂㅄㄻㄼㄿㅍ"
    kana = unicodedata.name(c, "")
    if kana.startswith(("HIRAGANA", "KATAKANA")):
        return kana.split()[-1][:1] in "MBP" and len(kana.split()[-1]) == 2, KANA.get(kana[-1], [EU]), False
    low = unit.lower()
    v = re.search(r"[aeiouy]+", low)
    if not v:
        return low[:1] in "mbp", [dict(A=.5, E=.2)], low[-1:] in "mbp"
    sound = v[0]
    glide = [EE] if sound[0] == "y" and len(sound) > 1 else []          # "you" begins broad and ends round
    sound = sound[1:] if glide else sound
    flow = glide + (LATIN.get(sound) or LATIN.get(sound[:2]) or LATIN[sound[0]])
    return low[:1] in "mbp", flow, len(low) > v.end() and low[-1] in "mbp"


def weight(unit, last=False):
    """how long a unit usually takes, compared with a simple Korean syllable; the end of a phrase is drawn out"""
    if hangul(unit[0]):
        return (1. if parts(unit)[2] == " " else 1.12) * (1.45 if last else 1.)
    if unit[0].isascii():
        return (.54 + .19 * min(len(unit), 6)) * (1.9 if last else 1.)         # "a" is much shorter than "Thank"
    return 1.45 if last else 1.


def track(voice):
    """(weights of KEYS, loudness), both RATE times a second, from what voice.json holds"""
    loud = np.asarray(voice["loud"], float)
    n = len(loud)
    t = np.arange(n) / RATE
    W = np.zeros((n, len(KEYS)))
    even = [(u, a, max(b, a + .06)) for u, a, b, _ in voice["units"]]
    for u, a, b in even:
        _, flow, _ = shape(u)
        m = (t >= a - .02) & (t < b + .02)
        x = np.clip((t[m] - a) / (b - a), 0, 1)
        size = (.30 + .70 * np.sin(np.pi * np.clip(x * .92 + .06, 0, 1))) * (.55 + .50 * loud[m])
        for i, s in enumerate(flow):
            here = np.ones_like(x) if len(flow) == 1 else np.clip(1.5 - np.abs(x * len(flow) - i - .5), 0, 1)
            for q, k in s.items():
                j = KEYS.index(q)
                W[m, j] = np.maximum(W[m, j], k * size * here)
    speaking = np.convolve((loud > .06).astype(float), np.ones(7) / 7, "same").clip(0, 1)
    W *= speaking[:, None]
    for u, a, b in even:
        first, _, last = shape(u)
        for closed, p, q in ((first, a - .035, a + .045), (last, b - .055, b + .02)):
            if closed:
                m = (t >= p) & (t < q)
                W[m] = 0
                W[m, KEYS.index("M")] = 1.
    k = np.exp(-.5 * (np.arange(-7, 8) / 2.1) ** 2)
    k /= k.sum()
    return np.stack([np.convolve(W[:, j], k, "same") for j in range(len(KEYS))], 1), loud
