"""The part of film.py that runs inside Blender. film.py calls it; nobody else has to.

    run.py voice RAW.wav OUT.json TEXT
    run.py words VOICE.json
    run.py image IMAGE.png [options as JSON]
    run.py check|look|beside|sheet|draw|sound|choices SCENE.py [options as JSON]
    run.py measure FRAMES.raw [options as JSON]
"""
import contextlib
import hashlib
import json
import math
import os
import sys
import time
import traceback

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True                          # no __pycache__ in the skill and beside the scene
SAY = os.fdopen(os.dup(1), "w", encoding="utf-8")       # Blender writes much to the normal output; only what we say gets through
FPS = 30


def say(*words):
    print(*words, file=SAY, flush=True)


def done(code=0):
    SAY.flush()
    os._exit(code)                                      # Blender would otherwise end with 0, whatever happened


# ---------- voice ----------

def make_voice(raw, out, text):
    import hear
    x, rate = hear.read(raw)
    y, a = hear.prepare(x.mean(0))
    data, b = hear.listen(y, " ".join(text.split()))
    data["sound"] = os.path.splitext(os.path.basename(out))[0] + ".wav"
    hear.write(os.path.join(os.path.dirname(out), data["sound"]), y)
    json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False)
    remarks = a + b
    if any(c.isdigit() for c in text):
        remarks.append('WARN  the text has digits: write numbers as they are said ("two thousand", "여섯 시"), else the mouth cannot follow. The letters in the picture may still show digits')
    for line in remarks or ["fine: the recording is clean and loud enough, and its length fits the text"]:
        say(line)
    words(out)


def words(path):
    """what is said when"""
    import hear
    data = json.load(open(path, encoding="utf-8"))
    say(f"{os.path.basename(path)}: {data['seconds']:.2f} s, {len(data['units'])} syllables. When every word begins and ends (seconds of the voice; times are {data['times']}):")
    say(hear.table(data))


# ---------- the scene ----------

def load(path, scale=1., samples=32, processor=False, fast=False):
    """runs the scene file; a mistake in it is told with its line, not with the insides of this program"""
    import acting
    F = acting.F
    F.scale, F.samples, F.processor, F.fast, F.folder = scale, samples, processor, fast, os.path.dirname(os.path.abspath(path))
    sys.path.append(F.folder)                           # a big world may lie in files of its own beside the scene file
    ours = [f for f in os.listdir(F.folder) if f.endswith(".py") and os.path.exists(os.path.join(HERE, f))]
    if ours:
        say(f"FAIL  {', '.join(ours)}: this name belongs to the skill, and its own file would be taken instead of yours. Give yours another name")
        done(1)
    own = lambda tb: [f for f in traceback.extract_tb(tb) if os.path.dirname(os.path.abspath(f.filename)) == F.folder]
    code = open(path, encoding="utf-8").read()
    try:
        exec(compile(code, path, "exec"), {"__name__": "scene", "__file__": path})
        F.finish()
    except SyntaxError as e:
        say(f"FAIL  {os.path.basename(e.filename or path)}, line {e.lineno}: {e.msg}")
        done(1)
    except SystemExit as e:                             # said by one of our own files, in one line
        where = own(e.__traceback__)
        say(f"FAIL  {f'{os.path.basename(where[-1].filename)}, line {where[-1].lineno}' if where else os.path.basename(path)}: {e}")
        done(1)
    except Exception as e:
        where = own(e.__traceback__)
        say(f"FAIL  {f'{os.path.basename(where[-1].filename)}, line {where[-1].lineno}: {where[-1].line}' if where else os.path.basename(path)}\n      {type(e).__name__}: {e}")
        if not where:
            traceback.print_exc(file=SAY)
        done(1)
    return F


def many(n, one):
    return f"{n} {one}{'' if n == 1 else 's'}"


def said_at(F, t):
    for v in F.voices:
        for i, w in enumerate(v.data["text"].split()):
            k = [u for u in v.units if u[3] == i]
            if k and v.at + k[0][1] <= t < v.at + k[-1][2] + .05:
                return w
    return ""


def trembles(way):
    """the seconds at which something turns round three times within half a second, as no gesture does. way: for every picture its height, as a part of the picture, and how high the figure stands: in the air it may"""
    y, up = np.array(way, float).T if len(way) > 9 else np.zeros((2, 9))
    v = np.diff(y)
    air = np.convolve(np.abs(up - np.median(up)) > 1e-3, np.ones(19), "same")[1:] > 0
    k = np.nonzero((np.abs(v) > .00035) & ~air)[0]                          # half a pixel in a picture
    k = k[1:][np.sign(v[k[1:]]) != np.sign(v[k[:-1]])]
    found = [a / FPS for a, b in zip(k, k[2:]) if b - a <= 14]
    return found if len(found) > 1 else []


def check(F):
    """walks through the film without drawing"""
    from words import TAKEN
    fail, warn, seen = [], [], set()

    def tell(what, key, line):
        if key not in seen:
            seen.add(key)
            what.append(line)
    for v in F.voices:
        if v.stop > F.seconds + .01:
            fail.append(f"the voice {os.path.basename(v.path)} ends at {v.stop:.1f} s, the film at {F.seconds:.1f} s: leave seconds= away, or make it longer")
        elif v.stop > F.seconds - .8:
            warn.append(f"the film ends {F.seconds - v.stop:.1f} s after the voice: 2 seconds more let the last words sink in")
    for v in F.voices:
        if not v.said:
            warn.append(f"there is the voice {os.path.basename(v.path)}, but nobody says it: name.says(v)")
    used = {os.path.abspath(v.path) for v in F.voices}
    for f in sorted(f for f in os.listdir(F.folder) if f.endswith(".json")):
        if os.path.join(F.folder, f) not in used and os.path.exists(os.path.join(F.folder, f[:-5] + ".wav")):
            warn.append(f'the recording {f} lies beside the scene, but nobody speaks with it: voice("{f}", at=...)')
    order = sorted(F.voices, key=lambda v: v.start)
    for v, w in zip(order, order[1:]):
        if w.start < v.stop - .05:
            warn.append(f"{os.path.basename(v.path)} and {os.path.basename(w.path)} are heard at the same time from {w.start:.1f} to {min(v.stop, w.stop):.1f} s: voice(..., at=v.stop + .4) lets one after the other speak")
    for a in F.actors:
        for b in F.actors:
            if a.name < b.name and math.dist(a.home, b.home) < a.f.room + b.f.room:
                warn.append(f"{a.name} and {b.name} stand {math.dist(a.home, b.home):.2f} m apart and go through each other: {a.f.room + b.f.room + .15:.1f} m is close, {a.f.room + b.f.room + .35:.1f} m is comfortable")
    for l in F.words:
        n, time_ = sum(not c.isspace() for c in l.text), min(l.stop, F.seconds) - max(l.start, 0)
        if l.part < .052:
            warn.append(f'the letters "{l.text[:18]}" are small ({100 * l.part:.1f} % of the picture\'s width): fewer words, or two letters() one after the other')
        if len(l.lines) > 3:
            warn.append(f'the letters "{l.text[:18]}" fill {len(l.lines)} lines: nobody reads that in a film. A few words, or two letters() one after the other')
        if time_ < .5 + .055 * n:
            warn.append(f'the letters "{l.text[:18]}" stand for {time_:.1f} s only: too short to read')
    for what, font in TAKEN.items():
        warn.append(f"the font of the skill has no {what}: {font} is used for these letters. Another one: font=")
    for a, b in zip(F.views, F.views[1:]):
        if 0 < a["move"] and b["at"] - a["at"] < a["move"] - .05:
            warn.append(f'camera("{a["view"]}") at {a["at"]:.1f} s never arrives: its way takes {a["move"]:.1f} s, and the next view begins after {b["at"] - a["at"]:.1f} s. Leave one of them out, or move= shorter')
    if F.views[-1]["at"] + F.views[-1]["move"] > F.seconds - .3 and len(F.views) > 1:
        warn.append(f'camera("{F.views[-1]["view"]}") at {F.views[-1]["at"]:.1f} s is still moving when the film ends: begin it earlier')
    cut, heads = {}, {a.name: [] for a in F.actors}
    for i in range(int(F.seconds * FPS)):
        t = i / FPS
        F.pose(t)
        for a in F.actors:
            p = a.f.head.matrix_world.translation
            heads[a.name].append((p.z / F.camera.height(max((p - F.camera.at).length, .1)), a.f.root.location.z))
        if i % 3:
            continue
        faces = []
        for a, p, r in F.faces:
            u, v, d = F.camera.seen(p)
            r = r / F.camera.height(max(d, .1))
            faces.append((a, u, v, r))
            out = d < 0 or u * F.ratio - r < -.3 * r or u * F.ratio + r > F.ratio + .3 * r or v - r < -.3 * r or v + r > 1 + .3 * r
            if out and a.speaking(t):
                tell(fail, ("out", a.name), f"at {t:.1f} s {a.name} speaks, but its face is not in the picture: camera(..., who={a.name}) or a wider view")
            side = min(u, 1 - u) * F.ratio / r                  # -1 outside, 1 whole; between them the edge goes through the face
            cut[a.name] = cut.get(a.name, 0) + 1 if -.8 < side < .85 else 0
            if cut[a.name] == 8:
                tell(warn, ("edge", a.name), f"from {t - .7:.1f} s on the edge of the picture goes through the face of {a.name}: camera(\"face\", who=...) leaves it out, a view of both shows it whole")
            for w in "RL":
                if w in a.f.arm and a.f.arm[w].get("short", 0) > .14:
                    tell(warn, ("arm", a.name, w), f"at {t:.1f} s the hand {w} of {a.name} is told to go {100 * a.f.arm[w]['short']:.0f} cm farther than the arm reaches")
        for l, (x0, x1, y0, y1) in F.covered:
            if x0 < 0 or x1 > 1 or y0 < 0 or y1 > 1:
                tell(fail, ("cut", l.text), f'at {t:.1f} s the letters "{l.text[:18]}" are cut off by the edge of the picture')
            for a in F.actors:                                  # letters at the bottom hide the feet
                u, v, _ = F.camera.seen(a.f.root.matrix_world.translation)
                up = .12 * a.f.size / F.camera.height((a.f.root.matrix_world.translation - F.camera.at).length)
                if v > .01 and y1 > v + .25 * up and y0 < v + up and x0 - .10 * a.f.size < u < x1 + .10 * a.f.size:
                    tell(warn, ("feet", l.text, a.name), f'at {t:.1f} s the letters "{l.text[:18]}" lie on the feet of {a.name}: smaller letters (size=.6), another where=, or camera("half")')
            for a, u, v, r in faces:
                dx, dy = max(x0 - u, 0, u - x1) * F.ratio, max(y0 - v, 0, v - y1)
                if math.hypot(dx, dy) < .72 * r:
                    tell(fail, ("face", l.text, a.name), f'at {t:.1f} s the letters "{l.text[:18]}" lie on the face of {a.name}: a wider view, another where=, or fewer words')
    for name, way in heads.items():
        at = trembles(way)
        if at:
            warn.append(f"the head of {name} goes up and down from picture to picture near {at[0]:.1f} s, {many(len(at), 'time')} in the film: it trembles, and no single picture shows that. Look for what jumps in your own does() or moves()")
    for s in fail:
        say("FAIL ", s)
    for s in warn:
        say("WARN ", s)
    say(f"{'not ready' if fail else 'fine'}: {F.seconds:.1f} s, {round(F.seconds * FPS)} pictures of {F.w}x{F.h}, {many(len(F.actors), 'character')}, {many(len(F.words), 'line')} of letters, drawn by {F.chip}")
    done(1 if fail else 0)


# ---------- drawing ----------

def tag(F, words, line):
    """a line of text under a picture, for sheets. line: its height as a part of the picture, which becomes that much higher"""
    import bpy
    from mathutils import Matrix
    from words import FONT, solid
    from shapes import mesh, plain
    if not hasattr(tag, "o"):
        font = bpy.data.fonts.load(FONT, check_existing=True)
        tag.o = solid("tag", "x", font, plain("tag.ink", "#ffffff", glow=1.), None, 0, 0)
        tag.o.data.align_x = "LEFT"
        tag.plate = mesh("tag.plate", [(-50, -.9, -.02), (50, -.9, -.02), (50, 1.12, -.02), (-50, 1.12, -.02)], [(0, 1, 2, 3)], plain("tag.plate", "#1c2130", glow=.2), smooth=False)
        tag.o.visible_shadow = tag.plate.visible_shadow = False
    tag.o.data.body = words
    c = F.camera.o.data
    c.dof.use_dof = False
    c.lens, c.shift_y = F.camera.lens / (1 + line), -line / 2 / (1 + line)
    d = .42
    k = F.camera.height(d) * line / 1.62
    for o in (tag.o, tag.plate):
        o.matrix_basis = Matrix.LocRotScale(F.camera.point(.03, -line * .69, d), F.camera.o.rotation_euler, (k,) * 3)
    bpy.context.view_layer.update()


def pixels(path):
    import bpy
    import numpy as np
    i = bpy.data.images.load(path)
    w, h = i.size
    v = np.empty(w * h * i.channels, np.float32)
    i.pixels.foreach_get(v)
    v = v.reshape(h, w, i.channels)[:, :, :3].copy()
    bpy.data.images.remove(i)
    return v


def board(rows, path, gap=6):
    """one JPEG from rows of pictures (lists of arrays with the same height)"""
    import bpy
    import numpy as np
    rows = [np.concatenate([np.pad(p, ((0, gap), (0, gap), (0, 0)), constant_values=1.) for p in r], 1) for r in rows]
    wide = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 0), ((wide - r.shape[1]) // 2, wide - r.shape[1] - (wide - r.shape[1]) // 2), (0, 0)), constant_values=1.) for r in rows]
    b = np.concatenate(rows[::-1], 0)
    h, w = b.shape[:2]
    i = bpy.data.images.new("board", w, h)
    i.pixels.foreach_set(np.concatenate([b, np.ones((h, w, 1), np.float32)], 2).astype(np.float32).ravel())
    i.filepath_raw, i.file_format = path, "JPEG"
    i.save(quality=90)


# ---------- the image from which a film is built ----------

DIGITS = {c: [[int(b) for b in f"{int(q):03b}"] for q in r] for c, r in {"0": "75557", "1": "26227", "2": "71747", "3": "71717", "4": "55711", "5": "74717", "6": "74757", "7": "71122", "8": "75757", "9": "75717", ".": "00002"}.items()}


def resized(v, w, h):
    """a picture (array, lowest row first) in another size: the mean of what falls together, a soft line where it grows"""
    import numpy as np
    for axis, n in ((0, h), (1, w)):
        m = v.shape[axis]
        if n < m:
            c = np.concatenate([np.zeros_like(np.take(v, [0], axis), np.float64), np.cumsum(v, axis, dtype=np.float64)], axis)
            e = np.linspace(0, m, n + 1)
            i = np.minimum(e.astype(int), m - 1)
            f = (e - i).reshape([-1 if k == axis else 1 for k in range(3)])
            at = np.take(c, i, axis) * (1 - f) + np.take(c, i + 1, axis) * f
            v = np.diff(at, axis=axis) * n / m
        elif n > m:
            e = np.clip((np.arange(n) + .5) * m / n - .5, 0, m - 1)
            i = np.minimum(e.astype(int), max(m - 2, 0))
            f = (e - i).reshape([-1 if k == axis else 1 for k in range(3)])
            v = np.take(v, i, axis) * (1 - f) + np.take(v, np.minimum(i + 1, m - 1), axis) * f
    return v.astype(np.float32)


def cut(v, part):
    """the part (left, right, bottom, top) of a picture"""
    h, w = v.shape[:2]
    x0, x1, y0, y1 = part
    return v[int(y0 * h):max(int(y0 * h) + 1, round(y1 * h)), int(x0 * w):max(int(x0 * w) + 1, round(x1 * w))]


def framed(v, part=(0, 1, 0, 1), lines=True):
    """a picture in a frame with the numbers of its places, as the scene file counts them: 0 to 1 from the lower left"""
    import numpy as np
    (h, w), (x0, x1, y0, y1) = v.shape[:2], part
    k = max(2, round(max(w, h) / 420))
    left, low = 23 * k, 9 * k
    b = np.full((h + low + 4 * k, w + left + 9 * k, 3), .09, np.float32)
    v = v.copy()

    def number(text, x, y, right=False):
        text = text.rstrip("0").rstrip(".") if "." in text else text
        glyphs = [np.kron(np.array(DIGITS[c][::-1], np.float32), np.ones((k, k))) for c in text]
        x -= len(glyphs) * 4 * k * (1 if right else .5)
        for g in glyphs:
            i, j = int(y - 2.5 * k), int(x)
            if 0 <= i and 0 <= j and i + g.shape[0] <= b.shape[0] and j + g.shape[1] <= b.shape[1]:
                b[i:i + g.shape[0], j:j + g.shape[1]] = np.maximum(b[i:i + g.shape[0], j:j + g.shape[1]], g[..., None])
            x += 4 * k
    step = next(q for q in (.1, .05, .02, .01, .005) if max(x1 - x0, y1 - y0) / q >= 5 or q == .005)
    for axis, a, z, n in ((1, x0, x1, w), (0, y0, y1, h)):
        for i in range(math.ceil(a / step - 1e-6), math.floor(z / step + 1e-6) + 1):
            at = min(n - 1, max(0, round((i * step - a) / (z - a) * n)))
            if lines and 0 < at < n - 1:
                row = v[:, at] if axis else v[at]
                row[:] = row * .55 + (0 if row.mean() > .5 else 1) * .45
            text = f"{i * step:.3f}"
            if axis:
                number(text, left + at, low - 5 * k)
                b[low - k:low, left + at:left + at + max(1, k // 2)] = .8
            else:
                number(text, left - 3 * k, low + at, right=True)
                b[low + at:low + at + max(1, k // 2), left - 2 * k:left] = .8
    b[low:low + h, left:left + w] = v
    return b


def hexed(c):
    return "#" + "".join(f"{round(255 * min(1, max(0, float(x)))):02x}" for x in c)


def lab(c):
    """a color (values as in a picture file) as (light, green to red, blue to yellow), in which equal ways look equally far; 100 is from black to white"""
    import numpy as np
    c = np.asarray(c, float)
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    m = c @ np.array([[.4122214708, .2119034982, .0883024619], [.5363325363, .6806995451, .2817188376], [.0514459929, .1073969566, .6299787005]])
    return np.cbrt(m) @ np.array([[.2104542553, 1.9779984951, .0259040371], [.7936177850, -2.4285922050, .7827717662], [-.0040720468, .4505937099, -.8086757660]]) * 100


def colors_apart(a, b, part=(0, 1, 0, 1), most=6):
    """tells where the colors of two pictures of the same size differ most"""
    import numpy as np
    h, w = a.shape[:2]
    nx, ny = (6, max(3, round(6 * h / w))) if h >= w else (max(3, round(6 * w / h)), 6)
    p, q = resized(a, nx, ny), resized(b, nx, ny)
    d = lab(q) - lab(p)
    far = np.linalg.norm(d, axis=2)
    lines = [f"colors: {far.mean():.1f} apart on average (100 is black and white; below 3 nobody sees it). Farthest apart, as x from-to, y from-to:"]
    x0, x1, y0, y1 = part
    for i in np.argsort(-far, None)[:most]:
        r, c = divmod(int(i), nx)
        l, g, y = d[r, c]
        say_ = [t for v, t in ((l, "darker" if l > 0 else "lighter"), (g, "less red" if g > 0 else "redder"), (y, "bluer" if y > 0 else "yellower")) if abs(v) > max(2., .35 * far[r, c])]
        lines.append(f"  x {x0 + (x1 - x0) * c / nx:.2f}-{x0 + (x1 - x0) * (c + 1) / nx:.2f}  y {y0 + (y1 - y0) * r / ny:.2f}-{y0 + (y1 - y0) * (r + 1) / ny:.2f}   image {hexed(p[r, c])}  film {hexed(q[r, c])}  {far[r, c]:4.1f}   it has to become {' and '.join(say_) or 'like the image'}")
    return lines


def image(path, o):
    """the image with numbers, a part of it, or its colors at some places"""
    import acting
    v = pixels(path)
    h, w = v.shape[:2]
    if o.get("at"):
        for x, y in o["at"]:
            if not (0 <= x <= 1 and 0 <= y <= 1):
                raise SystemExit(f"FAIL  {x},{y}: places go from 0 to 1, from the lower left")
            r = max(1, round(.004 * max(w, h)))
            i, j = min(h - 1, int(y * h)), min(w - 1, int(x * w))
            say(f"{x:.3f},{y:.3f}   {hexed(v[max(0, i - r):i + r + 1, max(0, j - r):j + r + 1].mean((0, 1)))}")
        return
    part = o.get("part") or (0, 1, 0, 1)
    c = cut(v, part)
    k = 1400 / max(c.shape[:2])
    name = "image-part.jpg" if o.get("part") else "image-grid.jpg"
    out = os.path.join(o["out"], name)
    board([[framed(resized(c, round(c.shape[1] * k), round(c.shape[0] * k)), part)]], out, 0)
    say(out)
    if not o.get("part"):
        size, a, b = acting.like(w, h)
        say(f"image.png: {w}x{h}. The film will be {a}x{b} ({size}). Places are counted from 0 to 1, from the lower left, as on this picture")


def beside(F, o):
    """the image and the film at one moment, next to each other"""
    import bpy
    import stage
    if not F.image:
        say("FAIL  scene.py has no image: film(image=\"image.png\", ...)")
        done(1)
    t, part = o["at"], o.get("part") or (0, 1, 0, 1)
    F.pose(t)
    if not o.get("letters"):                            # the image has none
        for l in F.words:
            l.pose(-1e9, F.camera, F.near)
    x0, x1, y0, y1 = part
    r = bpy.context.scene.render
    k = 1340 / max((x1 - x0) * F.w, (y1 - y0) * F.h)    # the part in the size in which it can be looked at
    r.resolution_x, r.resolution_y = round(F.w * k), round(F.h * k)
    r.use_border, r.use_crop_to_border = True, True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = part
    p = os.path.join(o["out"], ".beside.png")
    stage.picture(p)
    b = pixels(p)
    os.remove(p)
    h, w = b.shape[:2]
    a = resized(cut(pixels(F.image), part), w, h)
    out = os.path.join(o["out"], "beside.jpg")
    if os.path.exists(out):
        os.replace(out, os.path.join(o["out"], "beside-before.jpg"))
    board([[framed(a, part, o.get("grid")), framed(b, part, o.get("grid"))]], out)
    say(f"{out}   left the image, right the film at {t:.1f} s" + ("" if o.get("letters") or not F.words else ", without its letters"))
    for line in colors_apart(a, b, part):
        say(line)


def look(F, o):
    import stage
    import bpy
    bpy.context.scene.render.image_settings.file_format = "JPEG"
    bpy.context.scene.render.image_settings.quality = 92
    for t in o["at"]:
        if not 0 <= t <= F.seconds:
            say(f"WARN  {t} s: the film goes from 0 to {F.seconds} s")
        F.pose(t)
        p = os.path.join(o["out"], f"look_{t:05.2f}.jpg")
        stage.picture(p)
        say(f"{p}   {said_at(F, t)}")


def sheet(F, o):
    import bpy
    import stage
    n, tiles = o["n"], []
    r = bpy.context.scene.render
    line = 24 / r.resolution_y
    r.resolution_y += 24
    for i in range(n):
        t = (i + .5) * F.seconds / n
        F.pose(t)
        tag(F, f"{t:.1f}  {said_at(F, t)}", line)
        p = os.path.join(o["out"], ".tile.png")
        stage.picture(p)
        tiles.append(pixels(p))
        os.remove(p)
    c = o["columns"]
    p = os.path.join(o["out"], "sheet.jpg")
    if os.path.exists(p):
        os.replace(p, os.path.join(o["out"], "sheet-before.jpg"))         # to compare
    board([tiles[i:i + c] for i in range(0, n, c)], p)
    say(f"{p}   {n} moments, each with its second and the word that is being said")


def marks():
    """what does not change during the film, as a short code: forms, colors, light, size"""
    import bpy
    import numpy as np
    from shapes import RECIPES
    h = hashlib.sha1()

    def add(*x):
        for v in x:
            h.update(v.tobytes() if hasattr(v, "tobytes") else repr(v).encode())

    def told(v):
        if isinstance(v, float):
            return round(v, 5)
        try:
            return tuple(round(float(x), 5) for x in v) if not isinstance(v, str) else v
        except (TypeError, ValueError):
            return v if isinstance(v, (int, bool)) else getattr(v, "name", None)

    def settings(x, but=()):
        """every number and choice of a modifier, a node or a lamp"""
        return [(p.identifier, told(getattr(x, p.identifier))) for p in x.bl_rna.properties
                if p.type in ("FLOAT", "INT", "BOOLEAN", "ENUM", "STRING") and p.identifier not in but and not p.identifier.startswith(("show_", "is_", "location", "select", "ui_", "persistent", "session", "execution"))]

    def nodes(tree):
        for n in sorted(tree.nodes, key=lambda n: n.name):
            add(n.bl_idname, settings(n, ("width", "height", "name", "label", "dimensions", "color", "use_custom_color", "hide", "mute", "warning_propagation")), [told(i.default_value) for i in n.inputs if hasattr(i, "default_value")])
            if hasattr(n, "color_ramp"):
                add(n.color_ramp.interpolation, [(round(e.position, 5), told(e.color)) for e in n.color_ramp.elements])
            if getattr(n, "image", None):
                f = bpy.path.abspath(n.image.filepath)
                add(f, os.path.getmtime(f) if os.path.exists(f) else 0)
        add(sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier) for l in tree.links))
    for m in sorted(bpy.data.meshes, key=lambda m: m.name):
        v = np.empty(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get("co", v)
        add(m.name, np.round(v, 5), [x.name for x in m.materials if x])
        for q in m.color_attributes:
            w = np.empty(len(q.data) * 4, np.float32)
            q.data.foreach_get("color", w)
            add(q.name, np.round(w, 4))
        if m.shape_keys:
            for k in m.shape_keys.key_blocks:
                w = np.empty(len(k.data) * 3, np.float32)
                k.data.foreach_get("co", w)
                add(k.name, np.round(w, 5))
    for q in sorted(bpy.data.hair_curves, key=lambda q: q.name):
        a = q.attributes["position"].data
        v = np.empty(len(a) * 3, np.float32)
        a.foreach_get("vector", v)
        add(q.name, np.round(v, 5))
    for c in sorted(bpy.data.curves, key=lambda c: c.name):
        add(c.name, getattr(c, "body", ""), round(c.extrude, 5), round(c.bevel_depth, 5), round(c.offset, 5), [x.name for x in c.materials if x])
    for m in sorted(bpy.data.materials, key=lambda m: m.name):
        add(m.name, RECIPES.get(m.name), m.cycles.emission_sampling if hasattr(m, "cycles") else "")
        if m.node_tree:
            nodes(m.node_tree)
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        add(o.name, o.visible_shadow, o.visible_camera, [settings(m) for m in o.modifiers])
        lit = o.light_linking.receiver_collection if o.type == "LIGHT" else None
        if lit:
            add(sorted(q.name for q in lit.objects), [q.light_linking.link_state for q in lit.collection_objects])
    for l in sorted(bpy.data.lights, key=lambda l: l.name):
        add(l.name, settings(l, ("energy", "color")))
    s = bpy.context.scene
    nodes(s.world.node_tree)
    add(s.render.resolution_x, s.render.resolution_y, s.cycles.samples, s.view_settings.view_transform, s.view_settings.look, round(s.view_settings.exposure, 4), round(s.view_settings.gamma, 4))
    if s.render.engine != "CYCLES":
        add(s.render.engine, s.eevee.taa_render_samples)
    return h.hexdigest()


def mark(fixed):
    """one moment as a short code: where everything is, and how bright"""
    import bpy
    import numpy as np
    h = hashlib.sha1(fixed.encode())
    for tree in [m.node_tree for m in sorted(bpy.data.materials, key=lambda m: m.name) if m.node_tree] + [bpy.context.scene.world.node_tree]:
        for n in tree.nodes:                            # what a scene file may change while the film runs
            if n.type in ("BSDF_PRINCIPLED", "EMISSION", "BACKGROUND", "MAPPING"):
                h.update(np.round([x for i in n.inputs if hasattr(i, "default_value") for x in (i.default_value if hasattr(i.default_value, "__len__") else (i.default_value,)) if isinstance(x, (int, float))], 5).tobytes())
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if o.hide_render:
            h.update(b"-")
            continue
        h.update((np.round(np.array(o.matrix_world, np.float32), 5) + 0.).tobytes())
        if o.type == "MESH" and o.data.shape_keys:
            h.update(np.round([k.value for k in o.data.shape_keys.key_blocks], 4).tobytes())
        if o.type == "LIGHT":                           # a lamp may flicker, a morning may become brighter
            h.update(repr((round(o.data.energy, 4), [round(x, 4) for x in o.data.color])).encode())
        if o.type == "CURVE":
            for s in o.data.splines:
                h.update(np.round([(*p.co, p.radius) for p in s.points], 5).tobytes())
    c = bpy.context.scene.camera.data
    h.update(repr((round(c.lens, 4), c.dof.use_dof, round(c.dof.focus_distance, 4), round(c.dof.aperture_fstop, 4))).encode())
    return h.hexdigest()


def draw(F, o):
    """every picture of the film that is not there yet, or was drawn before a change"""
    import stage
    out, every = o["out"], o["every"]
    os.makedirs(out, exist_ok=True)
    book = os.path.join(out, "pictures.json")
    have = json.load(open(book)) if os.path.exists(book) else {}
    fixed, total = marks(), round(F.seconds * FPS)
    todo, numbers = [], list(range(0, total, every))
    for i in numbers:
        F.pose(i / FPS)
        m = mark(fixed)
        name = f"{i // every:05d}.png"
        if have.get(name) != m or not os.path.exists(os.path.join(out, name)):
            todo.append((i, name, m))
    wanted = {f"{i // every:05d}.png" for i in numbers}
    for f in os.listdir(out):                       # pictures behind the end of a film that became shorter
        if f.endswith(".png") and f not in wanted:
            os.remove(os.path.join(out, f))
    say(f"{len(numbers)} pictures, {len(numbers) - len(todo)} of them are there already, drawn by {F.chip}")
    start = last = time.time()
    for k, (i, name, m) in enumerate(todo):
        F.pose(i / FPS)
        stage.picture(os.path.join(out, ".part.png"))
        os.replace(os.path.join(out, ".part.png"), os.path.join(out, name))
        have[name] = m
        json.dump(have, open(book + ".new", "w"))
        os.replace(book + ".new", book)
        now = time.time()
        if now - last > 20 or k == len(todo) - 1:
            each = (now - start) / (k + 1)
            say(f"  {k + 1} of {len(todo)} drawn, {each:.1f} s each, {each * (len(todo) - k - 1) / 60:.0f} min left")
            last = now
    if o.get("trial"):                              # a picture in full size, to tell how long the film takes
        trial, times = os.path.join(out, ".trial.png"), []
        for fast in (False, True):
            if fast and "fast" not in stage.engine(F.w, F.h, 32, F.processor, True):
                continue
            stage.engine(F.w, F.h, 32, F.processor, fast)
            F.pose(F.seconds / 2)
            stage.picture(trial)                    # the first one takes longer: it is not counted
            t = time.time()
            for k in range(3 if fast else 1):
                F.pose(F.seconds / 2 + (k + 1) / FPS)
                stage.picture(trial)
            times.append((time.time() - t) / (3 if fast else 1))
        os.remove(trial)
        told = [f"{t:.1f} s each, about {max(1, round(t * total / 60))} min" for t in times]
        say(f"the final film: {total} pictures of {F.w}x{F.h}, {told[0]} on this computer" + (f"; with --fast {told[1]}" if told[1:] else ""))


def make_sound(F, o):
    import hear
    import sound
    voices = []
    for v in F.voices:
        x, rate = hear.read(v.sound)
        voices.append((v.at, x.mean(0)))
    music = None
    if F.music == "box":
        music = sound.music_box(F.seconds)
    elif F.music:
        music, rate = hear.read(o["music"])
        k = min(music.shape[1], int(1.5 * hear.RATE))
        n = int(F.seconds * hear.RATE)
        music = music[:, :n]
        k = min(k, music.shape[1])
        music[:, -k:] *= [math.cos(math.pi / 2 * i / k) for i in range(k)]
    x = sound.mix(F.seconds, voices, music)
    hear.write(o["out"], x)
    say(f"{o['out']}: {F.seconds:.1f} s, {hear.loudness(x):.1f} LUFS")


# ---------- the finished film ----------

def measure(raw, o):
    """looks at every picture of the finished film, small and grey: stretches where nothing moves, and single broken pictures"""
    import numpy as np
    w, h = o["w"], o["h"]
    x = np.fromfile(raw, np.uint8)
    n = len(x) // (w * h)
    x = x[:n * w * h].reshape(n, h, w).astype(np.float32)
    d = np.abs(np.diff(x, axis=0)).mean((1, 2))
    fail = []
    still, start = d < .012, None
    for i, s in enumerate(np.append(still, False)):
        if s and start is None:
            start = i
        if not s and start is not None:
            if i - start > .6 * FPS:
                fail.append(f"nothing moves from {start / FPS:.1f} to {i / FPS:.1f} s")
            start = None
    for i in range(1, n - 1):                       # far from both neighbours, while these are close to each other
        across = np.abs(x[i + 1] - x[i - 1]).mean()
        if min(d[i - 1], d[i]) > 3.0 and min(d[i - 1], d[i]) > 3.5 * max(across, .4):
            fail.append(f"the picture at {i / FPS:.2f} s is broken: it fits neither to the one before nor to the one after")
    if abs(n / FPS - o["seconds"]) > .12:
        fail.append(f"the film is {n / FPS:.2f} s long, planned are {o['seconds']:.2f} s")
    for s in fail:
        say("FAIL ", s)
    if not fail:
        say(f"fine: {n} pictures, something moves all the time, none is broken")
    done(1 if fail else 0)


# ---------- everything there is to choose from ----------

def choices(o):
    import bpy
    import characters
    import places
    import shapes
    import stage
    from words import Letters
    rows = []
    who = [("1", "robot", "로봇", lambda: characters.Robot("r"))] + [(str(i + 2), k, ko, lambda k=k, c=c: characters.Animal(k, k, c)) for i, (k, ko, c) in enumerate((("bear", "곰", "red"), ("rabbit", "토끼", "mint"), ("cat", "고양이", "yellow"), ("dog", "강아지", "sky"), ("fox", "여우", "navy")))]
    where = [("A", "studio", "스튜디오"), ("B", "meadow", "풀밭"), ("C", "snow", "눈밭"), ("D", "party", "파티"), ("E", "night", "밤")]
    w, h = o["w"], o["h"]
    for kind, items in (("who", who), ("where", where)):
        tiles = []
        for item in items:
            shapes.fresh()
            stage.engine(w if kind == "who" else round(w * 6 / 5), h, 32, o["processor"], o.get("fast"))
            p = places.PLACES["studio" if kind == "who" else item[1]]()
            ratio = (w if kind == "who" else round(w * 6 / 5)) / h
            c = stage.Camera(ratio * h, h)
            if kind == "who":
                f = item[3]()
                f.pose(mouth=dict(smile=.8), R=(-.40, -.17, .57), elbowR=(-.8, .3, -.5), facing=5)
                c.aim((0, -6.2, 1.12), (0, 0, .86), 88)
            else:
                f = characters.Robot("r")
                f.pose(mouth=dict(smile=.8))
                c.aim((0, -8.2, 1.8), (0, 0, 1.55), 65)
            p.move(1.2)
            bpy.context.view_layer.update()
            l = Letters("name", f"{item[0]} {item[2]}", (.05, .95, .015, .13) if kind == "who" else (.05, .95, .85, .97), ratio, -9, 9, ink=p.ink, tint=p.tint, biggest=.13)
            l.pose(5., c, 4.4)
            bpy.context.view_layer.update()
            t = os.path.join(o["out"], ".tile.png")
            stage.picture(t)
            tiles.append(pixels(t))
            os.remove(t)
            say(f"  {item[0]} {item[1]}")
        rows.append(tiles)
    p = os.path.join(o["out"], "choices.jpg")
    board(rows, p)
    say(p)


def too_old(version):
    """what to say to somebody whose Blender is older than the skill needs; None when it is new enough"""
    return None if version[0] >= 5 else f"FAIL  this is Blender {'.'.join(map(str, version))}, and the skill needs Blender 5: https://www.blender.org/download/. Where both are installed, BLENDER=/path/to/blender names the new one"


def main(a):
    what = a[0]
    if what == "voice":
        make_voice(*a[1:4])
        done()
    if what == "words":
        words(a[1])
        done()
    o = json.loads(a[2]) if len(a) > 2 else {}
    if what == "measure":
        measure(a[1], o)
    import bpy
    if too_old(bpy.app.version):
        raise SystemExit(too_old(bpy.app.version))
    import stage
    stage.waiting = lambda: say("      still at the first picture: a Blender that draws on this computer for the first time prepares the graphics chip for some minutes, only this once")
    if what == "image":
        image(a[1], o)
        done()
    if what == "choices":
        choices(o)
        done()
    F = load(a[1], o.get("scale", 1.), o.get("samples", 32), o.get("processor", False), o.get("fast", False))
    if what == "facts":
        say(json.dumps(dict(seconds=F.seconds, w=F.w, h=F.h, cover=F.cover, music=F.music)))
    else:
        dict(check=lambda F, o: check(F), look=look, beside=beside, sheet=sheet, draw=draw, sound=make_sound)[what](F, o)
    done()


if __name__ == "__main__":
    os.dup2(os.open(os.devnull, os.O_WRONLY), 1)        # from here on only say() is heard
    given = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    try:
        main(given)
    except SystemExit as e:
        if e.code and not isinstance(e.code, int):
            say(e.code)
        done(1 if e.code else 0)
    except BaseException:
        traceback.print_exc(file=SAY)
        done(1)
