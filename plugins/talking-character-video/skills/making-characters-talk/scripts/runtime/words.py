"""Letters that stand in the picture as real things: each one comes on its own, with the voice when it is spoken."""
import glob
import math
import os
import struct
import sys

import bpy
from mathutils import Matrix, Vector

import mouth
from shapes import color, empty, link, mesh, plain

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Jua-Regular.ttf")
WIDTHS, SIGNS, TAKEN = {}, {}, {}


def signs(path):
    """all signs that a font file (.ttf, .otf, the first font of a .ttc) can write, as numbers"""
    if path in SIGNS:
        return SIGNS[path]
    have = SIGNS[path] = set()
    try:
        b = open(path, "rb").read()
        at = struct.unpack(">I", b[12:16])[0] if b[:4] == b"ttcf" else 0
        tables = {b[at + 12 + 16 * i:at + 16 + 16 * i]: struct.unpack(">I", b[at + 20 + 16 * i:at + 24 + 16 * i])[0] for i in range(struct.unpack(">H", b[at + 4:at + 6])[0])}
        c = tables[b"cmap"]
        for i in range(struct.unpack(">H", b[c + 2:c + 4])[0]):
            o = c + struct.unpack(">I", b[c + 8 + 8 * i:c + 12 + 8 * i])[0]
            kind = struct.unpack(">H", b[o:o + 2])[0]
            if kind == 12:
                for j in range(struct.unpack(">I", b[o + 12:o + 16])[0]):
                    first, last, _ = struct.unpack(">III", b[o + 16 + 12 * j:o + 28 + 12 * j])
                    have.update(range(first, last + 1))
            elif kind == 4:
                n = struct.unpack(">H", b[o + 6:o + 8])[0] // 2
                part = lambda k, form="H": struct.unpack(f">{n}{form}", b[k:k + 2 * n])
                ends, starts, delta, ways = part(o + 14), part(o + 16 + 2 * n), part(o + 16 + 4 * n, "h"), part(o + 16 + 6 * n)
                for j, (first, last, d, way) in enumerate(zip(starts, ends, delta, ways)):
                    for q in range(first, min(last, 0xFFFE) + 1):
                        k = o + 16 + 6 * n + 2 * j + way + 2 * (q - first)
                        g = (q + d) & 0xFFFF if not way else struct.unpack(">H", b[k:k + 2])[0] if k + 2 <= len(b) else 0
                        if g:
                            have.add(q)
    except (OSError, KeyError, struct.error):
        pass
    return have


def font_for(text, font=None):
    """a font that has every sign of this text: the one that is named, that of the skill, or the first of this computer. TAKEN remembers the last kind, for the check"""
    want = {ord(c) for c in text if not c.isspace()}
    if font:
        if not os.path.exists(font):
            raise SystemExit(f"font={font}: there is no such file")
        missing = [chr(c) for c in want if c not in signs(font)]
        if missing and signs(font):
            raise SystemExit(f'the font {os.path.basename(font)} has no {" ".join(missing)}: name another one with font=, or leave font away')
        return font
    if want <= signs(FONT):
        return FONT
    home = os.path.expanduser("~")
    folders = dict(darwin=["/System/Library/Fonts", "/System/Library/Fonts/Supplemental", "/Library/Fonts", home + "/Library/Fonts"], win32=[r"C:\Windows\Fonts"]).get(
        sys.platform, ["/usr/share/fonts/**", "/usr/local/share/fonts/**", home + "/.local/share/fonts/**", home + "/.fonts/**"])
    files = sorted({f for d in folders for f in glob.glob(d + "/*.*", recursive=True) if f.lower().endswith((".ttf", ".otf", ".ttc")) and not any(w in f.lower() for w in ("emoji", "lastresort", "symbol"))}, key=lambda f: (not any(w in f.lower() for w in ("gothic", "cjk", "nanum", "malgun", "sans")), f))
    for f in files:
        if os.path.getsize(f) > 3e5 and want <= signs(f):       # small ones have no signs for East Asia
            TAKEN[" ".join(sorted(chr(c) for c in want - signs(FONT)))] = f
            return f
    raise SystemExit(f'no font of this computer has {" ".join(sorted(chr(c) for c in want - signs(FONT)))}: name a font file with font=')


def pop(t, a, f=11., d=6.5):
    """0 before a, then 1, a little too far at first, like something on a spring"""
    u = t - a
    return 0. if u <= 0 else 1 - math.exp(-d * u) * math.cos(f * u)


def width_of(c, font):
    """how far the next letter stands from this one, at size 1"""
    key = (font.name, c)
    if key not in WIDTHS:
        def wide(text):
            d = bpy.data.curves.new("measure", "FONT")
            d.font, d.body = font, text
            o = link(bpy.data.objects.new("measure", d))
            bpy.context.view_layer.update()
            w = o.dimensions.x
            bpy.data.objects.remove(o)
            bpy.data.curves.remove(d)
            return w
        WIDTHS[key] = wide(f"|{c}|") - wide("||")
    return WIDTHS[key]


def solid(name, c, font, mat, parent, deep=.050, edge=.010, bold=0.):
    """a letter as a thing, its front at a depth of 0"""
    d = bpy.data.curves.new(name, "FONT")
    d.font, d.body, d.align_x, d.extrude, d.bevel_depth, d.bevel_resolution = font, c, "CENTER", deep, edge, 3
    d.offset = bold
    if mat:
        d.materials.append(mat)
    return link(bpy.data.objects.new(name, d), parent)


def written(name, text, high, mat, parent=None, at=(0, 0, 0), font=None, deep=.004, turn=(0, 0, 0)):
    """letters on a thing: on a sign, a door, a kite, a cup. They look to the viewer, `high` metres high, their middle at `at`, and stand `deep` out of it"""
    o = solid(name, text, bpy.data.fonts.load(font_for(text, font), check_existing=True), None, None, 0., 0.)
    o.data.align_y = "CENTER"
    bpy.context.view_layer.update()
    B = [Vector(b) for b in o.bound_box]
    k = high / max(1e-6, max(b.y for b in B) - min(b.y for b in B))
    m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    mid = (min(b.y for b in B) + max(b.y for b in B)) / 2
    V, F = [(v.co.x * k, 0, (v.co.y - mid) * k) for v in m.vertices], [tuple(q.vertices) for q in m.polygons]
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(m)
    o = mesh(name, V, F, mat, parent, at, smooth=False)
    o.rotation_euler = turn
    s = o.modifiers.new("deep", "SOLIDIFY")
    s.thickness, s.offset = 2 * deep, 0
    return o


def outline(name, c, font, mat, parent, wide=.060, back=-.055, bold=0.):
    """a flat rim behind a letter, made of shifted copies: a bevel this wide would grow long spikes where two strokes meet, as in ㅅ"""
    o = solid(name, c, font, None, None, 0., 0., bold)
    bpy.context.view_layer.update()
    m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    V = [v.co.copy() for v in m.vertices]
    F = [tuple(p.vertices) for p in m.polygons]
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(m)
    P, Q, n = [], [], len(V)
    for i in range(16):
        a = 2 * math.pi * i / 16
        P += [(v.x + wide * math.cos(a), v.y + wide * math.sin(a), back - .0004 * i) for v in V]
        Q += [tuple(j + i * n for j in f) for f in F]
    return mesh(name, P, Q, mat, parent, smooth=False)


def split(text, n):
    """the text in n lines of about the same length, broken only between words"""
    if "\n" in text:
        return text.split("\n")
    words = text.split()
    best = None

    def tries(start, left):
        if left == 1:
            yield [" ".join(words[start:])]
            return
        for i in range(start + 1, len(words) - left + 2):
            for rest in tries(i, left - 1):
                yield [" ".join(words[start:i])] + rest
    for lines in tries(0, n) if len(words) >= n else ():
        k = max(map(len, lines))
        if best is None or k < best[0]:
            best = (k, lines)
    return best[1] if best else None


class Letters:
    """zone: (left, right, bottom, top) in the picture, from 0 to 1. biggest: the most the letters may measure, as a part of the short side of the picture"""
    def __init__(self, name, text, zone, ratio, start, stop, times=None, ink="#26304a", tint="#ffffff", biggest=.15, font=None, accent=None, bold=0.):
        self.text, self.zone, self.start, self.stop = text, zone, start, stop
        self.font = bpy.data.fonts.load(font_for(text, font), check_existing=True)
        base = 1 / max(1, 1 / ratio) if ratio < 1 else 1.          # the short side, when the height of the picture is 1
        room_w, room_h = (zone[1] - zone[0]) * ratio, zone[3] - zone[2]
        best = None
        for n in range(1, 5):
            lines = split(text, n)
            if not lines:
                break
            wide = max(sum(width_of(c, self.font) * (.75 if c == " " else 1) for c in l) for l in lines)
            size = min(biggest * base, room_w / wide, room_h / (1.02 + 1.18 * (len(lines) - 1)))
            if best is None or size > best[0] * 1.10:
                best = (size, lines, wide)
            if "\n" in text:
                break
        self.size, self.lines, self.wide = best          # size: height of a line as a part of the height of the picture
        self.part = self.size / base
        self.root = empty(name)
        light = sum(color(ink)[:3]) / 3 > .4
        bright = lambda c: .25 if sum(color(c)[:3]) / 3 > .4 else 0
        a, b = plain(name + ".ink", ink, rough=.40, shine=.3, glow=.25 if light else 0), None if tint == "none" else plain(name + ".edge", tint, rough=.6, shine=.2, glow=0 if light else .30)
        special = set()                                 # the signs of the text, counted without blanks, that have the other color
        if accent:
            signs_, part = "".join(text.split()), "".join(accent[0].split())
            i = signs_.find(part)
            if not part or i < 0:
                raise SystemExit(f'accent=("{accent[0]}", ...): this is not in the letters "{text}"')
            special, other = set(range(i, i + len(part))), plain(name + ".accent", accent[1], rough=.40, shine=.3, glow=bright(accent[1]))
        self.items, self.hops, k = [], None, 0
        for row, line in enumerate(self.lines):
            x = -sum(width_of(c, self.font) * (.75 if c == " " else 1) for c in line) / 2
            y = (len(self.lines) - 1) / 2 * 1.18 - row * 1.18 - .36
            for c in line:
                w = width_of(c, self.font) * (.75 if c == " " else 1)
                if c != " ":
                    e = empty(f"{name}.{k}", parent=self.root)
                    for o in (solid(f"{name}.{k}.ink", c, self.font, other if k in special else a, e, bold=bold), *([outline(f"{name}.{k}.edge", c, self.font, b, e, bold=bold)] if b else [])):
                        o.location = (0, -.36, 0)
                        o.visible_shadow = False
                    self.items.append((e, Vector((x + w / 2, y + .36, 0)), times[k] if times else start + .045 * k))
                    k += 1
                x += w

    def shown(self, t):
        return self.start - .06 < t < self.stop

    def pose(self, t, camera, distance):
        on = self.shown(t)
        for e, _, _ in self.items:
            for o in e.children:
                o.hide_render = not on
        if not on:
            return
        u, v = (self.zone[0] + self.zone[1]) / 2, (self.zone[2] + self.zone[3]) / 2
        k = self.size * camera.height(distance)
        self.root.matrix_basis = Matrix.LocRotScale(camera.point(u, v, distance), camera.o.rotation_euler, (k,) * 3)
        away = min(1., max(0., (self.stop - t) / .18))
        for i, (e, p, a) in enumerate(self.items):
            a = a - .05
            q, late = pop(t, a), max(0., t - a)
            fall = .22 * math.exp(-9 * late) + .010 * math.sin(1.7 * t + i * .7)
            e.location = p + Vector((0, fall, 0))
            e.rotation_euler = (0, 0, math.radians(13 * math.exp(-5 * late) * math.cos(12 * late) + .8 * math.sin(1.3 * t + i)))
            u = (t - self.hops[i] + .05) / .30 if self.hops else 0
            if 0 < u < 2:                               # it stands there already and hops when it is said: up, down, and a little deeper before it is still
                up = math.sin(math.pi * u) if u < 1 else -.22 * math.sin(math.pi * (u - 1))
                e.location.y += .13 * up
                q *= 1 + .10 * up
            e.scale = (max(.001, q * away),) * 3

    def box(self, t, ratio):
        """the part of the picture that is covered: (left, right, bottom, top), and whether all letters are there"""
        here = [p for e, p, a in self.items if t > a - .05]
        if not here:
            return None
        u, v = (self.zone[0] + self.zone[1]) / 2, (self.zone[2] + self.zone[3]) / 2
        s = self.size
        return u + (min(p.x for p in here) - .55) * s / ratio, u + (max(p.x for p in here) + .55) * s / ratio, v + (min(p.y for p in here) - .56) * s, v + (max(p.y for p in here) + .56) * s


def times_in(text, spoken):
    """when every letter of the text is said, one time for each letter without the blanks. spoken: [(unit, start), ...] of the voice; None when it is not said like this"""
    want = [u for w in text.split() for u in mouth.units(w)]
    have = [u.lower() for u, _ in spoken]
    low = [u.lower() for u in want]
    if not low:
        return None
    for i in range(len(have) - len(low) + 1):
        if have[i:i + len(low)] == low:
            out, k = [], 0
            signs = [c for c in text if not c.isspace()]
            for u, (_, a) in zip(want, spoken[i:i + len(low)]):
                n = len(u)
                while k < len(signs) and not mouth.letters(signs[k]):       # a sign before the word
                    out.append(a)
                    k += 1
                for j in range(n):
                    out.append(a + .03 * j)
                    k += 1
                while k < len(signs) and (not mouth.letters(signs[k]) or signs[k] == "'"):
                    out.append(a + .03 * n)
                    k += 1
            return out[:len(signs)] + [out[-1]] * (len(signs) - len(out))
    return None
