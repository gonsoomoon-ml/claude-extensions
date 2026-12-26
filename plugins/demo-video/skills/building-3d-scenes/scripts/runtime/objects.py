"""Shapes and ready-made things for a 3D scene, built in code. A scene file gets all of them with `from stage import *`.

Units are roughly metres; x runs to the right, y away from the viewer, z up. `at` is where the middle of a thing's foot stands:
(x, y) stands on the ground or on the plate or road that lies there, (x, y, z) has its foot at that height, on="table" puts it on top of
another thing. `facing` is the side that its front looks to: "front" (to the viewer), "left", "right", "back" or degrees.
Everything that takes a name can later be moved, shown, turned and pointed at by that name. The list for people is references/objects.md."""
import contextlib
import math
import os
import re
import subprocess

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

COLORS = {"bg": "#f7f7f5", "white": "#ffffff", "ink": "#16181d", "ink-2": "#3a3f4a", "line": "#c9ccd4", "grey": "#e3e5ea", "mid": "#7a8090",
          "accent": "#3b3a98", "accent-fill": "#e8e8f7", "yellow": "#f3bd0c", "yellow-fill": "#fdf3cf", "red": "#c9342b"}
SIDES = {"front": 0, "right": 90, "back": 180, "left": -90}
THINGS = {}              # name -> Thing, in the order in which they were built
FOLDER = {"path": "."}   # pictures and fonts are looked up from here
_open = []               # the things that are being built, the innermost last
_paints, _fonts = {}, {}


class Mistake(Exception):
    """something in the scene file that cannot work; the message says what to change"""


def need(name):
    if name not in THINGS:
        raise Mistake(f'there is no thing called "{name}"; there are: {", ".join(THINGS) or "none yet"}')
    return THINGS[name]


def degrees(facing):
    if isinstance(facing, str):
        if facing not in SIDES:
            raise Mistake(f'facing="{facing}": use front, left, right, back or a number of degrees')
        return SIDES[facing]
    return float(facing)


# ---------- colors ----------

def _code(color):
    """#rrggbb, also of #rgb; None when it is no such code"""
    code = color if isinstance(color, str) else ""
    code = "#" + "".join(2 * c for c in code[1:]) if len(code) == 4 else code
    return code if re.fullmatch("#[0-9a-fA-F]{6}", code) else None


def linear(color):
    code = _code(COLORS.get(color, color))
    if not code:
        raise Mistake(f'there is no color "{color}"; use {", ".join(COLORS)} or a code such as "#0b7285"')
    v = [int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


def shade(color):
    """the color as the light of the scene wants it: white a little darker, so that its edges show; black a little lighter, so that its shape shows"""
    c = linear(color)
    light = .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
    gain = .9 if light > .9 else .97 if light > .7 else 1.8 if light < .02 else 1
    return (*(min(1, q * gain) for q in c), 1)


def _surface(material):
    return next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def _color(material):
    """the place in a material where its color stands"""
    color = _surface(material).inputs["Base Color"]
    return color.links[0].from_node.inputs["Color"] if color.is_linked else color


def paint(color, look="matte", owner=None):
    """the material of one thing; every thing has its own, so that recolor() changes one and not all"""
    owner = owner or (_open[-1].name if _open else "")
    key = (owner, color, look)
    if key not in _paints:
        m = bpy.data.materials.new("paint")      # never the name of a thing: with a Korean name in it the graphics chip of a Mac stops the rendering
        s = _surface(m)
        bright = sum(linear(color)) > 2
        s.inputs["Base Color"].default_value = shade(color)
        s.inputs["Roughness"].default_value = {"gloss": .16, "flat": .85}.get(look, .7 if bright else .45)
        s.inputs["Specular IOR Level"].default_value = {"gloss": .5, "flat": .2}.get(look, .3)
        s.inputs["Coat Weight"].default_value = {"gloss": .5, "flat": 0}.get(look, .1)
        s.inputs["Coat Roughness"].default_value = .12
        _paints[key] = m
    return _paints[key]


def _screen(path):
    """a surface that shows a picture as it is, like a lit screen"""
    full = os.path.join(FOLDER["path"], path.lstrip("/"))
    if not os.path.isfile(full):
        raise Mistake(f'picture="{path}": there is no such file in {os.path.abspath(FOLDER["path"])}')
    m = bpy.data.materials.new("screen")
    tree, s = m.node_tree, _surface(m)
    n = tree.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(full, check_existing=True)
    n.extension = "EXTEND"
    tree.links.new(n.outputs["Color"], s.inputs["Emission Color"])
    s.inputs["Emission Strength"].default_value = 1
    s.inputs["Base Color"].default_value = (0, 0, 0, 1)
    s.inputs["Specular IOR Level"].default_value = 0
    return m


# ---------- things ----------

class Thing:
    def __init__(self, name, root, at, turn, inside, color, air, stands):
        self.name, self.root, self.at, self.turn, self.inside, self.color, self.air = name, root, Vector(at), turn, inside, color, air
        self.stands = stands          # True: its height follows the ground under it
        self.flat = False             # a plate or a road: others stand on it
        self.loose = False            # pipes, arrows, letters: may run through others
        self.car = False              # turns its front along its path
        self.plain = False            # nothing but one box
        self.front = False            # it says something on its front only: a face, a screen, a sheet
        self.fields = False           # a calendar
        self.over = 0                 # allow(): how many of the things that it may go through were built before it
        self.scale = 1.0
        self.hinge = None             # (object, axis, degrees when shut, degrees when open, 0 shut or 1 open as built)
        self.lines, self.heads, self.tip = [], [], []
        self.way = None               # (points, height of the surface over them): what travels goes along it
        self.meshes, self.box = [], None

    def outermost(self):
        return self.inside.outermost() if self.inside else self


def _empty(name, parent=None, at=(0, 0, 0), turn=0):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.parent = parent
    e.location = (*at, 0)[:3]
    e.rotation_euler = (0, 0, math.radians(turn))
    return e


def _under(o):
    """the object and everything that hangs on it"""
    return [o] + [c for k in o.children for c in _under(k)]


def ground_at(x, y):
    """how high the ground is at this place: 0, or the top of the highest plate or road there"""
    high = 0.0
    for t in THINGS.values():
        for tree in getattr(t, "tops", ()) if t.flat else ():
            hit = tree.ray_cast(Vector((x, y, 50)), Vector((0, 0, -1)))
            if hit[0] is not None:
                high = max(high, hit[0].z)
    return high


def top_of(name, at=None):
    """(x, y, z) on top of a thing, in its middle or above `at`"""
    t = need(name)
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(c) for o in _under(t.root) if o.type in ("MESH", "CURVE") for c in o.bound_box]
    if not corners:
        raise Mistake(f'on="{name}": it is still empty')
    x, y = at[:2] if at else [(min(c[i] for c in corners) + max(c[i] for c in corners)) / 2 for i in (0, 1)]
    best, view = None, bpy.context.evaluated_depsgraph_get()
    for o in _under(t.root):
        if o.type == "MESH":
            back = o.matrix_world.inverted()
            up, down = back @ Vector((x, y, 100)), (back.to_3x3() @ Vector((0, 0, -1))).normalized()
            hit, where, _, _ = o.ray_cast(up, down, depsgraph=view)
            if hit:
                z = (o.matrix_world @ where).z
                best = z if best is None else max(best, z)
    if best is None:
        low, high = [[f(c[i] for c in corners) for i in (0, 1)] for f in (min, max)]
        raise Mistake(f'({x:g}, {y:g}) is not above "{name}": it reaches from ({low[0]:.1f}, {low[1]:.1f}) to ({high[0]:.1f}, {high[1]:.1f})')
    return Vector((x, y, best))


@contextlib.contextmanager
def thing(name, at=None, facing="front", on=None, color=None, scale=1.0, air=False):
    """What is built inside belongs together and is moved together; places inside count from the foot of the thing.

    with thing("desk", at=(0, 2)):
        box("top", (0, 0, .7), (1.6, .8, .06), "white")
        for x in (-.7, .7): box(f"leg {x}", (x, 0), (.06, .7, .7), "grey")
    """
    if name in THINGS:
        raise Mistake(f'two things are called "{name}"; give each its own name')
    inside = _open[-1] if _open else None
    if on is not None:
        bpy.context.view_layer.update()
        out = inside.root.matrix_world if inside else Matrix.Identity(4)      # places inside a thing count from its foot
        spot = out.inverted() @ top_of(on, out @ Vector((*at[:2], 0)) if at else None)
    elif at is None or len(at) == 2:
        x, y = at or (0, 0)
        spot = Vector((x, y, 0 if inside else ground_at(x, y)))
    else:
        spot = Vector(at)
    turn = degrees(facing)
    root = _empty(name, inside.root if inside else None, spot, turn)
    root.scale = (scale,) * 3
    t = Thing(name, root, spot, turn, inside, color, air, on is None and (at is None or len(at) == 2) and not inside)
    t.scale = scale
    THINGS[name] = t
    _open.append(t)
    try:
        yield t
    finally:
        _open.pop()


@contextlib.contextmanager
def _shape(name, at, color, place, look="matte"):
    """a shape on its own is a thing; inside `with thing(...)` it is a part. Yields what puts a mesh there"""
    def adder(holder):
        def add(o, material=None):
            o.parent = holder
            if o.data is not None and not o.data.materials:
                o.data.materials.append(material or paint(color, look))
            return o
        return add
    if _open:
        facing = place.pop("facing", "front")
        if place:
            raise Mistake(f'part "{name}": only `at` and `facing` can be given inside a thing, not {", ".join(place)}')
        yield adder(_empty(name, _open[-1].root, at or (0, 0, 0), degrees(facing)))
    else:
        with thing(name, at, color=color, **place) as t:
            yield adder(t.root)


# ---------- meshes ----------

def _mesh(bm, name, bevel=0.0, steps=4, angle=32, smooth=True):
    data = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(data)
    bm.free()
    o = bpy.data.objects.new(name, data)
    o["built"] = len(bpy.data.objects)      # Blender lists its objects by name
    bpy.context.scene.collection.objects.link(o)
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method, b.angle_limit = bevel, steps, "ANGLE", math.radians(angle)
        b.harden_normals = b.use_clamp_overlap = True
    return o


def rounded(points, r, steps=6):
    """a closed outline with round corners; r is a number, or one for each corner"""
    n, out = len(points), []
    radii = r if isinstance(r, (list, tuple)) else [r] * n
    for i in range(n):
        p, a, b = Vector(points[i]), Vector(points[i - 1]), Vector(points[(i + 1) % n])
        u, v = (a - p).normalized(), (b - p).normalized()
        angle = u.angle(v)
        if radii[i] <= 0 or angle > math.pi - .02:
            out.append(tuple(p))
            continue
        d = min(radii[i] / math.tan(angle / 2), (a - p).length * .49, (b - p).length * .49)
        q = d * math.tan(angle / 2)
        c = p + (u + v).normalized() * (q / math.sin(angle / 2))
        s, e = p + u * d - c, p + v * d - c
        first = math.atan2(s.y, s.x)
        sweep = (math.atan2(e.y, e.x) - first + math.pi) % (2 * math.pi) - math.pi
        out += [(c.x + q * math.cos(first + sweep * k / steps), c.y + q * math.sin(first + sweep * k / steps)) for k in range(steps + 1)]
    return out


def _solid(points, low, high, axis="z", bevel=0.0, steps=4, angle=32):
    """an outline pulled into depth. axis z: seen from above, from height low to high; y: seen from the front; x: seen from the side"""
    place = {"z": lambda a, b, h: (a, b, h), "y": lambda a, b, h: (a, h, b), "x": lambda a, b, h: (h, a, b)}[axis]
    bm, n = bmesh.new(), len(points)
    one, two = [[bm.verts.new(place(a, b, h)) for a, b in points] for h in (low, high)]
    bm.faces.new(one)
    bm.faces.new(two)
    for i in range(n):
        bm.faces.new((one[i], one[(i + 1) % n], two[(i + 1) % n], two[i]))
    return _mesh(bm, "solid", bevel, steps, angle, smooth=bool(bevel))


def _turned(profile, n=64):
    """a profile [(radius, height), ...] turned about the upright axis"""
    bm, rings = bmesh.new(), []
    for r, z in profile:
        rings.append([bm.verts.new((0, 0, z))] if r < 1e-5 else [bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            corner = []
            for v in (a[i % len(a)], a[(i + 1) % n % len(a)], b[(i + 1) % n % len(b)], b[i % len(b)]):
                if v not in corner:
                    corner.append(v)
            if len(corner) > 2:
                bm.faces.new(corner)
    return _mesh(bm, "turned")


def _soft(profile, steps=6):
    """the same profile without corners"""
    p, out = [profile[0]] + profile + [profile[-1]], []
    for i in range(1, len(p) - 2):
        for k in range(steps):
            t = k / steps
            f = lambda a, b, c, d: .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
            out.append(tuple(f(p[i - 1][j], p[i][j], p[i + 1][j], p[i + 2][j]) for j in (0, 1)))
    return [(max(0, r), z) for r, z in out] + [profile[-1]]


def _panel(corners, inset, r, thick):
    """a thin rounded sheet on a face with four corners, `inset` from its edges"""
    q = [Vector(p) for p in corners]
    middle = sum(q, Vector()) / 4
    x = ((q[1] - q[0]) + (q[2] - q[3])).normalized()
    z = x.cross(q[3] - q[0]).normalized()
    y = z.cross(x)
    flat = [Vector(((p - middle).dot(x), (p - middle).dot(y))) for p in q]
    inner = []
    for i in range(4):
        a, b, c = flat[i - 1], flat[i], flat[(i + 1) % 4]
        e, f = (b - a).normalized(), (c - b).normalized()
        p, s = b + Vector((-e.y, e.x)) * inset, b + Vector((-f.y, f.x)) * inset
        inner.append(tuple(p + e * (((s.x - p.x) * f.y - (s.y - p.y) * f.x) / (e.x * f.y - e.y * f.x))))
    o = _solid(rounded(inner, r), .004 - thick, .004 + thick, "z", min(thick * .6, .012), 2)
    m = Matrix.Identity(4)
    for i, v in enumerate((x, y, z, middle)):
        m.col[i][:3] = v
    o.matrix_local = m
    return o


def bent(points, bend):
    """a line through the points with round bends"""
    p = [Vector((*q, 0)[:3]) for q in points]
    out = [p[0]]
    for a, q, b in zip(p, p[1:], p[2:]):
        u, v = a - q, b - q
        d = min(bend, u.length * .49, v.length * .49)
        s, e = q + u.normalized() * d, q + v.normalized() * d
        out += [(1 - k / 10) ** 2 * s + 2 * k / 10 * (1 - k / 10) * q + (k / 10) ** 2 * e for k in range(11)]
    return out + [p[-1]]


def _line(points, r):
    data = bpy.data.curves.new("line", "CURVE")
    data.dimensions, data.bevel_depth, data.bevel_resolution, data.use_fill_caps = "3D", r, 8, True
    s = data.splines.new("POLY")
    s.points.add(len(points) - 1)
    for q, w in zip(s.points, points):
        q.co = (*w, 1)
    s.use_smooth = True
    o = bpy.data.objects.new("line", data)
    bpy.context.scene.collection.objects.link(o)
    return o


# ---------- shapes ----------

def box(name, at=None, size=(1, 1, 1), color="white", round=.05, **place):
    """size = width, depth, height"""
    w, d, h = size
    with _shape(name, at, color, place) as add:
        add(_solid([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], 0, h, "z", min(round, .45 * min(size))))
    if not _open:
        THINGS[name].plain = min(size) * THINGS[name].scale > .5


def cylinder(name, at=None, r=.5, h=1, color="white", top=None, round=.03, **place):
    """top = radius at the upper end: 0 makes a cone"""
    top = r if top is None else top
    edge = min(round, .4 * h, .4 * r)
    with _shape(name, at, color, place) as add:
        if top == r:
            n = 64
            add(_solid([(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)], 0, h, "z", edge, 3))
        else:
            add(_turned([(0, 0), (r, 0), (max(top, 0), h), (0, h)] if top > 0 else [(0, 0), (r, 0), (0, h)])).data.polygons.foreach_set("use_smooth", [False] * (64 * (3 if top > 0 else 2)))


def ball(name, at=None, r=.5, color="white", **place):
    with _shape(name, at, color, place) as add:
        add(_turned([(r * math.sin(math.pi * i / 32), r - r * math.cos(math.pi * i / 32)) for i in range(33)]))


def ring(name, at=None, r=.5, thick=.08, color="white", standing=False, **place):
    with _shape(name, at, color, place) as add:
        o = add(_turned([(r + thick * math.cos(2 * math.pi * i / 24), thick * math.sin(2 * math.pi * i / 24)) for i in range(25)]))
        o.location.z = r + thick if standing else thick
        o.rotation_euler.x = math.pi / 2 if standing else 0


def cutout(name, at=None, outline=((-.5, 0), (.5, 0), (0, 1)), depth=.2, color="white", round=.03, lying=False, **place):
    """any flat form with a depth: outline = [(x, z), ...] seen from the front, or [(x, y), ...] seen from above when it is lying"""
    with _shape(name, at, color, place) as add:
        add(_solid(list(outline), 0, depth, "z", round) if lying else _solid(list(outline), -depth / 2, depth / 2, "y", round))


def pipe(name, points, r=.09, color="accent", bend=.4, head=False):
    """a line through points (x, y) on the ground or (x, y, z), with round bends; draw() lets it run from its first point to its last"""
    lifted = [tuple(p) if len(p) > 2 else (*p, r + (0 if _open else ground_at(*p))) for p in points]
    with _shape(name, (0, 0, 0), color, {}) as add:
        t = _open[-1]
        t.loose = t.loose or t.name == name
        end = Vector(lifted[-1])
        way = (end - Vector(lifted[-2])).normalized()
        if head:
            lifted[-1] = tuple(end - way * r * 4.2)
        line = bent(lifted, bend)
        t.lines.append(add(_line(line, r)))
        t.way = t.way or (line, r)
        if head:
            t.tip = [end]
            side = way.cross((0, 0, 1) if abs(way.z) < .8 else (0, -1, 0)).normalized()      # flat, with its broad side up: a cone seen from above or from behind is no arrow
            o = add(_solid([(-r * 3.6, 0), (r * 3.6, 0), (0, r * 6.4)], -r * 1.03, r * 1.03, "z", r * .25))
            o.location, o.rotation_mode, o.rotation_quaternion = end - way * r * 6.4, "QUATERNION", Matrix((side, way, side.cross(way))).transposed().to_quaternion()
            t.heads.append(o)


def arrow(name, points, color="accent", r=.09, bend=.6):
    pipe(name, points, r, color, bend, head=True)


def plate(name, low, high, color="white", h=.08, round=.5):
    """a piece of ground from its left front corner to its right back corner; things placed there stand on it. On another plate it is a step higher"""
    (a, b), (c, d) = low, high
    base = max(ground_at(a + (c - a) * (i + .5) / 8, b + (d - b) * (j + .5) / 8) for i in range(8) for j in range(8))
    with thing(name, (0, 0, 0), color=color) as t:
        t.flat = True
        o = _solid(rounded([(a, b), (c, b), (c, d), (a, d)], round, 10), -.02, base + h, "z", min(.03, h * .4), 3)
        o.parent = t.root
        o.data.materials.append(paint(color, "flat"))
    _tops(t)


def road(name, points, width=2.2, color="line", dashes=True, bend=1.2):
    """a flat band along points (x, y); the first and the last point may lie far outside the picture"""
    line = [p.xy for p in bent(points, bend)]
    base = max(ground_at(*p) for p in line)

    def side(i, w):
        way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        return Vector((-way.y, way.x)) * w / 2
    with thing(name, (0, 0, 0), color=color) as t:
        t.flat, t.way = True, ([Vector((*p, base + .02)) for p in line], 0)
        o = _solid([tuple(p + side(i, width)) for i, p in enumerate(line)] + [tuple(p - side(i, width)) for i, p in enumerate(line)][::-1], base - .02, base + .02)
        o.parent = t.root
        o.data.materials.append(paint(color, "flat"))
        steps = [0]
        for p, q in zip(line, line[1:]):
            steps.append(steps[-1] + (q - p).length)

        def along(s):
            i = next((i for i in range(len(steps) - 2) if steps[i + 1] >= s), len(steps) - 2)
            return line[i].lerp(line[i + 1], (s - steps[i]) / max(1e-6, steps[i + 1] - steps[i]))
        s = .5
        while dashes and s + .8 < steps[-1]:
            a, b = along(s), along(s + .8)
            n = (b - a).normalized()
            n = Vector((-n.y, n.x)) * .05
            o = _solid([tuple(a + n), tuple(a - n), tuple(b - n), tuple(b + n)], base + .02, base + .026)
            o.parent = t.root
            o.data.materials.append(paint("white", "flat"))
            s += 1.7
    _tops(t)


def _tops(t):
    bpy.context.view_layer.update()
    t.tops = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]) for o in _under(t.root) if o.type == "MESH"]


def _font():
    """a font file that knows Korean: from film.json, or one that the computer has"""
    if "file" not in _fonts:
        named = FOLDER.get("fonts") or {}
        found = [os.path.join(FOLDER["path"], named[w]) for w in ("700", "400") if w in named]
        found += ["/System/Library/Fonts/AppleSDGothicNeo.ttc", "/System/Library/Fonts/Supplemental/AppleGothic.ttf", "C:/Windows/Fonts/malgunbd.ttf", "C:/Windows/Fonts/malgun.ttf"]
        try:
            found.append(subprocess.run(["fc-match", "-f", "%{file}", "sans:bold:lang=ko"], capture_output=True, text=True, timeout=10).stdout)
        except (OSError, subprocess.TimeoutExpired):
            pass
        file = next((f for f in found if f and os.path.isfile(f)), None)
        if not file:
            raise Mistake('letters(): no font with Korean letters was found; name one in film.json: "fonts": {"700": "fonts/Bold.ttf"}')
        _fonts["file"] = bpy.data.fonts.load(file)
    return _fonts["file"]


def letters(name, words, at=None, size=.8, color="accent", depth=.05, lying=False, **place):
    """words as an object: a name on a roof or on the ground. Words that explain belong into the drawn layer, not here"""
    with _shape(name, at, color, place) as add:
        _open[-1].loose = _open[-1].loose or _open[-1].name == name
        data = bpy.data.curves.new("letters", "FONT")
        data.body, data.font, data.size, data.extrude, data.bevel_depth, data.align_x = words, _font(), size, depth / 2, .006, "CENTER"
        o = bpy.data.objects.new("letters", data)
        bpy.context.scene.collection.objects.link(o)
        o.location.z = depth / 2 if lying else 0
        o.rotation_euler.x = 0 if lying else math.pi / 2
        add(o)


# ---------- ready-made things ----------

def person(name, at=None, color="ink", sits=False, **place):
    """a round figure, 1.75 high; sits=True puts it on a chair of its own, 1.4 high"""
    with thing(name, at, color=color, **place) as t:
        body = _turned([(0, 0)] + _soft([(.27, 0), (.3, .03), (.3, .1), (.285, .45), (.25, .78), (.2, .95), (.12, 1.03), (0, 1.05)]))
        head = _turned([(.235 * math.sin(math.pi * i / 28), 1.27 - .235 * math.cos(math.pi * i / 28)) for i in range(29)])
        for o in (body, head):
            o.parent, o.scale = t.root, (1.165,) * 3
            o.data.materials.append(paint(color))
        if sits:
            _chair("line")
            body.scale, body.location.z = (.95, .8, .72), .5
            head.scale, head.location.z = (1.1, 1.1, 1.1), .02


def robot(name, at=None, color="accent", **place):
    """a small helper for an AI agent or an automatic program, 1.5 high; head and badge in `color`"""
    with thing(name, at, color=color, **place) as t:
        t.front = True
        for x in (-.24, .24):
            box(f"foot {x}", (x, -.03), (.3, .46, .16), "ink", .06)
        box("body", (0, 0, .13), (.94, .62, .6), "white", .15)
        box("badge", (0, -.3, .33), (.4, .04, .2), color, .015)
        cylinder("neck", (0, 0, .7), .12, .14, "mid", round=.01)
        box("head", (0, 0, .82), (.86, .56, .5), color, .15)
        box("face", (0, -.27, .93), (.62, .04, .28), "ink", .015)
        for x in (-.15, .15):
            ball(f"eye {x}", (x, -.285, 1.015), .055, "white")
        cylinder("aerial", (0, 0, 1.3), .025, .14, "mid", round=.005)
        ball("tip", (0, 0, 1.41), .07, color)


def calendar(name, at=None, color="accent", **place):
    """2 wide and 1.7 high, stands; its head is in `color`. field() says where a slip hangs in it"""
    with thing(name, at, color=color, **place) as t:
        t.front = t.fields = True
        box("board", (0, 0), (2, .14, 1.7), "white", .05)
        box("head", (0, 0, 1.36), (2.04, .19, .36), color, .05)
        for x in (-.6, .6):
            ring(f"hook {x}", (x, 0, 1.6), .1, .03, "ink", standing=True)
        for column in range(5):
            for row in range(3):
                box(f"field {column} {row}", _field(column, row, -.07), (.32, .02, .34), "grey", .008)


def board(name, at=None, rows=("accent", "yellow", "mid"), picked=None, color="ink", width=1.5, **place):
    """a list on two legs: a mark in its color and a line for every row; picked=2 frames the second row. The frame is in `color`"""
    with thing(name, at, color=color, **place) as t:
        t.front = True
        h = .4 * len(rows) + .16
        for x in (-1, 1):
            box(f"leg {x}", (x * (width / 2 - .2), .05), (.1, .08, .7), color, .02)
        box("frame", (0, .03, .55), (width + .12, .09, h + .12), color, .05)
        box("sheet", (0, -.03, .61), (width, .06, h), "white", .03)
        for i, c in enumerate(rows, 1):
            z = .61 + h - .08 - .4 * i + .06
            if i == picked:
                box("picked", (0, -.075, z - .05), (width - .12, .03, .38), "ink", .05)
                box("inside", (0, -.092, z - .015), (width - .19, .03, .31), "yellow-fill", .03)
            box(f"mark {i}", (.3 - width / 2, -.12, z), (.28, .05, .28), c, .04)
            box(f"line {i}", (.22, -.115, z + .1), (width - .9, .03, .08), "mid", .01)


def _field(column, row, y):
    return -.76 + column * .38, y, .94 - row * .41


def field(name, column, row):
    """(x, y, z) of a slip in a calendar: column 1 to 5 from the left, row 1 to 3 from the top; for at= and for move()"""
    t = need(name)
    if not t.fields:
        raise Mistake(f'field("{name}"): only a calendar() has fields')
    if not (1 <= column <= 5 and 1 <= row <= 3):
        raise Mistake(f"field({column}, {row}): use column 1 to 5 and row 1 to 3")
    bpy.context.view_layer.update()
    x, y, z = _field(column - 1, row - 1, -.115)
    return tuple(round(v, 4) for v in t.root.matrix_world @ Vector((x, y, z + .05)))


def building(name, at=None, floors=3, width=4.2, depth=2.2, color="white", trim="accent", **place):
    """walls in `color`; roof and door in `trim`"""
    with thing(name, at, color=color, **place):
        h = floors * .86 + .55
        box("walls", (0, 0), (width, depth, h), color, .07)
        box("roof", (0, 0, h), (width + .18, depth + .18, .16), trim, .05)
        box("door", (0, -depth / 2), (.84, .06, .9), trim, .02)
        box("canopy", (0, -depth / 2 - .2, .95), (1.2, .5, .08), "white", .02)
        for f in range(floors):
            z = .3 + f * .86
            for side, long, off in (("front", width, depth / 2), ("left", depth, width / 2), ("right", depth, width / 2)):
                n = max(2, int(long / 1.0))
                for i in range(n):
                    u = (i - (n - 1) / 2) * (long - .5) / n
                    if side == "front" and f == 0 and abs(u) < .8:
                        continue
                    p = {"front": (u, -off), "left": (-off, u), "right": (off, u)}[side]
                    box(f"window {side} {f} {i}", (*p, z), (.54, .05, .54), "#b9bfd3", .015, facing=side)


def car(name, at=None, color="white", **place):
    """drives to the side that it is `facing`"""
    glass = "#4a5060" if sum(linear(color)) > 2 else "#e4e6ec"
    with thing(name, at, color=color, **place) as t:
        t.car = True
        holder = _empty("body", t.root, (0, 0, 0), -90)      # built with its front to +x

        def add(o, material):
            o.parent = holder
            o.data.materials.append(material)
            return o
        body, window = paint(color), paint(glass, "gloss")
        low = add(_solid(rounded([(-1.96, .33), (1.94, .33), (2.02, .72), (1.62, .93), (.7, 1.02), (-1.3, 1.03), (-1.98, .96)], [.12, .14, .2, .5, .6, .5, .2], 7), -.9, .9, "y", .17, 6), body)
        disc = lambda x, z, r, y0, y1, bevel=0.0, n=48: _solid([(x + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)], y0, y1, "y", bevel, 3)
        for x in (-1.2, 1.22):
            for s in (-1, 1):
                cut = add(disc(x, .37, .455, min(s * .5, s * 1.1), max(s * .5, s * 1.1)), body)
                cut["cutter"], cut.hide_render = True, True
                b = low.modifiers.new("arch", "BOOLEAN")
                b.operation, b.object, b.solver = "DIFFERENCE", cut, "EXACT"
                add(disc(x, .37, .37, min(s * .66, s * .94), max(s * .66, s * .94), .06), paint("#2b2e36", "flat"))
                add(disc(x, .37, .2, min(s * .92, s * .957), max(s * .92, s * .957), .012, 40), paint("grey"))
        foot = [Vector(p) for p in ((-1.42, -.79, .98), (.98, -.79, .98), (.98, .79, .98), (-1.42, .79, .98))]
        roof = [Vector(p) for p in ((-.88, -.6, 1.58), (.3, -.6, 1.58), (.3, .6, 1.58), (-.88, .6, 1.58))]
        bm = bmesh.new()
        a, b = [[bm.verts.new(p) for p in q] for q in (foot, roof)]
        bm.faces.new(a)
        bm.faces.new(b)
        for i in range(4):
            bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
        add(_mesh(bm, "cabin", .13, 5, 25), body)
        add(_panel([foot[1], foot[2], roof[2], roof[1]], .115, .07, .012), window)
        add(_panel([foot[3], foot[0], roof[0], roof[3]], .115, .07, .012), window)
        for a0, a1, b1, b0 in ((foot[0], foot[1], roof[1], roof[0]), (foot[2], foot[3], roof[3], roof[2])):
            low_mid, top_mid, way = a0.lerp(a1, .5), b0.lerp(b1, .5), (a1 - a0).normalized() * .04
            add(_panel([a0, low_mid + way, top_mid + way, b0], .11, .06, .012), window)
            add(_panel([low_mid - way, a1, b1, top_mid - way], .11, .06, .012), window)
        for s in (-1, 1):
            for x, y, z, w, d, h, c in ((1.9, .58, .66, .18, .34, .15, "white" if glass == "#e4e6ec" else "mid"), (-1.93, .6, .72, .12, .3, .13, "red"), (.62, .9, 1.02, .16, .16, .12, None)):
                o = add(_solid([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], 0, h, "z", .04), paint(c) if c else body)
                o.location = (x, s * y, z)


def gate(name, at=None, width=2.6, color="red", **place):
    """a barrier; `at` is the middle of the passage. facing="front": one passes from the front to the back; "left" or "right": from side to side"""
    with thing(name, at, color=color, **place) as t:
        box("post", (width / 2 + .4, 0), (.6, .6, 1.75), "ink", .09)
        box("rest", (-width / 2 - .28, 0), (.3, .3, .98), "ink", .06)
        arm = _empty("arm", t.root, (width / 2 + .1, 0, 1.2))
        t.hinge = (arm, 1, 0, 82, 0)
        n, long = 5, (width + .32) / 5
        for i in range(n):
            o = _solid(rounded([(-.13, -.15), (.13, -.15), (.13, .15), (-.13, .15)], .05, 3), -(i + 1) * long, -i * long, "x")
            o.parent = arm
            o.data.materials.append(paint(color if i % 2 == 0 else "white"))


def sign(name, at=None, kind="no entry", h=1.5, color=None, **place):
    """a round sign on a pole. kind: "no entry" (red with a white bar), "ok" (a tick) or "pause" (two bars)"""
    if kind not in ("no entry", "ok", "pause"):
        raise Mistake(f'sign "{name}": kind is "no entry", "ok" or "pause"; words go into the drawn layer')
    color = color or ("red" if kind == "no entry" else "accent")
    with thing(name, at, color=color, **place) as t:
        t.front = True
        cylinder("pole", (0, 0), .045, h + .2, "ink")
        cylinder("foot", (0, 0), .27, .05, "ink")
        disc = lambda r, y0, y1: _solid([(r * math.cos(2 * math.pi * i / 64), h + .55 + r * math.sin(2 * math.pi * i / 64)) for i in range(64)], y0, y1, "y", .015, 2)
        for r, y0, y1, c in ((.66, -.06, .04, "white"), (.58, -.085, -.02, color)):
            o = disc(r, y0, y1)
            o.parent = t.root
            o.data.materials.append(paint(c))
        bars = {"no entry": [(0, 0, .76, .2, 0)], "pause": [(-.15, 0, .15, .52, 0), (.15, 0, .15, .52, 0)], "ok": [(-.17, -.1, .32, .11, -45), (.09, .02, .58, .11, 48)]}[kind]
        for x, z, w, high, turn in bars:
            o = _solid(rounded([(-w / 2, -high / 2), (w / 2, -high / 2), (w / 2, high / 2), (-w / 2, high / 2)], .03, 3), -.11, -.07, "y")
            o.parent, o.location, o.rotation_euler = t.root, (x, 0, h + .55 + z), (0, -math.radians(turn), 0)
            o.data.materials.append(paint("white"))


def table(name, at=None, width=2.4, depth=1.2, h=.8, color="line", **place):
    """its top is what one sees of it, so it is not white: on a white floor it would be gone"""
    with thing(name, at, color=color, **place):
        box("top", (0, 0, h - .08), (width, depth, .08), color, .03)
        for x in (-1, 1):
            for y in (-1, 1):
                cylinder(f"leg {x} {y}", (x * (width / 2 - .14), y * (depth / 2 - .14)), .045, h - .08, "mid", round=.01)


def shelf(name, at=None, color="accent", width=1.6, goods=True, **place):
    """1.9 high, open to the front, three boards at .09, .69 and 1.29; goods=False leaves them empty"""
    with thing(name, at, color=color, **place):
        for x in (-1, 1):
            box(f"side {x}", (x * (width / 2 - .03), 0), (.06, .5, 1.94), color, .012)
        box("back", (0, .23), (width - .04, .04, 1.92), color, .01)
        for i in range(4):
            box(f"board {i}", (0, 0, .04 + .6 * i), (width - .04, .49, .05), color, .01)
        for i, row in enumerate((((-.3, .34, .36, "white"), (.08, .22, .26, "mid"), (.33, .2, .4, "white")), ((-.33, .24, .4, "mid"), (0, .32, .24, "white"), (.33, .22, .32, "white")), ((-.28, .36, .28, "white"), (.12, .2, .4, "white"), (.35, .16, .3, "mid"))) if goods else ()):
            for x, w, h, c in row:
                box(f"goods {i} {x}", (x * width, -.03, .09 + .6 * i), (w * width, .34, h), c, .02)


def chair(name, at=None, color="accent", **place):
    """who sits on it looks to its front"""
    with thing(name, at, color=color, **place):
        _chair(color)


def _chair(color):
    box("seat", (0, 0, .42), (.56, .54, .08), color, .03)
    box("back", (0, .27, .5), (.54, .07, .55), color, .03)
    for x in (-1, 1):
        for y in (-1, 1):
            cylinder(f"leg {x} {y}", (x * .23, y * .21), .025, .42, "mid", round=.005)


def _face(t, w, h, picture, y=-.001):
    """a lit surface, w wide and h high, that looks to the front; its lower edge is at height 0"""
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((-w / 2, y, 0), (w / 2, y, 0), (w / 2, y, h), (-w / 2, y, h))]
    f = bm.faces.new(v)
    uv = bm.loops.layers.uv.new("uv")
    for loop, at in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = at
    o = _mesh(bm, "screen", smooth=False)
    o.data.materials.append(_screen(picture))
    return o


def laptop(name, at=None, color="mid", picture=None, **place):
    """1 wide; picture="images/app.png" is shown on its screen (16:10)"""
    with thing(name, at, color=color, **place) as t:
        box("base", (0, 0), (1, .68, .045), color, .02)
        box("keys", (0, .05, .045), (.86, .34, .006), "ink-2", .002)
        box("pad", (0, -.24, .045), (.3, .14, .004), "line", .001)
        lid = _empty("lid", t.root, (0, .33, .045))
        lid.rotation_euler.x = math.radians(-14)
        t.hinge = (lid, 0, 90, -14, 1)
        for w, h, y0, y1, z, c in ((1, .66, -.018, .018, 0, color), (.93, .58, -.022, -.012, .04, "accent-fill")):
            o = _solid(rounded([(-w / 2, z), (w / 2, z), (w / 2, z + h), (-w / 2, z + h)], .03, 5), y0, y1, "y")
            o.parent = lid
            o.data.materials.append(paint(c))
        if picture:
            o = _face(t, .93, .58, picture, -.024)
            o.parent, o.location.z = lid, .04
        else:
            for i, w in enumerate((.42, .72, .72, .5)):
                o = _solid([(-.38, .5 - i * .12), (-.38 + w, .5 - i * .12), (-.38 + w, .55 - i * .12), (-.38, .55 - i * .12)], -.026, -.02, "y")
                o.parent = lid
                o.data.materials.append(paint("accent" if i == 0 else "mid"))


def phone(name, at=None, color="ink", picture=None, chat=False, **place):
    """2 high, on a stand; picture="images/app.png" is shown on its screen (9:19), chat=True shows a conversation"""
    with thing(name, at, color=color, **place) as t:
        t.front = True
        cylinder("stand", (0, .05), .42, .06, "white")
        for w, h, y0, y1, c, z in ((1, 1.98, -.06, .06, color, .06), (.9, 1.86, -.066, -.05, "accent-fill", .12)):
            o = _solid(rounded([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], .13, 8), y0, y1, "y", .015 if c == color else 0, 3)
            o.parent, o.location.z = t.root, z
            o.data.materials.append(paint(c))
        if picture:
            o = _face(t, .86, 1.78, picture, -.07)
            o.parent, o.location.z = t.root, .16
        else:
            page = [(0, .66, .12, 1.62, "accent"), (0, .66, .07, 1.4, "mid"), (0, .48, .07, 1.24, "mid"), (0, .66, .24, .3, "accent")]
            talk = [(-.09, .5, .2, 1.58, "white"), (.09, .5, .2, 1.3, "accent"), (-.09, .5, .2, 1.02, "white"), (.14, .4, .2, .74, "accent")]
            for x, w, h, z, c in talk if chat else page:
                o = _solid(rounded([(x - w / 2, 0), (x + w / 2, 0), (x + w / 2, h), (x - w / 2, h)], h * .3, 4), -.075, -.06, "y")
                o.parent, o.location.z = t.root, z
                o.data.materials.append(paint(c))


def paper(name, at=None, color="accent", lying=False, **place):
    """a page with lines, 1.3 high; `color` is that of its heading"""
    w, h, d = .95, 1.28, .035
    with thing(name, at, color=color, **place) as t:
        page = _empty("page", t.root)
        if lying:
            page.location, page.rotation_euler.x = (0, -h / 2, d / 2 + .003), math.radians(-90)
        for x0, x1, z0, z1, y0, y1, c in [(-w / 2, w / 2, 0, h, -d / 2, d / 2, "white"), (-.33, .17, h - .25, h - .16, -d / 2 - .01, 0, color)] + [(-.33, -.33 + l, h - .43 - .17 * i, h - .38 - .17 * i, -d / 2 - .01, 0, "mid") for i, l in enumerate((.64, .64, .64, .4))]:
            o = _solid(rounded([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], .06 if c == "white" else .01, 5), y0, y1, "y")
            o.parent = page
            o.data.materials.append(paint(c))


def stack(name, at=None, sheets=6, color="accent", **place):
    """papers on a pile"""
    with thing(name, at, color=color, **place):
        for i in range(sheets):
            box(f"sheet {i}", (0, 0, i * .05), (.72, .96, .036), "white", .004, facing=((i * 37) % 11 - 5) * 1.6)
        for i, (w, y) in enumerate(((.5, .3), (.5, .16), (.5, .02), (.32, -.12))):
            box(f"line {i}", ((w - .5) / 2, y, sheets * .05 - .014), (w, .05, .006), color if i == 0 else "mid", .001, facing=(((sheets - 1) * 37) % 11 - 5) * 1.6)


def folder(name, at=None, color="yellow", **place):
    """an open folder with two sheets in it, 1.5 wide"""
    with thing(name, at, color=color, **place) as t:
        back = rounded([(-.75, 0), (.75, 0), (.75, 1.02), (-.1, 1.02), (-.2, 1.16), (-.66, 1.16), (-.75, 1.06)], [.05, .05, .07, .04, .05, .06, .05], 5)
        front = rounded([(-.75, 0), (.75, 0), (.75, .84), (-.75, .84)], .06, 5)
        for outline, y, c, tilt, thick in ((back, .1, color, -6, .05), ([(-.6, .1), (.5, .1), (.5, 1.2), (-.6, 1.2)], .03, "white", -3, .02), ([(-.45, .1), (.62, .1), (.62, 1.1), (-.45, 1.1)], -.03, "white", 2, .02), (front, -.09, color, 13, .05)):
            o = _solid(outline, -thick / 2, thick / 2, "y", .012, 2)
            o.parent, o.location.y, o.rotation_euler.x = t.root, y, math.radians(tilt)
            o.data.materials.append(paint(c))


def database(name, at=None, color="accent", **place):
    """three discs on each other, 1 high"""
    with thing(name, at, color=color, **place):
        for i in range(3):
            cylinder(f"disc {i}", (0, 0, i * .35), .5, .29, "white", round=.05)
            if i < 2:
                cylinder(f"gap {i}", (0, 0, .27 + i * .35), .44, .1, color)


def drop(name, at=None, color="yellow", h=1.2, **place):
    """a drop that stands on its round end: fuel, data, water"""
    with thing(name, at, color=color, **place) as t:
        n = 60
        o = _turned([(0, 0)] + [(h * .52 * math.sin(math.pi * i / n) * math.cos(math.pi * i / n / 2) ** 1.25, h * (.5 - .5 * math.cos(math.pi * i / n))) for i in range(1, n)] + [(0, h)])
        o.parent = t.root
        o.data.materials.append(paint(color, "gloss"))


def tree(name, at=None, color="#cfd6d2", **place):
    with thing(name, at, color=color, **place):
        cylinder("trunk", (0, 0), .07, .8, "mid", round=.01)
        ball("leaves", (0, 0, .55), .62, color)


def flag(name, at=None, color="accent", h=2.7, **place):
    with thing(name, at, color=color, **place) as t:
        cylinder("pole", (0, 0), .05, h, "ink", round=.01)
        cylinder("foot", (0, 0), .27, .06, "ink")
        o = _solid([(.03, h - .04), (.03, h - 1.02), (1.4, h - .53)], -.03, .03, "y", .012, 2)
        o.parent = t.root
        o.data.materials.append(paint(color))


def bake():
    """turns bevels and cuts into plain meshes, so that a moved thing costs nothing, and notes what belongs to every thing"""
    bpy.context.view_layer.update()
    view, scene = bpy.context.evaluated_depsgraph_get(), bpy.context.scene
    for o in [o for o in scene.objects if o.type == "MESH" and o.modifiers]:
        data = bpy.data.meshes.new_from_object(o.evaluated_get(view), preserve_all_data_layers=True, depsgraph=view)
        o.modifiers.clear()
        o.data = data
    for o in [o for o in scene.objects if "cutter" in o]:      # a mark of our own: a part of a thing may well be called so
        bpy.data.objects.remove(o)
    for t in THINGS.values():
        if not t.inside:
            _apart(t)
    bpy.context.view_layer.update()
    for t in THINGS.values():
        t.meshes = [o for o in _under(t.root) if o.type in ("MESH", "CURVE", "FONT")]
        if not t.meshes:
            raise Mistake(f'the thing "{t.name}" is empty: build something inside `with thing("{t.name}")`')
        back = t.root.matrix_world.inverted()
        corners = [back @ o.matrix_world @ Vector(c) for o in t.meshes for c in o.bound_box]
        t.box = [[f(c[i] for c in corners) for i in (0, 1, 2)] for f in (min, max)]      # lowest and highest corner, in its own space
        t.top = _top(t, back)


def _apart(t):
    """Two surfaces in the same place come out black, or as stripes. So every part is a hair larger than the parts built before it,
    and a thing that may go through others lies a little higher and nearer to the viewer than those built before it."""
    for n, o in enumerate(sorted((o for o in _under(t.root) if "built" in o), key=lambda o: o["built"])):
        del o["built"]      # done
        v = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        middle, size = (v.min(0) + v.max(0)) / 2, v.max(0) - v.min(0)
        o.data.vertices.foreach_set("co", ((v - middle) * (1 + .0008 * min(n, 60) / np.maximum(size, .001)) + middle).ravel())
    if t.over:
        up = Matrix.Rotation(-math.radians(t.turn), 3, "Z") @ Vector((0, -.02, .02)) * t.over / t.scale
        for o in t.root.children:
            o.location += up
        t.over = 0


def _top(t, back):
    """the point of a thing that a label holds on to: on its surface, near the middle of what is highest"""
    low, high = t.box[0][2], t.box[1][2]
    solid = [(o, back @ o.matrix_world) for o in t.meshes if o.type == "MESH"]
    tops = [p for o, m in solid for p in (m @ v.co for v in o.data.vertices) if p.z > high - max(.04, .05 * (high - low))]
    if not tops:
        return Vector([(t.box[0][i] + t.box[1][i]) / 2 for i in (0, 1)] + [high])
    middle, hits = sum(tops, Vector()) / len(tops), []
    for o, m in solid:
        there = m.inverted()
        found, place, *_ = o.ray_cast(there @ Vector((middle.x, middle.y, high + 1)), there.to_3x3() @ Vector((0, 0, -1)))
        if found:
            hits.append(m @ place)
    best = max(hits, key=lambda p: p.z, default=None)
    if best is None or best.z < high - .15 * (high - low):      # between two horns or into an open box: the nearest high point then
        best = min((p for p in tops if p.z > high - .01), key=lambda p: (p - middle).length, default=middle)
    return best


def fresh(folder=".", colors=None, fonts=None):
    """an empty world"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for store in (THINGS, _open, _paints, _fonts):
        store.clear()
    FOLDER.clear()
    FOLDER.update(path=folder, fonts=fonts)
    for k, v in (colors or {}).items():
        name = "white" if k == "card" else k
        if name in COLORS and not _code(v):
            raise Mistake(f'the color "{k}" is {v!r}; write it as a code such as "#0b7285"')
        COLORS[name] = v
