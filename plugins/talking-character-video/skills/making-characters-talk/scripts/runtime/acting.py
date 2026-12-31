"""What a scene file uses: from acting import *

A scene file says who is there, what is said, who does what when, which letters appear, and what the camera shows. There are no pictures to
count and no loops: everything that happens has a time in seconds of the film, best taken from the voice: v.word("새해").

A film that begins with an image has an empty world. image_camera() puts the camera where the image was seen from; ground(), at_depth() and
metres() then turn places of the image into places of the world, so that everything built there stands where the image has it.
"""
import json
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import characters
import mouth
import places
import shapes
import stage
import things
from words import FONT, Letters, pop, times_in, written

__all__ = ["film", "voice", "robot", "animal", "figure", "hand_in_hand", "letters", "camera", "confetti", "hearts", "sparks", "image_camera", "image_sky", "ground", "at_depth", "metres", "moves", "falls", "flutters", "hangs", "pinned", "written", "there", "ease", "along"]
SIZES = dict(upright=(1080, 1920), square=(1080, 1080), wide=(1920, 1080))
FPS = 30
VIEWS = ("wide", "whole", "half", "face")


class Mistake(SystemExit):
    """something in the scene file that cannot work; said in one line"""


# ---------- curves ----------

def ease(t, a, b):
    """0 before a, 1 after b, soft at both ends"""
    x = min(1., max(0., (t - a) / max(b - a, 1e-6)))
    return x * x * (3 - 2 * x)


def there(t, a, b, rise=.35, fall=.40):
    """0, then 1 between a and b, then 0 again"""
    rise, fall = min(rise, (b - a) / 2), min(fall, (b - a) / 2)
    return ease(t, a, a + rise) * (1 - ease(t, b - fall, b))


def mix(p, q, k):
    return tuple(a + (b - a) * k for a, b in zip(p, q))


def along(*keys):
    """a value, or a point, that goes softly through what you write down: along((0, 0), (1.2, -12), (3, 5))(t) is 0 at first, -12 at second 1.2 and 5 from second 3 on"""
    keys = sorted(((float(a), v) for a, v in keys), key=lambda k: k[0])

    def f(t):
        for (a, p), (b, q) in zip(keys, keys[1:]):
            if t < b:
                k = ease(t, a, b)
                return mix(p, q, k) if isinstance(p, (tuple, list)) else p + (q - p) * k
        return keys[-1][1]
    return f


def jump(t, a, d, h):
    """(height, squash) of a jump that leaves the ground at a and comes down d later: crouch, stretch, land, settle"""
    if a - .16 < t < a:
        return 0., .10 * math.sin(math.pi * (t - a + .16) / .16)
    if a <= t < a + d:
        u = (t - a) / d
        return 4 * h * u * (1 - u), -.07 * math.sin(math.pi * u)
    if a + d <= t < a + d + .6:
        u = t - a - d
        return 0., .15 * math.exp(-8 * u) * math.sin(19 * u)
    return 0., 0.


# ---------- the film ----------

def like(w, h):
    """(name of the nearest size, width, height) of a film with the form of this image: its short side becomes 1080"""
    for name, (a, b) in SIZES.items():
        if abs(math.log(w / h * b / a)) < .025:             # image tools do not hit 9:16 exactly
            return name, a, b
    k = 1080 / min(w, h)
    return "upright" if w / h < .8 else "wide" if w / h > 1.25 else "square", 2 * round(w * k / 2), 2 * round(h * k / 2)


class Film:
    """everything that the scene file said; there is one"""
    def __init__(self):
        self.ready = False
        self.scale, self.samples, self.processor, self.fast = 1., 32, False, False          # set by run.py

    def begin(self, place, size, seconds, color, music, cover, blur, image):
        if size and size not in SIZES:
            raise Mistake(f'size="{size}": use one of {", ".join(SIZES)}')
        if place and place not in places.PLACES:
            raise Mistake(f'place="{place}": use one of {", ".join(places.PLACES)}, or empty')
        shapes.fresh()
        self.size = size or "upright"
        self.w, self.h = SIZES[self.size]
        self.image = image and os.path.join(self.folder, image)
        if image:
            if not os.path.exists(self.image):
                raise Mistake(f'image="{image}" is not there: bring it in with film.py image PICTURE')
            i = bpy.data.images.load(self.image)
            if not size:
                self.size, self.w, self.h = like(*i.size)
            bpy.data.images.remove(i)
        self.ratio, self.length, self.music, self.cover, self.blur = self.w / self.h, seconds, music, cover, blur
        self.chip = stage.engine(round(self.w * self.scale / 2) * 2, round(self.h * self.scale / 2) * 2, self.samples, self.processor, self.fast)
        places.Place.ratio = self.ratio
        self.lens, self.eye = LENS, None                    # the eye: (where it is, where it looks), set by image_camera()
        self.place = places.PLACES[place](color) if place else places.Place()
        if not place:
            stage.sky("#dfe6f2", .6)                        # until the scene file makes its own light
        self.place.free, self.place.lit = self.free, self.lit
        self.camera = stage.Camera(self.w, self.h)
        self.actors, self.voices, self.words, self.views, self.effects = [], [], [], [], []
        self.faces, self.covered, self.pins, self.pairs = [], [], [], []
        self.ready = True

    @property
    def seconds(self):
        if self.length:
            return float(self.length)
        return round((max(v.stop for v in self.voices) + 2.2 if self.voices else 8.) * 2) / 2

    def finish(self):
        """after the scene file: letters that share a place take turns, and the first view is there from the start"""
        if not self.ready:
            raise Mistake("the scene file has to begin with film(...)")
        for i, l in enumerate(self.words):
            later = [m.start for m in self.words if m is not l and m.zone == l.zone and m.start > l.start]
            l.stop = min([l.stop or self.seconds + 1] + [a - .02 for a in later])
        if not self.views or min(v["at"] for v in self.views) > 0:
            self.views.append(dict(view="image" if self.eye else "whole", at=0., who=None, move=0.))
        self.views.sort(key=lambda v: v["at"])
        for v in self.views:
            v["shot"] = self.shot(v["view"], v["who"] or self.actors)
        if self.place.air:
            c, start, end, most = self.place.air
            here = -(self.eye[0].y if self.eye else self.views[0]["shot"][0].y)         # from the camera to the characters
            shapes.hazed(c, here + start, here + end, most)

    # ---------- the camera ----------
    def shot(self, view, who):
        """(where the camera stands, where it looks) so that these characters fill their part of the picture and the letters have room"""
        if isinstance(view, tuple):                         # a part of the image: straight on, in the direction from which the image was seen, until this part fills the picture
            l, r, b, t = view
            at, to = self.eye
            way, p = (to - at).normalized(), at_depth((l + r) / 2, (b + t) / 2)
            return p - way * ((p - at).dot(way) * max(r - l, t - b)), p
        if view == "image" or not who and self.eye:
            return self.eye
        if not who:
            return Vector((0, -5.6, 1.5)), Vector((0, 0, 1.2))
        # how much of the picture the characters fill, from which height on
        share, low = dict(upright=dict(whole=(.50, .13), half=(.58, .02), face=(.44, .07), wide=(.36, .12)), square=dict(whole=(.60, .06), half=(.66, .01), face=(.62, -.02), wide=(.46, .10)),
                          wide=dict(whole=(.66, .19), half=(.76, .01), face=(.76, -.02), wide=(.48, .22)))[self.size][view]
        floor = lambda a: self.place.height(*a.home)
        bottom = min(floor(a) + dict(whole=0., wide=0., half=a.f.build["hip"], face=a.f.build["neck"] - .06)[view] * a.f.size for a in who)
        top = max(floor(a) + a.f.tall for a in who)
        side = lambda a: a.f.size * (a.f.head_size[0] * 1.31 if view == "face" else a.f.fit((dict(whole=.54, wide=.64, half=.44)[view], 0, 0))[0])      # room for a hand that waves
        left, right = min(a.home[0] - side(a) for a in who), max(a.home[0] + side(a) for a in who)
        y = sum(a.home[1] for a in who) / len(who)
        H = max((top - bottom) / share, (right - left) / self.ratio / .94)
        d = H * self.lens / 36
        middle = bottom + (.5 - low) * H
        pitch = math.radians(dict(whole=2.6, wide=3.2, half=1.6, face=.4)[view])
        to = Vector(((left + right) / 2, y, middle))
        back = (self.eye[0] - self.eye[1]).normalized() if self.eye else Vector((0, -math.cos(pitch), math.sin(pitch)))      # an image is always seen from its own direction
        return to + d * back, to

    def look(self, t):
        """the camera at t: from view to view, and never quite still"""
        at, to = self.views[0]["shot"]
        at, to = at.copy(), to.copy()
        for v in self.views[1:]:
            k = ease(t, v["at"], v["at"] + v["move"]) if v["move"] > 0 else float(t >= v["at"])
            at, to = at.lerp(v["shot"][0], k), to.lerp(v["shot"][1], k)
        k = 1 - .030 * t / self.seconds                                     # comes slowly closer
        d = (at - to) * k
        d.x += .012 * d.length * math.sin(.45 * t)
        self.camera.aim(to + d, to, self.lens, blur=self.blur)
        return (to - (to + d)).length

    # ---------- one moment ----------
    def pose(self, t):
        far = self.look(t)
        self.faces, self.covered = [], []
        saying = [a for a in self.actors if a.speaking(t)]
        for a in self.actors:
            a.pose(t, [b for b in saying if b is not a])
        for p in self.pairs:
            p(t)
        bpy.context.view_layer.update()
        self.faces = [(a, a.f.head_place(), max(a.f.head_size) * a.f.size) for a in self.actors]
        near = min([far] + [(p - self.camera.at).length for _, p, _ in self.faces])
        self.near = max(.55 * near, near - .95)                             # letters stand in front of everybody
        if self.blur and (self.pins or any(l.shown(t) for l in self.words)):
            self.sharp(t, far)
        for l in self.words:
            l.pose(t, self.camera, self.letters_at(l))
            if l.shown(t):
                b = l.box(t, self.ratio)
                if b:
                    self.covered.append((l, b))
        for o, x, y, high in self.pins:
            o.matrix_basis = Matrix.LocRotScale(self.camera.point(x, y, self.near), (self.camera.o.rotation_euler.to_matrix() @ Matrix.Rotation(-math.pi / 2, 3, "X")).to_euler(), (high * self.camera.height(self.near),) * 3)
        self.place.move(t)
        for e in self.effects:
            e(t)
        bpy.context.view_layer.update()

    def letters_at(self, l):
        """how far away these letters stand: in front of everybody, and above the ground"""
        low = self.camera.point(.5, l.zone[2], 1.).z - self.camera.at.z         # how much a line of sight along their lower edge falls
        return min(self.near, .9 * (self.camera.at.z - .05) / -low) if low < 0 else self.near

    def sharp(self, t, s):
        """in a near view letters far in front of the faces would be as soft as the background. There they stand only as far in front as a body reaches under them, and the lens is closed as much as they need. s: where it is sharp"""
        dof, f = self.camera.o.data.dof, self.lens / 1000
        nearest = lambda: min([self.letters_at(l) for l in self.words if l.shown(t)] + [self.near] * bool(self.pins))
        soft = lambda: f / dof.aperture_fstop * f / (s - f) * abs(s - nearest()) / nearest() / .036         # how wide a point becomes, as a part of the height of the picture
        most = .0007
        if soft() <= most:
            return
        zones = [l.zone for l in self.words if l.shown(t)] + [(x - .1, x + .1, y - .1, y + .1) for _, x, y, _ in self.pins]
        n = .93 * s
        for a in self.actors:
            k = a.f.size
            for p, r in [(a.f.head_place(), 1.25 * max(a.f.head_size) * k), *((a.f.hand_place(w), .11 * k) for w in a.f.arm), *((a.f.waist.matrix_world @ Vector((0, 0, z)), .27 * k) for z in (0, .25)), (a.f.root.matrix_world @ Vector((0, 0, .2)), .22 * k)]:
                u, v, d = self.camera.seen(p)
                q = r / self.camera.height(max(d, .1))
                if any(l - q / self.ratio < u < e + q / self.ratio and b - q < v < o + q for l, e, b, o in zones):
                    n = min(n, d - r)
        self.near = max(self.near, n)
        dof.aperture_fstop *= max(1., soft() / most)

    def lit(self, p, t):
        """0 for a lamp behind letters, 1 elsewhere. It goes out before they come and on again after them"""
        u, v, _ = self.camera.seen(p)
        k = 1.
        for l in self.words:
            on = ease(t, l.start - .45, l.start - .05) * (1 - ease(t, l.stop - .05, l.stop + .35))
            if on > 0:
                x0, x1, y0, y1 = l.box(1e9, self.ratio)
                k = min(k, 1 - on * (1 - min(1., math.hypot(max(0., x0 - u, u - x1) * self.ratio, max(0., y0 - v, v - y1)) / .02)))
        return k

    def free(self, p, behind=False):
        """0 for a small thing in front of a face or of letters, 1 elsewhere: a snowflake on a mouth looks like a tooth. behind=True: also for one behind letters"""
        u, v, d = self.camera.seen(p)
        k = 1.
        for _, head, r in self.faces:
            a, b, far = self.camera.seen(head)
            if 0 < d < far:
                size = r / self.camera.height(far)
                k = min(k, max(0., math.hypot((u - a) * self.ratio, v - b) / size - 1.0) / .25)
        if behind or d < self.near + .2:
            for _, (l, r, b, o) in self.covered:
                k = min(k, max(0., math.hypot(max(0., l - u, u - r) * self.ratio, max(0., b - v, v - o))) / .03)
        return k


LENS = 65.
F = Film()


def film(place=None, size=None, seconds=None, color=None, music=None, cover=None, blur=.6, image=None):
    """image: the picture from which the film is built; the film takes its form, and the world is empty until the scene file builds it. Without an image:
    place: studio, meadow, snow, party, night. size: upright, square, wide. seconds: None ends 2.2 seconds after the voice.
    color: of the studio, the wall of the party, the ground of meadow and night. music: "box" (a quiet music box, calculated here) or a sound file. cover: the second that becomes the cover picture.
    Returns the place: its parts wide_ground, backdrop, far_hills and cloud help to build a world of your own"""
    F.begin(None if place == "empty" else place or (None if image else "studio"), size, seconds, color, music, cover, blur, image)
    return F.place


# ---------- from places of the image to places of the world ----------

def image_camera(horizon, feet, top, tall=1.4, lens=50.):
    """Puts the camera where the image was seen from. All are parts of the height of the image, from below: horizon: the line of the far ground, or the height at which lines
    meet that run away from the viewer; feet and top: of somebody who stands upright and is to be `tall` metres high. This one then stands at y = 0"""
    need_film()
    up = lambda y: math.atan((y - .5) * 36 / lens)
    low, high = math.tan(up(horizon) - up(feet)), math.tan(up(horizon) - up(top))
    if not feet < min(top, horizon):
        raise Mistake(f"image_camera(horizon={horizon}, feet={feet}, top={top}): the feet have to be lower than the top and the horizon")
    d = tall / (low - high)
    at = Vector((0, -d, d * low))
    F.eye, F.lens, F.horizon = (at, at + Vector((0, d, -d * math.tan(up(horizon))))), float(lens), horizon
    F.camera.aim(*F.eye, F.lens)                            # also while the world is built: F.camera.seen(point) tells where the image has it


def sight(x, y):
    """(where the eye is, the direction in which it sees this place of the image). The camera of the film stays as it is: this may be asked for every picture"""
    need_film()
    if not F.eye:
        raise Mistake("say first image_camera(...): without it nobody knows from where the image was seen")
    at, to = F.eye
    k = 36 / F.lens
    return at.copy(), (to - at).to_track_quat("-Z", "Y") @ Vector(((x - .5) * k * F.camera.ratio, (y - .5) * k, -1.))


def ground(x, y):
    """(x, y) in metres of the ground that the image shows here: where somebody stands whose feet are here"""
    at, way = sight(x, y)
    if way.z > -1e-4:
        raise Mistake(f"ground({x}, {y}): this lies above the horizon, there is no ground")
    p, h = at, 0.
    for _ in range(12):                                     # hills: the ground is where the ray meets its own height
        p = at + way * ((h - at.z) / way.z)
        h = F.place.height(p.x, p.y)
    return p.x, p.y


def at_depth(x, y, depth=0.):
    """the point of the world that the image shows here, if it is `depth` metres behind the place of image_camera (less than 0: in front of it)"""
    at, way = sight(x, y)
    return at + way * ((depth - at.y) / way.y)


def metres(wide, high=0., depth=0.):
    """(width, height) in metres of something that fills these parts of the width and height of the image, `depth` metres behind the place of image_camera"""
    a, b = at_depth(.5 - wide / 2, .5, depth), at_depth(.5 + wide / 2, .5, depth)
    at, to = F.eye
    return (b - a).length, high * (a - at).dot((to - at).normalized()) * 36 / F.lens


def image_sky(low=None, without=(), far=130.):
    """The sky of the image as a surface far away: its colors, the big clouds, the glow around the sun, softly and without what stands in front of it. The disc of the sun, birds and kites are things of their own.
    low: the height in the image at which the sky ends, None: at the horizon; what is below is hidden by hills and houses. without: parts of the image (left, right, bottom, top) that something big covers,
    a tree, a roof; letters, branches and other thin things are found without that. The colors come out as they are in the image, whatever the lamps do"""
    need_film()
    if not F.image or not F.eye:
        raise Mistake("image_sky(): needs film(image=...) and image_camera(...) before it")
    i = bpy.data.images.load(F.image)
    a = np.empty(i.size[0] * i.size[1] * 4, np.float32)
    i.pixels.foreach_get(a)
    a = a.reshape(i.size[1], i.size[0], 4)[::-1, :, :3]
    bpy.data.images.remove(i)
    c = places.sky_of(np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4), F.horizon if low is None else low, without)
    side, n = .35, 9                                        # wider than the image, because the camera moves
    X, Y = np.linspace(-side, 1 + side, n), np.linspace(-side, 1 + side, n)
    V = [at_depth(x, y, far) for y in Y for x in X]
    o = shapes.mesh("sky", V, shapes.grid_faces(n, n, False), shapes.shining("sky.image", c), uv=[(x, y) for y in Y for x in X])
    o.visible_shadow = False
    return o


def moves(fn):
    """something of the world that moves: fn(t) is called for every picture"""
    need_film()
    F.place.moving.append(fn)
    return fn


def falls(things, across=(-2.5, 2.5), deep=(-2.5, 8.), top=4., speed=(.3, .6), turn=False):
    """these things come down again and again, as snow, leaves or paper do; they keep away from faces and letters. turn=True: they tumble"""
    need_film()
    for o in things:
        o.visible_shadow = False
    f = places.Falling(things, (across, deep, top), speed, len(F.place.moving) + 1, turn)
    F.place.moving.append(lambda t: f.move(t, F.free))


def flutters(o, at, far=.10, ripples=1.2, speed=1., side=None):
    """wind in something soft: a flag, the tail of a kite, a ribbon, a curtain. at: where it is fastened, a point of its form as you built it, or two points for an edge, as of a flag at its pole.
    What lies there stays, the far end goes to and fro by `far` metres.
    ripples: how many waves lie on it. side: the direction in which it moves; None: square to its length, as the viewer sees it; (0, 1, 0), to and from the viewer, for a flag.
    At second 0 it is as you built it"""
    need_film()
    V = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", V)
    at = np.array(at, float).reshape(-1, 3)
    away = V.reshape(-1, 3) - at[0]
    if len(at) > 1:
        edge = (at[1] - at[0]) / np.linalg.norm(at[1] - at[0])
        away = away - np.outer(away @ edge, edge)
    end = away[np.linalg.norm(away, axis=1).argmax()]
    s = np.clip(away @ end / (end @ end), 0, 1)
    d = np.array(side or (-end[2], 0, end[0]), float)
    d /= np.linalg.norm(d) + 1e-9
    form = lambda f: d * (.5 * far * s ** 1.2 * f(2 * math.pi * ripples * s))[:, None]
    keys, w, p = shapes.bends(o, sin=form(np.sin), cos=form(np.cos)), 5.2 * speed, 1.3 * len(F.place.moving)

    def fly(t):
        keys["sin"].value, keys["cos"].value = math.cos(w * t + p) - math.cos(p), math.sin(p) - math.sin(w * t + p)
    F.place.moving.append(fly)


def world(o):
    """where a thing stands, also before Blender has reckoned it"""
    M = o.matrix_basis
    while o.parent:
        M, o = o.parent.matrix_basis @ o.matrix_parent_inverse @ M if o.parent_type == "OBJECT" else M, o.parent
    return M


def hangs(things, at, swing=1.):
    """what hangs at the clothes or the head of somebody: ribbons, a tassel, a braid, an earring. It stays plumb while the body bends and swings a little with every movement.
    things: one or several that hang on the same carrier, f.waist or f.head, built as they hang when nobody moves; at: the point from which they hang, in the frame of this carrier"""
    need_film()
    things = [things] if isinstance(things, bpy.types.Object) else list(things)
    carrier, up = things[0].parent, things[0].parent
    while up and up.parent:
        up = up.parent
    who = next((a for a in F.actors if a.f.root == up), None)
    if not who or any(o.parent != carrier for o in things):
        raise Mistake("hangs(): give things that all hang on f.waist, or all on f.head, of a character that is in the film")
    at, k = Vector(at), who.f.size
    e = shapes.empty(things[0].name + ".hangs", at, carrier)
    for o in things:
        o.matrix_parent_inverse = Matrix.Translation(-at) @ o.matrix_parent_inverse
        o.parent = e
    who.stand()
    rest, p, d = world(carrier).to_quaternion(), 1.7 * len(F.place.moving), .07

    def plumb(t):
        now = world(carrier).to_quaternion()
        q = now @ rest.inverted()
        around = Quaternion((q.w, 0, 0, q.z)) if abs(q.w) + abs(q.z) > 1e-6 else Quaternion()                  # what is left when it does not lean: the turn around the upright axis
        free = (now.inverted() @ around.normalized() @ rest).to_euler()
        S, Z = who.state(t)[0], who.state(t - d)[0]
        v = lambda q: (S[q] - Z[q]) / d
        a, x, y = math.radians(S["facing"]), *((b - c) / d / k for b, c in zip(S["at"], Z["at"]))
        ahead, aside = -(y * math.cos(a) - x * math.sin(a)), x * math.cos(a) + y * math.sin(a)                 # it lags behind, and flies up when the body comes down
        out = swing * (6 * max(0., -v("lift")) + .06 * abs(v("bow")) + .35 * (1 + math.sin(2.1 * t + p)))
        x, y = free.x, free.y + math.radians(swing * (.7 * math.sin(2.6 * t + p) + 7 * aside + .12 * v("lean") + .04 * v("tilt")))
        if at.y < -.02:                                     # in front of the body it swings to the front, never into the body; behind it to the back
            x = min(0., x) - math.radians(out - 5 * min(0., ahead))
        elif at.y > .02:
            x = max(0., x) + math.radians(out + 5 * max(0., ahead))
        e.rotation_euler = (x, y, free.z)
    F.place.moving.append(plumb)
    return e


def pinned(o, x, y, high=1.):
    """keeps a thing at its place of the picture, wherever the camera goes: a frame, an ornament in a corner, a logo of your own. One metre of it becomes `high` parts of the height of the picture"""
    need_film()
    F.pins.append((o, float(x), float(y), float(high)))
    return o


# ---------- the voice ----------

class Voice:
    """a recording with the times of its words; v.word("새해") is the second of the film in which it is said"""
    def __init__(self, path, at):
        if not os.path.exists(path):
            raise Mistake(f'{path} is not there: make it with film.py voice RECORDING --text "..."')
        self.path, self.at, self.data, self.said = path, float(at), json.load(open(path, encoding="utf-8")), False
        self.units = self.data["units"]
        self.sound = os.path.join(os.path.dirname(path) or ".", self.data["sound"])
        self.flat = [(c, i) for i, u in enumerate(self.units) for c in mouth.letters(u[0]).lower()]

    start = property(lambda self: self.at + self.units[0][1])
    stop = property(lambda self: self.at + self.units[-1][2])

    def find(self, text, n=1):
        """(first, last) unit of the n-th place where this is said"""
        want, have, at = mouth.letters(text).lower(), "".join(c for c, _ in self.flat), -1
        for _ in range(n):
            at = have.find(want, at + 1) if want else -1
            if at < 0:
                raise Mistake(f'"{text}" is not said in {os.path.basename(self.path)}{f" {n} times" if n > 1 else ""}. It says: {self.data["text"]}')
        return self.flat[at][1], self.flat[at + len(want) - 1][1]

    def word(self, text, n=1):
        """when this word begins"""
        return self.at + self.units[self.find(text, n)[0]][1]

    def end(self, text=None, n=1):
        """when this word ends; without a word, when the voice ends"""
        return self.at + self.units[self.find(text, n)[1]][2] if text else self.stop


def voice(path="voice.json", at=1.0):
    need_film()
    v = Voice(os.path.join(F.folder, path), at)
    F.voices.append(v)
    return v


def need_film():
    if not F.ready:
        raise Mistake("the scene file has to begin with film(...)")


# ---------- somebody who acts ----------

class Actor:
    """a character and everything it does. Every action begins at a second of the film; several may run at the same time"""
    def __init__(self, f, at, facing, hands=None, elbows=None, stands=None):
        self.f, self.home, self.facing, self.lines, self.acts, self.walk = f, (float(at[0]), float(at[1])), facing, [], [], []
        self.stands, self.elbows = stands or {}, elbows or {}
        self.name, g = f.name, np.random.default_rng(len(F.actors) * 7 + 11)
        self.p = g.uniform(0, 6.28, 8)
        self.blinks = np.cumsum(g.uniform(1.7, 4.2, 60)) - 1.2
        self.thing, self.held, self.loose, self.last = None, set(), {}, {}
        self.listens = True                     # turns to the one who speaks; False: you say with looks() or does() where it looks
        F.actors.append(self)
        if hands:                               # places of the world, for the body as it stands there
            back = self.stand()
            f.rest.update({w: tuple(back @ Vector(p)) for w, p in hands.items()})

    def stand(self):
        """puts the body as it stands before it does anything; returns what turns places of the world into places from its waist"""
        acts, self.acts = self.acts, []
        self.pose(0., [])
        self.acts = acts
        bpy.context.view_layer.update()
        return self.f.waist.matrix_world.inverted()

    def with_hands(self, what):
        if not self.f.arm:
            raise Mistake(f"{self.name}.{what}(): it has no arms. It can speak, look, nod, shake, bow, hop, dance, smile, be surprised and walk")

    def act(self, start, fn):
        self.acts.append((float(start), fn))
        self.acts.sort(key=lambda a: a[0])
        return self

    # ---------- speaking ----------
    def says(self, v, quote=None, hands=True):
        """speaks this voice, or only the quoted part of it. hands=False: the hands stay quiet"""
        v.said = True
        data = dict(v.data)
        a, b = v.find(quote) if quote else (0, len(v.units) - 1)
        units = v.units[a:b + 1]
        first, last = units[0][1], units[-1][2]
        loud = np.array(data["loud"], float)
        k = np.arange(len(loud)) / mouth.RATE
        loud = np.where((k > first - .12) & (k < last + .25), loud, 0)
        W, loud = mouth.track(dict(units=units, loud=loud))
        bell = np.exp(-.5 * (np.arange(-40, 41) / 12.) ** 2)
        calm = np.convolve(loud, bell / bell.sum())                               # the body follows words and phrases: if it followed every syllable, it would tremble. It begins 40 values before the voice
        breaks = [0] + [i for i in range(1, len(units)) if units[i][1] - units[i - 1][2] > .22] + [len(units)]
        parts = [(v.at + units[i][1], v.at + units[j - 1][2]) for i, j in zip(breaks, breaks[1:])]
        beats = [v.at + u[1] for i, u in enumerate(units) if i == 0 or u[3] != units[i - 1][3]]
        self.lines.append(dict(at=v.at, W=W, loud=loud, calm=calm, first=v.at + first, last=v.at + last, parts=parts, beats=beats, hands=hands))
        return self

    def speaking(self, t):
        return any(l["first"] - .1 < t < l["last"] + .1 for l in self.lines)

    # ---------- things to do ----------
    def waves(self, at, seconds=1.7, hand="R"):
        self.with_hands("waves")
        i = -1 if hand == "R" else 1

        def fn(t, S):
            k = there(t, at, at + seconds)
            self.arm(S, hand, ((.400 + .052 * math.sin(12.5 * (t - at))) * i, -.17, .57), k, (.8 * i, .3, -.5), alone=True, palm=(0, -1, .1), grip=0.)
            S["roll"] += 4 * i * k
            S["smile"] = max(S["smile"], .7 * k)
        return self.act(at, fn)

    def bows(self, at, seconds=1.7, deep=30):
        def fn(t, S):
            fold = there(t, at - .25, at + seconds + .2, .35, .40)
            k = ease(t, at, at + .36 * seconds) * (1 - ease(t, at + .62 * seconds, at + seconds))
            self.arm(S, "R", (-.020, -.305, .165), fold, (-.8, .3, -.5), palm=(0, 1, 0), grip=.15)
            self.arm(S, "L", (.022, -.330, .180), fold, (.8, .3, -.5), palm=(0, 1, 0), grip=.15)
            S["bow"] += deep * k
            S["nod"] += .42 * deep * k
            S["glad"] = max(S["glad"], ease(k, .25, .6))
            S["quiet"] = max(S["quiet"], fold)
        return self.act(at, fn)

    def hops(self, at, times=1, high=.12):
        def fn(t, S):
            for i in range(times):
                up, flat = jump(t, at + .18 + .56 * i, .36, high)
                S["lift"] += up
                S["squash"] += flat
                u = (t - at - .18 - .56 * i) / .36
                if 0 < u < 1:                           # in the air the knees bend and the feet hang behind, one a little more than the other
                    self.legs(S, 13 * math.sin(math.pi * u) ** .8)
            k = there(t, at, at + .56 * times + .35, .2, .3)
            for w, i in (("R", -1), ("L", 1)):
                self.arm(S, w, (.37 * i, -.12, .36), k, (1. * i, .1, -.3), palm=(0, -.3, -1), grip=.15)
            S["glad"] = max(S["glad"], k)
            S["smile"] = max(S["smile"], k)
        return self.act(at, fn)

    def cheers(self, at, seconds=1.6):
        self.with_hands("cheers")
        def fn(t, S):
            k = there(t, at, at + seconds, .28, .4)
            for w, i in (("R", -1), ("L", 1)):
                self.arm(S, w, (.355 * i, -.12, .60 + .035 * math.sin(11 * (t - at) + i)), k, (1. * i, .2, -.2), palm=(-.3 * i, -1, 0), grip=.05, needs=True)
            S["glad"], S["smile"], S["nod"] = max(S["glad"], k), max(S["smile"], k), S["nod"] - 6 * k
            S["lift"] += .030 * k * abs(math.sin(5.5 * (t - at)))
        return self.act(at, fn)

    def claps(self, at, seconds=1.6):
        self.with_hands("claps")
        def fn(t, S):
            k = there(t, at, at + seconds)
            gap = .034 + .105 * abs(math.sin(math.pi * (t - at) / .27))
            for w, i in (("R", -1), ("L", 1)):
                self.arm(S, w, (gap * i, -.335, .30), k, (1. * i, .2, -.4), palm=(-i, 0, 0), grip=.05, needs=True)
            S["glad"], S["smile"] = max(S["glad"], k), max(S["smile"], k)
        return self.act(at, fn)

    def points(self, at, seconds=1.4, to="up", hand=None):
        """to: up, left, right (of the picture), viewer, or another character"""
        self.with_hands("points")
        if isinstance(to, Actor):
            to = "left" if to.home[0] < self.home[0] else "right"
        if to not in ("up", "left", "right", "viewer"):
            raise Mistake(f'points(to="{to}"): use up, left, right, viewer or a character')
        hand = hand or ("L" if to == "right" else "R")
        i = -1 if hand == "R" else 1
        way = dict(up=(.42 * i, -.30, .85), left=(-1., -.25, .10), right=(1., -.25, .10), viewer=(.10 * i, -1., .10))[to]
        n = math.sqrt(sum(x * x for x in way))
        spot = [s * (i if j == 0 else 1) + .375 * x / n for j, (s, x) in enumerate(zip(characters.SHOULDER, way))]
        palm = (0, -1, 0) if to == "up" else (0, 0, -1)

        def fn(t, S):
            k = there(t, at, at + seconds, .28, .38)
            self.arm(S, hand, spot, k * (1 + .03 * math.sin(9 * (t - at))), (.8 * i, .4, -.5), alone=True, palm=palm, grip=.8)
            S["first" + hand] = k
            S["turn"] += dict(left=-20, right=20).get(to, 0) * k
            S["nod"] -= (9 if to == "up" else 0) * k
            S["brows"] += .5 * k
        return self.act(at, fn)

    def looks(self, at, seconds=1.4, to="viewer"):
        """turns the head. to: left, right (of the picture), up, down, viewer, or another character"""
        if isinstance(to, Actor):
            to = "left" if to.home[0] < self.home[0] else "right"
        if to not in ("left", "right", "up", "down", "viewer"):
            raise Mistake(f'looks(to="{to}"): use left, right, up, down, viewer or a character')

        def fn(t, S):
            k, eyes = there(t, at, at + seconds, .30, .40), 22 * there(t, at - .06, at + seconds - .1, .16, .30)         # the eyes go first
            S["turn"] += dict(left=-27, right=27).get(to, 0) * k
            S["nod"] += dict(up=-13, down=13).get(to, 0) * k
            S["gaze"] = mix(S["gaze"], (dict(left=-eyes, right=eyes).get(to, 0), dict(up=eyes, down=-eyes).get(to, 0)), min(1., eyes))
            S["quiet"] = max(S["quiet"], k)
        return self.act(at, fn)

    def nods(self, at, times=2):
        def fn(t, S):
            if at < t < at + .42 * times:
                S["nod"] += 9 * math.sin(math.pi * ((t - at) / .42 % 1)) ** 2
        return self.act(at, fn)

    def shakes(self, at, times=2):
        def fn(t, S):
            S["turn"] += 13 * math.sin(2 * math.pi * (t - at) / .50) * there(t, at, at + .50 * times, .12, .15)
        return self.act(at, fn)

    def smiles(self, at, seconds=1.5):
        """eyes shut with joy"""
        def fn(t, S):
            k = there(t, at, at + seconds, .20, .25)
            S["glad"], S["smile"] = max(S["glad"], k), max(S["smile"], .9 * k)
        return self.act(at, fn)

    def is_surprised(self, at, seconds=1.2):
        def fn(t, S):
            k = there(t, at, at + seconds, .12, .35)
            S["wide"], S["oh"] = max(S["wide"], k), max(S["oh"], .8 * k)
            S["squash"] -= .05 * k
            for w, i in (("R", -1), ("L", 1)):
                self.arm(S, w, (.26 * i, -.24, .22), k, (1. * i, .3, -.5), palm=(0, -1, 0), grip=0.)
        return self.act(at, fn)

    def dances(self, at, seconds=2.4, beat=.50):
        """swings from side to side with its arms"""
        def fn(t, S):
            k, q = there(t, at, at + seconds), math.sin(math.pi * (t - at) / beat)
            S["lean"] += 5 * q * k
            S["tilt"] -= 6 * q * k
            S["roll"] += 7 * q * k
            S["lift"] += .025 * k * abs(q)
            self.arm(S, "R", (-.33, -.18, .22 + .15 * q), k, (-1., .2, -.4))
            self.arm(S, "L", (.33, -.18, .22 - .15 * q), k, (1., .2, -.4))
            S["glad"], S["smile"] = max(S["glad"], k), max(S["smile"], .8 * k)
        return self.act(at, fn)

    def walks(self, at, seconds, start):
        """comes from start=(x, y) to its place; start may lie outside of the picture"""
        start = (float(start[0]), float(start[1]))
        self.walk.append((float(at), float(seconds), start))
        way = math.hypot(self.home[0] - start[0], self.home[1] - start[1])
        steps = max(2, round(way / (.24 * self.f.size * self.f.build["hip"] / characters.BUILD["hip"])))

        def fn(t, S):
            k = ease(t, at, at + seconds)
            S["at"] = mix(start, self.home, k)
            go = there(t, at - .1, at + seconds, .15, .25)
            q = math.pi * steps * k
            S["step"] = (24 * math.sin(q) * go, -24 * math.sin(q) * go)
            S["knee"] = tuple(38 * max(0., i * math.cos(q)) * go for i in (-1, 1))          # the leg that comes forward is bent
            S["lift"] += .018 * abs(math.cos(q)) * go
            S["facing"] += math.degrees(math.atan2(self.home[0] - start[0], -(self.home[1] - start[1]))) * .75 * go
            self.arm(S, "R", (-.265, -.05 - .13 * math.sin(q), .02), go)
            self.arm(S, "L", (.265, -.05 + .13 * math.sin(q), .02), go)
            S["roll"] += 2.5 * math.sin(q) * go
        self.acts.insert(0, (-1e9, fn))
        return self

    def holds(self, what="gift", start=0., stop=None, wide=None, hand=None, **colors):
        """gift, flowers, card or heart, in both hands from start to stop. Or a thing of your own, an object that carries its parts and stands where it is held; the hands are then at
        their places of figure(hands=...), or in front of the belly, `wide` metres apart. hand="R" or "L": only this one holds it, and it goes where the hand goes"""
        self.with_hands("holds")
        if isinstance(what, bpy.types.Object):
            e, M = what, self.stand() @ what.matrix_world
            e.parent = self.f.waist
            e.matrix_parent_inverse.identity()
            e.matrix_basis = M
            home, _, size = M.decompose()
        elif what in things.HOLD:
            e, w = things.HOLD[what](f"{self.name}.{what}", self.f.waist, **colors)
            k = self.f.long
            home, size, wide = Vector((0, -.335 * k, .085 * k + self.f.shoulder.z - characters.SHOULDER[2] * k)), Vector((k,) * 3), wide or w * k
        else:
            raise Mistake(f'holds("{what}"): use one of {", ".join(things.HOLD)}, or an object of your own')
        if hand and hand not in ("R", "L"):
            raise Mistake(f'holds(hand="{hand}"): use R, the right hand of the character, or L')
        self.stand()
        self.thing = dict(e=e, home=home, size=size, wide=wide, start=float(start), stop=stop, hand=hand, off=self.f.arm[hand]["hand"].matrix_basis.inverted() @ home if hand else None)
        self.acts.insert(0, (-1e8, self.keep))
        return self

    def keep(self, t, S):
        a, b = self.thing["start"], self.thing["stop"]
        S["held"] = ease(t, a - .3, a) * (1 - (ease(t, b, b + .3) if b is not None else 0))

    def gives(self, at, seconds=1.8):
        """holds the thing out to the viewer"""
        if not self.thing:
            raise Mistake(f"{self.name}.gives(): it holds nothing; say first {self.name}.holds(...)")

        def fn(t, S):
            k = there(t, at, at + seconds, .40, .45)
            S["pushed"] = max(S["pushed"], k)
            S["bow"] += 7 * k
            S["smile"] = max(S["smile"], .7 * k)
        return self.act(at, fn)

    def sends_hearts(self, at, seconds=2.0, color="coral"):
        self.with_hands("sends_hearts")

        def fn(t, S):
            k, open_ = there(t, at, at + seconds, .30, .45), ease(t, at + .25, at + .70)
            for w, i in (("R", -1), ("L", 1)):
                self.arm(S, w, mix((.035 * i, -.33, .27), (.21 * i, -.36, .34), open_), k, (1. * i, .2, -.5), palm=(-.4 * i, 0, 1), grip=.1, needs=True)
            S["glad"], S["smile"] = max(S["glad"], k * (1 - open_)), max(S["smile"], .8 * k)
        h = things.Hearts(f"{self.name}.hearts{len(F.effects)}", at + .3, seconds, color)
        F.effects.append(lambda t: h.pose(t, self.f.waist.matrix_world @ Vector((0, -.2, .25)), lambda p: F.free(p, True)))
        return self.act(at, fn)

    def does(self, at, fn):
        """anything else: fn(t, S) changes what is in S for the time t, see references/acting.md"""
        return self.act(at, fn)

    def plays(self, **ways):
        """what it does all through the film, written down by the second, every part of the body for itself: plays(turn=[(0, 0), (1.2, -12), (3, 5)], smile=[(0, .2), (2, .8)]).
        Angles, lift and squash are added to how it stands and to its gestures; smile, glad, wide, brows and oh are the values themselves; R, L: metres by which a hand leaves its place"""
        values, added = ("smile", "glad", "wide", "brows", "oh"), TURNS + ("lift",)
        if set(ways) - set(values + added + ("R", "L")):
            raise Mistake(f'{self.name}.plays({", ".join(sorted(set(ways) - set(values + added + ("R", "L"))))}=...): use {", ".join(added + values)}, R, L')
        if self.f.arm == {} and set(ways) & {"R", "L"}:
            self.with_hands("plays")
        ways = {q: w if callable(w) else along(*w) for q, w in ways.items()}

        def fn(t, S):
            for q, w in ways.items():
                S[q] = w(t) if q in values else S[q] + w(t) if q in added else tuple(a + b for a, b in zip(S[q], w(t)))
        return self.act(-1e7, fn)

    def legs(self, S, k):
        """bends the legs in the air: k degrees in the hip, about four times as much in the knee. On four legs it stretches"""
        if self.f.knee:
            S["step"], S["knee"] = (S["step"][0] - k, S["step"][1] - .74 * k), (S["knee"][0] + 3.8 * k, S["knee"][1] + 2.8 * k)
        elif self.f.hind:
            S["step"] = tuple(s - .9 * k for s in S["step"])

    # ---------- all of it together ----------
    def arm(self, S, w, to, k, elbow=None, alone=False, palm=None, grip=None, needs=False):
        """brings a hand to a place, given for the ready-made build. alone=True: a gesture of one hand, it may let go of what both hands hold. palm: where the palm looks to; grip: 0 open, 1 a fist.
        needs=True: nothing without this hand, so it lets go of the hand of somebody else"""
        if k > 0 and self.f.arm and (w not in self.held or alone or needs):
            S["loose" + w] = max(S["loose" + w], k)
            S[w] = mix(S[w], self.f.fit(to), k)
            if alone:
                S["alone" + w] = max(S["alone" + w], k)
            for what, v in (("elbow", elbow), ("palm", palm)):
                if v:
                    S[what + w] = mix(S[what + w], v, k)
            if grip is not None:
                S["grip" + w] += (grip - S["grip" + w]) * min(1., k)

    def state(self, t, others=()):
        """(what every part of the body does at t, the mouth), without moving anything"""
        f, p, sin = self.f, self.p, math.sin
        wave = lambda i, speed, much: much * sin(2 * math.pi * speed * t + p[i])
        S = dict(at=self.home, lift=0., facing=self.facing + wave(0, .11, 1.5), lean=0., squash=wave(1, .42, .006), bow=0., twist=wave(2, .19, 1.4), tilt=wave(3, .23, .9), nod=wave(4, .31, 1.1), turn=wave(5, .13, 2.6),
                 roll=wave(6, .17, 1.8), R=f.rest["R"], L=f.rest["L"], elbowR=self.elbows.get("R", (-.6, .75, -.45)), elbowL=self.elbows.get("L", (.6, .75, -.45)), palmR=(1., .25, 0.), palmL=(-1., .25, 0.), gripR=.35, gripL=.35, firstR=0., firstL=0.,
                 gaze=(0., 0.), glad=0., wide=0., brows=.15, smile=0., oh=0., quiet=0., aloneR=0., aloneL=0., looseR=0., looseL=0., step=(0., 0.), knee=(0., 0.), held=0., pushed=0.)
        for q, v in self.stands.items():                        # how it stands when it does nothing
            S[q] = S[q] + v if q in TURNS else v
        S["R"], S["L"] = [(x, y - .008 * sin(1.3 * t + p[7]), z + .006 * sin(1.7 * t + p[0] + i)) for i, (x, y, z) in enumerate((S["R"], S["L"]))]
        m, says = {}, 0.
        for l in self.lines:                                    # speaking: the mouth, a nod on every word, the hands go along
            i = (t - l["at"] + .045) * mouth.RATE               # the mouth is a little ahead of the sound, as with people
            v = float(np.interp(i + 40, np.arange(len(l["calm"])), l["calm"], 0, 0))
            beat = sum(math.exp(-((t - b - .07) / .075) ** 2) for b in l["beats"])
            S["nod"] += 3.0 * beat - 1.2 * v
            S["squash"] -= .010 * v
            S["brows"] += .25 * v
            S["beat"] = max(S.get("beat", 0.), beat)
            if 0 <= i < len(l["loud"]) - 1:
                j, k = int(i), i - int(i)
                w = l["W"][j] * (1 - k) + l["W"][j + 1] * k
                m = {q: float(v) for q, v in zip(mouth.KEYS, w)}
            for n, (a, b) in enumerate(l["parts"]):
                k = there(t, a - .25, b + .30, .35, .40)
                says = max(says, k)
                if l["hands"] and b - a > .5:
                    w, i = ("R", -1) if n % 2 == 0 else ("L", 1)
                    up = .035 * S.get("beat", 0.)
                    self.arm(S, w, ((.215 + .02 * sin(2.6 * t)) * i, -.315, .235 + up), k * .9, (.9 * i, .3, -.6), palm=(-.6 * i, -.3, .8), grip=.15)
                    if n % 3 == 2:
                        self.arm(S, "R", (-.215, -.315, .235 + up), k * .9, (-.9, .3, -.6), palm=(.6, -.3, .8), grip=.15)
                S["roll"] += (3.5 if n % 2 else -3.5) * k
            S["smile"] = max(S["smile"], .75 * there(t, l["last"] + .05, l["last"] + 1.7, .25, .5))
        if self.listens and others and not says:                # who listens looks at the one who speaks
            way = np.sign(others[0].home[0] - self.home[0])
            k = max(there(t, l["first"] - .1, l["last"] + .3, .5, .5) for l in others[0].lines)
            S["turn"] += 17 * way * k
            S["twist"] += 5 * way * k
            S["gaze"] = (14 * way * k, 0.)
        for _, fn in self.acts:
            fn(t, S)
        return S, m

    def pose(self, t, others):
        f, sin, (S, m) = self.f, math.sin, self.state(t, others)
        wave = lambda i, speed, much: much * sin(2 * math.pi * speed * t + self.p[i])
        if self.thing:
            h, k, out, j = self.thing, S["held"], S["pushed"], f.long
            on = Vector((0, -.045 * out, .115 * out + .004 * sin(1.7 * t))) * j
            for w, i in (("R", -1), ("L", 1)) if not h["hand"] else ():
                own = k * (1 - S["alone" + w])
                S[w] = mix(S[w], h["home"] + on + Vector((h["wide"] / 2 * i, .055 * j, .055 * j)) if h["wide"] else Vector(f.rest[w]) + on, own)
                S["elbow" + w], S["palm" + w] = mix(S["elbow" + w], self.elbows.get(w, (1. * i, .3, -.6)), own), mix(S["palm" + w], (-1. * i, 0., 0.), own)
                S["grip" + w] += (.45 - S["grip" + w]) * own
            if h["hand"]:
                S[h["hand"]] = Vector(S[h["hand"]]) + on * (1 - S["alone" + h["hand"]])
                S["grip" + h["hand"]] = max(S["grip" + h["hand"]], .75 * k)
            h["e"].location, h["e"].scale = h["home"] + on, h["size"] * max(k, .001)
        shut = max([0.] + [max(0., 1 - abs(t - x) / .075) for x in self.blinks])
        quiet = 1 - S["quiet"]
        total = sum(m.values())
        for q, v in (("smile", S["smile"]), ("O", S["oh"])):    # what is said comes before a smile
            m[q] = max(m.get(q, 0.), v * max(0., 1 - 1.6 * total))
        x, y = S["at"]
        f.pose(at=(x, y), lift=F.place.height(x, y) + S["lift"], facing=S["facing"], lean=S["lean"], squash=S["squash"], bow=S["bow"], twist=S["twist"] * quiet, tilt=S["tilt"], nod=S["nod"], turn=S["turn"], roll=S["roll"],
               R=S["R"], L=S["L"], elbowR=S["elbowR"], elbowL=S["elbowL"], palmR=S["palmR"], palmL=S["palmL"], gripR=S["gripR"], gripL=S["gripL"], firstR=S["gripR"] * (1 - S["firstR"]), firstL=S["gripL"] * (1 - S["firstL"]),
               eyes=1 - shut, glad=S["glad"], wide=S["wide"], brows=S["brows"], mouth=m, ears=(wave(1, .27, 4) + 16 * S["wide"], wave(2, .31, 4) + 16 * S["wide"]),
               tail=wave(3, .55, 9) + 14 * S["smile"] * sin(9 * t), step=S["step"], knee=S["knee"], gaze=S["gaze"])
        self.loose, self.last = {w: S["loose" + w] for w in "RL"}, {w: (S["elbow" + w], S["palm" + w]) for w in "RL"}
        if self.thing and self.thing["hand"]:                   # it stays where the hand grips it, and hangs down as before
            self.thing["e"].location = f.arm[self.thing["hand"]]["hand"].matrix_basis @ self.thing["off"]


TURNS = ("facing", "lean", "bow", "twist", "tilt", "nod", "turn", "roll", "squash")          # these are added to the small movements that are always there
STANDS = TURNS + ("smile", "glad", "wide", "brows", "oh", "palmR", "palmL", "gripR", "gripL", "step", "knee")


def dress(f, wears):
    for w in ([wears] if isinstance(wears, (str, tuple)) else wears or []):
        w, c = (w, None) if isinstance(w, str) else w
        if w not in characters.WEAR:
            raise Mistake(f'wears="{w}": use one of {", ".join(characters.WEAR)}, or (name, color)')
        characters.WEAR[w](f, *([c] if c else []))


def free_name(name):
    have = [a.name for a in F.actors]
    return name if name not in have else next(f"{name}{i}" for i in range(2, 99) if f"{name}{i}" not in have)


def robot(name="robot", at=(0, 0), facing=0, wears=None, **look):
    """look: clothes, shell, light, arms (colors), size, antenna. at: x to the right, y away from the viewer. facing: degrees, plus is to the right of the picture"""
    need_film()
    f = characters.Robot(free_name(name), **look)
    dress(f, wears)
    return Actor(f, at, facing)


def animal(kind="bear", at=(0, 0), facing=0, wears=None, name=None, **look):
    """kind: bear, rabbit, cat, dog, fox. look: clothes, trousers (colors), size, and every part of KINDS in characters.py: skin, ears, tail, ..."""
    need_film()
    f = characters.Animal(free_name(name or kind), kind, **look)
    dress(f, wears)
    return Actor(f, at, facing)


def figure(f, at=(0, 0), facing=0, wears=None, hands=None, elbows=None, **stands):
    """a character of your own: an object of a class made from characters.Figure. at: ground(x, y) of its feet in the image.
    How it stands when it does nothing: hands: dict(R=point, L=point), places of the world, as at_depth() gives them; elbows: the directions in which they point;
    turn, nod, roll (head), twist, tilt, bow (upper body), lean: degrees; smile, brows, gripR, gripL: 0 to 1; palmR, palmL: directions. Every gesture begins there and comes back"""
    need_film()
    if set(stands) - set(STANDS):
        raise Mistake(f'figure({", ".join(sorted(set(stands) - set(STANDS)))}=...): use {", ".join(STANDS)}')
    dress(f, wears)
    return Actor(f, at, facing, hands, elbows, stands)


def hand_in_hand(a, b):
    """these two hold hands from now on, whatever they do; who waves with this hand, claps or cheers lets go. Give both the place where the hands meet with figure(hands=...)"""
    left, right = (a, b) if a.home[0] < b.home[0] else (b, a)
    hands = (left, "L"), (right, "R")
    at = lambda q: q.f.root.matrix_basis @ q.f.waist.matrix_basis
    big = 0 if left.f.tall >= right.f.tall else 1
    for i, (q, w) in enumerate(hands):                      # the back of the bigger hand looks to the viewer, the smaller one lies behind it with its palm in it
        q.with_hands("hand_in_hand")
        q.held.add(w)
        for n, v in (("palm" + w, ((.35, 1., 0.) if w == "L" else (-.35, 1., 0.)) if i == big else (0., -1., .1)), ("grip" + w, .62 if i == big else .42)):
            q.stands.setdefault(n, v)
        q.stand()
    to = [at(q) @ Vector(q.f.rest[w]) for q, w in hands]
    middle = (to[0] + to[1]) / 2
    for _ in range(4 if (to[0] - to[1]).length < .03 else 0):           # one place for both: there the palms meet, the bigger one in front, wherever their arms come from
        half, short = [], []
        for i, (q, w) in enumerate(hands):
            a = q.f.arm[w]
            along = (at(q) @ a["hand"].matrix_basis).to_3x3() @ Vector((0, 0, 1))
            half.append(along * .050 * a["big"] + Vector((0, (.020 if i == big else -.020) * a["big"], 0)))          # from the wrist to there
            q.f.rest[w] = tuple(at(q).inverted() @ (middle - half[i]))
            q.stand()
            short.append(a["short"])
        if max(short) > .001:                               # an arm is too short to come there: they meet where it ends
            i = short.index(max(short))
            q, w = hands[i]
            middle = at(q) @ q.f.arm[w]["at"] + half[i]
    palm = lambda q, w: at(q) @ q.f.arm[w]["hand"].matrix_basis @ Vector((0, 0, .05 * q.f.arm[w]["big"]))
    apart = palm(left, "L") - palm(right, "R")              # how the two hands lie to each other

    def together(t):
        P = [palm(q, w) for q, w in hands]
        k = 1 - max(q.loose[w] for q, w in hands)
        middle, sides = (P[0] + P[1]) / 2, (apart / 2, -apart / 2)

        def go(i, to):
            """brings the palm there; returns how far from it it stays"""
            (q, w), to = hands[i], P[i].lerp(to, k)
            for _ in range(3):                              # a hand turns with its arm
                q.f.reach(w, at(q).inverted() @ (at(q) @ q.f.arm[w]["at"] + to - palm(q, w)), *q.last[w])
            return (palm(q, w) - to).length
        off = [go(i, middle + sides[i]) for i in (0, 1)]
        if max(off) > .001:                                 # an arm is too short to come so far, or its own body is in the way: the other one comes to its hand
            i = off.index(max(off))
            go(1 - i, palm(*hands[i]) - sides[i] + sides[1 - i])
    F.pairs.append(together)


# ---------- letters, camera, things that fly ----------

ZONES = dict(upright=dict(top=(.07, .93, .665, .895), bottom=(.07, .93, .025, .135), middle=(.07, .93, .40, .60)), square=dict(top=(.06, .94, .72, .95), bottom=(.06, .94, .03, .15), middle=(.06, .94, .40, .60)),
             wide=dict(top=(.08, .92, .80, .96), bottom=(.10, .90, .035, .165), left=(.04, .40, .34, .80), right=(.60, .96, .34, .80), middle=(.10, .90, .40, .60)))


def letters(text, at=None, until=None, where="top", color=None, edge=None, size=1., font=None, accent=None, bold=0., hops=None):
    """text: what stands there, or a voice: then its sentences one after the other. at: None takes the time from the voice, letter by letter.
    0 stands there complete from the first picture on; a list gives the second of every sign, without the blanks. Letters at the same place take turns by themselves. where: top, bottom, middle, in a wide film also left, right, or (left, right, bottom, top) in parts of the picture.
    accent: ("word", color), a part of it in another color. edge: the color of the thin rim, or "none". font: a font file; bold: .01 makes its lines clearly thicker, to come near to the letters of an image.
    hops: letters that stand there already hop when they are said: the second at which the first one does, or a list with one for every sign; "said": the voice says exactly these words"""
    need_film()
    if isinstance(text, Voice):
        return [letters(part, at, until, where, color, edge, size, font, accent if accent and accent[0] in part else None, bold, hops) for part in sentences(text.data["text"])]
    zone = ZONES[F.size].get(where) if isinstance(where, str) else tuple(where)
    if not zone:
        raise Mistake(f'letters(where="{where}"): use one of {", ".join(ZONES[F.size])}, or four numbers')
    times, n = None, len("".join(text.split()))
    if isinstance(at, (tuple, list)):
        times, at = [float(a) for a in at], float(at[0]) if at else 0.
        if len(times) != n:
            raise Mistake(f'letters("{text}", at=[...]): {len(times)} times for {n} signs')
    elif at is not None and at <= 0:
        at = -2.
    for v in F.voices if not times and (at is None or at >= 0) else ():
        used = [l.start for l in F.words]
        spoken = [(u[0], v.at + u[1]) for u in v.units]
        found = times_in(text, spoken)
        while found and any(abs(found[0] - u) < 1e-6 for u in used):        # said twice, shown twice: take the next one
            k = next(i for i, (_, a) in enumerate(spoken) if abs(a - found[0]) < 1e-6)
            spoken = spoken[k + 1:]
            found = times_in(text, spoken)
        if found and (at is None or abs(found[0] - at) < 1.2):
            times = found
            break
    if at is None and not times:
        raise Mistake(f'letters("{text}"): the voice does not say this, so it needs a time: at=...')
    l = Letters(f"letters{len(F.words)}", text, zone, F.ratio, min(times) if times else float(at), until, times, color or F.place.ink, edge or F.place.tint, .15 * size, font, accent, bold)
    if hops is not None:
        if hops == "said":
            found = [q for q in (times_in(text, [(u[0], v.at + u[1]) for u in v.units]) for v in F.voices) if q]
            if not found:
                raise Mistake(f'letters("{text}", hops="said"): the voice does not say exactly this; give the second at which they hop')
            hops = found[0]
        l.hops = [float(a) for a in hops] if isinstance(hops, (tuple, list)) else [float(hops) + .09 * i for i in range(n)]
        if len(l.hops) != n:
            raise Mistake(f'letters("{text}", hops=[...]): {len(l.hops)} times for {n} signs')
    F.words.append(l)
    return l


def sentences(text):
    """parts that can be read at a glance: broken at the signs, long ones once more in the middle"""
    import re
    out = []
    for s in re.findall(r"[^.,!?…。、！？\n]+[.,!?…。、！？]*", text):
        s = s.strip().rstrip(",.、。")
        if not mouth.letters(s):
            continue
        n = max(1, math.ceil(len(s) / 26))
        words, k = s.split(), 0
        for i in range(n):
            j = len(words) if i == n - 1 else min(len(words), k + math.ceil((len(words) - k) / (n - i)))
            if j > k:
                out.append(" ".join(words[k:j]))
            k = j
    return out


def camera(view="whole", at=0., who=None, move=1.3):
    """view: wide, whole, half, face, and image: as the image shows it. (left, right, bottom, top): the part of the image that is to fill the picture, from 0 to 1.
    who: a character or a list of them; None is everybody. move: seconds the way takes, 0 cuts"""
    need_film()
    part = tuple(map(float, view)) if isinstance(view, (tuple, list)) else None
    if (part or view == "image") and not F.eye:
        raise Mistake(f"camera({view!r}): say first image_camera(...)")
    if part and not (len(part) == 4 and 0 <= part[0] < part[1] <= 1 and 0 <= part[2] < part[3] <= 1):
        raise Mistake(f"camera({view!r}): a part of the image is (left, right, bottom, top), each from 0 to 1")
    if not part and view not in VIEWS + ("image",):
        raise Mistake(f'camera("{view}"): use {", ".join(VIEWS)}, image, or (left, right, bottom, top) of the image')
    view = part or view
    F.views.append(dict(view=view, at=float(at), who=[who] if isinstance(who, Actor) else who, move=float(move) if at > 0 else 0.))


def confetti(at, seconds=3.5):
    need_film()
    c = things.Confetti(f"confetti{len(F.effects)}", float(at), seconds)
    F.effects.append(lambda t: c.pose(t, F.camera.point(.5, 1.04, F.camera.at.length * .75).z + .1, lambda p: F.free(p, True)))


def sparks(at, source, seconds=1., n=40, up=1., wide=.5, size=.045, color="gold"):
    """golden sparks that leave something, from second `at` on. source: a thing, a character or a point of the world. up: how fast they rise from it, for `seconds` seconds, as from a gift that is opened;
    up=0: all at once to all sides, `wide` metres far, as around a word"""
    need_film()
    s = things.Sparks(f"sparks{len(F.effects)}", float(at), seconds, max(2, n), up, wide, size, color)
    home = (lambda: source.f.waist.matrix_world @ Vector((0, -.3, .15))) if isinstance(source, Actor) else (lambda: world(source).translation) if isinstance(source, bpy.types.Object) else lambda: source
    F.effects.append(lambda t: s.pose(t, home(), F.camera.o.rotation_euler.x - math.pi / 2, F.free))


def hearts(at, seconds=2.0, who=None, color="coral"):
    """hearts that rise around somebody who is doing something else"""
    need_film()
    a = who or F.actors[0]
    h = things.Hearts(f"hearts{len(F.effects)}", float(at), seconds, color)
    F.effects.append(lambda t: h.pose(t, a.f.waist.matrix_world @ Vector((0, -.2, .25)), lambda p: F.free(p, True)))
