"""Places where a film happens. Each has a ground, a background, its own light, and things that move a little. `Place` alone is empty, for a world built from an image.

A place is made with place(name, camera, ...) and moves with place.move(t). Characters stand around (0, 0); nothing of a place stands
between them and the camera. `ink` is the color in which letters can be read in front of it.
"""
import math

import numpy as np

import stage
from shapes import (TAU, Nodes, ball, ball_points, cloth, color, empty, flat, frames, grid_faces, ground_cover, lathe, mesh, painted, plain, shade, smooth_line, star_line, tube)


def soft(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def spread(v, s):
    """blurs an array over its first two axes, s: how far"""
    r = int(3 * s) + 1
    g = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
    g /= g.sum()
    for ax in (0, 1):
        p = np.pad(v, [(r, r) if i == ax else (0, 0) for i in range(v.ndim)], mode="edge")
        v = np.apply_along_axis(lambda q: np.convolve(q, g, "valid"), ax, p)
    return v


def sky_of(a, low, without=(), fine=200):
    """the sky of an image without what stands in front of it. a: rows from the top, columns, 3 linear colors; low: the height at which it ends; without: parts (left, right, bottom, top) that are covered.
    What is missing is filled from what lies around it"""
    k = max(1, round(max(a.shape[:2]) / fine))
    h, w = a.shape[0] // k, a.shape[1] // k
    b = a[: h * k, : w * k].reshape(h, k, w, k, 3).transpose(0, 2, 1, 3, 4).reshape(h, w, k * k, 3)
    seen = np.clip(b, 0, 1) ** (1 / 2.2)                    # as the eye sees it
    c, m, rough = np.median(b, 2), np.median(seen, 2), (seen.max(2) - seen.min(2)).max(-1)
    y, x = 1 - (np.arange(h) + .5) / h, (np.arange(w) + .5) / w
    sky = np.repeat((y > low)[:, None], w, 1)
    for l, r, lo, up in without:
        sky &= ~((x > l) & (x < r) & (y > lo)[:, None] & (y < up)[:, None])
    if sky.sum() < 40:
        raise SystemExit(f"image_sky(low={low:.2f}): there is no sky left above this height")
    calm = sky & (rough < .13)
    usual = np.stack([np.median(q[f], 0) if f.sum() > 3 else np.full(3, 9.) for q, f in zip(m, calm)])[:, None]
    free, sides = calm & (np.abs(m - usual).max(-1) < .03), ((0, 1), (0, -1), (1, 1), (1, -1))
    for _ in range(h + w):                                  # the sky is what can be reached from there without a hard step: clouds and glow are, letters, branches and birds are not
        old = free.sum()
        for ax, s in sides:
            free = free | (calm & np.roll(free, s, ax) & (np.abs(m - np.roll(m, s, ax)).max(-1) < .045))
        if free.sum() == old:
            break
    edge = ~free & sky
    for ax, s in sides:                                     # not the soft edge of what stands in front
        free = free & ~np.roll(edge, s, ax)
    around = lambda what, s: spread(what * free[..., None], s) / np.maximum(spread(free.astype(float), s), 1e-5)[..., None]
    out, done = np.zeros((h, w, 3)), np.zeros((h, w), bool)
    for s in (1., 2., 4., 8., 16., 32., 64.):
        much = spread(free.astype(float), s)
        new = ~done & (much > (.45 if s < 3 else .12))
        out[new], done = around(c, s)[new], done | new
    out[~done] = around(c, 90.)[~done]
    return spread(out, 1.4)


class Place:
    """by itself an empty world: the scene file builds what is in it"""
    ink, tint = "#26304a", "#ffffff"        # letters, and the thin line around them
    free = None                             # set by the film: a function that says whether a small thing may be seen at a point
    lit = None                              # the same for a lamp behind the letters: lit(point, t)
    ratio = 9 / 16                          # width of the picture for its height
    falling = ()

    def __init__(self, c=None):
        self.moving = []                    # functions of the time
        self.air = None

    def haze(self, c, start=3., end=60., most=.7):
        """air between the viewer and far things: they take on this color, from `start` metres behind the characters on; at `end` it is `most` of them. A color of the sky near the ground"""
        self.air = c, start, end, most

    def move(self, t):
        for f in self.moving:
            f(t)

    def height(self, x, y):
        return 0.

    # ---------- parts that several places use ----------
    def wide_ground(self, mat, far=60., wide=34.):
        x = np.concatenate([np.linspace(-wide, -4, 40), np.linspace(-3.9, 3.9, 90), np.linspace(4, wide, 40)])
        y = np.concatenate([np.linspace(-12, -2.6, 26), np.linspace(-2.5, 6, 90), np.linspace(6.3, far, 60)])
        X, Y = np.meshgrid(x, y)
        Z = np.vectorize(self.height)(X, Y)
        return mesh("ground", np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1), grid_faces(len(y), len(x), False), mat)

    def backdrop(self, stops, low=-4., high=46., glow=1., blend="B_SPLINE"):
        """the sky, 130 m away: its colors from the height low to the height high"""
        o = mesh("sky", [(-120, 130, -14), (120, 130, -14), (120, 130, 100), (-120, 130, 100)], [(0, 1, 2, 3)], painted("sky", stops, low, high, glow, blend=blend))
        o.visible_shadow = False
        return o

    def far_hills(self, rows, seed=3):
        """rows: (distance, height, color of the foot, color of the top), the far ones paler"""
        g = np.random.default_rng(seed)
        for i, (y, h, low, top) in enumerate(rows):
            x = np.linspace(-90, 90, 240)
            f = .16 / (1 + y / 45)
            z = h * (.55 + .32 * np.sin(x * f * 2.1 + g.uniform(0, 6)) + .16 * np.sin(x * f * 5.3 + g.uniform(0, 6)) + .05 * np.sin(x * f * 13 + g.uniform(0, 6)))
            V = np.vstack([np.stack([x, np.full_like(x, y), z], 1), np.stack([x, np.full_like(x, y), np.full_like(x, -9.)], 1)])
            o = mesh(f"hill{i}", V, [(j, 240 + j, 240 + j + 1, j + 1) for j in range(239)], painted(f"hill{i}", [(0, low), (1, top)], 0, h * 1.05, blend="EASE"), smooth=False)
            o.visible_shadow = False

    def cloud(self, at, size, mat, seed):
        g = np.random.default_rng(seed)
        e = empty(f"cloud{seed}", at)
        for i in range(7):
            x = (i - 3) / 3
            r = (1 - .55 * abs(x)) * g.uniform(.75, 1.05)
            ball(f"puff{seed}.{i}", (x * 1.35 * size, g.uniform(-.2, .2) * size, (r * .42 - .1) * size), (r * .62 * size, r * .5 * size, r * .50 * size), mat, e, seg=28, rings=18).visible_shadow = False
        self.moving.append(lambda t: setattr(e, "location", (at[0] + .10 * t, at[1], at[2])))
        return e


class Studio(Place):
    """one color all around, like in a photo studio: nothing distracts"""
    def __init__(self, c=None):
        super().__init__()
        c = c or "#cfe3ee"
        P = smooth_line([(0, -14, 0), (0, 0, 0), (0, 2.4, 0), (0, 3.6, .35), (0, 4.3, 1.5), (0, 4.5, 5), (0, 4.5, 14)], 60)
        mesh("cove", [(x, p[1], p[2]) for p in P for x in (-16, 16)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(59)], plain("cove", c, rough=.95, shine=.08))
        dark = sum(color(c)[:3]) / 3 < .22
        self.ink, self.tint = ("#fff6e6", "#1d2436") if dark else (self.ink, self.tint)
        stage.sky("#e6edf8", .78)
        stage.sun((.45, 1.0, -1.1), 2.5, "#fff0dc", 6)
        stage.lamp((-2.8, -5.0, 3.8), (0, 0, .9), 3.2, 190, "#fff6ea")
        stage.lamp((3.2, 2.0, 3.0), (0, 0, 1.0), 1.6, 90, "#ffe6c8")


class Meadow(Place):
    """a green hill on a clear day: clouds, round trees, flowers"""
    ink = "#1f3a63"

    def height(self, x, y):
        back = float(soft((y - 1.6) / 12))
        return .035 * math.sin(x * 1.1 + .6) * math.sin(y * .8) * float(soft((abs(x) - .9) / 2 + (abs(y) - .8) / 2)) + back * (1.5 * math.exp(-((x - 7) / 9) ** 2) + .9 * math.exp(-((x + 8) / 7) ** 2) - .25) - .3 * float(soft((y - 16) / 24))

    def __init__(self, c=None):
        super().__init__()
        self.wide_ground(ground_cover("grass", c or "#7cb356", scale=1.4, bump=.5, fine=120))
        self.backdrop([(0, "#eef8ff"), (.30, "#c5e6fa"), (.65, "#8accf3"), (1, "#5fb2ea")], blend="EASE")
        self.far_hills([(62, 7.5, "#b9dcae", "#9fd0a4"), (84, 11.5, "#cbe5d2", "#b3d8cd"), (106, 16., "#d8ecee", "#c3e0ea")])
        white = Nodes("cloud", "cloud", "#ffffff")
        white.set(Base_Color=color("#ffffff"), Roughness=1., Emission_Color=color("#dcecfb"), Emission_Strength=.55)
        for i, (x, y, z, s) in enumerate(((-7.6, 60, 14.6, 2.3), (8.8, 68, 18.4, 2.8), (-2.0, 84, 24.0, 2.6), (20, 74, 15, 3.0), (-22, 76, 19, 3.2))):
            self.cloud((x, y, z), s, white.m, i + 1)
        g = np.random.default_rng(8)
        trunk = plain("trunk", "#8a5c3b", rough=.9)
        for i, (x, y, s) in enumerate(((-3.6, 7.0, 1.05), (4.3, 8.5, 1.25), (-6.4, 12, 1.5), (7.8, 14, 1.6), (2.4, 15, 1.2), (-2.2, 17, 1.3))):
            z = self.height(x, y)
            lathe(f"trunk{i}", [(0, .13), (.3, .095), (.9, .08)], trunk, seg=20, rings=8, at=(x, y, z - .03))
            leaves = cloth(f"leaves{i}", ("#5ea84c", "#74b957", "#4f9d5b")[i % 3], vary=.10, scale=26, bump=.5)
            for j, (dx, dz, r) in enumerate(((0, 1.35, .62), (-.36, 1.05, .42), (.38, 1.10, .44), (.05, 1.78, .40))):
                ball(f"leaves{i}.{j}", (x + dx * s, y + .1 * j, z + dz * s), r * s, leaves, seg=32, rings=20)
        petals = [plain(f"petal{i}", q, rough=.7) for i, q in enumerate(("#ffffff", "#ffd84a", "#ff8fa8", "#c79bff"))]
        middle = plain("flower.middle", "#f7a928", rough=.7)
        stem = plain("stem", "#4f9640", rough=.8)
        for i in range(46):
            a, r = g.uniform(0, TAU), g.uniform(.75, 3.4)
            x, y = r * math.cos(a) * 1.1, r * math.sin(a) * .9 + .5
            if y < .25 and abs(x) < 1.0 or y < -1.6:       # none in front of the characters
                continue
            z, h = self.height(x, y), g.uniform(.07, .15)
            e = empty(f"flower{i}", (x, y, z))
            tube(f"stem{i}", [(0, 0, -.02), (.004, 0, h * .5), (0, 0, h)], .0045, stem, e, seg=6)
            k = g.uniform(.022, .032)
            for j in range(6):
                b = TAU * j / 6
                ball(f"petal{i}.{j}", (k * 1.05 * math.cos(b), -.008, h + k * 1.05 * math.sin(b)), (k * .72, .007, k * .72), petals[i % 4], e, seg=10, rings=7)
            ball(f"middle{i}", (0, -.013, h), (k * .55, .008, k * .55), middle, e, seg=10, rings=7)
            p, q = g.uniform(0, 6), g.uniform(1.2, 2.0)
            self.moving.append(lambda t, e=e, p=p, q=q: setattr(e, "rotation_euler", (0, .10 * math.sin(q * t + p), 0)))
        blade, tuft = [], g.uniform((-3.6, -1.8), (3.6, 5.0), (2600, 2))
        for x, y in tuft:
            z, h, w, d = self.height(x, y), g.uniform(.03, .075), g.uniform(.003, .006), g.uniform(-.02, .02)
            blade.append(((x - w, y, z - .005), (x + w, y, z - .005), (x + d, y - .008, z + h)))
        mesh("grass.blades", [p for b in blade for p in b], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(blade))], plain("blade", "#6fa94a", rough=.9), smooth=False)
        stage.sky("#cfe6fb", .85)
        stage.sun((.55, .95, -1.05), 3.6, "#fff1d6", 2.5)
        stage.lamp((-2.8, -5.2, 3.4), (0, 0, .9), 3.4, 150, "#fff8ec")


class Falling:
    """many small things that come down: snow, paper. They grow at the top and vanish at the ground, so none appears suddenly"""
    def __init__(self, things, box, speed, seed=1, turn=False):
        self.things, g = things, np.random.default_rng(seed)
        (x0, x1), (y0, y1), self.top = box
        n = len(things)
        self.x, self.y, self.z = g.uniform(x0, x1, n), g.uniform(y0, y1, n), g.uniform(0, self.top, n)
        self.v, self.p, self.m = g.uniform(*speed, n), g.uniform(0, TAU, n), g.uniform(.7, 1.5, n)
        self.turn, self.size = turn, [o.scale.copy() for o in things]

    def move(self, t, free=None):
        for i, o in enumerate(self.things):
            h = (self.z[i] - self.v[i] * t) % self.top
            at = (self.x[i] + .12 * math.sin(self.m[i] * t + self.p[i]) + .04 * t, self.y[i], h)
            k = min(1, (self.top - h) / .3, h / .1)
            if free:                            # small things keep away from faces and letters
                k *= free(at)
            o.location, o.scale = at, self.size[i] * max(k, .001)
            if self.turn:
                o.rotation_euler = (self.p[i] + 2.1 * self.m[i] * t, self.p[i] * 2 + 1.7 * self.m[i] * t, self.p[i])


class Snow(Place):
    """a snowy field with fir trees in the light of the morning; it snows"""
    ink = "#23406e"

    def height(self, x, y):
        return .05 * math.sin(x * .9 + 1) * math.cos(y * .7) * float(soft((abs(x) - .8) / 2 + (abs(y) - .8) / 2)) + float(soft((y - 2) / 12)) * (1.1 * math.exp(-((x + 7) / 7) ** 2) + 1.3 * math.exp(-((x - 9) / 8) ** 2) - .2)

    def __init__(self, c=None):
        super().__init__()
        snow = ground_cover("snow", "#f3f6fc", scale=2.2, bump=.35, fine=90, soft=.25)
        self.wide_ground(snow)
        self.backdrop([(0, "#ffe9d6"), (.22, "#ffdcc4"), (.45, "#e9dcee"), (.72, "#bcd3f3"), (1, "#93b9ea")], blend="EASE")
        self.far_hills([(60, 7., "#f3ecf2", "#d3dcef"), (84, 12., "#fbe9e2", "#dfe3f2"), (106, 17., "#ffe7d8", "#ebe5f0")], seed=6)
        g = np.random.default_rng(4)
        trunk = plain("trunk", "#6b4a35", rough=.9)
        for i, (x, y, s) in enumerate(((-2.9, 5.2, 1.15), (3.4, 6.4, 1.45), (-5.6, 9.5, 1.8), (6.6, 11, 2.0), (1.6, 13, 1.5), (-1.7, 15, 1.7), (9.5, 17, 2.2), (-9, 16, 2.3))):
            z = self.height(x, y) - .03
            lathe(f"trunk{i}", [(0, .10 * s), (.30 * s, .08 * s)], trunk, seg=16, rings=5, at=(x, y, z))
            green = cloth(f"fir{i}", ("#3f7a5e", "#356b57", "#4a8464")[i % 3], vary=.10, scale=36, bump=.6)
            for j in range(4):
                r, h, low = (.62 - .125 * j) * s, .62 * s, (.22 + .36 * j) * s
                w = g.uniform(0, 6)
                ruffle = lambda V, r=r, w=w: V * np.stack([1 + .07 * np.sin(9 * np.arctan2(V[:, 1], V[:, 0]) + w)] * 2 + [np.ones(len(V))], 1)
                P = np.array(smooth_line([(0, r * .72), (.02 * s, r), (h * .30, r * .66), (h * .72, r * .24), (h, .012)], 18))
                a = np.linspace(0, TAU, 44, endpoint=False)
                V = ruffle(np.vstack([np.stack([q * np.cos(a), q * np.sin(a), np.full(44, zz)], 1) for zz, q in P]))
                mesh(f"fir{i}.{j}", V, grid_faces(18, 44) + [tuple(range(44))[::-1]], green, at=(x, y, z + low))
                W = V[44 * 9:].copy()
                W[:, :2] *= 1.05
                W[:, 2] += .018 * s
                mesh(f"cap{i}.{j}", W, grid_faces(9, 44) + [tuple(range(9 * 44 - 44, 9 * 44))], snow, at=(x, y, z + low))
        flake = Nodes("flake", "flake")
        flake.set(Base_Color=color("#ffffff"), Roughness=.9, Emission_Color=color("#ffffff"), Emission_Strength=.35)
        near = [ball(f"flake{i}", (0, 0, 0), r, flake.m, seg=10, rings=7) for i, r in enumerate(g.uniform(.008, .015, 60))]
        far = [ball(f"farflake{i}", (0, 0, 0), r, flake.m, seg=8, rings=6) for i, r in enumerate(g.uniform(.018, .036, 150))]
        for o in near + far:
            o.visible_shadow = False
        self.falling = [Falling(near, ((-1.9, 1.9), (-2.6, .9), 3.2), (.28, .5), 2), Falling(far, ((-7, 7), (1.2, 11), 8.), (.4, .7), 3)]
        self.moving += [lambda t, f=f: f.move(t, self.free) for f in self.falling]
        stage.sky("#d5e2f8", .92)
        stage.sun((-.75, .95, -.80), 3.0, "#ffdcb8", 3)
        stage.lamp((2.8, -5.2, 3.4), (0, 0, .9), 3.4, 150, "#fff4e6")


class Party(Place):
    """a room made ready for a party: flags on a string, balloons, paper on the floor"""
    COLORS = ("#e8584f", "#f7c744", "#4fb0a5", "#5a8fe0", "#f29ab4")

    def __init__(self, c=None):
        super().__init__()
        c = c or "#bfe0e4"
        self.ink = "#4a2148" if sum(color(c)[:3]) / 3 > .22 else "#fff3dd"
        self.tint = "#ffffff" if self.ink == "#4a2148" else "#2a1822"
        g = np.random.default_rng(12)
        floor = Nodes("floor", "boards")
        floor.set(Base_Color=color("#d9b487"), Roughness=.42, Specular_IOR_Level=.35)
        mesh("floor", [(-14, -14, 0), (14, -14, 0), (14, 3.2, 0), (-14, 3.2, 0)], [(0, 1, 2, 3)], floor.m, smooth=False)
        gap = plain("gap", "#b98f62", rough=.8)
        for i in range(-20, 21):
            x = i * .34
            mesh(f"gap{i}", [(x, -14, .0012), (x + .008, -14, .0012), (x + .008, 3.2, .0012), (x, 3.2, .0012)], [(0, 1, 2, 3)], gap, smooth=False)
        mesh("wall", [(-14, 3.2, 0), (14, 3.2, 0), (14, 3.2, 12), (-14, 3.2, 12)], [(0, 1, 2, 3)], cloth("wall", c, vary=.02, scale=30, bump=.03, sheen=0), smooth=False)
        lower = cloth("panel", shade(c, .80), vary=.02, scale=30, bump=.03, sheen=0)
        mesh("panel", [(-14, 3.17, 0), (14, 3.17, 0), (14, 3.17, .62), (-14, 3.17, .62)], [(0, 1, 2, 3)], lower, smooth=False)
        tube("rail", [(-14, 3.15, .64), (14, 3.15, .64)], .030, plain("rail", "#fff7ea", rough=.5), seg=12)
        cord = plain("cord", "#fff7ea", rough=.8)
        paper = [cloth(f"flag{i}", q, vary=.02, scale=60, bump=.05, sheen=.1) for i, q in enumerate(self.COLORS)]
        for k, (z0, sag, y, first) in enumerate(((3.36, .30, 2.9, 0), (4.20, .45, 3.0, 2))):
            line = lambda u, z0=z0, sag=sag: z0 - sag * (1 - (2 * ((u / 3.4) % 1) - 1) ** 2)
            X = np.linspace(-6.8, 6.8, 160)
            tube(f"cord{k}", [(x, y, line(x)) for x in X], .008, cord, seg=6)
            for j, x in enumerate(np.arange(-6.6, 6.7, .40)):
                e = empty(f"flag{k}.{j}", (x, y - .012, line(x)))
                flat(f"flag{k}.{j}", [(-.135, 0), (.135, 0), (0, -.31)], .006, paper[(j + first) % 5], e, soft=.002)
                p = g.uniform(0, 6)
                self.moving.append(lambda t, e=e, p=p: setattr(e, "rotation_euler", (.10 * math.sin(1.5 * t + p), 0, .06 * math.sin(1.1 * t + 2 * p))))
        for i, (x, y, z, r) in enumerate(((-.79, 1.6, 1.30, .17), (-.88, 2.1, 1.66, .18), (.81, 1.7, 1.24, .18), (.88, 2.2, 1.63, .18), (-1.72, 1.9, 1.38, .24), (1.80, 1.9, 1.46, .23), (-2.35, 2.4, 1.95, .27), (2.45, 2.4, 1.90, .26))):
            e = empty(f"balloon{i}", (x, y, z))
            skin = plain(f"balloon{i}", self.COLORS[i % 5], rough=.16, shine=.5, coat=.6)
            ball(f"balloon{i}.skin", (0, 0, 0), (r * .86, r * .86, r), skin, e, seg=40, rings=28, bend=lambda V, r=r: np.stack([V[:, 0] * (1 + .16 * V[:, 2] / r), V[:, 1] * (1 + .16 * V[:, 2] / r), V[:, 2]], 1))
            lathe(f"balloon{i}.knot", [(-.035, .020), (-.03, .024), (0, .008)], skin, e, seg=16, rings=6, at=(0, 0, -r))
            tube(f"balloon{i}.string", [(0, 0, -r - .03), (.03, 0, -r - .35), (-.02, .02, -r - .8), (.01, .03, -z)], .004, cord, e, seg=6, n=24)
            p = g.uniform(0, 6)
            self.moving.append(lambda t, e=e, p=p, at=(x, y, z): (setattr(e, "location", (at[0] + .03 * math.sin(.9 * t + p), at[1], at[2] + .035 * math.sin(1.3 * t + 1.7 * p))), setattr(e, "rotation_euler", (0, .06 * math.sin(.8 * t + p), 0))))
        for i in range(70):
            a, r = g.uniform(0, TAU), g.uniform(.5, 2.8)
            if abs(r * math.cos(a)) < .60:      # none that seems to stick to a leg
                continue
            o = mesh(f"paper{i}", [(-.022, -.014, 0), (.022, -.014, .002), (.022, .014, 0), (-.022, .014, .003)], [(0, 1, 2, 3)], paper[i % 5], at=(r * math.cos(a) * 1.1, r * math.sin(a) * .8, .006), smooth=False)
            o.rotation_euler = (g.uniform(-.2, .2), g.uniform(-.2, .2), g.uniform(0, TAU))
        stage.sky("#fff3e6", .62)
        stage.lamp((-2.8, -4.8, 4.0), (0, 0, .9), 2.8, 260, "#fff6ea")
        stage.lamp((3.0, -2.6, 3.6), (0, .6, 1.0), 2.0, 110, "#ffe4c4")
        stage.lamp((0, 1.2, 4.6), (0, 3.2, 1.8), 2.4, 60, "#ffe2bd")


class Night(Place):
    """a hill at night: stars, a big moon, little lamps on a string"""
    ink, tint = "#fff1cf", "#18224a"

    def height(self, x, y):
        return .04 * math.sin(x * 1.1) * math.sin(y * .8 + 1) * float(soft((abs(x) - .9) / 2 + (abs(y) - .8) / 2)) - .5 * float(soft((y - 3) / 10))

    def __init__(self, c=None):
        super().__init__()
        self.wide_ground(ground_cover("grass", c or "#54857c", scale=1.4, bump=.5, fine=120))
        self.backdrop([(0, "#6d6fb4"), (.16, "#4f5aa6"), (.42, "#2f3f86"), (.75, "#1d2a63"), (1, "#141d4a")], blend="EASE")
        self.far_hills([(56, 6., "#37477f", "#2c3b72"), (80, 10., "#4a568f", "#3a4882")], seed=9)
        g = np.random.default_rng(21)
        star, dot = plain("star", "#fff4d6", glow=3.2), plain("dot", "#c3cdf5", glow=1.1)
        P, F, k = [], [], 0
        for i in range(190):
            x, z, r = g.uniform(-46, 46), g.uniform(9, 74), g.choice([.06, .09, .14], p=[.55, .33, .12])
            n = 4 if r < .12 else 5
            pts = star_line(r * 3.4, n, .36)
            P += [(x + a, 124, z + b) for a, b in pts]
            F.append(tuple(range(k, k + len(pts))))
            k += len(pts)
        mesh("stars", P, F, dot, smooth=False).visible_shadow = False
        big = [flat(f"star{i}", star_line(s, 5, .5), .02, star, at=(x, 118, z), soft=.02) for i, (x, z, s) in enumerate(((-15, 24, 1.7), (-6, 29.5, 1.4), (-19, 15.5, 1.3), (3, 23.5, 1.1), (30, 30, 1.8)))]
        self.moving.append(lambda t: [setattr(o, "scale", (.80 + .28 * math.sin(1.9 * t + 2.1 * i),) * 3) for i, o in enumerate(big)])
        moon = Nodes("moon", "moon")
        e, n = moon.add("Emission", Strength=.80), moon.add("TexNoise", Scale=.28, Detail=3.)
        mix = moon.add("Mix", data_type="RGBA")
        mix.inputs[6].default_value, mix.inputs[7].default_value = color("#a9b8ea"), color("#cfd8f7")
        moon.join(n.outputs["Fac"], mix.inputs["Factor"])
        moon.join(mix.outputs[2], e.inputs["Color"])
        moon.join(e.outputs[0], moon.out.inputs["Surface"])
        ball("moon", (23. * self.ratio, 112, 21.5), 3.6, moon.m, seg=64, rings=40).visible_shadow = False
        cord, bulb = plain("cord", "#1c2342", rough=.8), plain("bulb", "#ffd98a", glow=5.)
        for k, (y, z0, sag) in enumerate(((2.0, 3.55, .30), (3.2, 4.5, .40))):
            line = lambda u, z0=z0, sag=sag: z0 - sag * (1 - (2 * ((u / 3.6 + .5) % 1) - 1) ** 2)
            tube(f"cord{k}", [(x, y, line(x)) for x in np.linspace(-7.2, 7.2, 160)], .010, cord, seg=6)
            for j, x in enumerate(np.arange(-7.0, 7.1, .42)):
                o = ball(f"bulb{k}.{j}", (x, y, line(x) - .050), (.034, .034, .044), bulb, seg=16, rings=12)
                o.visible_shadow = False
                self.moving.append(lambda t, o=o: setattr(o, "scale", (max(.001, self.lit(o.location, t) if self.lit else 1),) * 3))      # a lamp between two letters looks like a full stop
        for x, y in ((-1.8, 2.0), (1.8, 2.0)):
            tube(f"pole{x}", [(x, y, -.1), (x, y, 3.57)], .026, cord, seg=12)
        fly = plain("firefly", "#ffe58a", glow=7.)
        flies = [ball(f"firefly{i}", (0, 0, 0), .011, fly, seg=8, rings=6) for i in range(26)]
        where = g.uniform((-2.3, -.9, .12), (2.3, 3.2, 1.5), (26, 3))
        for o in flies:
            o.visible_shadow = False

        def glow(t):
            for i, (o, (x, y, z)) in enumerate(zip(flies, where)):
                o.location = (x + .22 * math.sin(.5 * t + i), y + .15 * math.sin(.37 * t + 2 * i), z + .16 * math.sin(.61 * t + 3 * i))
                o.scale = (max(.001, .5 + .5 * math.sin(1.7 * t + 2.4 * i)) * (self.free(o.location) if self.free else 1),) * 3
        self.moving.append(glow)
        stage.sky("#5e6fb8", .55)
        stage.sun((-.5, -.55, -.75), 2.2, "#bcd0ff", 3)
        stage.lamp((-2.6, -4.8, 3.2), (0, 0, .9), 3.0, 230, "#ffe2b6")
        stage.lamp((2.4, 1.6, 3.2), (0, 0, 1.0), 1.2, 90, "#ffcf87")


PLACES = dict(studio=Studio, meadow=Meadow, snow=Snow, party=Party, night=Night)
