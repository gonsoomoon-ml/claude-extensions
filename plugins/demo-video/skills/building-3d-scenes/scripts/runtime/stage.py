"""When the things of a scene come, move and leave, and where the camera is. A scene file begins with `from stage import *`, builds its things
and then says what happens, each with its second. Every picture is worked out from its time alone and nothing is kept from the one before,
so any moment can be rendered at any time. The list for people is references/motion.md."""
import itertools
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import objects
from objects import *  # noqa: F401,F403
from objects import COLORS, THINGS, Mistake, _color, _paints, _surface, ground_at, linear, need, degrees, shade, top_of  # noqa: F401

FOV = 16                 # a long lens: things look like small models and keep their proportions
SCENE = {}               # "id", "seconds" and "lines" from timeline.json; empty for a picture that belongs to no film
FRAME = {"w": 1920, "h": 1080}
INTO = {"left": (-1, 0), "right": (1, 0), "front": (0, -1), "back": (0, 1)}
PLACES = {None: (.07, .10, .93, .80), "right": (.05, .10, .50, .80), "left": (.50, .10, .95, .80), "top": (.07, .08, .93, .62), "bottom": (.07, .36, .93, .82)}
_does, _views, _points, _together = [], [], {}, set()
_last = {}               # (thing, what about it) -> (function, second) of the last call that changes this


# ---------- time ----------

def clamp(p):
    return min(1.0, max(0.0, p))


def ease(p):
    """slow, fast, slow: for things that move"""
    p = clamp(p)
    return p * p * p * (p * (6 * p - 15) + 10)


def out(p):
    """fast, then slow: for things that arrive"""
    return 1 - (1 - clamp(p)) ** 3


def mix(a, b, p):
    return a + (b - a) * p


def share(now, at, d, curve=ease):
    """0 before `at`, 1 from `at + d` on"""
    return curve((now - at) / d) if d > 0 else float(now >= at)


def cue(line, word=None, edge="start", nth=1):
    """the second at which the voice says this word; the same as F.cue in the drawn layer"""
    if not SCENE:
        raise Mistake("cue() needs a film with a timeline.json; in a single picture give seconds instead")
    row = next((l for l in SCENE["lines"] if l["id"] == line), None)
    if row is None:
        raise Mistake(f'cue: there is no line {line} in scene {SCENE["id"]}; there are: {", ".join(l["id"] for l in SCENE["lines"]) or "none"}')
    if not word:
        return row[edge]
    at = -1
    for _ in range(nth):
        at = row["spoken"].find(word, at + 1)
        if at < 0:
            raise Mistake(f'cue: "{word}" is not in {line}: {row["spoken"]}')
    at, start = at + (len(word) - 1 if edge == "end" else 0), 0
    for w, a, b in row["words"]:
        p = row["spoken"].find(w, start)
        if at < p + len(w):
            return a if edge == "start" else b
        start = p + len(w)
    return row["end"]


def seconds():
    """how long the scene is"""
    return SCENE.get("seconds", 10.0)


# ---------- where a thing is in one picture ----------

class Pose:
    def __init__(self, t):
        self.place = t.at.copy()             # where it stands
        self.aside = Vector((0, 0, 0))       # a passing displacement: on its way in or out, a hop
        self.turn, self.scale, self.shown, self.drawn, self.color = t.turn, 1.0, True, 1.0, None
        self.size = 1.0                      # the part of the scale that resize() gave it
        self.swing = t.hinge[4] if t.hinge else 0
        self.rides = False                   # on a pipe or a road by travel(): what carries it is known

    def key(self):
        if not self.shown:
            return None
        return tuple(round(v, 4) for v in (*self.place, *self.aside, self.turn, self.scale, self.drawn, self.swing, *(self.color or ())))


_now = {}                # name -> Pose, while a picture is being worked out


def pose(name, place=None, turn=None, scale=None, lift=None, shown=None):
    """sets a thing directly; only for the functions given to tween() and each()"""
    if name not in _now:
        need(name)
        raise Mistake("pose() works only inside a function given to tween() or each()")
    q = _now[name]
    if place is not None:
        q.place = Vector(place) if len(place) == 3 else Vector((*place, _height(place)))
    q.turn = q.turn if turn is None else degrees(turn)
    q.scale = q.scale if scale is None else scale
    q.aside.z = q.aside.z if lift is None else lift
    q.shown = q.shown if shown is None else shown


def _height(at):
    return ground_at(at[0], at[1])


def _spot(name, to, on):
    """(what gives the place in a picture, whether it stands on the ground there)"""
    if on is not None:
        _own("move", name)
        under = need(on).outermost()
        up = top_of(on, to) - under.at

        def there():      # the thing below may have moved, turned or grown since it was built
            q = _now[under.name]
            return q.place + Matrix.Rotation(math.radians(q.turn - under.turn), 3, "Z") @ up * q.size
        return there, False
    if to is None or len(to) not in (2, 3):
        raise Mistake(f'move("{name}"): give to=(x, y), to=(x, y, z) or on="another thing"')
    inner = need(name).inside
    end, stands = (Vector((*to, 0 if inner else _height(to))), not inner) if len(to) == 2 else (Vector(to), False)
    return lambda: end, stands


def _own(call, name):
    """places inside a thing count from its foot, so what was built there cannot go to another thing"""
    if need(name).inside:
        whole = THINGS[name].outermost().name
        raise Mistake(f'{call}("{name}"): it was built inside "{whole}" and stays with it. Build it outside, for example with on="{whole}"; then it can go to other things')


def _after(call, name, at, what):
    """A call begins where the one before it ended, so calls for one thing have to stand in the order of time. Returns (function, second) of that one"""
    before = _last.get((name, what))
    if before and at < before[1] - 1e-6:
        raise Mistake(f'{call}("{name}") at {at:.2f} s stands below {before[0]}("{name}") at {before[1]:.2f} s: write what happens to one thing in the order of time')
    _last[name, what] = call, at
    return before


def _known(kind, name, how, ways):
    if how not in ways:
        raise Mistake(f'{kind}("{name}", how="{how}"): use one of {", ".join(ways)}')


# ---------- what happens; every call takes the second at which it begins ----------

def enter(name, at, how="pop", seconds=None):
    """pop: grows from its foot; fall: from above; rise: out of the ground; left, right, front, back: comes in from this side of the picture"""
    t = need(name)
    _known("enter", name, how, ("pop", "fall", "rise", *INTO))
    d, before = seconds or {"pop": .45, "fall": .55, "rise": .8}.get(how, 1.6), _after("enter", name, at, "being there")
    if before and before[0] == "enter":
        raise Mistake(f'enter("{name}") at {at:.2f} s: it is there since {before[1]:.2f} s. Let it leave() first, or point at it with hop()')

    def go(now):
        q, p = _now[name], (now - at) / d
        if p <= 0:
            q.shown = q.shown and bool(before)      # one that has left comes again; until it left, it was there
            return
        q.shown = True
        if how == "pop":
            w = clamp(p) - 1
            q.scale *= max(.001, 1 + 2.4 * w ** 3 + 1.4 * w ** 2)
        elif how == "fall":
            c = clamp(p)
            q.aside.z += 2.2 * max(0, 1 - (c / .68) ** 2 if c < .68 else .07 * (1 - ((c - .84) / .16) ** 2))
            q.scale *= max(.001, ease(p * 5))
        elif how == "rise":
            q.aside.z -= (t.box[1][2] * t.scale + .02) * (1 - out(p))
        else:
            q.aside += Vector((*INTO[how], 0)) * _outside(t, at) * (1 - out(p))
    _does.append(go)


def leave(name, at, how="pop", seconds=None):
    """pop: shrinks into its foot; sink: into the ground; left, right, front, back: goes out on this side of the picture"""
    t = need(name)
    _known("leave", name, how, ("pop", "sink", *INTO))
    _after("leave", name, at, "being there")
    d = seconds or {"pop": .35, "sink": .7}.get(how, 1.6)

    def go(now):
        q, p = _now[name], (now - at) / d
        if p <= 0:
            return
        if p >= 1:
            q.shown = False
        elif how == "pop":
            q.scale *= max(.001, 1 - ease(p))
        elif how == "sink":
            q.aside.z -= (t.box[1][2] * t.scale + .02) * ease(p)
        else:
            q.aside += Vector((*INTO[how], 0)) * _outside(t, at) * clamp(p) ** 2
    _does.append(go)


def _outside(t, at):
    """far enough to the side to be out of the picture that the camera shows at this moment"""
    first = [v for v in _views if v[0] <= at + .01] or _views[:1]
    width = _framed(first[-1][1])[3] if first else 16
    return width * .75 + max(t.box[1][i] - t.box[0][i] for i in (0, 1)) * t.scale


def move(name, at, to=None, seconds=1.2, on=None, arc=0.0):
    """to another place; arc = how high it flies on the way. A car drives there in a curve and ends with its front in its direction"""
    t, d, (goal, stands) = need(name), seconds, _spot(name, to, on)
    _after("move", name, at, "place")

    def go(now):
        p = share(now, at, d)
        if p <= 0:
            return
        q, end = _now[name], goal()
        q.rides = False
        start, way = q.place.copy(), end - q.place
        q.place = start.lerp(end, p)
        if t.car and way.xy.length > .3 and not arc:
            q.place.xy, q.turn = _drive(start.xy, q.turn, end.xy, p)
        if stands and t.stands and 0 < p < 1:      # over the edge of a plate without a jump
            half = min(1.4, max(t.box[1][i] - t.box[0][i] for i in (0, 1)) * t.scale / 2) / max(.01, way.xy.length)
            line = [_height(start.xy.lerp(end.xy, clamp(p + half * k / 4))) for k in range(-4, 5)]
            q.place.z = mix(q.place.z, sum(line) / 9, min(1, p * 5, (1 - p) * 5))
        q.place.z += arc * 4 * p * (1 - p)
    _does.append(go)


def _drive(start, turn, end, p):
    front = Vector((math.sin(math.radians(turn)), -math.cos(math.radians(turn))))
    way = end - start
    angle = math.degrees(front.angle(way))
    if angle < 3 or angle > 120:                   # straight on, or straight back
        return start.lerp(end, p), turn
    bend = start + front * way.length * .5
    place = (1 - p) ** 2 * start + 2 * p * (1 - p) * bend + p * p * end
    now = (1 - p) * (bend - start) + p * (end - bend)
    goal = math.degrees(math.atan2(now.x, -now.y))
    return place, turn + (goal - turn + 180) % 360 - 180


def travel(name, at, along, seconds=2.0, start=0.0, end=1.0):
    """along a pipe, an arrow or a road, from the share `start` of its length to the share `end`; a car keeps its front in its direction"""
    t, way = need(name), need(along).way
    if way is None:
        raise Mistake(f'travel("{name}"): "{along}" is no pipe, arrow or road')
    _own("travel", name)
    _after("travel", name, at, "place")
    points, over = way
    steps = np.concatenate([[0], np.cumsum([(b - a).length for a, b in zip(points, points[1:])])])

    def go(now):
        if now < at:
            return
        q, s = _now[name], mix(start, end, share(now, at, seconds)) * steps[-1]
        q.rides = True
        i = int(np.clip(np.searchsorted(steps, s, "right") - 1, 0, len(points) - 2))
        a, b = points[i], points[i + 1]
        q.place = a.lerp(b, (s - steps[i]) / max(1e-9, steps[i + 1] - steps[i])) + Vector((0, 0, over))
        if t.car:
            u = (points[min(i + 3, len(points) - 1)] - points[max(i - 2, 0)]) * (1 if end >= start else -1)
            q.turn = math.degrees(math.atan2(u.x, -u.y))
    _does.append(go)


def turn(name, at, facing, seconds=.6):
    goal = degrees(facing)
    _after("turn", name, at, "place" if need(name).car else "turn")      # the way of a car turns it, too

    def go(now):
        q, p = _now[name], share(now, at, seconds)
        q.turn += ((goal - q.turn + 180) % 360 - 180) * p if abs(goal) <= 180 else (goal - q.turn) * p      # more than 180 degrees: a whole turn is wanted
    _does.append(go)


def swing(name, at, to=1.0, seconds=.7):
    """the bar of a gate or the lid of a laptop: 1 open, 0 shut"""
    if need(name).hinge is None:
        raise Mistake(f'swing("{name}"): only a gate and a laptop can open')
    _after("swing", name, at, "swing")

    def go(now):
        q = _now[name]
        q.swing = mix(q.swing, to, share(now, at, seconds))
    _does.append(go)


def draw(name, at, seconds=1.0):
    """a pipe or an arrow runs from its first point to its last"""
    if not need(name).lines:
        raise Mistake(f'draw("{name}"): only a pipe or an arrow can be drawn; let other things enter()')
    if _after("draw", name, at, "line"):
        raise Mistake(f'draw("{name}") at {at:.2f} s: it is drawn already. What runs along it is a thing with travel()')

    def go(now):
        _now[name].drawn *= share(now, at, seconds)
    _does.append(go)


def recolor(name, at, color, seconds=.3):
    """the main color of a thing changes"""
    t, goal = need(name), shade(color)

    def go(now):
        q, p = _now[name], share(now, at, seconds)
        if p > 0:
            q.color = tuple(mix(a, b, p) for a, b in zip(q.color or shade(t.color), goal))
    if t.color is None:
        raise Mistake(f'recolor("{name}"): say its main color when it is built: thing("{name}", color="accent")')
    _after("recolor", name, at, "color")
    _does.append(go)


def resize(name, at, scale, seconds=.5):
    """to this size, counted from the one with which it was built: 2 is twice as large, 1 as at the beginning"""
    need(name)
    if scale <= .05:
        raise Mistake(f'resize("{name}", scale={scale:g}): nobody would see it; let it leave()')
    _after("resize", name, at, "size")

    def go(now):
        q, was = _now[name], _now[name].size
        q.size = mix(was, scale, share(now, at, seconds))
        q.scale *= q.size / was
    _does.append(go)


def hop(name, at, h=.35, seconds=.5):
    """a small jump: look here"""
    need(name)

    def go(now):
        p = clamp((now - at) / seconds)
        _now[name].aside.z += h * 4 * p * (1 - p)
    _does.append(go)


def shake(name, at, seconds=.6):
    """from side to side: no, not allowed"""
    need(name)

    def go(now):
        p = clamp((now - at) / seconds)
        _now[name].turn += 14 * math.sin(p * 4 * math.pi) * (1 - p)
        _now[name].aside.x += .07 * math.sin(p * 4 * math.pi) * (1 - p)
    _does.append(go)


def tween(at, seconds, fn, curve=ease):
    """fn(p) for every picture, p from 0 to 1; use pose() in it"""
    _does.append(lambda now: fn(share(now, at, seconds, curve)))


def each(fn):
    """fn(t) for every picture; use pose() in it"""
    _does.append(fn)


def allow(*names):
    """these things may go through each other: somebody in a car, a plug in a socket. Where they share a surface, the one built later is seen"""
    for i, t in enumerate(sorted(map(need, names), key=list(THINGS.values()).index)):
        t.over = max(t.over, i)
    _together.update(frozenset((a, b)) for a in names for b in names if a != b)


def mark(name, point, of=None):
    """a point of its own for labels, in the space of the thing `of`. Every thing has three without asking: "name" (its top), "name.middle", "name.foot" """
    if of is not None:
        need(of)
    _points[name] = (of, Vector(point))


# ---------- the camera ----------

def view(what="all", side=-24, height=30, free=None, room=1.0, width=None):
    """What the picture shows. what: "all", a name, a list of names, or a point (x, y, z) together with width = metres across the picture.
    side: from where the camera looks, in degrees: 0 straight from the front, -24 a little from the left, 24 from the right. height: 12 low to 80 from above.
    free: the side of the picture that stays empty for words: "left", "right", "top" or "bottom". room: 1 fills the picture, 1.5 leaves more space around."""
    if free not in PLACES:
        raise Mistake(f'view(free="{free}"): use left, right, top or bottom')
    if not 12 <= height <= 80:
        raise Mistake(f"view(height={height}): use 12 (low) to 80 (from above)")
    point = isinstance(what, (tuple, Vector)) and all(isinstance(v, (int, float)) for v in what)
    if point and not width:
        raise Mistake("view((x, y, z)): give width=, the metres across the picture")
    if not point and what != "all":
        what = [what] if isinstance(what, str) else list(what)
        for n in what:
            need(n)
    return {"what": what, "point": point, "side": side, "height": height, "free": free, "room": room, "width": width}


def camera(at, shows, seconds=1.4):
    """from the second `at` on the camera goes to this view. The first call is the picture with which the scene begins.
    A view of a thing that moves goes along with it."""
    if not isinstance(shows, dict):
        shows = view(shows)
    if _views and at < _views[-1][0]:
        raise Mistake(f"camera({at:g}): the calls have to be in the order of time")
    _views.append((at, shows, seconds))


def _basis(side, height):
    a, e = math.radians(side), math.radians(height)
    back = np.array((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    right = np.array((math.cos(a), math.sin(a), 0.0))
    return right, np.cross(back, right), back


def _turned(p, degrees):
    """points turned around an upright line"""
    r = math.radians(degrees)
    return np.stack([p[:, 0] * math.cos(r) - p[:, 1] * math.sin(r), p[:, 0] * math.sin(r) + p[:, 1] * math.cos(r), p[:, 2]], 1)


def _box_of(t, q, scale=1.0, aside=False, box=None):
    """the eight corners of the box around a thing, in the world; around one inside another thing, in the space of that one"""
    (a, b, c), (d, e, f) = box or t.box
    p = np.array([(x, y, z) for x in (a, d) for y in (b, e) for z in (c, f)]) * t.scale * scale
    return _turned(p, q.turn) + np.array(q.place + q.aside if aside else q.place)


def _outside_of(p, t, poses):
    """points in the space in which a thing stands, in the world: what is inside another thing goes along with it"""
    while t.inside:
        t = t.inside
        q = poses[t.name] if poses else Pose(t)
        p = _turned(p * t.scale, q.turn) + np.array(q.place)
    return p


def _framed(shows, poses=None):
    """(target, side, height, width, shift to the side, shift upwards) of the camera for a view"""
    x0, y0, x1, y1 = PLACES[shows["free"]]
    tall = FRAME["h"] / FRAME["w"]
    shift = np.array(((1 - x0 - x1) / 2, (1 - y0 - y1) / 2 * tall))
    right, up, back = _basis(shows["side"], shows["height"])
    half = math.tan(math.radians(FOV / 2))
    if shows["point"]:
        return (np.array(shows["what"], float), shows["side"], shows["height"], float(shows["width"]), *(shift if shows["free"] else (0, 0)))
    if shows["what"] == "all":
        chosen = [(t, Pose(t)) for t in THINGS.values() if not t.inside and not (t.flat and t.way)]
        chosen = chosen or [(t, Pose(t)) for t in THINGS.values() if not t.inside]
    else:
        chosen = [(THINGS[n], poses[n] if poses else Pose(THINGS[n])) for n in shows["what"]]
    if not chosen:
        raise Mistake("there is nothing in the scene yet: build things before the first camera()")
    points = np.concatenate([_outside_of(_box_of(t, q), t, poses) for t, q in chosen])
    target, far = points.mean(0), 40.0
    goal = np.array((x1 - x0, (y1 - y0) * tall)) * 2 / shows["room"]
    for _ in range(14):
        v = points - target
        flat = np.stack([v @ right, v @ up], 1) / ((far - v @ back) * half)[:, None]
        low, high = flat.min(0), flat.max(0)
        middle = (low + high) / 2 * far * half
        target = target + right * middle[0] + up * middle[1]
        far = max(far * max((high - low) / goal), points.shape[0] and (v @ back).max() + 2)
    width = max(2 * far * half, shows["width"] or 6.0)
    return (target, shows["side"], shows["height"], width, *shift)


def _camera(now, poses):
    if not _views:
        _views.append((0, view("all"), 0))
    c = _framed(_views[0][1], poses)
    for at, shows, d in _views[1:]:
        p = share(now, at, d)
        if p > 0:
            n = _framed(shows, poses)
            c = (mix(c[0], n[0], p), mix(c[1], n[1], p), mix(c[2], n[2], p), math.exp(mix(math.log(c[3]), math.log(n[3]), p)), mix(c[4], n[4], p), mix(c[5], n[5], p))
    return c


# ---------- one picture ----------

class Picture:
    """the scene at one moment: poses, camera, and where points are on the picture"""

    def __init__(self, now):
        _now.clear()
        _now.update((n, Pose(t)) for n, t in THINGS.items())
        for do in _does:
            do(now)
        self.now, self.poses = now, dict(_now)
        _now.clear()
        self.camera = _camera(now, self.poses)
        target, side, height, width, *self.shift = self.camera
        self.right, self.up, self.back = _basis(side, height)
        self.half = math.tan(math.radians(FOV / 2))
        self.far = width / 2 / self.half
        self.eye = target + self.back * self.far

    def key(self):
        c = self.camera
        return tuple(q.key() for q in self.poses.values()), tuple(round(float(v), 4) for v in (*c[0], *c[1:]))

    def there(self, name):
        """is this thing, and everything that it is a part of, on the stage at this moment?"""
        t = THINGS[name]
        q = self.poses[name]
        return q.shown and q.scale > .05 and (q.drawn > .02 or not t.lines) and (t.inside is None or self.there(t.inside.name))

    def on_picture(self, points):
        """px from the left, px from the top"""
        v = np.atleast_2d(np.asarray(points, float)) - self.eye
        deep = -(v @ self.back)
        x, y = [v @ a / (deep * self.half) - 2 * s for a, s in zip((self.right, self.up), self.shift)]
        return np.stack([(x + 1) / 2 * FRAME["w"], FRAME["h"] / 2 - y * FRAME["w"] / 2], 1)

    def corners(self, name, box=None):
        t = THINGS[name]
        return _box_of(t, self.poses[name], max(.001, self.poses[name].scale), True, box)

    def points(self):
        """name -> (thing or None, place in the world)"""
        found = {}
        for t in THINGS.values():
            if not t.inside:
                c = self.corners(t.name)
                low, high = c.min(0), c.max(0)
                mid = (low + high) / 2
                found[t.name] = (t.name, self.place_of(t.name, t.top))
                found[t.name + ".middle"] = (t.name, tuple(mid))
                found[t.name + ".foot"] = (t.name, (mid[0], low[1], low[2]))
        for n, (of, p) in _points.items():
            if of is None:
                found[n] = (None, tuple(p))
            else:
                t = THINGS[of].outermost()
                found[n] = (t.name, tuple(THINGS[of].root.matrix_world @ p) if THINGS[of].inside else self.place_of(of, p))
        return found

    def place_of(self, name, p):
        """a point in the space of a thing, in the world"""
        t, q = THINGS[name], self.poses[name]
        r, s = math.radians(q.turn), p * t.scale * q.scale
        return tuple(Vector((s.x * math.cos(r) - s.y * math.sin(r), s.x * math.sin(r) + s.y * math.cos(r), s.z)) + q.place + q.aside)

    def show(self):
        """puts everything in Blender where it is at this moment"""
        for n, q in self.poses.items():
            t, root = THINGS[n], THINGS[n].root
            root.location, root.rotation_euler, root.scale = q.place + q.aside, (0, 0, math.radians(q.turn)), (t.scale * q.scale,) * 3
            if t.hinge:
                part, axis, shut, open_, _ = t.hinge
                part.rotation_euler[axis] = math.radians(mix(shut, open_, q.swing))
            for line in t.lines:
                line.data.bevel_factor_end = max(1e-4, min(1, q.drawn * (1.12 if t.heads else 1)))
            for head in t.heads:
                head.scale = (max(.001, clamp(q.drawn * 8 - 7)),) * 3
            hidden = not self.there(n)      # what is inside a thing comes after it in the list, so it may be hidden alone
            for o in t.meshes:
                o.hide_render = hidden
        for (owner, c, _), m in _paints.items():      # the color of a part is that of its thing, or of the thing around that one
            t = THINGS.get(owner)
            while t and not (t.color == c and self.poses[t.name].color):
                t = t.inside
            color, now = self.poses[t.name].color if t else shade(c), _color(m)
            if any(abs(a - b) > 1e-5 for a, b in zip(now.default_value, color)):
                now.default_value = color
        eye = bpy.context.scene.camera
        c = eye.data
        eye.location = Vector(self.eye)
        eye.rotation_euler = Vector(-self.back).to_track_quat("-Z", "Y").to_euler()
        c.shift_x, c.shift_y = self.shift
        c.clip_start, c.clip_end = max(.1, self.far * .02), self.far + 500


# ---------- light and ground ----------

def set_up(w, h, engine="eevee", quick=False, clear=False):
    s = bpy.context.scene
    r = s.render
    FRAME.update(w=w, h=h)
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.film_transparent = clear
    s.view_settings.view_transform, s.view_settings.look = "Standard", "None"
    if engine == "eevee":
        r.engine = "BLENDER_EEVEE"
        s.eevee.taa_render_samples = 16 if quick else 24
        s.eevee.use_raytracing = s.eevee.use_fast_gi = False      # they tint and mottle the ground, which has to be exactly the color of the page
        s.eevee.use_shadows = True
        s.eevee.shadow_ray_count, s.eevee.shadow_step_count = (1, 6) if quick else (3, 8)      # less grain in the soft shadows
    else:
        r.engine = "CYCLES"
        c = s.cycles
        c.samples, c.use_adaptive_sampling, c.adaptive_threshold = (12, True, .05) if quick else (160, True, .015)
        c.use_denoising, c.max_bounces, c.diffuse_bounces, c.glossy_bounces = True, 6, 4, 3
        _graphics_chip(c)
    world = bpy.data.worlds.new("world")
    s.world = world
    sky = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    sky.inputs[0].default_value, sky.inputs[1].default_value = (.955, .965, 1, 1), .66
    if engine == "eevee":
        _soft_light(world.node_tree, sky)
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle, sun.color = 1.95, math.radians(14), (1, .985, .96)
    o = bpy.data.objects.new("sun", sun)
    s.collection.objects.link(o)
    o.rotation_euler = Vector(-_basis(-62, 52)[2]).to_track_quat("-Z", "Y").to_euler()
    _ground(clear)


def _soft_light(tree, sky):
    """What the fast engine leaves out. The bright ground lights whatever stands on it: the lower half of the sky gets the color of the ground, darker
    on the side to which the shadows fall. And corners and gaps get little light. With this a front has the same color as in the exact engine."""
    way = tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"]

    def part(axis, operation, value):
        dot, m = tree.nodes.new("ShaderNodeVectorMath"), tree.nodes.new("ShaderNodeMath")
        dot.operation, dot.inputs[1].default_value = "DOT_PRODUCT", axis
        m.operation, m.use_clamp, m.inputs[1].default_value = operation, True, value
        tree.links.new(way, dot.inputs[0])
        tree.links.new(dot.outputs["Value"], m.inputs[0])
        return m.outputs[0]

    def blend(factor, a, b, to):
        m = tree.nodes.new("ShaderNodeMix")
        m.data_type = "RGBA"
        one, two = [i for i in m.inputs if i.type == "RGBA"]
        one.default_value, two.default_value = a, b
        tree.links.new(factor, m.inputs[0])
        tree.links.new(next(o for o in m.outputs if o.type == "RGBA"), to)
        return one

    ground = (*[v / sky.inputs[1].default_value for v in linear("bg")], 1)
    below = blend(part((0, 0, 1), "GREATER_THAN", 0), ground, sky.inputs[0].default_value, sky.inputs[0])
    blend(part((.88, .47, 0), "MULTIPLY", .8), ground, (0, 0, 0, 1), below)
    for m in _paints.values():
        corners, color = m.node_tree.nodes.new("ShaderNodeAmbientOcclusion"), _color(m)
        corners.samples, corners.inputs["Distance"].default_value, corners.inputs["Color"].default_value = 8, .6, color.default_value
        m.node_tree.links.new(corners.outputs["Color"], color)


def _graphics_chip(cycles):
    """Cycles on the graphics chip when there is one that it knows, else on the processor"""
    cycles.device = "CPU"
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                p.compute_device_type = kind
            except TypeError:
                continue
            p.get_devices()
            if any(d.type == kind for d in p.devices):
                for d in p.devices:
                    d.use = d.type == kind
                cycles.device = "GPU"
                return
    except (KeyError, AttributeError):
        pass


def _ground(clear):
    """An endless ground in the color of the page, so that a picture has no edge. The light makes a color lighter or darker; a first tiny picture
    of the empty ground says by how much."""
    s = bpy.context.scene
    data = bpy.data.meshes.new("ground")
    data.from_pydata([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new("ground", data)
    s.collection.objects.link(ground)
    if clear:
        ground.is_shadow_catcher = True
        return
    m = bpy.data.materials.new("ground")
    surface = _surface(m)
    surface.inputs["Roughness"].default_value, surface.inputs["Specular IOR Level"].default_value = 1, 0
    data.materials.append(m)
    goal = np.array(linear("bg"))
    surface.inputs["Base Color"].default_value = (.8, .8, .8, 1)
    seen = np.array(_tiny_picture(ground))
    surface.inputs["Base Color"].default_value = (*np.clip(.8 * goal / np.maximum(seen, 1e-4), 0, 1), 1)


def _tiny_picture(ground):
    """the color of the bare ground, as light and engine show it"""
    import os
    import tempfile
    s, r = bpy.context.scene, bpy.context.scene.render
    others = [o for o in s.objects if o is not ground and o.type not in ("LIGHT", "CAMERA") and not o.hide_render]
    for o in others:
        o.hide_render = True
    size = r.resolution_x, r.resolution_y, r.filepath, r.image_settings.file_format
    s.camera.location, s.camera.rotation_euler = (0, 0, 50), (0, 0, 0)
    s.camera.data.clip_end = 1000
    with tempfile.TemporaryDirectory() as folder:
        r.resolution_x = r.resolution_y = 16
        r.image_settings.file_format, r.filepath = "OPEN_EXR", os.path.join(folder, "ground.exr")
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(r.filepath)
        values = np.empty(16 * 16 * image.channels, np.float32)
        image.pixels.foreach_get(values)
        color = values.reshape(-1, image.channels)[:, :3].mean(0)
        bpy.data.images.remove(image)
    r.resolution_x, r.resolution_y, r.filepath, r.image_settings.file_format = size
    for o in others:
        o.hide_render = False
    return color


# ---------- what is wrong with a scene ----------

SEEN, OUTSIDE, BEHIND, GONE = range(4)


class Eyes:
    """asks the evaluated scene what lies on a line"""

    def __init__(self):
        self.owner = {o.name: t for t in THINGS.values() for o in t.meshes}      # the innermost thing: it comes after the one around it

    def look(self, picture):
        picture.show()
        bpy.context.view_layer.update()
        self.picture, self.view = picture, bpy.context.evaluated_depsgraph_get()

    def hit(self, start, way, reach=1e4):
        """(thing or None for the ground, place) of the first thing on the line that is on the stage"""
        start, way = Vector(start), Vector(way).normalized()
        for _ in range(60):
            ok, place, _, _, o, _ = bpy.context.scene.ray_cast(self.view, start, way, distance=reach)
            if not ok:
                return None
            t = self.owner.get(o.name)
            if t is None or self.picture.there(t.name):
                return t and t.outermost().name, place
            step = (place - start).length + 1e-3
            start, reach = start + way * step, reach - step
            if reach <= 0:
                return None
        return None

    def state(self, name, place):
        """can the viewer see this point of a thing? (SEEN, OUTSIDE, BEHIND or GONE, what hides it)"""
        if name is not None and not self.picture.there(name):
            return GONE, None
        x, y = self.picture.on_picture(place)[0]
        if not (0 <= x <= FRAME["w"] and 0 <= y <= FRAME["h"]):
            return OUTSIDE, None
        way = Vector(place) - Vector(self.picture.eye)
        first = self.hit(self.picture.eye, way, way.length - .06)
        return (BEHIND, first[0]) if first and first[0] not in (name, None) and not THINGS[first[0]].flat else (SEEN, None)


def _surface_of(t, eyes, p):
    """(corners, faces) of a thing in its own space, as it is in this picture: a bar goes up, a lid opens, what is inside it comes and goes"""
    corners, faces = [], []
    for o in t.meshes:
        inner = eyes.owner[o.name]
        while inner is not t and p.poses[inner.name].shown:
            inner = inner.inside
        if o.type != "MESH" or inner is not t:
            continue
        n, v = len(o.data.vertices), np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", v)
        m, up = Matrix.Identity(4), o
        while up != t.root:
            m, up = up.matrix_parent_inverse @ up.matrix_basis @ m, up.parent
        m = np.array(m)
        first = sum(map(len, corners))
        corners.append(v.reshape(n, 3) @ m[:3, :3].T + m[:3, 3])
        faces += [[first + i for i in p.vertices] for p in o.data.polygons]
    all_of = np.concatenate(corners) if corners else np.zeros((0, 3))
    return all_of, faces


def _through(a, b, pa, pb, surfaces, less=.03):
    """does the thing a, made smaller by three centimetres on every side, cut or lie inside the thing b? With less=-.05, five centimetres larger: does it touch b?"""
    trees = []
    for t, q, less in ((a, pa, less), (b, pb, 0)):
        v, faces = surfaces[t.name]
        low, high = v.min(0), v.max(0)
        v = (v - (low + high) / 2) * np.maximum(.2, 1 - 2 * less / t.scale / np.maximum(high - low, 1e-6)) + (low + high) / 2
        w = _turned(v * t.scale * q.scale, q.turn) + np.array(q.place + q.aside)
        trees.append((BVHTree.FromPolygons(w.tolist(), faces), w))
    if trees[0][0].overlap(trees[1][0]):
        return True
    start, inside = Vector(trees[0][1][0]), 0                    # no surface is cut; is it whole inside?
    for _ in range(80):
        place, normal, _, _ = trees[1][0].ray_cast(start, Vector((.013, .021, 1)))
        if place is None:
            break
        inside += 1 if normal.z > 0 else -1
        start = place + Vector((0, 0, 1e-4))
    return inside > 0


def _spread(line, n=20):
    """n points at equal distances along a line"""
    far = [0.0]
    for a, b in zip(line, line[1:]):
        far.append(far[-1] + (b - a).length)
    out = []
    for d in (far[-1] * (i + .5) / n for i in range(n)):
        k = next(k for k in range(1, len(far)) if far[k] >= d)
        out.append(line[k - 1].lerp(line[k], (d - far[k - 1]) / max(1e-9, far[k] - far[k - 1])))
    return out


def _crosses(line, t, q, tree):
    """does this line go into the thing and come out again? One that begins or ends in it does not"""
    r, size, place, ends = math.radians(-q.turn), t.scale * q.scale, q.place + q.aside, []
    local = [Vector((v.x * math.cos(r) - v.y * math.sin(r), v.x * math.sin(r) + v.y * math.cos(r), v.z)) / size for v in (p - place for p in line)]
    for a, b in zip(local, local[1:]):
        way, left = (b - a).normalized(), (b - a).length
        while left > 0:
            hit, normal, _, far = tree.ray_cast(a, way, left)
            if hit is None:
                break
            ends.append(normal.dot(way) < 0)      # True: it goes in here
            a, left = hit + way * 1e-4, left - far - 1e-4
    return len(ends) > 1 and ends[0] and not ends[-1]


def _support(name, picture, boxes, trees):
    """what a thing stands on, (height, name): the highest surface of another thing below its foot, or the ground, (0, None)"""
    low, high = boxes[name].min(0), boxes[name].max(0)
    middle, half, best, by = (low + high) / 2, (high - low) / 2, 0.0, None
    spots = [middle + half * (u, v, 0) for u in (0, -.35, .35, -.75, .75) for v in (0, -.35, .35, -.75, .75)]
    for other, box in boxes.items():
        if other == name or (box.max(0)[:2] < low[:2]).any() or (box.min(0)[:2] > high[:2]).any() or box[:, 2].min() > low[2]:
            continue
        t, q = THINGS[other], picture.poses[other]
        size, place, r = t.scale * q.scale, q.place + q.aside, math.radians(-q.turn)
        for x, y, _ in spots:
            x, y = (x - place.x) / size, (y - place.y) / size
            hit = trees[other].ray_cast(Vector((x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r), (low[2] + .03 - place.z) / size)), Vector((0, 0, -1)))[0]
            if hit is not None and hit.z * size + place.z > best:
                best, by = hit.z * size + place.z, other
    return best, by


def problems(end, step=.25):
    """[(FAIL or WARN, first second, last second, what)] of the scene; nothing is rendered. end = 0: a picture in which nothing moves"""
    names = [t.name for t in THINGS.values() if not t.inside]
    solid = [n for n in names if not THINGS[n].flat and not THINGS[n].loose]
    parts = {n: [t for t in THINGS.values() if t.inside and t.outermost().name == n] for n in names}
    surfaces, trees, places, forms, boxed = {}, {}, {}, {}, {}      # of every thing: its surface, a tree that finds places on it, forty of them, how it is just now, its box when that changes
    eyes, found, last, known = Eyes(), {}, {}, {}

    def form(p):
        """the surfaces of the things as they are in this picture"""
        now = {n: (p.poses[n].swing, *(p.poses[t.name].key() for t in parts[n])) for n in names}
        other = [n for n in names if forms.get(n) != now[n]]
        if other:
            p.show()
        for n in other:
            forms[n], surfaces[n] = now[n], _surface_of(THINGS[n], eyes, p)
            for store in (trees, places, boxed):
                store.pop(n, None)
            v, faces = surfaces[n]
            if faces:
                trees[n] = BVHTree.FromPolygons(v.tolist(), faces)
                places[n] = v[np.linspace(0, len(v) - 1, 40).astype(int)]
                if THINGS[n].hinge or parts[n]:
                    boxed[n] = v.min(0), v.max(0)

    def touch(a, b, p, boxes):
        """do two things touch, or nearly?"""
        a, b = sorted((a, b), key=lambda n: float(np.prod(boxes[n].max(0) - boxes[n].min(0))))
        if (boxes[a].min(0) - .05 > boxes[b].max(0)).any() or (boxes[b].min(0) - .05 > boxes[a].max(0)).any():
            return False
        key = ("touch", a, b, p.poses[a].key(), p.poses[b].key(), forms[a], forms[b])
        if key not in known:
            known[key] = _through(THINGS[a], THINGS[b], p.poses[a], p.poses[b], surfaces, -.05)
        return known[key]

    def say(kind, what, now, least):      # least: for how many seconds it has to be so before it disturbs anybody
        row = found.setdefault(what, [kind, now, now, least if end else 0])
        row[2] = now

    boxes = [f'"{n}"' for n in solid if THINGS[n].plain and not any(w in n.lower() for w in ("box", "block", "parcel", "package", "crate", "cube", "step", "brick"))]
    if boxes:
        say("WARN", f"nobody recognises a plain box: {', '.join(boxes)}. Take a ready-made thing, or build it from parts inside `with thing(...)`", 0, 0)
    if end and not _does and len(_views) < 2:
        say("WARN", "nothing moves in this scene: let a thing come at the word that names it, enter(name, cue(...)), and let a movement show what happens", 0, 0)
    for n in names:
        t = THINGS[n]
        if t.loose and t.tip:
            line, r = t.way[0] + t.tip, t.way[1]
            long = sum((b - a).length for a, b in zip(line, line[1:]))
            if long < 8 * r:
                say("WARN", f'"{n}" is {long:.1f} m long, and its head takes {6.4 * r:.1f} m of that: nobody sees an arrow. Let it run from thing to thing, {20 * r:.1f} m or longer, or make it thinner with r=', 0, 0)
    before, acts, came = None, set(), set()                       # acts: what comes, moves or goes. That is where one looks
    for i in range(int(end * 30) + 1):                            # every picture: does anything jump?
        p = Picture(i / 30)
        for n in names:
            if n not in came and p.there(n):
                came.add(n)
            if before and p.poses[n].key() != before.poses[n].key():
                acts.add(n)
            if before and p.there(n) and before.there(n):
                way = (p.poses[n].place + p.poses[n].aside - before.poses[n].place - before.poses[n].aside).length
                if way > 2.6:
                    say("FAIL", f'"{n}" jumps {way:.1f} m from one picture to the next', i / 30, 0)
        before = p
    for n in names:
        if n not in came:
            say("WARN", f'"{n}" is never there in these {end:.1f} s: let it enter() before the end, or do not build it', 0, 0)

    start, stop = (.5, end - .3) if end > 1.5 else (0.0, end)
    now = start
    while now <= stop + 1e-6:
        p = Picture(now)
        form(p)
        eyes.look(p)
        there = [n for n in solid if p.there(n)]
        boxes = {n: p.corners(n, boxed.get(n)) for n in names if p.there(n)}
        views = [v for v in _views if v[0] <= now] or _views[:1]
        everything = views[-1][1]["what"] == "all" and (len(views) == 1 or now >= views[-1][0] + views[-1][2])      # and the camera is there, not on its way
        carry = {n: b for n, b in boxes.items() if n in trees}
        rests = {n for n in there if not end or last.get(n) == p.poses[n].key()}
        stands = {}                                               # what does not stand on the ground itself: on what then? Its own name: on nothing
        for n in there:
            t, low = THINGS[n], boxes[n][:, 2].min()
            if n in rests and not p.poses[n].rides:
                top, by = _support(n, p, {**carry, n: boxes[n]}, trees)
                if by or low - top > .05:
                    stands[n] = by if low - top <= .05 else n
                sunk = max(0, ground_at(*boxes[n].mean(0)[:2])) - low
                if sunk > .05:
                    say("FAIL", f'"{n}" is sunk {sunk:.2f} m into the ground', now, .3)
            if t.front and n in rests and math.cos(math.radians(p.poses[n].turn - p.camera[1])) < -.1:
                near = "left" if p.camera[1] < 0 else "right"
                say("WARN", f'"{n}" turns its back to the viewer, who looks from the {near}: turned to the "{near}" or the "front" it shows its front', now, 2.4)
            on = p.on_picture(boxes[n])
            if n not in places:
                continue
            q = p.poses[n]
            w = _turned(places[n] * t.scale * q.scale, q.turn) + np.array(q.place + q.aside)
            states = [eyes.state(n, s) for s in w]
            outside = sum(s == OUTSIDE for s, _ in states) / len(states)
            hidden = [by for s, by in states if s == BEHIND]
            if n in rests and .12 < outside < .97:
                side = "left" if on[:, 0].min() < 0 else "right" if on[:, 0].max() > FRAME["w"] else "upper" if on[:, 1].min() < 0 else "lower"
                say("WARN", f'"{n}" is cut off by the {side} edge of the picture', now, .9)
            if n in rests and n in acts and outside >= .97 and everything:
                say("WARN", f'"{n}" went out of the picture: view("all") shows the places where things were built. Name it in the view, or let it leave()', now, .9)
            much, by = len(hidden) / len(states) / (1 - outside) if outside < .5 else 0, max(sorted(set(hidden)), key=hidden.count, default=None)
            if much > .7:
                say("WARN", f'"{n}" is hidden behind "{by}"', now, .9)
            elif much > .5 and n in acts and n in rests and not touch(n, by, p, boxes):      # what lies on it may cover it
                say("WARN", f'more than half of "{n}" is hidden behind "{by}"', now, 2.4)
        held = [n for n in carry if n not in stands]              # the lists grow while they are read
        for n in held:                                            # from the ground upwards: what stands on what is held
            held += [m for m in stands if m not in held and stands[m] == n]
        for n in held:                                            # a slip on a calendar and a picture on a wall hang there; so does what is on them. Nothing hangs on an arrow
            held += [m for m in stands if m not in held and (stands[m] == n or not THINGS[n].loose and touch(m, n, p, boxes))]
        flying = [n for n in stands if n not in held]
        while flying:
            group = [flying.pop()]
            for n in group:
                near = [m for m in flying if n in (m, stands[m]) or stands[n] == m or touch(m, n, p, boxes)]
                group += near
                flying = [m for m in flying if m not in near]
            face = {n: float(np.prod(np.sort(boxes[n].max(0) - boxes[n].min(0))[1:])) for n in group}
            chief = max(sorted(group), key=face.get)              # the largest carries the others, so it is the one to lower
            gap = boxes[chief][:, 2].min() - _support(chief, p, {chief: boxes[chief], **{n: b for n, b in carry.items() if n not in group}}, trees)[0]
            more, z = ", ".join(f'"{n}"' for n in sorted(group) if n != chief), p.poses[chief].place.z
            on = f" (with {more} on it)" if more else ""
            down = f'The third number of a place is the height of the foot, not of the middle: give "{chief}" {z - gap:.2f} there instead of {z:.2f}' + (", and lower what is on it as much" if more else "")
            if not THINGS[chief].air:
                say("FAIL", f'"{chief}"{on} floats {gap:.2f} m above what is under it, and hangs on nothing. {down}. Or put it against what should hold it', now, .3)
            elif face[chief] > 1.2:
                say("WARN", f'"{chief}"{on} stays {gap:.2f} m up in the air, because air=True allows it. That is right for a cloud or a balloon; a board, a wall or a shelf stands on something. {down}', now, .9)
        for n in names:
            if THINGS[n].loose and THINGS[n].way and p.there(n):
                way = THINGS[n].way[0] + THINGS[n].tip
                hidden = [by for s, by in (eyes.state(n, place) for place in _spread(way)) if s == BEHIND]
                head = THINGS[n].tip and eyes.state(n, THINGS[n].tip[0])[0] == BEHIND      # an arrow without its head says nothing
                if len(hidden) > (6 if head else 14):
                    say("WARN", f'"{n}" is hidden behind "{max(set(hidden), key=hidden.count)}"', now, .9)
                for b in there:
                    if frozenset((n, b)) not in _together and b in trees and _crosses(way, THINGS[b], p.poses[b], trees[b]):
                        say("WARN", f'"{n}" runs through "{b}": lead it past, or let it end there', now, .9)
        inside = [n for n in names if p.there(n) and not THINGS[n].flat and any(0 <= x <= FRAME["w"] and 0 <= y <= FRAME["h"] for x, y in p.on_picture(p.corners(n)))]
        if not inside:
            say("FAIL", "nothing is on the picture", now, .3)
        last = {n: p.poses[n].key() for n in there}
        now += step

    since, keys = {}, {}                                          # who goes through whom, and since when
    for i in range(int((stop - start) * 30 + 1e-6) + 1):          # every picture: a fast car is through a shut gate in a third of a second
        now = start + i / 30
        p = Picture(now)
        form(p)
        there = [n for n in solid if n in trees and p.there(n)]
        before, keys = keys, {n: (p.poses[n].key(), forms[n]) for n in there}
        boxes = {n: p.corners(n, boxed.get(n)) for n in there}
        ends = {n: (b.min(0), b.max(0)) for n, b in boxes.items()}
        for a, b in itertools.combinations(there, 2):
            (low, high), (low2, high2) = ends[a], ends[b]
            through = frozenset((a, b)) not in _together and not (low + .03 > high2).any() and not (low2 + .03 > high).any()
            if through:
                key = (a, b, keys[a], keys[b])
                if key not in known:
                    small, big = sorted((a, b), key=lambda n: float(np.prod(ends[n][1] - ends[n][0])))
                    known[key] = _through(THINGS[small], THINGS[big], p.poses[small], p.poses[big], surfaces)
                through = known[key]
            if not through:
                since.pop((a, b), None)
                continue
            first = since.setdefault((a, b), now)
            if not end or now - first > .24 or before.get(a) == keys[a] and before.get(b) == keys[b]:      # a shorter touch in passing disturbs nobody
                for t in (first, now):
                    say("FAIL", f'"{a}" and "{b}" go through each other', t, 0)
    return sorted(((k, a, b, what) for what, (k, a, b, least) in found.items() if b - a >= least - 1e-6), key=lambda f: (f[0], f[1]))


def fresh(folder=".", colors=None, fonts=None, scene=None):
    objects.fresh(folder, colors, fonts)
    for store in (_does, _views, _points, _together, _last, SCENE, _now):
        store.clear()
    SCENE.update(scene or {})
    data = bpy.data.cameras.new("camera")
    data.angle, data.sensor_fit = math.radians(FOV), "HORIZONTAL"
    s = bpy.context.scene
    s.camera = bpy.data.objects.new("camera", data)
    s.collection.objects.link(s.camera)
