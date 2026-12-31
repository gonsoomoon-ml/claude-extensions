"""Many small forms in one mesh, each in its own color: what makes a wall, a roof, a tree or a town out of an area. from heap import Heap, colored"""
import math

import bpy
import numpy as np
from mathutils import Euler

from shapes import TAU, Nodes, color, frames, link, smooth_line


def rgb(c):
    return np.array(color(c)[:3])


class Heap:
    """many small forms in one mesh: the tiles of a roof, the stones of a wall, the leaves of a tree, a hundred windows. Thousands of them cost as little as one thing.
    Everywhere c is a color, or (r, g, b), for the whole form; ball, tube, grid and sweep also take one for each point. h = Heap(); h.box(...); h.ball(...); h.make("wall", colored("wall"))"""
    def __init__(self, seed=0):
        self.V, self.F, self.C, self.S, self.n, self.g = [], [], [], [], 0, np.random.default_rng(seed)

    def add(self, V, F, c, smooth=True):
        """any form: its points and its faces"""
        V = np.asarray(V, float).reshape(-1, 3)
        c = np.asarray(rgb(c) if isinstance(c, str) else c, float)
        self.V.append(V)
        self.C.append(np.broadcast_to(c, (len(V), 3)))
        self.F += [tuple(int(i) + self.n for i in f) for f in F]
        self.S += [smooth] * len(F)
        self.n += len(V)

    def vary(self, c, much=.08):
        """the color a little lighter or darker, by chance: no two stones are alike"""
        c = np.asarray(rgb(c) if isinstance(c, str) else c, float)
        return np.clip(c * (1 + self.g.normal(0, much)) * (1 + self.g.normal(0, much * .3, 3)), 0, 1)

    def ball(self, at, r, c, seg=12, rings=8, turn=None, bend=None):
        """r: one radius or three. turn: angles, before it goes to its place; bend: a function that moves the points, before the turn"""
        r = np.array((r,) * 3 if np.isscalar(r) else r, float)
        b, a = np.linspace(-math.pi / 2, math.pi / 2, rings), np.linspace(0, TAU, seg, endpoint=False)
        b, a = np.repeat(b, seg), np.tile(a, rings)
        V = np.stack([r[0] * np.cos(b) * np.cos(a), r[1] * np.cos(b) * np.sin(a), r[2] * np.sin(b)], 1)
        if bend:
            V = bend(V)
        if turn is not None:
            V = V @ np.array(Euler(turn).to_matrix() if len(np.shape(turn)) == 1 else turn).T
        F = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(rings - 1) for j in range(seg)]
        self.add(V + np.asarray(at, float), F, c)

    def tube(self, P, r, c, seg=8, n=None, closed=False, caps=True, flat=1.):
        """a round line. flat: its height as a part of its width, for lines that lie on something (seen from the front: thinner towards the viewer)"""
        P = np.asarray(P, float)
        if n:
            P = smooth_line(P, n)
        if closed:
            P = np.vstack([P, P[:1]])
        k = len(P)
        R = np.interp(np.linspace(0, 1, k), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r))
        T, N, B = frames(P)
        a = np.linspace(0, TAU, seg, endpoint=False)
        V = np.vstack([p + q * (np.cos(a)[:, None] * u + flat * np.sin(a)[:, None] * v) for p, q, u, v in zip(P, R, N, B)])
        F = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(k - 1) for j in range(seg)]
        if caps and not closed:
            F += [tuple(range(seg))[::-1], tuple(range((k - 1) * seg, k * seg))]
        c = np.asarray(rgb(c) if isinstance(c, str) else c, float)
        self.add(V, F, np.repeat(c, seg, 0) if c.ndim == 2 and len(c) == k else c)

    def grid(self, Q, c, smooth=True, wrap=False):
        """a bent area through points Q[row][column]"""
        Q = np.asarray(Q, float)
        m, n = Q.shape[:2]
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n if wrap else n - 1)]
        c = np.asarray(rgb(c) if isinstance(c, str) else c, float)
        self.add(Q.reshape(-1, 3), F, c.reshape(-1, 3) if c.ndim == 3 else c, smooth)

    def hexa(self, K, c, e=.012):
        """a body with eight corners, the four below then the four above, both the same way around, with cut edges: beams, posts, slabs, houses"""
        K = np.asarray(K, float)
        m = K.mean(0)
        sides = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        if np.dot(np.cross(K[1] - K[0], K[3] - K[0]), K[4] - K[0]) < 0:        # the other way around
            sides = [s[::-1] for s in sides]
        V, at = [], {}
        for s, f in enumerate(sides):
            q = K[list(f)]
            for i, k in enumerate(f):
                a, b = q[(i + 1) % 4] - q[i], q[i - 1] - q[i]
                la, lb = np.linalg.norm(a) + 1e-9, np.linalg.norm(b) + 1e-9
                at[s, k] = len(V)
                V.append(q[i] + a / la * min(e, .45 * la) + b / lb * min(e, .45 * lb))
        F = [tuple(at[s, k] for k in f) for s, f in enumerate(sides)]
        for s, f in enumerate(sides):
            for i in range(4):
                a, b = f[i], f[(i + 1) % 4]
                for t in range(s + 1, 6):
                    if a in sides[t] and b in sides[t]:
                        F.append((at[s, b], at[s, a], at[t, a], at[t, b]))
        for k in range(8):
            t = [s for s, f in enumerate(sides) if k in f]
            q = [at[s, k] for s in t]
            nrm = np.cross(np.array(V[q[1]]) - V[q[0]], np.array(V[q[2]]) - V[q[0]])
            F.append(tuple(q if np.dot(nrm, K[k] - m) > 0 else q[::-1]))
        self.add(V, F, c, False)

    def box(self, at, size, c, turn=(0, 0, 0), e=.01):
        """e: how wide its edges are cut"""
        x, y, z = np.asarray(size, float) / 2
        K = np.array([(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)])
        self.hexa(K @ np.array(Euler(turn).to_matrix()).T + np.asarray(at, float), c, e)

    def beam(self, a, b, wide, high, c, up=(0, 0, 1), e=.01):
        """a beam from a to b; wide: across, high: along `up`"""
        a, b = np.asarray(a, float), np.asarray(b, float)
        t = (b - a) / (np.linalg.norm(b - a) + 1e-9)
        s = np.cross(t, up)
        s /= np.linalg.norm(s) + 1e-9
        u = np.cross(s, t)
        q = [-s * wide / 2 - u * high / 2, s * wide / 2 - u * high / 2, s * wide / 2 + u * high / 2, -s * wide / 2 + u * high / 2]
        self.hexa([a + x for x in q] + [b + x for x in q], c, e)

    def sweep(self, line, outline, c, up=(0, 0, 1), closed=True, caps=True, smooth=False, size=None):
        """an outline [(across, up), ...] drawn along a line: ridges, boards, snow. c: a color, or one for each point of the outline. size: how big it is at each point of the line"""
        L = np.asarray(line, float)
        n, m = len(L), len(outline)
        T = np.gradient(L, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
        U = np.tile(np.asarray(up, float), (n, 1)) if np.ndim(up) == 1 else np.asarray(up, float)
        S = np.cross(T, U)
        S /= np.linalg.norm(S, axis=1)[:, None] + 1e-9
        U = np.cross(S, T)
        O = np.asarray(outline, float)
        k = np.ones(n) if size is None else np.asarray(size, float)
        V = np.stack([p + q * (O[:, :1] * s + O[:, 1:] * u) for p, s, u, q in zip(L, S, U, k)])
        c = np.asarray(rgb(c) if isinstance(c, str) else c, float)
        if smooth:
            F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m if closed else m - 1)]
            if caps and closed:
                F += [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))]
            self.add(V.reshape(-1, 3), F, np.tile(c, (n, 1)) if c.ndim == 2 else c, True)
            return
        for j in range(m if closed else m - 1):                 # every side with points of its own: sharp edges
            a, b = V[:, j], V[:, (j + 1) % m]
            self.add(np.vstack([a, b]), [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)], c[j] if c.ndim == 2 else c, True)
        if caps and closed:
            for i, turn in ((0, -1), (n - 1, 1)):
                self.add(V[i], [tuple(range(m))[::turn]], c[0] if c.ndim == 2 else c, False)

    def make(self, name, mat, parent=None, at=None, shadow=True):
        """makes one thing of everything that lies on the heap. mat: colored(...) shows each form in its color"""
        m = bpy.data.meshes.new(name)
        V, C = np.vstack(self.V), np.vstack(self.C)
        m.from_pydata(V.tolist(), [], self.F)
        m.polygons.foreach_set("use_smooth", self.S)
        a = m.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.hstack([C, np.ones((len(C), 1))]).astype(np.float32).ravel())
        m.materials.append(mat)
        m.update()
        o = link(bpy.data.objects.new(name, m), parent, at)
        o.visible_shadow = shadow
        return o


def colored(name, rough=.8, shine=.25, vary=.10, scale=14., bump=.12, glow=0., sheen=0., coat=0., deep=.01, stretch=(1, 1, 1)):
    """for Heap.make(): every form in its own color, a little uneven. vary: how uneven, bump and deep: how rough to the touch, stretch: (1, 1, .1) draws the unevenness out into fibres.
    glow: how much it shines in its own color, for far things in the haze"""
    k = Nodes(name, "colored", rough, shine, vary, scale, bump, glow, sheen, coat, deep, stretch)
    c = k.add("VertexColor", layer_name="Col")
    where, m = k.add("TexCoord"), k.add("Mapping")
    m.inputs["Scale"].default_value = stretch
    k.join(where.outputs["Object"], m.inputs["Vector"])
    a, b = k.add("TexNoise", Scale=scale * .22, Detail=4., Roughness=.6), k.add("TexNoise", Scale=scale, Detail=5., Roughness=.65)
    for t in (a, b):
        k.join(m.outputs[0], t.inputs["Vector"])
    both = k.add("Math", operation="ADD")
    k.join(a.outputs["Fac"], both.inputs[0])
    k.join(b.outputs["Fac"], both.inputs[1])
    r = k.add("MapRange")
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value, r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .7, 1.3, 1 - vary, 1 + vary
    k.join(both.outputs[0], r.inputs["Value"])
    s = k.add("VectorMath", operation="SCALE")
    k.join(c.outputs["Color"], s.inputs[0])
    k.join(r.outputs[0], s.inputs["Scale"])
    k.join(s.outputs[0], k.body.inputs["Base Color"])
    if bump:
        h = k.add("Bump", Strength=bump, Distance=deep)
        k.join(b.outputs["Fac"], h.inputs["Height"])
        k.join(h.outputs[0], k.body.inputs["Normal"])
    k.set(Roughness=rough, Specular_IOR_Level=shine, Sheen_Weight=sheen, Sheen_Roughness=.45, Coat_Weight=coat)
    if glow:
        k.join(s.outputs[0], k.body.inputs["Emission Color"])
        k.set(Emission_Strength=glow)
    return k.m
