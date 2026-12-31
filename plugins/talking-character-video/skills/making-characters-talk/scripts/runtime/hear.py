"""Makes a recording ready and works out when every syllable is said. Needs numpy only.

The times are an estimate from the pauses, the loudness and the letters. align.py measures them instead, where a speech model is installed.
"""
import json
import re
import struct
import wave

import numpy as np

import mouth

RATE = 48000
STEP = RATE // mouth.RATE           # one value every 10 ms
GOAL = -16.                         # loudness of the voice (LUFS), as phones and video sites expect it


def read(path):
    """(samples from -1 to 1, one row for each channel; samples a second) of a WAV file. Python's own module cannot open the 24 bit files of ffmpeg before 3.12, and Blender 5.0 brings 3.11"""
    b, at, form, raw = open(path, "rb").read(), 12, None, None
    while at + 8 <= len(b) and raw is None:
        name, size = struct.unpack("<4sI", b[at:at + 8])
        if name == b"fmt ":
            form = struct.unpack("<HHIIHH", b[at + 8:at + 24])
        if name == b"data":
            raw = b[at + 8:at + 8 + size]
        at += 8 + size + size % 2
    if b[:4] != b"RIFF" or not form or raw is None or form[0] not in (1, 65534) or form[5] not in (16, 24, 32):
        raise SystemExit(f"FAIL  {path} is no WAV file with 16, 24 or 32 bit: make it again with film.py voice")
    _, n, rate, _, block, bits = form
    raw, wide = raw[:len(raw) // block * block], bits // 8
    if wide == 2:
        x = np.frombuffer(raw, "<i2") / 32768
    elif wide == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
        x = ((b[:, 0] << 8 | b[:, 1] << 16 | b[:, 2] << 24) >> 8) / 8388608
    else:
        x = np.frombuffer(raw, "<i4") / 2147483648
    return x.reshape(-1, n).T.astype(float), rate


def write(path, x, rate=RATE):
    x = np.atleast_2d(x)
    with wave.open(path, "wb") as w:
        w.setnchannels(len(x))
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(x.T, -1, 1) * 32767).round().astype("<i2").tobytes())


# ---------- loudness ----------

def recursive(x, b, a):
    """a filter with two poles, done in the frequency domain: numpy has no fast loop for it"""
    n = 1 << int(np.ceil(np.log2(len(x) + RATE)))
    z = np.exp(-2j * np.pi * np.fft.rfftfreq(n))
    h = (b[0] + b[1] * z + b[2] * z * z) / (1 + a[1] * z + a[2] * z * z)
    return np.fft.irfft(np.fft.rfft(x, n) * h, n)[:len(x)]


def loudness(x):
    """LUFS of a sound at 48 kHz (ITU-R BS.1770), silence left out. x: one row for each channel"""
    p = 0.
    for c in np.atleast_2d(x):
        c = recursive(c, (1.53512485958697, -2.69169618940638, 1.19839281085285), (1, -1.69065929318241, .73248077421585))
        c = recursive(c, (1, -2, 1), (1, -1.99004745483398, .99007225036621))
        s = np.concatenate([[0], np.cumsum(c * c)])
        i = np.arange(0, max(1, len(c) - 19200 + 1), 4800)
        p = p + (s[np.minimum(i + 19200, len(c))] - s[i]) / 19200
    m = -.691 + 10 * np.log10(p + 1e-12)
    m = m[m > -70]
    if not len(m):
        return -70.
    mean = lambda q: 10 * np.log10(np.mean(10 ** (q / 10)))
    return float(mean(m[m > mean(m) - 10]))


def limit(x, most=.84):
    """turns single peaks down for some milliseconds, so that nothing is cut off"""
    x = np.atleast_2d(x)
    need = np.minimum(1, most / np.maximum(np.abs(x).max(0), 1e-9))
    n = 288                         # 6 ms
    pad = np.pad(need, n, constant_values=1)
    low = np.lib.stride_tricks.sliding_window_view(pad, 2 * n + 1).min(1)
    k = np.hanning(n + 2)[1:-1]
    soft = np.convolve(np.pad(low, n // 2, mode="edge"), k / k.sum(), "same")[n // 2:][:len(need)]
    return x * np.minimum(soft, need)


def level(x):
    """how loud every 10 ms are, in dB; a window of 30 ms"""
    n = len(x) // STEP
    s = np.concatenate([[0], np.cumsum(x * x)])
    i = np.arange(n) * STEP
    a, b = np.maximum(0, i - STEP), np.minimum(len(x), i + 2 * STEP)
    return 10 * np.log10((s[b] - s[a]) / (b - a) + 1e-10)


# ---------- from the raw recording to voice.wav ----------

def prepare(x):
    """(voice, remarks): silence cut off at both ends, brought to the usual loudness"""
    say, peak = [], np.abs(x).max()
    if peak < .003:
        raise SystemExit("FAIL  the recording is silent")
    if np.mean(np.abs(x) > .985 * peak) > .0004 and peak > .97:
        say.append("WARN  the recording is overdriven: its loudest parts are cut off. Record again with more distance to the microphone")
    db = level(x)
    noise, voice = np.percentile(db, 5), np.percentile(db, 95)
    if voice - noise < 24:
        say.append(f"WARN  much noise: the voice is only {voice - noise:.0f} dB above it. A quiet room and 15 cm to the phone give 40 dB or more")
    on = np.flatnonzero(db > max(noise + 10, voice - 34))
    a, b = max(0, on[0] - 6), min(len(db), on[-1] + 14)
    y = x[a * STEP:b * STEP].copy()
    n = RATE // 100
    y[:n] *= np.linspace(0, 1, n)
    y[-n * 4:] *= np.linspace(1, 0, n * 4)
    gain = 10 ** ((GOAL - loudness(y)) / 20)
    if gain > 12:
        say.append("WARN  the recording is very quiet; making it louder makes its noise louder too")
    return limit(y * gain)[0], say


def spread(words):
    """[(unit, its word)], and after which units the text has a sign that asks for a pause"""
    out, stops = [], set()
    for i, w in enumerate(words):
        for u in mouth.units(w):
            out.append((u, i))
        if out and re.search(r"[.,!?…。、！？:;]", w[-2:]):
            stops.add(len(out) - 1)
    return out, stops


def without_clicks(parts, units, stops):
    """leaves out a short noise before or after the speech, a breath or a click, unless the text begins or ends with a word that short"""
    first = min(stops, default=len(units)) + 1
    last = len(units) - max([s for s in stops if s < len(units) - 1], default=-1) - 1
    if len(parts) > 1 and parts[0][1] - parts[0][0] < .30 and parts[1][0] - parts[0][1] > .45 and first > 2:
        parts = parts[1:]
    if len(parts) > 1 and parts[-1][1] - parts[-1][0] < .30 and parts[-1][0] - parts[-2][1] > .45 and last > 2:
        parts = parts[:-1]
    return parts


def runs(db):
    """(start, end) of every stretch of speech, in seconds"""
    top = np.percentile(db, 95)
    on = db > max(np.percentile(db, 4) + 9, top - 33)
    parts, start = [], None
    for i, v in enumerate(np.append(on, False)):
        if v and start is None:
            start = i
        if not v and start is not None:
            parts.append([start, i])
            start = None
    joined = []
    for p in parts:                                 # a gap below 0.14 s is the closure of a k or t, no pause
        if joined and p[0] - joined[-1][1] < 14:
            joined[-1][1] = p[1]
        elif p[1] - p[0] >= 5:
            joined.append(p)
    return [(a / mouth.RATE, b / mouth.RATE) for a, b in joined]


def share(units, stops, parts):
    """which units belong to which stretch: the lengths have to fit, and a pause likes to stand at a sign or between words"""
    n, m = len(units), len(parts)
    ends = {i for i in range(n) if i == n - 1 or units[i + 1][1] != units[i][1]}
    if m > len(ends):                               # more pauses than words: join the closest stretches
        parts = list(parts)
        while len(parts) > len(ends):
            i = min(range(len(parts) - 1), key=lambda i: parts[i + 1][0] - parts[i][1])
            parts[i:i + 2] = [(parts[i][0], parts[i + 1][1])]
        m = len(parts)
    w = np.concatenate([[0], np.cumsum([mouth.weight(u) for u, _ in units])])
    pace = sum(b - a for a, b in parts) / (w[-1] + .45 * m)
    best, back = np.full((m + 1, n + 1), 1e9), np.zeros((m + 1, n + 1), int)
    best[0, 0] = 0
    for j in range(1, m + 1):
        a, b = parts[j - 1]
        for i in range(1, n + 1):
            if i - 1 not in ends or (j == m) != (i == n) and j == m:
                continue
            for k in range(i):
                if best[j - 1, k] > 1e8:
                    continue
                miss = (b - a) - pace * (w[i] - w[k] + .45)
                cost = best[j - 1, k] + (miss / .12) ** 2 / (1 + .35 * (w[i] - w[k])) + (0 if i - 1 in stops or i == n else 1.6)
                if cost < best[j, i]:
                    best[j, i], back[j, i] = cost, k
    cut, i = [], n
    for j in range(m, 0, -1):
        cut.append((back[j, i], i))
        i = back[j, i]
    return cut[::-1], parts


def times(units, stops, db):
    """[(start, end)] of every unit"""
    cut, parts = share(units, stops, without_clicks(runs(db), units, stops))
    smooth = np.convolve(db, np.hanning(7)[1:-1] / np.hanning(7).sum(), "same")
    out = []
    for (i, j), (a, b) in zip(cut, parts):
        w = np.array([mouth.weight(u, last=k == j - 1) for k, (u, _) in enumerate(units[i:j], i)])
        edge = a + (b - a) * np.concatenate([[0], np.cumsum(w)]) / w.sum()
        for k in range(1, len(edge) - 1):           # a border between two syllables lies where the voice is weakest
            reach = .32 * min(edge[k] - edge[k - 1], edge[k + 1] - edge[k])
            lo, hi = int((edge[k] - reach) * mouth.RATE), int((edge[k] + reach) * mouth.RATE) + 1
            t = np.arange(lo, hi)
            if len(t) > 1 and t[-1] < len(smooth):
                edge[k] = t[np.argmin(smooth[t] + 60 * np.abs(t / mouth.RATE - edge[k]))] / mouth.RATE
        out += list(zip(edge[:-1], edge[1:]))
    return out


def listen(x, text, language=None):
    """what voice.json holds, except the name of the sound: text, seconds, units [[letters, start, end, word]], loud"""
    words = text.split()
    units, stops = spread(words)
    if not units:
        raise SystemExit("FAIL  the text is empty")
    db = level(x)
    at = times(units, stops, db)
    top = np.percentile(db, 95)
    loud = np.clip((db - (top - 26)) / 26, 0, 1)
    say, speech = [], sum(b - a for a, b in runs(db))
    pace = len(units) / speech
    if not 2.2 < pace < 9.5:
        say.append(f"WARN  {len(units)} syllables in {speech:.1f} s of speech, {pace:.1f} a second: people speak 3 to 8. Does the text say word for word what is said?")
    return dict(text=text, seconds=round(len(x) / RATE, 3), units=[[u, round(float(a), 3), round(float(b), 3), w] for (u, w), (a, b) in zip(units, at)], loud=[round(float(v), 3) for v in loud], times="estimated"), say


def table(data):
    """the words with their times, to read"""
    out, words = [], data["text"].split()
    for i, w in enumerate(words):
        t = [u for u in data["units"] if u[3] == i]
        if t:
            out.append(f"{t[0][1]:6.2f} {t[-1][2]:6.2f}  {w}")
    return "\n".join(out)
