"""Shapes and materials made from numbers, for Blender. Nothing here knows about characters or films.

Lengths are metres, angles radians. x runs to the right of the picture, y away from the viewer, z up.
"""
import hashlib
import math
import os

import bpy
import numpy as np
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

TAU = 2 * math.pi


# ---------- the file and its objects ----------

def fresh():
    """an empty file, without the cube, lamp and camera that Blender starts with"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def link(o, parent=None, at=None):
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    if at is not None:
        o.location = at
    return o


def empty(name, at=(0, 0, 0), parent=None):
    """a point that carries other things along"""
    return link(bpy.data.objects.new(name, None), parent, at)


def paint(o, mat):
    """gives a form its material; a color alone becomes a plain one"""
    if isinstance(mat, (str, tuple)):
        name = f"plain.{mat}"
        mat = bpy.data.materials.get(name) or plain(name, mat)
    if mat:
        o.materials.append(mat)


def copy_of(o, at=None, turn=None, scale=None, parent=None):
    """another one of a thing with everything that it carries: windows, trees, houses. It shares the forms, so a thousand cost little"""
    c = link(o.copy(), parent or o.parent, at)
    if turn is not None:
        c.rotation_euler = turn
    if scale is not None:
        c.scale = (scale,) * 3 if np.isscalar(scale) else scale
    for child in o.children:
        copy_of(child, parent=c)
    return c


def mesh(name, V, F, mat=None, parent=None, at=None, smooth=True, uv=None, around=False):
    """V: points, F: faces as numbers of points. uv: where each point lies on the picture of its material. around: the picture goes once around the form, so that its end meets its beginning"""
    m = bpy.data.meshes.new(name)
    m.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F])
    m.update()
    if smooth:
        m.shade_smooth()
    paint(m, mat)
    if uv is not None:
        corner = np.empty(len(m.loops), int)
        m.loops.foreach_get("vertex_index", corner)
        at_corner, first = np.asarray(uv, np.float32)[corner], 0
        for f in F:
            for u in at_corner[first:first + len(f)].T if around and len(f) < 5 else ():
                if u.max() - u.min() > .5:
                    u[u < .5] += 1
            first += len(f)
        m.uv_layers.new(name="UVMap").data.foreach_set("uv", at_corner.ravel())
    return link(bpy.data.objects.new(name, m), parent, at)


# ---------- lines and faces ----------

def smooth_line(P, n):
    """n points on a soft curve through the given points"""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, len(P) - 1 - 1e-9, n)
    i = t.astype(int)
    f = (t - i)[:, None]
    a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


def grid_faces(rows, cols, wrap=True):
    F = []
    for i in range(rows - 1):
        for j in range(cols if wrap else cols - 1):
            k = (j + 1) % cols
            F.append((i * cols + j, i * cols + k, (i + 1) * cols + k, (i + 1) * cols + j))
    return F


def frames(P):
    """for every point of a line: its direction, and two directions across it that do not twist"""
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    n = np.cross(T[0], [0, 0, 1.])
    if np.linalg.norm(n) < 1e-3:
        n = np.cross(T[0], [1., 0, 0])
    N = [n / np.linalg.norm(n)]
    for t in T[1:]:
        n = N[-1] - t * np.dot(N[-1], t)
        N.append(n / (np.linalg.norm(n) + 1e-12))
    N = np.array(N)
    return T, N, np.cross(T, N)


# ---------- bodies ----------

def lathe(name, profile, mat, parent=None, seg=64, rings=40, deep=1., at=None, caps=True, folds=0, fold=.01):
    """a round body from (height, radius) points; `deep` flattens it from front to back, `folds` lays it in folds"""
    L = smooth_line(profile, rings)
    L[:, 1] = np.maximum(L[:, 1], 0)
    a = np.linspace(0, TAU, seg, endpoint=False)
    V = []
    for z, r in L:
        k = r + (fold * (np.sin(a * folds + .6 * np.sin(a * 3)) + .35 * np.sin(2 * a * folds + 1.3)) if folds else 0)
        V.append(np.stack([k * np.cos(a), deep * k * np.sin(a), np.full(seg, z)], 1))
    F = grid_faces(rings, seg)
    if caps:
        F += [tuple(range(seg))[::-1], tuple(range((rings - 1) * seg, rings * seg))]
    uv = np.stack([np.tile(np.linspace(0, 1, seg, endpoint=False), rings), np.repeat(np.linspace(0, 1, rings), seg)], 1)
    return mesh(name, np.vstack(V), F, mat, parent, at, uv=uv, around=True)


def ball_points(r, seg=40, rings=20):
    r = (r,) * 3 if np.isscalar(r) else r
    b, a = np.linspace(-math.pi / 2, math.pi / 2, rings), np.linspace(0, TAU, seg, endpoint=False)
    b, a = np.repeat(b, seg), np.tile(a, rings)
    return np.stack([r[0] * np.cos(b) * np.cos(a), r[1] * np.cos(b) * np.sin(a), r[2] * np.sin(b)], 1)


def ball(name, at, r, mat, parent=None, seg=40, rings=20, turn=(0, 0, 0), bend=None, weave=None):
    """a ball or an egg; `bend` may move its points: a function that takes and gives an array of (x, y, z).
    weave: for knitted things, how much of the pattern goes around it and up"""
    V = ball_points(r, seg, rings)
    uv = np.stack([np.tile(np.linspace(0, 1, seg, endpoint=False), rings), np.repeat(np.linspace(0, 1, rings), seg)], 1) if weave else None
    o = mesh(name, bend(V) if bend else V, grid_faces(rings, seg), mat, parent, at, uv=uv, around=True)
    if weave:
        layer = o.data.uv_layers[0].data
        q = np.empty(len(layer) * 2, np.float32)
        layer.foreach_get("uv", q)
        layer.foreach_set("uv", (q.reshape(-1, 2) * weave).astype(np.float32).ravel())
    o.rotation_euler = turn
    return o


def rounded_box(name, at, size, r, mat, parent=None, bulge=0., turn=(0, 0, 0)):
    """a box with round edges; `bulge` between 0 and 1 blows it up towards a ball"""
    import bmesh
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    for v in b.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    r = min(r, min(size) * .499)
    bmesh.ops.bevel(b, geom=b.edges[:], offset=r, segments=10, profile=.5, affect="EDGES")
    bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if e.calc_length() > r * .6], cuts=6, use_grid_fill=True)
    if bulge:
        half = Vector(size) / 2
        for v in b.verts:
            q = Vector((v.co.x / half.x, v.co.y / half.y, v.co.z / half.z))
            if q.length > 1e-6:
                p = q.normalized()
                v.co = v.co.lerp(Vector((p.x * half.x, p.y * half.y, p.z * half.z)) * 1.12, bulge)
    m = bpy.data.meshes.new(name)
    b.to_mesh(m)
    b.free()
    m.shade_smooth()
    paint(m, mat)
    o = link(bpy.data.objects.new(name, m), parent, at)
    o.rotation_euler = turn
    return o


def tube(name, P, r, mat, parent=None, seg=12, n=None, caps=True, at=None, closed=False, across=False):
    """a round line through points; r is one radius, or several along the line. across: a knitted pattern runs across the line, as on a hem"""
    P = np.asarray(P, float)
    if closed:
        P = np.vstack([P, P[:1]])
    k = n or len(P)
    R = np.interp(np.linspace(0, 1, k), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r))
    if n:
        P = smooth_line(P, k)
    T, N, B = frames(P)
    a = np.linspace(0, TAU, seg, endpoint=False)
    V = np.vstack([p + q * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) for p, q, u, v in zip(P, R, N, B)])
    F = grid_faces(k, seg)
    if caps and not closed:
        F += [tuple(range(seg))[::-1], tuple(range((k - 1) * seg, k * seg))]
    uv = np.stack([np.tile(np.linspace(0, 1, seg, endpoint=False), k), np.repeat(np.linspace(0, 1, k), seg)], 1)
    return mesh(name, V, F, mat, parent, at, uv=uv[:, ::-1] if across else uv, around=True)


def band(name, line, widths, thick, mat, parent=None, across=None, n=24, at=None, weave=(1., 1.)):
    """a strip of cloth along a line; `across` is the direction from one edge to the other. weave: how much of a knitted pattern lies across it and along it"""
    P = smooth_line(line, n)
    w = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(np.atleast_1d(widths))), np.atleast_1d(widths))
    T, N, B = frames(P)
    X = np.tile(np.asarray(across, float), (n, 1)) if across is not None else N
    X = X - T * np.sum(X * T, 1)[:, None]
    X /= np.linalg.norm(X, axis=1)[:, None]
    q = np.linspace(-.5, .5, 5)
    V = np.vstack([p + np.outer(q * ww, x) for p, ww, x in zip(P, w, X)])
    uv = np.stack([np.tile((q + .5) * weave[0], n), np.repeat(np.linspace(0, weave[1], n), 5)], 1)
    o = mesh(name, V, grid_faces(n, 5, False), mat, parent, at, uv=uv)
    s = o.modifiers.new("thick", "SOLIDIFY")
    s.thickness, s.offset = thick, 0
    return o


def sheet(name, f, mat, parent=None, at=None, n=(24, 24), thick=0., turn=(0, 0, 0)):
    """any bent sheet: a roof, a wall that turns, a sail, a flag, a leaf, a page, a path over a hill. f(u, v) gives its point for u and v from 0 to 1; a pattern or a picture runs along u and up v"""
    U, V = np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1])
    o = mesh(name, [f(u, v) for v in V for u in U], grid_faces(n[1], n[0], False), mat, parent, at, uv=[(u, v) for v in V for u in U])
    o.rotation_euler = turn
    if thick:
        s = o.modifiers.new("thick", "SOLIDIFY")
        s.thickness, s.offset = thick, 0
    return o


def ruled(name, A, B, mat, parent=None, thick=.005, bulge=.002, n=60, m=7):
    """cloth between two edges, each given as points: a collar, a lapel, a cape, a sail, an awning. bulge: how much it stands out in the middle"""
    A, B = np.asarray(smooth_line(A, n)), np.asarray(smooth_line(B, n))
    N = np.cross(np.gradient((A + B) / 2, axis=0), B - A)
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    N *= -1. if (N[:, 1].mean() if abs(N[:, 1].mean()) > .1 else -N[:, 2].mean()) > 0 else 1.                    # to the viewer, or up
    q = np.linspace(0, 1, m)
    V = [tuple(a + (b - a) * u + v * bulge * 4 * u * (1 - u)) for a, b, v in zip(A, B, N) for u in q]
    o = mesh(name, V, grid_faces(n, m, False), mat, parent, uv=np.stack([np.tile(q, n), np.repeat(np.linspace(0, 1, n), m)], 1))
    s = o.modifiers.new("thick", "SOLIDIFY")
    s.thickness, s.offset = thick, 0
    return o


def flat(name, outline, depth, mat, parent=None, at=None, turn=(0, 0, 0), soft=.006):
    """a flat form cut out along (x, z) points, as seen from the front: a heart, a star, a leaf"""
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.fill_mode = "2D", "BOTH"
    s = c.splines.new("POLY")
    s.points.add(len(outline) - 1)
    for p, (x, z) in zip(s.points, outline):
        p.co = (x, z, 0, 1)
    s.use_cyclic_u = True
    c.extrude, c.bevel_depth, c.bevel_resolution = depth / 2, soft, 3
    paint(c, mat)
    o = link(bpy.data.objects.new(name, c), parent, at)
    o.rotation_euler = (math.pi / 2 + turn[0], turn[1], turn[2])
    return o


def puffy(name, outline, depth, mat, parent=None, at=None, turn=(0, 0, 0), rings=9):
    """a little cushion with this outline, as seen from the front: a heart, a star. Round at every edge, however sharp the corners are"""
    P = np.asarray(outline, float)
    m, n = np.array([P[:, 0].mean(), P[:, 1].mean()]), len(P)
    V = [(m[0], -depth / 2, m[1])]
    for a in np.linspace(0, math.pi, rings * 2 + 1)[1:-1]:
        q, y = math.sin(a), -math.cos(a) * depth / 2
        V += [(m[0] + (p[0] - m[0]) * q, y, m[1] + (p[1] - m[1]) * q) for p in P]
    V.append((m[0], depth / 2, m[1]))
    k = rings * 2 - 1
    F = [(0, 1 + (j + 1) % n, 1 + j) for j in range(n)] + [(len(V) - 1, 1 + (k - 1) * n + j, 1 + (k - 1) * n + (j + 1) % n) for j in range(n)]
    F += [(1 + i * n + j, 1 + i * n + (j + 1) % n, 1 + (i + 1) * n + (j + 1) % n, 1 + (i + 1) * n + j) for i in range(k - 1) for j in range(n)]
    o = mesh(name, V, F, mat, parent, at)
    o.rotation_euler = turn
    return o


# ---------- clay: one soft form from many ----------

def egg(at, r, turn=(0, 0, 0)):
    """for clay(): a ball or an egg; r: the radius, or three half sizes; turn: angles around x, y and z"""
    r, M, at = np.array((r,) * 3 if np.isscalar(r) else r, float), np.array(Euler(turn).to_matrix()), np.array(at, float)

    def far(P):
        q = (P - at) @ M
        a = np.linalg.norm(q / r, axis=1)
        return np.where(a < 1e-4, -r.min(), a * (a - 1) / (np.linalg.norm(q / r ** 2, axis=1) + 1e-9))
    return far, at - r.max(), at + r.max()


def limb(a, b, ra, rb=None):
    """for clay(): a round stick from a to b that is ra thick at a and rb at b"""
    a, b, rb = np.array(a, float), np.array(b, float), ra if rb is None else rb
    d, L = b - a, max(1e-6, float(np.linalg.norm(np.array(b) - a)))
    s = np.clip((ra - rb) / L, -.999, .999)
    c = math.sqrt(1 - s * s)

    def far(P):
        y = (P - a) @ d / L
        x = np.linalg.norm(P - a - np.outer(y, d / L), axis=1)
        k = x * -s + y * c                                  # on which side of the cone: the ball at a, the cone, the ball at b
        return np.where(k < 0, np.hypot(x, y) - ra, np.where(k > c * L, np.hypot(x, y - L) - rb, x * c + y * s - ra))
    r = max(ra, rb)
    return far, np.minimum(a, b) - r, np.maximum(a, b) + r


def rope(P, r, n=14):
    """for clay(): a soft line through points, r is one radius or several along it: a lock of hair, a tail, a branch, a handle"""
    P = smooth_line(P, n)
    R = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r))
    return moulded([limb(a, b, p, q) for a, b, p, q in zip(P, P[1:], R, R[1:])], 0)


def slab(at, size, r=.01, turn=(0, 0, 0)):
    """for clay(): a box with round edges"""
    M, at, h = np.array(Euler(turn).to_matrix()), np.array(at, float), np.array(size, float) / 2 - r

    def far(P):
        q = np.abs((P - at) @ M) - h
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    e = float(np.linalg.norm(np.array(size))) / 2
    return far, at - e, at + e


def cut(part, soft=None):
    """for clay(): takes this away from everything that stands before it in the list"""
    return (*part[:3], dict(cut=True, soft=soft))


def near(part, soft):
    """for clay(): this part flows into the others with another softness: 0 keeps an edge"""
    return (*part[:3], dict(soft=soft))


def moulded(parts, soft=.02):
    """the field of clay(): below 0 inside, above 0 outside, in metres. It can be used as a part again: grown(field, .01)"""
    def far(P):
        d = np.full(len(P), 1e3)
        for part in parts:
            how = part[3] if len(part) > 3 else {}
            k, sign = soft if how.get("soft") is None else how["soft"], -1. if how.get("cut") else 1.
            box = np.linalg.norm(np.maximum(np.maximum(part[1] - P, P - part[2]), 0), axis=1)
            on = box <= np.maximum(sign * d, 0) + k         # elsewhere this part changes nothing
            if on.any():
                a, e = sign * d[on], part[0](P[on])
                h = np.maximum(k - np.abs(a - e), 0) / k if k else 0.
                d[on] = sign * (np.minimum(a, e) - h * h * k / 4)
        return d
    real = [p for p in parts if not (len(p) > 3 and p[3].get("cut"))]
    return far, np.min([p[1] for p in real], 0) - soft / 4, np.max([p[2] for p in real], 0) + soft / 4


def grown(part, by, wave=None):
    """for clay(): the same form thicker everywhere: hair or a hood over a head, snow over a stone. wave(P): so much more or less at each point, for strands and folds"""
    return (lambda P: part[0](P) - by - (wave(P) if wave else 0)), part[1] - by * 1.5 - .01, part[2] + by * 1.5 + .01


def lumps(part, size, seed=0, sink=.35, gap=1.25, keep=None):
    """for clay(): a list of round lumps all over this form: wool, the leaves of a tree, a cloud, a heap of snow. size: their radius; keep(P): where they are"""
    g = np.random.default_rng(seed)
    lo, hi = part[1], part[2]
    n = int(min(60000, 40 * np.prod(hi - lo) ** (2 / 3) / size ** 2))
    P = g.uniform(lo, hi, (n, 3))
    for _ in range(6):                                      # onto the surface
        d, e = part[0](P), size * .05
        G = np.stack([(part[0](P + e * v) - d) / e for v in np.eye(3)], 1)
        P = P - G * (d / np.maximum((G * G).sum(1), .2))[:, None]
    P = P[np.abs(part[0](P)) < .1 * size]
    if keep is not None:
        P = P[keep(P)]
    chosen = np.empty((0, 3))
    for p in P:
        if not len(chosen) or ((chosen - p) ** 2).sum(1).min() > (gap * size) ** 2:
            chosen = np.vstack([chosen, p])
    e = size * .05
    G = np.stack([(part[0](chosen + e * v) - part[0](chosen)) / e for v in np.eye(3)], 1)
    G /= np.linalg.norm(G, axis=1)[:, None] + 1e-9
    return [egg(p - q * size * sink, size * r) for p, q, r in zip(chosen, G, g.uniform(.82, 1.15, len(chosen)))]


def clay(name, parts, mat, parent=None, at=None, soft=.02, fine=None, turn=(0, 0, 0)):
    """one soft form pressed together from egg(), limb(), slab() and cut(): a head with chin, nose and ears, an animal with its legs, hair, a hood, snow on a roof.
    soft: how far the parts flow into each other, in metres. fine: the size of its faces; smaller is finer and slower"""
    f, lo, hi = moulded(parts, soft)
    lo, hi = np.asarray(lo, float) - .5 * soft, np.asarray(hi, float) + .5 * soft
    h = fine or max(.0015, float(np.prod(hi - lo)) ** (1 / 3) / 90)
    n = np.maximum(4, np.ceil((hi - lo) / h).astype(int) + 3)
    if np.prod(n.astype(float)) > 3e7:
        raise SystemExit(f'clay("{name}"): fine={h:.4f} is too small for something of {(hi - lo).max():.2f} m')
    lo = lo - h
    axes = [lo[i] + h * np.arange(n[i]) for i in range(3)]
    at_ = lambda *x: np.stack(np.meshgrid(*x, indexing="ij"), -1)
    rough = [np.append(a[:-1:4], a[-1] + 4 * h) for a in axes]              # first every fourth point: far from the surface nothing more is needed
    Q = f(at_(*rough).reshape(-1, 3)).reshape([len(a) for a in rough])
    close = np.abs(Q) < 4 * h * 2.6
    for i in range(3):
        m = np.moveaxis(close, i, 0)
        m[:-1] |= m[1:].copy()
        m[1:] |= m[:-1].copy()
    pick = np.ix_(*[np.arange(k) // 4 for k in n])
    D, todo = np.where(Q < 0, -1., 1.)[pick], close[pick]
    D[todo] = f(at_(*axes)[todo])
    ends = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    C = {e: D[e[0]:n[0] - 1 + e[0], e[1]:n[1] - 1 + e[1], e[2]:n[2] - 1 + e[2]] for e in ends}
    low = sum((c < 0).astype(np.int8) for c in C.values())
    mixed = (low > 0) & (low < 8)                           # one point for every little cube that the surface goes through
    if not mixed.any():
        raise SystemExit(f'clay("{name}"): nothing is left of it')
    where = np.full(mixed.shape, -1)
    where[mixed] = np.arange(mixed.sum())
    V, w = np.zeros((mixed.sum(), 3)), np.zeros(mixed.sum())
    for a in ends:
        for i in range(3):
            if a[i] == 0:
                b = tuple(1 if j == i else a[j] for j in range(3))
                p, q = C[a][mixed], C[b][mixed]
                on = (p < 0) != (q < 0)
                V[on] += np.array(a, float)
                V[on, i] += (p / np.where(on, p - q, 1))[on]
                w += on
    V = lo + h * (np.stack(np.nonzero(mixed), 1) + V / w[:, None])
    for _ in range(2):                                      # onto the exact surface
        d, e = f(V), h * .1
        g = np.stack([(f(V + e * v) - d) / e for v in np.eye(3)], 1)
        V -= g * np.clip(d / np.maximum((g * g).sum(1), .2), -h, h)[:, None]
    F = []
    for i in range(3):
        j, k = (i + 1) % 3, (i + 2) % 3
        s_ = D < 0
        a, b = np.moveaxis(s_, (i, j, k), (0, 1, 2)), np.moveaxis(where, (i, j, k), (0, 1, 2))
        change = a[:-1, 1:-1, 1:-1] != a[1:, 1:-1, 1:-1]
        inner = a[:-1, 1:-1, 1:-1][change]
        x, y, z = np.nonzero(change)
        q = np.stack([b[x, y, z], b[x, y + 1, z], b[x, y + 1, z + 1], b[x, y, z + 1]], 1)
        F.append(np.where(inner[:, None], q, q[:, ::-1]))
    o = mesh(name, V, np.vstack(F), mat, parent, at)
    o.rotation_euler = turn
    return o


def heart_line(size=1., n=48):
    t = np.linspace(0, TAU, n, endpoint=False)
    x, z = 16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    return [(a * size / 34, (b + 2.5) * size / 34) for a, b in zip(x, z)]


def star_line(size=1., points=5, inner=.5):
    a = np.linspace(0, TAU, points * 2, endpoint=False) + math.pi / 2
    r = np.where(np.arange(points * 2) % 2, inner, 1.) * size / 2
    return list(zip(r * np.cos(a), r * np.sin(a)))


def threads(name, roots, normals, mat, length=.05, curl=0., turns=1.5, k=6, r=(.0012, .0004), parent=None, seed=0, lean=.35, comb=(0, 0, 0)):
    """fine hairs or curly wool that stand on a surface. `comb` pulls their tips to one side"""
    g = np.random.default_rng(seed)
    n = len(roots)
    N = normals + g.normal(0, lean, (n, 3))
    N /= np.linalg.norm(N, axis=1)[:, None]
    u = np.cross(N, g.normal(size=(n, 3)))
    u /= np.linalg.norm(u, axis=1)[:, None]
    w = np.cross(N, u)
    phase, way = g.uniform(0, TAU, n), g.choice([-1, 1], n)
    tall, wide = length * g.uniform(.65, 1.25, n), curl * g.uniform(.6, 1.4, n)
    P = []
    for x in np.linspace(0, 1, k):
        a = phase + way * TAU * turns * x
        side = (u * np.cos(a)[:, None] + w * np.sin(a)[:, None]) - (u * np.cos(phase)[:, None] + w * np.sin(phase)[:, None])
        P.append(roots + N * (tall * x)[:, None] + side * (wide * min(1, 2.2 * x))[:, None] + np.asarray(comb, float) * (tall * x * x)[:, None])
    q = bpy.data.hair_curves.new(name)
    q.add_curves([k] * n)
    q.attributes["position"].data.foreach_set("vector", np.stack(P, 1).astype(np.float32).ravel())
    q.attributes.new("radius", "FLOAT", "POINT").data.foreach_set("value", np.tile(np.linspace(r[0], r[1], k), n).astype(np.float32))
    q.materials.append(mat)
    o = link(bpy.data.objects.new(name, q), parent)
    o.visible_shadow = exact()                      # in the fast renderer the shadows of single hairs are grey dots
    return o


def layer(o, mat, thick=.02, up=.45, ragged=.5, seed=0, name=None):
    """what lies on top of a thing: snow on a roof or a branch, moss, icing, dust. up: how steep the ground may be, 0 a wall, 1 only what is level; ragged: how uneven its edge is"""
    bpy.context.view_layer.update()
    m = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V, N, F = [np.array(o.matrix_world @ v.co) for v in m.vertices], [np.array((o.matrix_world.to_3x3() @ v.normal).normalized()) for v in m.vertices], [tuple(q.vertices) for q in m.polygons]
    o.to_mesh_clear()
    V, N, g = np.array(V), np.array(N), np.random.default_rng(seed)
    size = max(thick * 6, .02)
    W, q = g.uniform(-1, 1, (6, 3)) * 2.2 / size, g.uniform(0, TAU, 6)
    rough = np.sin(V @ W.T + q).mean(1) * 1.4                               # -1 to 1, a few times over the thing
    k = np.clip((N[:, 2] - up + .35 * ragged * rough) / .18, 0, 1)
    keep = [f for f in F if max(k[list(f)]) > 0]
    if not keep:
        raise SystemExit(f'layer("{o.name}"): nothing of it looks up; up={up} is too much')
    used = sorted({i for f in keep for i in f})
    new = {i: j for j, i in enumerate(used)}
    h = thick * np.sqrt(k[used]) * (1 + .30 * rough[used])
    A = V[used] - N[used] * .15 * thick * (1 - k[used])[:, None] + np.stack([N[used][:, 0] * .35 * h, N[used][:, 1] * .35 * h, h], 1)
    return mesh(name or o.name + ".layer", A, [tuple(new[i] for i in f) for f in keep], mat)


def exact():
    """whether Cycles draws, or the fast renderer (film.py --fast)"""
    return bpy.context.scene.render.engine == "CYCLES"


def surface_points(o, n, seed=0, keep=None):
    """n points spread evenly over the surface of a mesh, with the directions that stand on it; `keep` may leave some out"""
    m = o.data
    m.calc_loop_triangles()
    V = np.empty(len(m.vertices) * 3)
    m.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)
    T = np.empty(len(m.loop_triangles) * 3, int)
    m.loop_triangles.foreach_get("vertices", T)
    T = T.reshape(-1, 3)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    cross = np.cross(b - a, c - a)
    size = np.linalg.norm(cross, axis=1)
    g = np.random.default_rng(seed)
    i = g.choice(len(T), n, p=size / size.sum())
    s, t = g.random(n), g.random(n)
    s, t = np.where(s + t > 1, 1 - s, s), np.where(s + t > 1, 1 - t, t)
    P = a[i] + (b - a)[i] * s[:, None] + (c - a)[i] * t[:, None]
    N = cross[i] / size[i][:, None]
    if keep is not None:
        k = keep(P)
        P, N = P[k], N[k]
    return P, N


def hairs(o, mat, n=8000, length=.02, curl=0., turns=1.5, r=(.0013, .0004), lean=.42, comb=(0, 0, 0), seed=0, keep=None):
    """fur or wool all over a mesh. mat: fur(...). Wool: curl=.008, r=(.003, .0016). keep: a function that says for an array of points where hair grows"""
    P, N = surface_points(o, n, seed, keep)
    h = threads(o.name + ".hairs", P, N, mat, length, curl, turns, 9 if curl else 4, r, o.parent, seed, lean, comb)
    h.location, h.rotation_euler = o.location, o.rotation_euler
    return h


class Surface:
    """the outside of one or several meshes that hang on the same carrier, to lay things on it: eyes on a head, buttons and seams on a body, snow on a roof"""
    def __init__(self, *things):
        V, F, n = [], [], 0
        for o in things:
            v = np.empty(len(o.data.vertices) * 3)
            o.data.vertices.foreach_get("co", v)
            M = np.array(o.matrix_basis)
            v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            V += v.tolist()
            F += [[n + i for i in p.vertices] for p in o.data.polygons]
            n += len(v)
        self.tree = BVHTree.FromPolygons(V, F)
        self.points = np.array(V)[:, (0, 2)]

    def hit(self, x, z):
        """(point, direction that stands on it) of what a viewer in front sees at x, z; beside the form the place of its outline that is next to it"""
        look = lambda x, z: self.tree.ray_cast((x, -99, z), (0, 1, 0))[:2]
        p, n = look(x, z)
        if p is None:
            to = self.points[np.linalg.norm(self.points - (x, z), axis=1).argmin()]        # the outline as the viewer sees it, not the nearest point in space
            middle = self.points.mean(axis=0)
            for k in (.002, .01, .03, .1, .3):                                             # a little inside of it, where the look meets the form
                p, n = look(*(to + (middle - to) * k))
                if p is not None:
                    break
            else:
                p, n = self.tree.find_nearest((to[0], -.2, to[1]))[:2]
        return p, n

    def front(self, x, z, off=0.):
        """the point of the front at x, z, `off` in front of it"""
        p, _ = self.hit(x, z)
        return Vector((p.x, p.y - off, p.z))

    def turn(self, x, z):
        """the rotation that lays a thing which looks to the viewer onto the front at x, z"""
        _, n = self.hit(x, z)
        n = n if n.y < 0 else -n
        return -math.asin(max(-1., min(1., n.z))), 0., math.atan2(n.x, -n.y)

    def near(self, p, off=0.):
        """the point of the surface next to p, `off` above it"""
        q, n, _, _ = self.tree.find_nearest(p)
        return q + n * off

    def line(self, P, off=0., n=None):
        """a line of points laid onto the surface: a seam as tube("seam", s.line(...), .002, dark). n: so many points on a soft line through them"""
        return [self.near(p, off) for p in (smooth_line(P, n) if n else P)]

    def strip(self, name, P, widths, mat, parent=None, thick=.004, off=.002, n=60, closed=False):
        """a strip of cloth that lies on it along these points: a collar, a belt, a hem, a stripe, a path over a hill. widths: one, or several along it"""
        L = np.array(self.line(np.vstack([P, P[:1]]) if closed else P, off, n))
        N = np.array([self.tree.find_nearest(p)[1] for p in L])
        T, m = np.gradient(L, axis=0), max(1, n // 12)          # the faces of the surface are flat: without this the edges of the strip would be wavy
        T, N = (np.stack([np.convolve(np.pad(a[:, i], m, mode="wrap" if closed else "edge"), np.ones(2 * m + 1) / (2 * m + 1), "valid") for i in range(3)], 1) for a in (T, N))
        X = np.cross(T, N)
        X /= np.linalg.norm(X, axis=1)[:, None] + 1e-9
        w, k = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(np.atleast_1d(widths))), np.atleast_1d(widths)), 7
        V = [self.near(p + x * q * b, off) for p, x, b in zip(L, X, w) for q in np.linspace(-.5, .5, k)]
        uv = np.stack([np.tile(np.linspace(0, 1, k), n), np.repeat(np.linspace(0, 1, n), k)], 1)
        o = mesh(name, V, grid_faces(n, k, False), mat, parent, uv=uv)
        s = o.modifiers.new("thick", "SOLIDIFY")
        s.thickness, s.offset = thick, 0
        return o


# ---------- colors and materials ----------

COLORS = dict(white="#f7f4ec", cream="#f3e3c8", sand="#e2c08f", brown="#a5714a", dark="#33303a", black="#17151b", grey="#a9adb8",
              red="#e0483e", coral="#f2795e", orange="#f08a3c", yellow="#f7c744", green="#57a773", mint="#7fd1b9", teal="#2f9c9c",
              sky="#58aee0", blue="#3a6fc4", navy="#2b3f73", violet="#7d63c2", pink="#f39ab6", gold="#e8b23c")
RECIPES = {}


def color(c):
    """a name from COLORS or "#rrggbb", as Blender wants it"""
    if isinstance(c, str):
        c = COLORS.get(c, c)
        if not (c.startswith("#") and len(c) == 7):
            raise SystemExit(f'"{c}" is no color: use "#rrggbb" or one of {", ".join(COLORS)}')
        c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return (*c[:3], 1.)


def shade(c, k):
    """the same color darker (k below 1) or lighter (above 1)"""
    return tuple(min(1., x * k) for x in color(c)[:3])


class Nodes:
    """a short way to write a material"""
    def __init__(self, name, *recipe):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.tree = self.m.node_tree
        self.body, self.out = self.tree.nodes["Principled BSDF"], self.tree.nodes["Material Output"]
        RECIPES[self.m.name] = repr(recipe)         # film.py compares it to know which pictures are out of date

    def add(self, kind, **kw):
        n = self.tree.nodes.new("ShaderNode" + kind)
        for k, v in kw.items():
            if hasattr(n, k):
                setattr(n, k, v)
            else:
                n.inputs[k.replace("_", " ")].default_value = v
        return n

    def join(self, a, b):
        self.tree.links.new(a, b)

    def set(self, **kw):
        for k, v in kw.items():
            self.body.inputs[k.replace("_", " ")].default_value = v


def cloth(name, c, vary=.05, scale=70., bump=.12, sheen=.35, rough=.85):
    """woven or felted: a color that is not quite even, with a soft shine at the edges"""
    k, base = Nodes(name, "cloth", c, vary, scale, bump, sheen, rough), color(c)
    where = k.add("TexCoord")
    big, fine = k.add("TexNoise", Scale=5., Detail=3.), k.add("TexNoise", Scale=scale, Detail=4., Roughness=.7)
    for t in (big, fine):
        k.join(where.outputs["Object"], t.inputs["Vector"])
    half = k.add("Math", operation="MULTIPLY_ADD")
    half.inputs[1].default_value, half.inputs[2].default_value = .5, -.25
    k.join(fine.outputs["Fac"], half.inputs[0])
    both = k.add("Math", operation="ADD")
    k.join(big.outputs["Fac"], both.inputs[0])
    k.join(half.outputs[0], both.inputs[1])
    mix = k.add("Mix", data_type="RGBA")
    mix.inputs[6].default_value = [x * (1 - vary * 2.2) for x in base[:3]] + [1]
    mix.inputs[7].default_value = [min(1, x * 1.1) for x in base[:3]] + [1]
    k.join(both.outputs[0], mix.inputs["Factor"])
    k.join(mix.outputs[2], k.body.inputs["Base Color"])
    b = k.add("Bump", Strength=bump, Distance=.01)
    k.join(fine.outputs["Fac"], b.inputs["Height"])
    k.join(b.outputs[0], k.body.inputs["Normal"])
    k.set(Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.4, Specular_IOR_Level=.2)
    return k.m


def knit(name, c, rows=34, around=44):
    """a knitted pullover: small V stitches in rows. For bodies made with lathe() and for sleeves"""
    k, base = Nodes(name, "knit", c, rows, around), color(c)
    uv = k.add("TexCoord")
    p = k.add("SeparateXYZ")
    k.join(uv.outputs["UV"], p.inputs[0])

    def math_(op, a, b=None, c_=None):
        n = k.add("Math", operation=op)
        for i, v in enumerate((a, b, c_)):
            if v is None:
                continue
            if hasattr(v, "is_output"):
                k.join(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]
    u = math_("MULTIPLY", p.outputs["X"], float(around))
    slope = math_("PINGPONG", u, .5)                                # two halves of a stitch lean against each other
    v = math_("ADD", math_("MULTIPLY", p.outputs["Y"], float(rows)), math_("MULTIPLY", slope, -1.3))
    yarn = math_("SINE", math_("MULTIPLY", v, TAU))
    groove = math_("SINE", math_("MULTIPLY", slope, TAU))
    height = math_("ADD", math_("MULTIPLY", yarn, .5), math_("MULTIPLY", groove, .6))
    b = k.add("Bump", Strength=.42, Distance=.010)
    k.join(height, b.inputs["Height"])
    k.join(b.outputs[0], k.body.inputs["Normal"])
    mix = k.add("Mix", data_type="RGBA")
    mix.inputs[6].default_value = [x * .78 for x in base[:3]] + [1]
    mix.inputs[7].default_value = [min(1, x * 1.08) for x in base[:3]] + [1]
    k.join(math_("MULTIPLY_ADD", height, .5, .55), mix.inputs["Factor"])
    k.join(mix.outputs[2], k.body.inputs["Base Color"])
    k.set(Roughness=.95, Sheen_Weight=.12, Sheen_Roughness=.5, Sheen_Tint=base, Specular_IOR_Level=.05)       # a white shine would look like flour in the stitches
    return k.m


def plain(name, c, rough=.55, shine=.4, glow=0., metal=0., coat=0.):
    """smooth: plastic, lacquer (coat=1), metal (metal=1), a lamp (glow above 0)"""
    k = Nodes(name, "plain", c, rough, shine, glow, metal, coat)
    k.set(Base_Color=color(c), Roughness=rough, Specular_IOR_Level=shine, Metallic=metal, Coat_Weight=coat, Coat_Roughness=.08)
    if glow:
        k.set(Emission_Color=color(c), Emission_Strength=glow)
    return k.m


def skin(name, c, rough=.5, soft=.12):
    """skin, wax, or anything that lets a little light in"""
    m = plain(name, c, rough=rough, shine=.35)
    RECIPES[m.name] = repr(("skin", c, rough, soft))
    b = m.node_tree.nodes["Principled BSDF"].inputs
    b["Subsurface Weight"].default_value, b["Subsurface Scale"].default_value, b["Subsurface Radius"].default_value = soft, .02, (1., .35, .2)
    return m


def fur(name, c, dark=.80, through=None):
    """for threads(): darker at the root, and light shines through. Hairs shade each other, so pale fur needs more of that light, else it looks grey"""
    base = color(c)
    pale = min(base[:3])
    through = .30 + .35 * pale if through is None else through
    dark = dark + (1 - dark) * pale
    base = [min(1., x ** .86) for x in base[:3]] + [1]
    k = Nodes(name, "fur", c, dark, through)
    where = k.add("HairInfo")
    mix = k.add("Mix", data_type="RGBA")
    mix.inputs[6].default_value = [x * dark for x in base[:3]] + [1]
    mix.inputs[7].default_value = base
    k.join(where.outputs["Intercept"], mix.inputs["Factor"])
    k.join(mix.outputs[2], k.body.inputs["Base Color"])
    k.set(Roughness=.9, Specular_IOR_Level=.15, Sheen_Weight=.3)
    if not exact():                                 # no light goes from hair to hair there: a little of their own makes up for it
        k.join(mix.outputs[2], k.body.inputs["Emission Color"])
        k.set(Emission_Strength=.1)
    t = k.add("BsdfTranslucent")
    k.join(mix.outputs[2], t.inputs["Color"])
    m = k.add("MixShader")
    m.inputs[0].default_value = through
    k.join(k.body.outputs[0], m.inputs[1])
    k.join(t.outputs[0], m.inputs[2])
    k.join(m.outputs[0], k.out.inputs["Surface"])
    return k.m


def soft_spot(name, c, strength=.6, glow=0.):
    """a round spot that fades to its edge: a cheek, a gleam. Its mesh needs a uv that runs from 0 in the middle to 1 at the edge"""
    k = Nodes(name, "spot", c, strength, glow)
    x = k.add("SeparateXYZ")
    k.join(k.add("UVMap").outputs[0], x.inputs[0])
    r = k.add("MapRange", interpolation_type="SMOOTHSTEP")
    for i, v in (("From Min", 1.), ("From Max", .1), ("To Max", strength)):
        r.inputs[i].default_value = v
    k.join(x.outputs[0], r.inputs["Value"])
    k.set(Base_Color=color(c), Roughness=.9)
    if glow:
        k.set(Emission_Color=color(c), Emission_Strength=glow)
    k.join(r.outputs[0], k.body.inputs["Alpha"])
    k.m.surface_render_method = "BLENDED"           # for the fast renderer: soft, not a pattern of dots
    return k.m


def iris(name, c, at, r, white="#fbf6f1", lid=.012, gloss=1.):
    """the eye of a person: white, with an iris of the radius r around the empty `at`, which looks where the empty goes. lid: how far the shadow of the upper lid reaches down;
    gloss: how much it mirrors what is around it, 0 for a painted eye"""
    k = Nodes(name, "iris", c, r, white, lid, gloss)
    w = k.add("TexCoord")
    w.object = at
    flatten = k.add("VectorMath", operation="MULTIPLY")
    flatten.inputs[1].default_value = (1 / r, 0, 1 / r)
    k.join(w.outputs["Object"], flatten.inputs[0])

    def far(x=0., z=0.):
        d = k.add("VectorMath", operation="DISTANCE")
        d.inputs[1].default_value = (x, 0, z)
        k.join(flatten.outputs[0], d.inputs[0])
        return d.outputs["Value"]
    ramp = k.add("ValToRGB")
    e = ramp.color_ramp
    e.elements[0].position, e.elements[0].color = 0., color("#0c0706")
    e.elements[1].position, e.elements[1].color = .36, color("#0c0706")
    for q, v in ((.46, shade(c, .8)), (.78, shade(c, 1.5)), (.90, shade(c, .45)), (.98, shade(c, .40)), (1., white)):
        e.elements.new(q).color = (*v, 1) if len(v) == 3 else color(v)
    half = k.add("Math", operation="MULTIPLY")
    half.inputs[1].default_value = .94
    k.join(far(), half.inputs[0])
    k.join(half.outputs[0], ramp.inputs[0])
    k.join(ramp.outputs[0], k.body.inputs["Base Color"])
    glint = k.add("Math", operation="MAXIMUM")
    for i, (x, z, big) in enumerate(((.30, .36, .27), (-.34, -.34, .13))):          # the two lights in it: painted eyes have a small quiet one
        m = k.add("MapRange")
        m.inputs["From Min"].default_value, m.inputs["From Max"].default_value, m.inputs["To Max"].default_value = big * 1.12, big * .88, (.3 + .7 * min(1., gloss), .55 * min(1., gloss))[i]
        k.join(far(x, z), m.inputs["Value"])
        k.join(m.outputs[0], glint.inputs[i])
    k.join(glint.outputs[0], k.body.inputs["Emission Strength"])
    k.set(Emission_Color=(1, 1, 1, 1), Roughness=.12 + .43 * (1 - min(1., gloss)), Specular_IOR_Level=.5 * gloss, Coat_Weight=min(1., .6 * gloss))
    return k.m


def bends(o, **ways):
    """gives a mesh forms between which it can move, for something soft that has a way of its own to move: k = bends(cape, blown=D), then in a function of moves(): k["blown"].value = .5.
    D: how far every point of o.data.vertices goes, an array of (x, y, z). The values may run from -3 to 3"""
    V = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", V)
    if not o.data.shape_keys:
        o.shape_key_add(name="Basis")
    for name, D in ways.items():
        k = o.shape_key_add(name=name)
        k.slider_min, k.slider_max = -3, 3
        k.data.foreach_set("co", V + np.asarray(D, float).reshape(-1))
        k.value = 0
    return o.data.shape_keys.key_blocks


def halo(name, at, r, c, strength=.7, glow=1., parent=None):
    """a round glow that fades to its edge and looks to the viewer: around the sun, a lamp, a candle, a window; as steam or mist with a small strength"""
    t, k = np.linspace(0, TAU, 48, endpoint=False), 8
    V = [(0, 0, 0)] + [(r * i / k * math.cos(a), 0, r * i / k * math.sin(a)) for i in range(1, k + 1) for a in t]
    F = [(0, 1 + j, 1 + (j + 1) % 48) for j in range(48)] + [(1 + i * 48 + j, 1 + (i + 1) * 48 + j, 1 + (i + 1) * 48 + (j + 1) % 48, 1 + i * 48 + (j + 1) % 48) for i in range(k - 1) for j in range(48)]
    o = mesh(name, V, F, soft_spot(name, c, strength, glow), parent, at, uv=[(0, 0)] + [(i / k, 0) for i in range(1, k + 1) for _ in t])
    o.visible_shadow = False
    return o


def printed(name, what, wide=None, rough=.6, glow=0., repeat=(1, 1), back="#ffffff"):
    """a picture on a thing: a pattern on cloth, a sign, a poster, a screen (glow=1). what: a picture file, or an array of rows from the top with colors from 0 to 1.
    It follows sheet(), band() and tube(); wide: it lies on the front of anything else, so many metres wide around its middle, with the color `back` around it"""
    if isinstance(what, str):
        if not os.path.exists(what):
            raise SystemExit(f'printed("{name}"): there is no file {what}')
        i = bpy.data.images.load(what, check_existing=True)
    else:
        a = np.asarray(what, np.float32)
        if a.ndim != 3 or a.shape[2] not in (3, 4):
            raise SystemExit(f'printed("{name}"): an array has the form (rows, columns, 3 colors), this one {a.shape}')
        i = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=True)
        i.pixels.foreach_set(np.dstack([a, np.ones(a.shape[:2] + (1,), np.float32)])[::-1, :, :4].astype(np.float32).ravel())
        i.pack()
    k = Nodes(name, "printed", what if isinstance(what, str) else hashlib.sha1(a.tobytes()).hexdigest(), wide, rough, glow, repeat, back)
    where, m, t = k.add("TexCoord"), k.add("Mapping"), k.add("TexImage", extension="REPEAT" if wide is None else "CLIP")
    t.image = i
    if wide is None:
        m.inputs["Scale"].default_value = (*repeat, 1)
        k.join(where.outputs["UV"], m.inputs["Vector"])
    else:                                   # seen from the front: x runs along the picture, z up
        high = wide * i.size[1] / i.size[0]
        m.inputs["Rotation"].default_value, m.inputs["Location"].default_value, m.inputs["Scale"].default_value = (-math.pi / 2, 0, 0), (.5, .5, 0), (1 / wide, 1, 1 / high)
        k.join(where.outputs["Object"], m.inputs["Vector"])
    mix = k.add("Mix", data_type="RGBA")
    mix.inputs[6].default_value = color(back)
    k.join(m.outputs[0], t.inputs["Vector"])
    k.join(t.outputs["Alpha"], mix.inputs["Factor"])
    k.join(t.outputs["Color"], mix.inputs[7])
    k.join(mix.outputs[2], k.body.inputs["Base Color"])
    k.set(Roughness=rough, Specular_IOR_Level=.3)
    if glow:
        k.join(mix.outputs[2], k.body.inputs["Emission Color"])
        k.set(Emission_Strength=glow)
    return k.m


def light_of(c):
    """the light that something shining must have so that the picture shows this color: the curve of the camera (Khronos PBR Neutral) makes bright colors darker and paler. c: an array (..., 3), linear"""
    c = np.asarray(c, float)
    peak = c.max(-1, keepdims=True)
    big = np.where(peak >= .76, .0576 / np.maximum(1 - np.minimum(peak, .985), .015) + .52, peak)
    r = c * big / np.maximum(peak, 1e-6)
    low = r.min(-1, keepdims=True)
    return r + np.where(low > .04, .04, np.maximum(low, 0))


def shining(name, a):
    """for a sheet(): a picture that shines by itself in exactly these colors, as a sky does. a: rows from the top, columns, 3 numbers of light (linear)"""
    a = light_of(a).astype(np.float32)
    i = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=True, float_buffer=True)
    i.colorspace_settings.name = "Non-Color"
    i.pixels.foreach_set(np.dstack([a, np.ones(a.shape[:2] + (1,), np.float32)])[::-1].ravel())
    i.pack()
    k = Nodes(name, "shining", hashlib.sha1(a.tobytes()).hexdigest())
    t, e = k.add("TexImage", extension="EXTEND"), k.add("Emission")
    t.image = i
    k.join(k.add("TexCoord").outputs["UV"], t.inputs["Vector"])
    k.join(t.outputs["Color"], e.inputs["Color"])
    k.join(e.outputs[0], k.out.inputs["Surface"])
    return k.m


def paved(name, colors, size=.3, gap=.05, between="#8d8478", rows=None, flat_=True, bump=.6, rough=.85):
    """stones side by side: a street, a wall of field stones, cobbles, tiles. colors: one, or several that take turns; size: of a stone in metres; gap: a part of it; between: the color of the joints.
    rows=(length, height): bricks or boards in rows instead. flat_: lies on the ground; False: stands as a wall"""
    colors = [colors] if isinstance(colors, str) else colors
    k = Nodes(name, "paved", colors, size, gap, between, rows, flat_, bump, rough)
    where = k.add("TexCoord").outputs["Object"]
    pick = k.add("ValToRGB")
    e = pick.color_ramp
    e.interpolation = "CONSTANT" if len(colors) > 1 else "LINEAR"
    e.elements[0].position, e.elements[0].color, e.elements[1].position = 0., color(colors[0]), 1.
    e.elements[1].color = color(colors[-1])
    for i, c in enumerate(colors[1:-1] if len(colors) > 1 else (), 1):
        e.elements.new(i / len(colors)).color = color(c)
    if len(colors) > 1:
        e.elements[-1].position = (len(colors) - 1) / len(colors)
    if rows:
        p, q = k.add("SeparateXYZ"), k.add("CombineXYZ")
        k.join(where, p.inputs[0])
        along = k.add("Math", operation="ADD")          # a wall may run to the side or away from the viewer
        along.inputs[1].default_value = 0.
        k.join(p.outputs["X"], along.inputs[0])
        if not flat_:
            k.join(p.outputs["Y"], along.inputs[1])
        k.join(along.outputs[0], q.inputs["X"])
        k.join(p.outputs["Y" if flat_ else "Z"], q.inputs["Y"])
        t = k.add("TexBrick", Scale=1., Mortar_Size=gap * min(rows) / 2, Mortar_Smooth=.3, Bias=0., Brick_Width=float(rows[0]), Row_Height=float(rows[1]))
        t.inputs["Color1"].default_value, t.inputs["Color2"].default_value, t.inputs["Mortar"].default_value = (0, 0, 0, 1), (1, 1, 1, 1), (.5, .5, .5, 1)
        k.join(q.outputs[0], t.inputs["Vector"])
        k.join(t.outputs["Color"], pick.inputs[0])
        solid = k.add("Math", operation="SUBTRACT")
        solid.inputs[0].default_value = 1.
        k.join(t.outputs["Fac"], solid.inputs[1])
        stone = solid.outputs[0]
    else:
        a, b = k.add("TexVoronoi", Scale=1 / size, Randomness=.75), k.add("TexVoronoi", feature="DISTANCE_TO_EDGE", Scale=1 / size, Randomness=.75)
        for t in (a, b):
            k.join(where, t.inputs["Vector"])
        one = k.add("SeparateColor")
        k.join(a.outputs["Color"], one.inputs[0])
        k.join(one.outputs[0], pick.inputs[0])
        r = k.add("MapRange", interpolation_type="SMOOTHSTEP")
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = gap * .5, gap * .5 + .10
        k.join(b.outputs["Distance"], r.inputs["Value"])
        stone = r.outputs[0]
    grain = k.add("TexNoise", Scale=9 / size, Detail=5., Roughness=.65)
    k.join(where, grain.inputs["Vector"])
    tone = k.add("MapRange")
    tone.inputs["To Min"].default_value, tone.inputs["To Max"].default_value = .72, 1.22
    k.join(grain.outputs["Fac"], tone.inputs["Value"])
    lit = k.add("VectorMath", operation="SCALE")
    k.join(pick.outputs[0], lit.inputs[0])
    k.join(tone.outputs[0], lit.inputs["Scale"])
    mix = k.add("Mix", data_type="RGBA")
    mix.inputs[6].default_value = color(between)
    k.join(stone, mix.inputs["Factor"])
    k.join(lit.outputs[0], mix.inputs[7])
    k.join(mix.outputs[2], k.body.inputs["Base Color"])
    high = k.add("Math", operation="MULTIPLY_ADD")
    high.inputs[1].default_value = .22
    k.join(grain.outputs["Fac"], high.inputs[0])
    k.join(stone, high.inputs[2])
    h = k.add("Bump", Strength=bump, Distance=.02)
    k.join(high.outputs[0], h.inputs["Height"])
    k.join(h.outputs[0], k.body.inputs["Normal"])
    k.set(Roughness=rough, Specular_IOR_Level=.25)
    return k.m


def hazed(c, near, far, most=.7, but=("letters", "sky", "tag", "pinned")):
    """air: whatever is farther away than `near` metres takes on this color, until at `far` it is `most` of it. For all materials that are there; the film calls it at the end"""
    done = set()
    for m in list(bpy.data.materials):
        if not m.use_nodes or m.name.startswith(but) or m.name in done or RECIPES.get(m.name, "").startswith("('spot'"):
            continue
        done.add(m.name)
        tree = m.node_tree
        out = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if not out or not out.inputs["Surface"].links:
            continue
        old = out.inputs["Surface"].links[0].from_socket
        new = lambda kind: tree.nodes.new("ShaderNode" + kind)
        eye, r, light, mix = new("CameraData"), new("MapRange"), new("Emission"), new("MixShader")
        r.interpolation_type = "SMOOTHSTEP"
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value, r.inputs["To Max"].default_value = near, far, most
        light.inputs["Color"].default_value = color(c)
        for a, b in ((eye.outputs["View Distance"], r.inputs["Value"]), (r.outputs[0], mix.inputs[0]), (old, mix.inputs[1]), (light.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs["Surface"])):
            tree.links.new(a, b)


def painted(name, stops, low, high, glow=1., axis="Z", blend="B_SPLINE"):
    """a surface that shines in its own color and needs no light: skies and far hills. stops: [(0, color), ..., (1, color)] from low to high.
    blend: B_SPLINE is a soft sky, EASE has broad bands, LINEAR, CONSTANT has hard edges"""
    k = Nodes(name, "painted", stops, low, high, glow, axis, blend)
    p = k.add("SeparateXYZ")
    k.join(k.add("NewGeometry").outputs["Position"], p.inputs[0])
    r = k.add("MapRange")
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = low, high
    k.join(p.outputs[axis], r.inputs["Value"])
    ramp = k.add("ValToRGB")
    e = ramp.color_ramp
    e.interpolation = blend
    e.elements.remove(e.elements[1])
    e.elements[0].position, e.elements[0].color = stops[0][0], color(stops[0][1])
    for at, c in stops[1:]:
        e.elements.new(at).color = color(c)
    k.join(r.outputs[0], ramp.inputs[0])
    light = k.add("Emission", Strength=glow)
    k.join(ramp.outputs[0], light.inputs["Color"])
    k.join(light.outputs[0], k.out.inputs["Surface"])
    return k.m


def ground_cover(name, c, scale=2.2, bump=.35, fine=90., soft=0.):
    """grass, sand or snow (soft=.25 lets light into it)"""
    k, base = Nodes(name, "ground", c, scale, bump, fine, soft), color(c)
    where = k.add("TexCoord")
    a, b = k.add("TexNoise", Scale=scale, Detail=6., Roughness=.6), k.add("TexNoise", Scale=fine, Detail=2.)
    for t in (a, b):
        k.join(where.outputs["Object"], t.inputs["Vector"])
    m = k.add("Math", operation="MULTIPLY_ADD")
    m.inputs[1].default_value = .12
    k.join(b.outputs["Fac"], m.inputs[0])
    k.join(a.outputs["Fac"], m.inputs[2])
    h = k.add("Bump", Strength=bump, Distance=.05)
    k.join(m.outputs[0], h.inputs["Height"])
    k.join(h.outputs[0], k.body.inputs["Normal"])
    mix = k.add("Mix", data_type="RGBA")
    mix.inputs[6].default_value = [x * .86 for x in base[:3]] + [1]
    mix.inputs[7].default_value = [min(1, x * 1.08) for x in base[:3]] + [1]
    k.join(a.outputs["Fac"], mix.inputs["Factor"])
    k.join(mix.outputs[2], k.body.inputs["Base Color"])
    k.set(Roughness=.8, Specular_IOR_Level=.2, Subsurface_Weight=soft, Subsurface_Scale=.05)
    k.body.inputs["Subsurface Radius"].default_value = (.6, .8, 1.)
    return k.m


def wood(name, c, along="X", rough=.5, vary=.16, fine=1.):
    """wood with its grain along one axis of the thing: a floor board, a desk, a crate. Boards of one floor: a few materials that differ a little"""
    k, base = Nodes(name, "wood", c, along, rough, vary, fine), color(c)
    m = k.add("Mapping")
    m.inputs["Scale"].default_value = [(.9 if a == along else 11.) * fine for a in "XYZ"]
    k.join(k.add("TexCoord").outputs["Object"], m.inputs["Vector"])
    a, b = k.add("TexNoise", Scale=2., Detail=5., Roughness=.62, Distortion=.9), k.add("TexNoise", Scale=9., Detail=2.)
    for t in (a, b):
        k.join(m.outputs[0], t.inputs["Vector"])
    mix = k.add("Mix", data_type="RGBA")
    mix.inputs[6].default_value = [x * (1 - 2.4 * vary) for x in base[:3]] + [1]
    mix.inputs[7].default_value = [min(1., x * (1 + 1.1 * vary)) for x in base[:3]] + [1]
    r = k.add("MapRange")
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = .30, .70
    k.join(a.outputs["Fac"], r.inputs["Value"])
    k.join(r.outputs[0], mix.inputs["Factor"])
    k.join(mix.outputs[2], k.body.inputs["Base Color"])
    h = k.add("Bump", Strength=.10, Distance=.004)
    k.join(b.outputs["Fac"], h.inputs["Height"])
    k.join(h.outputs[0], k.body.inputs["Normal"])
    k.set(Roughness=rough, Specular_IOR_Level=.35)
    return k.m


def pane(name, c="#eef5fa", dim=.06, mirror=.10):
    """window glass: what lies behind it is seen, lamps shine in it. dim: how much of the color of the glass is on it, mirror: how much it reflects"""
    k = Nodes(name, "pane", c, dim, mirror)
    clear, shiny, film = k.add("BsdfTransparent"), k.add("BsdfGlossy", Roughness=.05), k.add("BsdfDiffuse")
    film.inputs["Color"].default_value = color(c)
    a, b = k.add("MixShader"), k.add("MixShader")
    a.inputs[0].default_value, b.inputs[0].default_value = dim, mirror
    k.join(clear.outputs[0], a.inputs[1])
    k.join(film.outputs[0], a.inputs[2])
    k.join(a.outputs[0], b.inputs[1])
    k.join(shiny.outputs[0], b.inputs[2])
    k.join(b.outputs[0], k.out.inputs["Surface"])
    k.m.surface_render_method = "BLENDED"
    return k.m
