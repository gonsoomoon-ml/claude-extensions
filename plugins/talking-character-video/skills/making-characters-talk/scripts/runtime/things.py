"""Things to hold and things that fly through the picture."""
import math

import bpy
import numpy as np
from mathutils import Vector

from shapes import TAU, ball, cloth, color, copy_of, empty, flat, heart_line, lathe, mesh, plain, puffy, rounded_box, shade, tube


# ---------- to hold in front of the belly, with both hands; each returns (its carrier, the distance between the hands) ----------

def gift(name, parent, c="red", ribbon="cream"):
    e = empty(name, parent=parent)
    paper, band = plain(name + ".paper", c, rough=.42, shine=.4), plain(name + ".ribbon", ribbon, rough=.35, shine=.5)
    rounded_box(name + ".box", (0, 0, .075), (.25, .19, .15), .012, paper, e)
    rounded_box(name + ".lid", (0, 0, .165), (.27, .21, .045), .012, plain(name + ".lid", shade(c, 1.12), rough=.42, shine=.4), e)
    for size in ((.045, .216, .196), (.276, .045, .196)):
        rounded_box(name + ".band", (0, 0, .097), size, .006, band, e)
    for i in (-1, 1):
        tube(f"{name}.loop{i}", [(0, 0, .192), (.050 * i, -.02, .245), (.095 * i, 0, .235), (.060 * i, .015, .200), (0, 0, .194)], [.012, .017, .018, .015, .011], band, e, n=28)
    ball(name + ".knot", (0, -.004, .200), (.020, .018, .016), band, e)
    return e, .30


def flowers(name, parent, c="pink"):
    e = empty(name, parent=parent)
    wrap = cloth(name + ".paper", "cream", vary=.03, scale=50, bump=.08)
    lathe(name + ".cone", [(-.13, .022), (-.04, .045), (.06, .088), (.12, .130)], wrap, e, folds=9, fold=.006, caps=False, deep=.8)
    tube(name + ".tie", [(.048 * math.cos(a), .040 * math.sin(a), -.030) for a in np.linspace(0, TAU, 24, endpoint=False)], .010, plain(name + ".tie", c, rough=.4), e, closed=True)
    leaf = cloth(name + ".leaf", "#5fa35c", vary=.08, scale=30, bump=.2)
    for i in range(9):
        a = TAU * i / 9
        ball(f"{name}.leaf{i}", (.105 * math.cos(a), .085 * math.sin(a), .135), (.040, .018, .060), leaf, e, seg=16, rings=10, turn=(0, 0, a))
    heads = [plain(f"{name}.petal{i}", q, rough=.6) for i, q in enumerate((c, "#fff3e0", "#ffcf5c"))]
    middle = plain(name + ".middle", "#f2a02c", rough=.7)
    for i, (x, y, z) in enumerate(((0, -.030, .205), (-.075, -.045, .165), (.075, -.045, .168), (-.045, .035, .200), (.050, .035, .196), (0, -.080, .150))):
        for j in range(7):
            b = TAU * j / 7
            ball(f"{name}.petal{i}.{j}", (x + .028 * math.cos(b), y - .010, z + .028 * math.sin(b)), (.021, .011, .021), heads[i % 3], e, seg=12, rings=8)
        ball(f"{name}.middle{i}", (x, y - .018, z), (.016, .010, .016), middle, e, seg=12, rings=8)
    return e, .13


def card(name, parent, c="cream"):
    e = empty(name, parent=parent)
    rounded_box(name + ".paper", (0, 0, .085), (.29, .010, .19), .005, plain(name + ".paper", c, rough=.6, shine=.2), e)
    flap = plain(name + ".flap", shade(c, .90), rough=.6, shine=.2)
    flat(name + ".flap", [(-.140, .176), (.140, .176), (0, .070)], .003, flap, e, (0, -.007, 0), soft=.001)
    puffy(name + ".seal", heart_line(.062), .018, plain(name + ".seal", "red", rough=.35, shine=.5), e, (0, -.012, .085))
    return e, .31


def heart(name, parent, c="red"):
    e = empty(name, parent=parent)
    puffy(name + ".heart", heart_line(.29), .11, plain(name + ".heart", c, rough=.30, shine=.5, coat=.4), e, (0, 0, .105))
    return e, .27


HOLD = dict(gift=gift, flowers=flowers, card=card, heart=heart)


# ---------- flying ----------

class Hearts:
    """small hearts that rise from somebody and grow smaller far above"""
    def __init__(self, name, start, seconds, c="coral", seed=3):
        n = round(min(40, max(8, 8 * seconds)))               # as many in every second, however long it lasts
        g = np.random.default_rng(seed)
        m = plain(name, c, rough=.35, shine=.5, glow=.25)
        self.things = [puffy(f"{name}.{i}", heart_line(s), s * .38, m) for i, s in enumerate(g.uniform(.055, .120, n))]
        for o in self.things:
            o.visible_shadow = False
        self.at = start + np.sort(g.uniform(0, max(.1, seconds - .2), n))
        self.side, self.up, self.deep, self.p = np.where(np.arange(n) % 2, 1, -1) * g.uniform(.38, .85, n), g.uniform(.50, .72, n), g.uniform(-.55, -.15, n), g.uniform(0, TAU, n)

    def pose(self, t, home, free):
        for i, o in enumerate(self.things):
            u = t - self.at[i]
            if not 0 < u < 2.6:
                o.scale = (.001,) * 3
                continue
            out = 1 - math.exp(-3.0 * u)
            at = (home[0] + self.side[i] * out + .05 * math.sin(2.4 * u + self.p[i]), home[1] - .20 + self.deep[i] * out, home[2] + self.up[i] * u + .10)
            k = min(1, u / .22) * min(1, (2.6 - u) / .7) * free(at)
            o.location, o.scale = at, (max(k, .001),) * 3
            o.rotation_euler = (0, .28 * math.sin(2.1 * u + self.p[i]), .3 * math.sin(1.6 * u + self.p[i]))


class Sparks:
    """small stars with four points that look to the viewer. up > 0: they rise from a place and come down again, as from a gift that is opened; up = 0: they fly apart to all sides, as around a word"""
    def __init__(self, name, start, seconds, n, up, wide, size, c, seed=3):
        g, base = np.random.default_rng(seed), np.array(color(c)[:3])
        L = [(math.cos(TAU * i / 16) * r, 0, math.sin(TAU * i / 16) * r) for i in range(16) for r in [(1., .30, .19, .30)[i % 4]]]
        mats = [plain(f"{name}.{i}", tuple(base + (1 - base) * k), rough=.5, glow=1.2) for i, k in enumerate((0., .55))]
        first = [mesh(f"{name}.star{i}", [(0, 0, 0)] + L, [(0, 1 + j, 1 + (j + 1) % 16) for j in range(16)], m, smooth=False) for i, m in enumerate(mats)]
        self.things = first + [copy_of(first[i % 2]) for i in range(n - 2)]
        for o in self.things:
            o.visible_shadow = False
        a = TAU * (np.arange(n) + g.uniform(-.3, .3, n)) / n                    # to all sides, evenly
        far = wide * g.uniform(.6, 1., n)
        self.up, self.start = up, start
        self.at = start + (seconds * (np.arange(n) / n) ** 1.15 if up else g.uniform(0, .08, n))
        self.long = g.uniform(1.1, 1.8, n) if up else g.uniform(.7, 1.1, n)
        self.side = np.stack([np.cos(a) * far, -.10 * np.ones(n), np.sin(a) * far], 1) if not up else np.stack([g.normal(0, .5, n) * wide, g.normal(0, .2, n) * wide - .1, up * g.uniform(.65, 1.15, n)], 1)
        self.size, self.p = size * g.uniform(.5, 1.2, n), g.uniform(0, TAU, n)

    def pose(self, t, home, tip, free):
        for i, o in enumerate(self.things):
            u = (t - self.at[i]) / self.long[i]
            if not 0 < u < 1:
                o.scale = (.001,) * 3
                continue
            s = t - self.at[i]
            if self.up:
                at = Vector(home) + Vector(self.side[i]) * s + Vector((.03 * math.sin(4 * s + self.p[i]), 0, -.45 * s * s))
                k = min(1., s / .10) * (1 - u ** 2.2) * (.72 + .28 * math.sin(15 * s + self.p[i]))
            else:
                at = Vector(home) + Vector(self.side[i]) * (.35 + .65 * (1 - (1 - u) ** 2.6))
                k = min(1., u / .12) * (1 - u ** 2.5)
            o.location, o.scale = at, (max(.001, self.size[i] * k * (free(at) if self.up else 1.)),) * 3
            o.rotation_euler = (tip, .5 * math.sin(3 * s + self.p[i]), 0)


class Confetti:
    """pieces of colored paper that come down all over the picture"""
    COLORS = ("#e8584f", "#f7c744", "#4fb0a5", "#5a8fe0", "#f29ab4", "#fff3dd")

    def __init__(self, name, start, seconds, n=110, seed=5):
        g = np.random.default_rng(seed)
        mats = [plain(f"{name}.{i}", q, rough=.45, shine=.4, glow=.10) for i, q in enumerate(self.COLORS)]
        w = g.uniform(.018, .034, n)
        self.things = [mesh(f"{name}.{i}", [(-a, -a * .6, 0), (a, -a * .6, .004), (a, a * .6, 0), (-a, a * .6, .004)], [(0, 1, 2, 3)], mats[i % 6], smooth=False) for i, a in enumerate(w)]
        for o in self.things:
            o.visible_shadow = False
        self.at, self.v = start + g.uniform(0, max(.1, seconds - 1.0), n), g.uniform(.75, 1.25, n)
        self.x, self.y, self.p, self.m = g.uniform(-1.7, 1.7, n), g.uniform(-1.6, 1.4, n), g.uniform(0, TAU, n), g.uniform(2.5, 6., n)

    def pose(self, t, top, free):
        for i, o in enumerate(self.things):
            u = t - self.at[i]
            z = top - self.v[i] * u
            if u <= 0 or z < .01:
                o.scale = (.001,) * 3
                continue
            at = (self.x[i] + .10 * math.sin(2.2 * u + self.p[i]), self.y[i], z)
            o.location, o.scale = at, (max(.001, min(1, z / .15) * free(at)),) * 3
            o.rotation_euler = (self.m[i] * u + self.p[i], .8 * self.m[i] * u, self.p[i])
