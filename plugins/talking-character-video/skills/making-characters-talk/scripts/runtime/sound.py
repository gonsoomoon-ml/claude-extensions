"""The sound of the film: the voices at their places, and quiet music under them. Needs numpy only."""
import numpy as np

import hear

RATE = hear.RATE


def bell(f, seconds=2.6):
    """one note of a music box: a small steel tooth and its overtones"""
    t = np.arange(int(seconds * RATE)) / RATE
    y = np.zeros(len(t))
    for ratio, much, fall in ((1, 1, 1.5), (2.0, .22, .8), (3.01, .10, .5), (5.43, .055, .22), (8.9, .02, .10)):
        if f * ratio < 14000:
            y += much * np.sin(2 * np.pi * f * ratio * t) * np.exp(-4.6 * t / fall)
    return y * np.minimum(1, t / .002) * np.minimum(1, (seconds - t) / .2)


def pad(notes, seconds):
    """a soft held chord"""
    t = np.arange(int((seconds + 1.2) * RATE)) / RATE
    y = np.zeros((2, len(t)))
    for m in notes:
        f = 440 * 2 ** ((m - 69) / 12)
        for c, w in ((-3, .3), (0, 1), (4, .3)):
            for side in (0, 1):
                q = f * 2 ** ((c + (side - .5) * .6) / 1200)
                y[side] += w * sum(np.sin(2 * np.pi * q * h * t + h + side) / h ** 2.4 for h in range(1, 5))
    return y * np.sin(np.pi / 2 * np.minimum(1, t / .9)) * np.sin(np.pi / 2 * np.clip((seconds + 1.2 - t) / 1.6, 0, 1))


def hall(x, wet=.30):
    """the sound of a room: noise that dies away"""
    n = int(1.7 * RATE)
    t = np.arange(n) / RATE
    g = np.random.default_rng(7)
    ir = g.standard_normal((2, n)) * 10 ** (-3 * t / 1.5) * np.minimum(1, t / .012)
    f = np.fft.rfftfreq(n, 1 / RATE)
    ir = np.fft.irfft(np.fft.rfft(ir) * (1 / (1 + (f / 3600) ** 2)) * (f > 180), n)
    ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
    k = 1 << int(np.ceil(np.log2(x.shape[1] + n)))
    return x + wet * np.fft.irfft(np.fft.rfft(x, k) * np.fft.rfft(ir, k), k)[:, :x.shape[1]]


def music_box(seconds):
    """a small tune in F major, four chords round and round; it ends on the first chord"""
    beat, n = .40, int(seconds * RATE)
    out, soft = np.zeros((2, n + 4 * RATE)), np.zeros((2, n + 4 * RATE))
    chords = ((53, 57, 60, 64), (50, 57, 60, 65), (46, 53, 58, 62), (48, 55, 58, 64))
    tune = ((81, None, 84, None, 79, None, 77, None), (77, None, 81, None, 74, None, 72, None), (74, None, 77, None, 82, None, 81, None), (79, None, 76, None, 72, None, 76, None))
    bars = max(1, int((seconds - 1.6) // (8 * beat)))
    beat = (seconds - 1.6) / (8 * bars) if bars else beat                  # the last note falls 1.6 s before the end
    beat = min(max(beat, .32), .50)
    g = np.random.default_rng(3)

    def play(m, at, much, pan):
        i, y = int(at * RATE), bell(440 * 2 ** ((m - 69) / 12)) * much
        y = y[:out.shape[1] - i]
        out[0, i:i + len(y)] += y * (1 - pan) ** .5
        out[1, i:i + len(y)] += y * pan ** .5
    t, i = 0., 0
    while t < seconds - 1.7:
        c = chords[i % 4] if t + 8 * beat < seconds - .8 else chords[0]
        p = pad([c[0] - 0, c[1], c[2]], 8 * beat)
        k = int(t * RATE)
        p = p[:, :soft.shape[1] - k]
        soft[:, k:k + p.shape[1]] += p
        for j in range(8):
            at = t + j * beat
            if at > seconds - 1.7:
                break
            play(c[(0, 2, 1, 3, 2, 1, 3, 2)[j]] + 12, at + g.uniform(0, .008), .34, .42)
            if tune[i % 4][j]:
                play(tune[i % 4][j], at + g.uniform(0, .008), .62, .58)
        t, i = t + 8 * beat, i + 1
    for m in (65, 69, 72, 77, 81):
        play(m, max(0, seconds - 1.6) + .05 * (m - 65) / 4, .5, .5)
    x = hall(out + .055 * soft)[:, :n]
    k = int(min(1.4, seconds / 3) * RATE)
    x[:, -k:] *= np.cos(np.pi / 2 * np.linspace(0, 1, k)) ** 1.5
    return x


def mix(seconds, voices, music=None, under=-33., alone=-25.):
    """voices: [(second, samples)]. music: samples in two rows. It lies `under` LUFS while somebody speaks and comes up to `alone` where nobody does"""
    n = int(round(seconds * RATE))
    v = np.zeros((2, n))
    talk = np.zeros(n)
    for at, x in voices:
        i = int(round(at * RATE))
        x = x[:max(0, n - i)]
        v[:, i:i + len(x)] += x
        a, b = max(0, i - int(.35 * RATE)), min(n, i + len(x) + int(.15 * RATE))
        talk[a:b] = 1
    if music is None:
        return hear.limit(v)
    m = np.zeros((2, n))
    k = min(n, music.shape[1])
    m[:, :k] = np.atleast_2d(music)[:, :k]
    m *= 10 ** ((alone - hear.loudness(m)) / 20)
    w = int(.5 * RATE)
    c = np.concatenate([[0], np.cumsum(np.pad(talk, w // 2, mode="edge"))])
    slow = (c[w:] - c[:-w])[:n] / w
    return hear.limit(v + m * 10 ** ((under - alone) * slow / 20))
