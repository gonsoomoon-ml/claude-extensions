"""Characters that can speak and act: a robot, five animals, and `Figure`, from which every other one is built. pose() sets everything they
can do; nothing here knows about time.

The ready-made ones are about 1.4 high, look at the viewer and stand with their feet at their place. Hands are given in metres from the middle
of the waist: x to the right of the picture, y away from the viewer, z up. R is the character's own right hand, so it is on the left of the picture.
"""
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from shapes import (TAU, Surface, ball, band, bends, clay, cloth, color, cut, egg, empty, flat, fur, grid_faces, grown, heart_line, iris, knit, lathe, limb, link, mesh, moulded, near, paint, plain, puffy, rope,
                    rounded_box, ruled, shade, slab, smooth_line, soft_spot, surface_points, threads, tube)

# The build: heights in metres from the ground. hip: where the legs begin; waist: where it bows; shoulder: (half the way from one to the other, height);
# neck: where the head turns; head_at: the middle of the head; head: its half width, half depth, half height; arm: upper arm and forearm; stance: half the way between the feet
BUILD = dict(hip=.36, waist=.40, shoulder=(.172, .722), neck=.86, head_at=1.105, head=(.275, .245, .250), arm=(.205, .195), stance=.100)
WAIST, SHOULDER = BUILD["waist"], (.172, .005, .322)               # of the ready-made ones; the shoulder from the waist
REST = dict(R=(-.272, -.075, -.018), L=(.272, -.075, -.018))        # where the hands hang
TORSO = [(.330, .150), (.336, .205), (.40, .226), (.50, .232), (.62, .223), (.72, .204), (.79, .162), (.845, .095)]
DEEP = .86
SIDES = ((-1, "R"), (1, "L"))
# half width of the mouth, how far it opens up and down, how far its corners stand up
MOUTH = dict(rest=(.042, .0016, .0022, .012), A=(.047, .010, .056, .006), O=(.027, .018, .036, .0), E=(.054, .007, .026, .012), U=(.036, .008, .022, .004), M=(.036, .0012, .0014, .004), smile=(.056, .008, .040, .016))


def soft(x):
    x = min(1., max(0., x))
    return x * x * (3 - 2 * x)


def build_mouth(name, parent, front, middle, size, inside, rim, tongue=None, lift=.0035, shapes=MOUTH):
    """a mouth that lies on a face. front(x, z) gives the depth of the face; every sound is a shape key, so the shapes flow into each other. shapes: MOUTH, or the same with other sizes for what moves with it"""
    J, K = 40, 7
    a = np.linspace(0, TAU, J, endpoint=False)

    def on(x, z, off):
        return x, front(x, z + middle) - off, z + middle

    def edge(q):
        w, u, d, c = (v * size for v in shapes[q])
        x = w * np.cos(a) * (1 - .10 * np.abs(np.sin(a)))
        z = np.where(np.sin(a) > 0, u, d) * np.sin(a) * (1 - .12 * np.cos(a) ** 2) + c * (np.cos(a) ** 2 - .5)
        return np.stack([x, z], 1)

    def fill(q):
        e = edge(q)
        m = e.mean(0)
        return [on(*m, lift)] + [on(*(m + (p - m) * k / K), lift) for k in range(1, K + 1) for p in e]

    def lick(q):
        w, u, d, c = (v * size for v in shapes[q])
        o = max(0., u + d - .012 * size)
        m = np.array([0, -d + .30 * o - c * .5])
        r = np.array([w * .62, .36 * o]) if o > 0 else np.array([w * .3, .0004])
        return [on(*m, lift + .0013)] + [on(m[0] + r[0] * k / 4 * math.cos(t), m[1] + r[1] * k / 4 * math.sin(t), lift + .0013) for k in range(1, 5) for t in np.linspace(0, TAU, 24, endpoint=False)]

    def line(q):
        e = edge(q)
        t = np.roll(e, -1, 0) - np.roll(e, 1, 0)
        t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
        out = np.stack([t[:, 1], -t[:, 0]], 1)
        return [on(*(p + v * .0030 * size * math.cos(b)), lift + .001 + .0028 * size * math.sin(b)) for b in np.linspace(0, TAU, 6, endpoint=False) for p, v in zip(e, out)]

    def fan(j, k):
        return [(0, 1 + (i + 1) % j, 1 + i) for i in range(j)] + [(1 + r * j + i, 1 + r * j + (i + 1) % j, 1 + (r + 1) * j + (i + 1) % j, 1 + (r + 1) * j + i) for r in range(k - 1) for i in range(j)]
    ring = [(b * J + i, b * J + (i + 1) % J, (b + 1) % 6 * J + (i + 1) % J, (b + 1) % 6 * J + i) for b in range(6) for i in range(J)]
    made = []
    for part, points, F, mat in (("inside", fill, fan(J, K), inside), ("tongue", lick, fan(24, 4), tongue), ("rim", line, ring, rim)):
        if not mat:
            continue
        o = mesh(f"{name}.{part}", points("rest"), F, mat, parent)
        o.visible_shadow = False
        o.shape_key_add(name="Basis")
        for q in MOUTH:
            if q != "rest":
                k = o.shape_key_add(name=q)
                k.data.foreach_set("co", np.array(points(q), np.float32).ravel())
                k.value = 0
        made.append(o)
    return made


def squircle(w, h, n=64, power=4.):
    """a rectangle with very round corners, as (x, z) points"""
    t = np.linspace(0, TAU, n, endpoint=False)
    f = lambda v: np.sign(v) * np.abs(v) ** (2 / power)
    return list(zip(w / 2 * f(np.cos(t)), h / 2 * f(np.sin(t))))


def turned(x, y, z, at):
    """the place and direction of a part, from its three axes"""
    return Matrix.Translation(at) @ Matrix((x, y, z)).transposed().to_4x4()


class Figure:
    """What every character has: a body that bows at the waist, two arms, two legs, a head with eyes and a mouth. A class of your own calls
    super().__init__(name, hip=.., shoulder=.., ...) with every number of BUILD that is different, makes its parts, and ends with self.pose()"""

    def __init__(self, name, size=1., seed=0, **build):
        wrong = set(build) - set(BUILD)
        if wrong:
            raise SystemExit(f'{", ".join(sorted(wrong))}: a build has {", ".join(BUILD)}')
        b = self.build = {**BUILD, **build}
        self.name, self.size, self.seed, self.head_size = name, size, seed, b["head"]
        self.shoulder = Vector((b["shoulder"][0], SHOULDER[1], b["shoulder"][1] - b["waist"]))
        self.long = sum(b["arm"]) / sum(BUILD["arm"])                   # its arms compared with the ready-made ones
        heads = (b["head_at"] + b["head"][2]) / (2 * b["head"][2])      # how many heads high: a toy 2.7, a child 4, a grown-up 5.5
        k = min(1., max(0., (heads - 3.2) / 1.8))                       # the arms of a toy stand off and are bent, those of a person hang down
        self.rest = {w: tuple(Vector(self.fit(REST[w])).lerp((i * (self.shoulder.x + .070 * self.long), -.050 * self.long, self.shoulder.z - .382 * self.long), k)) for i, w in SIDES}    # the hands when they have nothing to do
        k = self.shoulder.x / SHOULDER[0]
        self.collar = (.128 * k, .118 * k, b["neck"] - .030 - b["waist"])       # where a scarf lies: half width, half depth, height above the waist
        self.outline = None                                             # of the body, for the hands: set by make_body()
        self.root = empty(name)
        self.waist = empty(name + ".waist", (0, 0, b["waist"]), self.root)
        self.neck = empty(name + ".neck", (0, 0, b["neck"] - b["waist"]), self.waist)
        self.head = empty(name + ".head", (0, -.012, b["head_at"] - b["neck"]), self.neck)
        self.hind, self.knee = {}, {}                                   # a second pair of legs; legs that bend, see make_knee()
        self.arm, self.leg, self.eye, self.iris, self.arc, self.brow, self.ear = {}, {}, {}, {}, {}, {}, {}
        self.mouth, self.tail, self.jaw, self.face, self.throat = [], None, None, None, 0.

    def fit(self, p):
        """a place for a hand that is given for the ready-made build, on this one: the same gesture with longer arms or broader shoulders"""
        x, y, z = p
        a, s = abs(x), SHOULDER[0]
        a = a * self.shoulder.x / s if a < s else self.shoulder.x + (a - s) * self.long
        return math.copysign(a, x), y * self.long, self.shoulder.z + (z - SHOULDER[2]) * self.long

    # ---------- body ----------
    def make_body(self, outline, mat, deep=.86, name="body", **more):
        """the body from (height from the ground, half width) points, the lowest first. Hands keep outside of it"""
        b = self.build["waist"]
        self.outline = np.array([z - b for z, _ in outline]), np.array([r for _, r in outline]), deep
        return lathe(f"{self.name}.{name}", [(z - b, r) for z, r in outline], mat, self.waist, deep=deep, **more)

    def make_collar(self, body, lines, strips, inside=None, neck=None, back=None, around=-38.):
        """a collar whose two sides cross on the chest, as of a hanbok, a kimono or a bathrobe: from behind the neck around it and down. body: from make_body().
        lines: its inner edge on both sides as the image shows it, [(x, height from the ground), ...] from the neck down; the second side lies over the first one.
        strips: [(width, material), ...] from the inner edge outwards: a white one, then that of the jacket. inside: what is seen between the two sides, skin or a shirt.
        neck: (radius, y) of the ring that it makes around the neck; back: how high it stands behind, from the ground; around: at which angle it leaves the neck for the chest"""
        S, w, n = Surface(body), self.build["waist"], self.name
        top = int(np.argmax(self.outline[0]))
        r, y0 = neck or (max(float(self.outline[1][top]), self.throat) + .005, .009)
        high = (back or self.build["neck"] + .055) - w
        flat_ = [(q, z) for q, z in sorted((float(q), float(z)) for z, q in zip(*self.outline[:2])) if q > r + .012]          # the shoulders: how high they are at which distance from the middle
        lines = [[np.array((x, z - w)) for x, _, z in smooth_line([(x, 0, z) for x, z in line], 16)] for line in lines]             # close enough to follow the chest
        if inside:
            a, b = (np.array(sorted((z, x) for x, z in L)) for L in lines)
            Z = np.linspace(min(a[-1, 0], b[-1, 0], float(self.outline[0][top]) - .004), max(a[0, 0], b[0, 0]), 40)
            rows = [(z, *sorted((np.interp(z, a[:, 0], a[:, 1]), np.interp(z, b[:, 0], b[:, 1])))) for z in Z]
            side = np.sign(np.interp(Z[0], b[:, 0], b[:, 1]) - np.interp(Z[0], a[:, 0], a[:, 1]))
            rows = [q for q in rows if side * (np.interp(q[0], b[:, 0], b[:, 1]) - np.interp(q[0], a[:, 0], a[:, 1])) > -.004]          # down to where they cross
            mesh(n + ".inside", [S.front(x0 + (x1 - x0) * u, z, .0025) for z, x0, x1 in rows for u in np.linspace(0, 1, 11)], grid_faces(len(rows), 11, False), inside, self.waist)
        for j, L in enumerate(lines):
            i, P = 1 if L[0][0] > 0 else -1, [S.front(*p) for p in L]
            T = [P[min(k + 1, len(L) - 1)] - P[max(k - 1, 0)] for k in range(len(L))]
            low, to = L[0][1] + .020, math.radians(around)
            ring = [(math.pi / 2 + (to - math.pi / 2) * k / 4, high + (low - high) * (k / 4) ** 1.7) for k in range(5)]

            def edge(d, up, last):                              # the line in the distance d from the inner edge: down along the neck, out over the shoulder
                E = []
                for a, z in ring:
                    Q = np.array([(r, z), (r + .003, min(z - .004, flat_[0][1] + .010))] + flat_)
                    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
                    e = max(d, s[1] + .020) if last else d              # it always reaches the shoulder: no gap behind the neck
                    q, h = np.interp(e, s, Q[:, 0]) + (.006 + up) * .6, np.interp(e, s, Q[:, 1]) + (.006 + up) * .8
                    E.append((q * math.cos(a) * i, y0 + q * np.interp(q, (r, r + .07), (.90, .72)) * math.sin(a), h))
                for p, t in zip(P, T):                              # and over the chest, step by step along its surface
                    q, N = p, S.tree.find_nearest(p)[1]
                    to_ = t.cross(N).normalized()
                    to_ = to_ if to_.x * i - to_.z * .6 > 0 else -to_
                    for _ in range(10 if d else 0):
                        q, N = S.tree.find_nearest(q + to_ * d / 10)[:2]
                        to_ = (to_ - N * to_.dot(N)).normalized()
                    E.append(tuple(q + (N if N.y < 0 else -N) * (.006 + up)))
                return E
            at = np.concatenate([[0], np.cumsum([x for x, _ in strips])])
            for k, (x, mat) in enumerate(strips):
                up = (.003 * (len(strips) - 1 - k) + (.003 * len(strips) + .001) * j) * min(1., self.long)          # all of the second side lies over all of the first one
                begin = at[k] - .45 * strips[k - 1][0] if k else 0.             # each one begins under the one before
                ruled(f"{n}.collar{j}{k}", edge(begin, up, False), edge(at[k + 1], up, k == len(strips) - 1), mat, self.waist, thick=.006)

    # ---------- arms ----------
    def make_arms(self, sleeve, hand, cuff, thick=None, fingers=0, big=None, shoulders=True, shape=(.064, .072, .077, .076, .054)):
        """soft arms that bend like a bolster. thick, big: of the arms and of the hands, 1 for arms that are .40 long. fingers: 0 is a mitten, else how many beside the thumb.
        shape: how thick the sleeve is at the shoulder, on the upper arm, at the elbow, on the forearm and at the wrist, for arms that are .40 long"""
        k = self.long
        t = k if thick is None else thick
        for i, w in SIDES:
            c = bpy.data.curves.new(f"{self.name}.arm{w}", "CURVE")
            c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u, c.use_fill_caps = "3D", 1., 14, 36, True
            p = c.splines.new("NURBS")
            p.points.add(4)
            p.order_u, p.use_endpoint_u = 4, True
            paint(c, sleeve)
            link(bpy.data.objects.new(c.name, c), self.waist)
            r = shape[4] / .054 * t
            ring = tube(f"{self.name}.cuff{w}", [(0, 0, -.022 * k), (0, 0, -.008 * k), (0, 0, .014 * k)], [.056 * r, .060 * r, .057 * r], cuff, self.waist, seg=32) if cuff else empty(f"{self.name}.cuff{w}", parent=self.waist)
            lathe(f"{self.name}.end{w}", [(.006 * k, .050 * r), (.010 * k, .052 * r), (.0145 * k, .049 * r)], cuff or sleeve, ring, seg=28, rings=6)          # the sleeve is closed where the hand comes out: no dark hole around the wrist
            if shoulders:                       # else the arm begins with a flat end
                ball(f"{self.name}.round{w}", ((self.shoulder.x - .040 * k) * i, *self.shoulder[1:]), 1.04 * shape[0] * t, sleeve, self.waist, seg=32)
            self.arm[w] = dict(side=i, points=p, curve=c, cuff=ring, thick=[x * t for x in shape])
            self.make_hand(w, hand, k if big is None else big, fingers)

    def make_stiff_arms(self, shell, joint, hand=None, thick=None, fingers=4, big=None, upper=((.15, .034), (.19, .047), (.50, .052), (.79, .047), (.83, .034)),
                        lower=((.13, .036), (.17, .048), (.60, .057), (.90, .054), (.94, .040))):
        """stiff parts with a ball in the shoulder, the elbow and the wrist, as robots, dolls and wooden figures have them. upper, lower: their outlines, (part of the
        length, radius) points for arms that are .40 long. More parts of your own hang on f.arm["R"]["upper"] and ["lower"]: z runs along the arm, x is the hinge of the elbow"""
        k, (a, b) = self.long, self.build["arm"]
        t = k if thick is None else thick
        for i, w in SIDES:
            n = self.name + ".%s" + w
            u, l = empty(n % "upper", parent=self.waist), empty(n % "lower", parent=self.waist)
            ball(n % "ball", (0, 0, 0), .050 * t, joint, u, seg=32)
            lathe(n % "upperarm", [(p * a, r * t) for p, r in upper], shell, u, seg=48, rings=28)
            ball(n % "elbow", (0, 0, 0), .041 * t, joint, l, seg=32)
            lathe(n % "hinge", [(-.047 * t, .019 * t), (-.044 * t, .025 * t), (.044 * t, .025 * t), (.047 * t, .019 * t)], joint, l, seg=28, rings=10).rotation_euler = (0, math.pi / 2, 0)
            lathe(n % "forearm", [(p * b, r * t) for p, r in lower], shell, l, seg=48, rings=28)
            ball(n % "wrist", (0, 0, b), .034 * t, joint, l, seg=32)
            self.arm[w] = dict(side=i, upper=u, lower=l)
            self.make_hand(w, hand or shell, k if big is None else big, fingers)

    def make_hand(self, w, mat, k=1., fingers=0):
        """a mitten, or a palm with fingers. The palm looks to -y of f.arm[w]["hand"], the fingers point to z"""
        a, i, n = self.arm[w], self.arm[w]["side"], self.name + ".%s" + w
        h = a["hand"] = empty(n % "hand", parent=self.waist)
        a["fingers"], a["thumb"], a["big"] = [], None, k
        if not fingers:
            ball(n % "palm", (0, 0, .042 * k), (.046 * k, .040 * k, .056 * k), mat, h)
            ball(n % "thumb", (-.040 * i * k, -.012 * k, .026 * k), (.018 * k, .018 * k, .030 * k), mat, h, turn=(0, -.5 * i, 0))
            return
        rounded_box(n % "palm", (0, 0, .040 * k), (.078 * k, .040 * k, .076 * k), .019 * k, mat, h, bulge=.35)
        r = min(.0125, .034 / fingers) * k

        def finger(name, at, turn, long_, r):
            e = empty(name, at, h)
            e["turn"] = turn
            tube(name + "a", [(0, 0, 0), (0, 0, long_ * .52)], r, mat, e, seg=16)
            ball(name + "b", (0, 0, long_ * .54), r * 1.03, mat, e, seg=16, rings=10)
            f = empty(name + "c", (0, 0, long_ * .54), e)
            tube(name + "d", [(0, 0, 0), (0, 0, long_ * .40)], [r, r * .92], mat, f, seg=16)
            ball(name + "e", (0, 0, long_ * .40), r * .93, mat, f, seg=16, rings=10)
            return e, f
        for j in range(fingers):                                        # the first one is next to the thumb
            u = .5 - j / max(1, fingers - 1)
            a["fingers"].append(finger(n % f"finger{j}", (-i * u * .056 * k, 0, .070 * k), -i * u * .34, (.070 - .016 * abs(u - .1)) * k, r))
        a["thumb"] = finger(n % "thumb", (-i * .034 * k, -.006 * k, .030 * k), -i * .85, .060 * k, r * 1.08)

    def out_of_the_body(self, H):
        """a hand never sinks into the belly or the head: pushes its place out to the surface"""
        H, w, d = Vector(H), .262, .232
        inside = -.10 < H.z < .42
        if self.outline:
            z, r, deep = self.outline
            inside, w = z[0] < H.z < z[-1], float(np.interp(H.z, z, r))
            w, d = w + .034 * self.long, deep * w + .034 * self.long
        if inside:
            q = math.hypot(H.x / w, H.y / d)
            if q < 1:
                H = Vector((H.x / max(q, .05), H.y / max(q, .05), H.z))
        turn = self.neck.rotation_euler.to_matrix()
        m = self.neck.location + turn @ self.head.location
        r = [x + .052 * min(1., self.long) for x in self.head_size]
        d = turn.transposed() @ (H - m)
        q = math.sqrt(sum((x / y) ** 2 for x, y in zip(d, r)))
        if q < 1:
            H = m + turn @ (d / max(q, .05))
        return H

    def reach(self, w, hand, elbow=None, palm=None):
        """brings a hand to a place; the elbow bends to the side that `elbow` names, a hand with fingers turns its palm to `palm`"""
        a, (upper, lower) = self.arm[w], self.build["arm"]
        i, S, H = a["side"], Vector((self.shoulder.x * a["side"], *self.shoulder[1:])), self.out_of_the_body(hand)
        d = H - S
        far = (upper + lower) * .985
        a["short"] = max(0., d.length - far)                 # how much the arm is too short for this place; the check reads it
        if d.length > far:
            d *= far / d.length
            H = S + d
        near = abs(upper - lower) * 1.02 + 1e-4              # and it cannot fold up more than this
        if d.length < near:
            d = (d if d.length > 1e-6 else Vector((0, -1, 0))).normalized() * near
            H = S + d
        L, t = d.length, d.normalized()
        k = Vector(elbow) if elbow is not None else Vector((.6 * i, .75, -.45))
        k = k - t * k.dot(t)
        k = k.normalized() if k.length > 1e-4 else t.orthogonal().normalized()
        x = (upper ** 2 - lower ** 2 + L * L) / (2 * L)
        E = S + t * x + k * math.sqrt(max(upper ** 2 - x * x, 0))
        f = (H - E).normalized()
        if "points" in a:
            line = S - Vector((.045 * self.long * i, 0, 0)), S.lerp(E, .55), E, E.lerp(H, .5), H - f * .010 * self.long
            for q, P, thick in zip(a["points"].points, line, a["thick"]):
                q.co, q.radius = (*P, 1), thick
            a["curve"].update_tag()
        else:
            hinge = t.cross(k)
            for part, p, q in (("upper", S, E), ("lower", E, H)):
                z = (q - p).normalized()
                a[part].matrix_basis = turned(hinge, z.cross(hinge), z, p)
        u = Vector((0, 0, 1)).cross(f)
        if u.length > .05:
            u.normalize()
            M = turned(u, f.cross(u).normalized(), f, (0, 0, 0))
        else:
            M = f.to_track_quat("Z", "Y").to_matrix().to_4x4()
        if a["fingers"]:
            y = f * f.dot(Vector(palm or (-i, .25, 0))) - Vector(palm or (-i, .25, 0))
            if y.length > .05:
                y.normalize()
                M = turned(y.cross(f), y, f, (0, 0, 0))
        if "cuff" in a:
            a["cuff"].matrix_basis = Matrix.Translation(H - f * .010 * self.long) @ M
        a["hand"].matrix_basis = Matrix.Translation(H) @ M
        a["at"] = H

    def grip(self, w, k, first=None):
        """bends the fingers: 0 flat, 1 a fist. first: another number for the finger next to the thumb, to point with it"""
        a = self.arm[w]
        for j, (e, f) in enumerate(a["fingers"]):
            g = k if j or first is None else first
            e.rotation_euler, f.rotation_euler = (.08 + 1.30 * g, e["turn"] * (1 - .8 * g), 0), (.14 + 1.45 * g, 0, 0)
        if a["thumb"]:
            e, f = a["thumb"]
            e.rotation_euler, f.rotation_euler = (.15 + .85 * k, e["turn"] * (1 - .45 * k), 0), (.10 + .9 * k, 0, 0)

    # ---------- legs ----------
    def make_legs(self, leg, foot, sole=None, thick=1., big=1., feet=None, knees=True):
        """soft legs. thick, big: of the legs and of the feet. feet: where they stand if not side by side, dict(R=(x, y), L=(x, y)) in metres from the middle of the figure.
        knees=False: they do not bend, as those of a soft toy. Legs with fur need that, hairs do not bend along"""
        h = self.build["hip"]
        k = (h - .06) / .30
        for i, w in SIDES:
            x, y = feet[w] if feet else (self.build["stance"] * i, 0)
            e = empty(f"{self.name}.leg{w}", (x, y, h), self.root)
            o = lathe(f"{self.name}.shin{w}", [(z * k if z < 0 else z, r * thick) for z, r in ((-.30, .060), (-.285, .072), (-.20, .080), (-.10, .094), (-.02, .104), (.03, .100))], leg, e, seg=40, rings=28 if knees else 20)
            self.make_foot(w, e, (0, 0, -h), foot, sole, big)
            self.leg[w] = e
            if knees:
                self.make_knee(w, o)

    def make_knee(self, w, *cloth, at=None):
        """lets the leg on f.leg[w] bend, for hops and steps. cloth: its soft parts, meshes that bend along: the trouser leg. What else hangs on it below the knee, a shoe, goes with the shin.
        at: how high the knee is above the ground, None: half as high as the hip. For legs that you made yourself; make_legs() does it by itself"""
        leg, h = self.leg[w], self.build["hip"]
        p = Vector(at) if isinstance(at, (tuple, list, Vector)) else Vector((0, 0, (.5 * h if at is None else at) - h))
        soft_, keys = .13 * h, []
        for o in cloth:
            M, V = np.array(o.matrix_basis), np.empty(len(o.data.vertices) * 3)
            o.data.vertices.foreach_get("co", V)
            Q = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3] - np.array(p)
            s = np.clip((soft_ - Q[:, 2]) / (2 * soft_), 0, 1)
            s, back = (s * s * (3 - 2 * s))[:, None], np.linalg.inv(M[:3, :3]).T
            keys.append(bends(o, bent=s * Q * (0, 1, 1) @ back, turned=s * np.stack([0 * Q[:, 0], -Q[:, 2], Q[:, 1]], 1) @ back))          # around the knee by a: Q cos a + J Q sin a
        shin = empty(f"{self.name}.knee{w}", parent=leg)                          # turns around the knee; what hangs on it is counted from the hip, as on the leg
        for o in [o for o in leg.children if o not in cloth and o != shin and o.matrix_basis.translation.z <= p.z + 1e-4]:
            o.parent = shin
        self.knee[w] = keys, shin, p

    def make_foot(self, w, parent, at, mat, sole=None, k=1., toes=0.):
        i = -1 if w == "R" else 1
        e = empty(f"{self.name}.toes{w}", at, parent) if toes else parent
        if toes:
            e.rotation_euler, at = (0, 0, math.radians(toes) * i), (0, 0, 0)
        toe = lambda V: V + np.stack([V[:, 0] * 0, V[:, 1] * 0, .030 * k * np.clip(-V[:, 1] / (.12 * k), 0, 1) ** 3], 1)
        ball(f"{self.name}.foot{w}", (at[0] + .012 * i * k, at[1] - .042 * k, at[2] + .050 * k), (.080 * k, .122 * k, .052 * k), mat, e, bend=toe)
        if sole:
            ball(f"{self.name}.sole{w}", (at[0] + .012 * i * k, at[1] - .042 * k, at[2] + .022 * k), (.083 * k, .126 * k, .022 * k), sole, e)

    def make_stiff_legs(self, shell, joint, boot=None, sole=None, thick=1., big=1., feet=None, toes=8., thigh=((.10, .044), (.15, .058), (.50, .064), (.82, .056), (.87, .042)),
                        shin=((.12, .042), (.17, .056), (.55, .068), (.90, .078), (.96, .070))):
        """stiff parts with a ball in the hip and the knee. feet: as in make_legs; the knees bend as much as that needs. toes: degrees they point outwards.
        thigh, shin: outlines as in make_stiff_arms. More parts of your own hang on f.shin["R"] and f.thigh["R"]: z runs along the leg, x is the hinge of the knee"""
        h, s, low = self.build["hip"], self.build["stance"], .075 * big
        ways = {w: Vector(((feet[w][0] if feet else s * i) - s * i, feet[w][1] if feet else 0., low - h)) for i, w in SIDES}
        half = 1.012 * max(v.length for v in ways.values()) / 2
        self.thigh, self.shin = {}, {}
        for i, w in SIDES:
            n, d = self.name + ".%s" + w, ways[w]
            e = self.leg[w] = empty(n % "leg", (s * i, 0, h), self.root)
            t = d.normalized()
            k = Vector((.12 * i, -1, 0))
            k = (k - t * k.dot(t)).normalized()
            knee, hinge = d / 2 + k * math.sqrt(max(half ** 2 - d.length_squared / 4, 0)), t.cross(k)
            for part, book, p, q, line in (("thigh", self.thigh, Vector(), knee, thigh), ("shin", self.shin, knee, d, shin)):
                z = (q - p).normalized()
                c = book[w] = empty(n % part, parent=e)
                c.matrix_basis = turned(hinge, z.cross(hinge), z, p)
                ball(n % (part + "ball"), (0, 0, 0), .052 * thick, joint, c, seg=32)
                lathe(n % (part + "shell"), [(x * half, r * thick) for x, r in line], shell, c, seg=48, rings=28)
            lathe(n % "knee", [(-.057 * thick, .024 * thick), (-.054 * thick, .031 * thick), (.054 * thick, .031 * thick), (.057 * thick, .024 * thick)], joint, self.shin[w], seg=28, rings=10).rotation_euler = (0, math.pi / 2, 0)
            self.make_foot(w, e, d - Vector((0, 0, low)), boot or shell, sole, big, toes)
            self.make_knee(w, at=knee)

    # ---------- the head of a person ----------
    def at(self, x, y, z):
        """a place in the head, or three sizes of a part of it, counted in half widths, half depths and half heights of the head: at(0, -1, 0) is the middle of the face"""
        return x * self.head_size[0], y * self.head_size[1], z * self.head_size[2]

    def make_head(self, mat, jaw=1., corners=0., chin=1., cheeks=1., nose=1., nose_at=-.20, ears=1., ears_at=-.10, neck=.40):
        """a person's head of clay: skull, cheeks, chin, nose, ears, and the neck down into the collar. 1 is a grown-up; a child has cheeks=1.2, nose=.8 and a flatter head.
        corners: how clearly the jaw has corners below the ears, 0 for a round face, .5 to .9 for many men. nose_at, ears_at: the height of the tip of the nose and of the middle of the ears, as in at().
        neck: its half thickness as a part of the half width of the head. Returns the head, for make_face(); then make_hair()"""
        W, at = self.head_size[0], self.at
        soft = [egg(at(0, .10, .20), at(.98, .92, .80)), egg(at(0, -.14, -.30), at(.80 * jaw, .74, .68)), egg(at(0, -.50, -.78), at(.30 * jaw, .27, .19 * chin))]
        soft += [egg(at(.46 * i, -.50, -.36), at(.36 * cheeks, .34, .30 * cheeks)) for i in (-1, 1) if cheeks]
        soft += [egg(at(.48 * jaw * i, -.18, -.53), at(.36 * corners, .44, .30 * corners)) for i in (-1, 1) if corners]
        parts = [moulded(soft, .40 * W)]
        if nose:
            parts.append(limb(at(0, -.86, nose_at + .20), at(0, -.985, nose_at), .05 * W * nose, .105 * W * nose))
        parts += [p for i in (-1, 1) if ears for p in self.ear_of_clay(i, ears, ears_at)]
        z, b = self.build["head_at"] - self.build["waist"], self.build["neck"] - self.build["waist"]
        self.throat = neck * W * 1.06
        clay(self.name + ".throat", [limb((0, .10 * W, z - .45 * self.head_size[2]), (0, .10 * W, b - .8 * W), neck * W, neck * W * 1.12)], mat, self.waist, soft=0)
        return clay(self.name + ".skull", parts, mat, self.head, soft=.24 * W, fine=W / 40)

    def ear_of_clay(self, i, k, z, off=.45):
        """an ear: a shell whose rear edge stands off from the head, hollow, with a lobe. i: -1 on the left of the picture, 1 on the right; off: how far it is turned to the front"""
        W, at, r = self.head_size[0], self.at, np.array(self.at(1, 1, 1))
        n, c, turn = np.array((math.cos(off) * i, -math.sin(off), 0.)), np.array(at(1.00 * i, .06, z)), (0, 0, -off * i)          # n: where its hollow looks to
        shell = egg(c, r * (.055, .17 * k, .23 * k), turn)
        lobe = egg(c + n * .005 * W + at(0, -.05, -.145 * k), r * (.052, .10 * k, .080 * k), turn)
        hollow = egg(c + n * .069 * W + at(0, -.02, .022 * k), r * (.058, .10 * k, .14 * k), turn)
        return [near(shell, .05 * W), near(lobe, .05 * W), cut(hollow, .03 * W)]

    def make_hair(self, mat, *more, volume=.08, hairline=.60, width=.86, line=None, parting=None, ears="free", nape=-.62, fringe=None, sides=-.20, strands=34, deep=.009, whorl=(0., .25)):
        """hair of clay over make_head(). volume: how far it stands off. hairline: how high the forehead goes, width: how far the face is open to the sides, nape: how far down the hair reaches
        behind (-.6 short, -1 to the chin, -2.4 to the shoulder blades); all as in at(). ears: "free" or "covered". fringe: None, "straight", or the side to which it falls, "left" or "right" of the
        picture. sides: how low the hair in front of free ears ends, .15 for short hair. line: the edge of the hair over the face as the image shows it, [(x, z), ...] from ear to ear, instead of hairline and width.
        parting: where the hair is parted, -.3 on the left of the picture; it is combed from there to both sides. strands: grooves from the crown down, deep: how deep. more: what else there is, as parts of clay(): a knot egg(f.at(0, 1., -.4), f.at(.42, .36, .32)), a lock rope([f.at(..), ..], [..])"""
        W, at = self.head_size[0], self.at

        def wave(P):
            x, y = P[:, 0] / W - whorl[0], P[:, 1] / self.head_size[1] - whorl[1]
            a = np.arctan2(x, y)
            return deep * W * np.clip(np.hypot(x, y) * 2.2, 0, 1) * (np.sin(a * strands) + .5 * np.sin(a * round(strands * 1.7) + 1))

        def combed(P):
            x, y, z = np.abs(P[:, 0] / W - parting), P[:, 1] / self.head_size[1] - .1, P[:, 2] / self.head_size[2] + .1
            s = np.arctan2(y, z) + .45 * x                      # from the forehead over the top to the back of the head, a little down on the way
            return deep * W * np.clip(4 * x, 0, 1) * (np.sin(s * strands / 2) + .55 * np.sin(s * strands * .87 + 1) + .3 * np.sin(s * strands * 1.45 + 2))
        base = [egg(at(0, .12, .18), at(1., .96, .84)), egg(at(0, .05, -.25), at(.88, .86, .70))]
        if ears != "free":
            base += [egg(at(.80 * i, .02, -.30), at(.24, .62, .72)) for i in (-1, 1)]
        if nape < -.9:
            base.append(egg(at(0, .70, nape / 2 + .1), at(.94, .36, .1 - nape / 2)))
        parts = [grown(moulded(base, .3 * W), volume * W, (wave if parting is None else combed) if deep else None)]
        parts.append(cut(self.below(line), .035 * W) if line else cut(egg(at(0, -1.12, hairline - .94), at(width, .95, .94)), .10 * W))
        if parting is not None:
            parts.append(cut(rope([at(parting, -1.06, .74), at(parting, -.92, .98), at(parting * .8, -.50, 1.10 + volume), at(parting * .5, .10, 1.06 + volume)], [.050 * W, .040 * W, .028 * W, .008 * W]), .04 * W))
        if ears == "free":
            parts += [cut(egg(at(1.14 * i, .02, -.20), at(.34, .27, .36)), .06 * W) for i in (-1, 1)] if line else [cut(egg(at(0, -.80, sides - .92), at(1.6, .98, .92)), .06 * W)] + [cut(egg(at(1.14 * i, .02, -.20), at(.34, .27, .36)), .06 * W) for i in (-1, 1)]
        parts.append(cut(slab(at(0, 0, nape - 2), at(4, 4, 4), .02 * W), .10 * W))
        if fringe == "straight":
            parts += [near(rope([at(x * .50, -.34 + .18 * x * x, .86), at(x * .76, -.76 + .32 * x * x, .62), at(x * .84, -.93 + .42 * x * x, .27 - .06 * x * x)], [.08 * W, .12 * W, .035 * W], 8), .07 * W) for x in np.linspace(-.96, .96, 9)]
        elif fringe:                            # locks that fan out from a parting
            i = -1 if fringe == "left" else 1
            for k in np.linspace(0, 1, 5):
                P = (-.50 + .10 * k, -.40 - .16 * k, .90 - .06 * k), (.00 + .02 * k, -.72 - .16 * k, .90 - .20 * k), (.55 - .02 * k, -.70 - .14 * k, .66 - .16 * k), (.95 - .12 * k, -.32 - .30 * k, .18 + .10 * k)
                parts.append(near(rope([at(x * i, y, z) for x, y, z in P], [.06 * W, .13 * W, .12 * W, .02 * W]), .06 * W))
            for k in (0., .5, 1.):
                P = (-.48, -.42 - .12 * k, .90 - .05 * k), (-.72 - .02 * k, -.42 - .18 * k, .64 - .04 * k), (-.92, -.24 - .22 * k, .28)
                parts.append(near(rope([at(x * i, y, z) for x, y, z in P], [.05 * W, .11 * W, .03 * W]), .06 * W))
        return clay(self.name + ".hair", parts + list(more), mat, self.head, soft=.10 * W, fine=W / 40)

    def below(self, line, back=-.36, over=.30):
        """for cut(): what the hair leaves free under this line, given as (x, z) from ear to ear. back: how far it goes to the ears; over: how much the edge hangs over the forehead"""
        W, D, H = self.head_size
        L = np.array(smooth_line([(x, 0, z) for x, z in sorted(line)], 200))
        steep = np.gradient(L[:, 2] * H, L[:, 0] * W)

        def far(P):
            x, y, z = P[:, 0] / W, P[:, 1] / D, P[:, 2] / H
            return np.maximum((z - np.interp(x, L[:, 0], L[:, 2]) - over * (y + 1.05)) * H / np.sqrt(1 + np.interp(x, L[:, 0], steep) ** 2), (y - back) * D)
        return far, np.array((-1.6 * W, -2.2 * D, -2. * H)), np.array((1.6 * W, .2 * D, 1.4 * H))

    # ---------- a face on a round head ----------
    def on_head(self, a, b, off=0.):
        """the point of an egg-shaped head at the angle a to the side and b up"""
        r = [x + off for x in self.head_size]
        return Vector((r[0] * math.cos(b) * math.sin(a), -r[1] * math.cos(b) * math.cos(a), r[2] * math.sin(b)))

    def spot(self, name, a, b, r, mat, off=.0025):
        return self.disc(name, r, mat, lambda x, z: self.on_head(a + x / self.head_size[0], b + z / self.head_size[2], off))

    def disc(self, name, r, mat, on):
        """a round spot of the radius r that lies on a face; on(x, z) gives the point of the face for a place on the spot"""
        V, uv = [on(0, 0)], [(0, 0)]
        for i in range(1, 7):
            for t in np.linspace(0, TAU, 28, endpoint=False):
                V.append(on(r * i / 6 * math.cos(t), r * i / 6 * math.sin(t)))
                uv.append((i / 6, 0))
        F = [(0, 1 + j, 1 + (j + 1) % 28) for j in range(28)]
        F += [(1 + i * 28 + j, 1 + (i + 1) * 28 + j, 1 + (i + 1) * 28 + (j + 1) % 28, 1 + i * 28 + (j + 1) % 28) for i in range(5) for j in range(28)]
        o = mesh(f"{self.name}.{name}", V, F, mat, self.head, uv=uv)
        o.visible_shadow = False
        return o

    def make_face(self, *on, eyes=(.36, .10), eye="#17100e", eye_size=(.0335, .0425), white=None, slant=4., brows=.44, brow="#4a3428", brow_size=(1., 1.), cheeks=(.60, -.24), cheek="#f0716a", nose=-.10, nose_color=None,
                  nose_size=(.022, .016), mouth=-.40, mouth_size=None, lips="#7a3b32", full=0., teeth=0., gloss=1., lash=1.):
        """a soft face on these parts of the head (a ball, a rounded box, a snout): shining eyes that blink and smile, brows, cheeks, a nose, a mouth that speaks.
        Places are parts of the half width and half height of the head, counted from its middle: eyes=(.36, .10) is a third to the side and a little above. None leaves a part out.
        Sizes are for a head that is .55 wide and shrink with it. white: eyes of people, with lids and an iris of the color `eye`; without it they are dark beads as animals have them.
        slant: degrees that the outer corner stands higher. For a person of make_head(): white="#fbf6f1", eye="#4a2c20", eyes=(.41, -.04), eye_size=(.046, .027), brows=.24,
        brow_size=(1., .8), cheeks=(.60, -.34), mouth=-.53, mouth_size=.55 * half width / .118. A child: rounder eyes, (.044, .034), and lower ones.
        full: 0 draws the lips as a thin line, 1 as lips with a color of their own. teeth: .3 to .6 shows the upper row when the mouth is open. gloss: how much the eyes mirror; .15 for painted eyes, and wherever a bright sky makes them grey.
        lash: how thick the upper lid is drawn; 1.5 for a face that is small in the picture"""
        n, (W, _, H), S = self.name, self.head_size, Surface(*on)
        k = W / .275
        self.face = dict(on=S, eyes=(eyes[0] * W, eyes[1] * H), brows=None if brows is None else (eyes[0] * 1.05 * W, brows * H), k=k)
        dark, thread, shine = plain(n + ".dark", eye, rough=.10 + .45 * (1 - min(1, gloss)), shine=.6 * gloss, coat=min(1., gloss)), plain(n + ".thread", brow or eye, rough=.85, shine=.1), plain(n + ".shine", "#ffffff", glow=2.2)
        a, b = (x * k for x in eye_size)
        for i, w in SIDES:
            x, z = self.face["eyes"]
            e = self.eye[w] = empty(f"{n}.eye{w}", S.front(x * i, z, -.002), self.head)
            e.rotation_euler = S.turn(x * i, z)
            if white:
                self.lids(w, S, a, b, slant, eye, white, dark, gloss, lash)
            else:
                ball(f"{n}.bead{w}", (0, 0, 0), (a, .016 * k, b), dark, e, seg=36, rings=24)
                ball(f"{n}.shine{w}", (a * .30, -.0148 * k, b * .38), (a * .275, .0038 * k, b * .24), shine, e, seg=14, rings=10)
                ball(f"{n}.gleam{w}", (-a * .33, -.0145 * k, -b * .35), (a * .137, .0024 * k, b * .118), shine, e, seg=10, rings=8)
            c = self.arc[w] = empty(f"{n}.arc{w}", S.front(x * i, z, .006 * k), self.head)
            c.rotation_euler = e.rotation_euler
            u, v = (1., .034 * k) if white else (1.37, b)
            tube(f"{n}.lid{w}", [(u * a * t, (-.007 + .010 * t * t) * k, (.56 * (1 - t * t) - .21) * v) for t in np.linspace(-1, 1, 11)], [.0035 * k, .0076 * k, .0082 * k, .0076 * k, .0035 * k], dark, c, seg=8)
            if brows is not None:
                x, z = self.face["brows"]
                c = self.brow[w] = empty(f"{n}.brow{w}", S.front(x * i, z, .003), self.head)
                c.rotation_euler = S.turn(x * i, z)
                u, v = brow_size
                tube(f"{n}.line{w}", [(.95 * a * u * t, .004 * k * t * t * u * u, .009 * k * u * (1 - t * t)) for t in np.linspace(-1, 1, 9)], [.0025 * k * v, .0062 * k * v, .0066 * k * v, .0025 * k * v], thread, c, seg=8)
            if cheeks:
                x, z = cheeks[0] * W * i, cheeks[1] * H
                self.disc("cheek" + w, .054 * k, soft_spot(f"{n}.cheek{w}", cheek, .55), lambda p, q: S.front(x + p, z + q, .003))
        if nose_color:
            a, b = (x * k for x in nose_size)
            ball(n + ".nose", S.front(0, nose * H, .002), (a, .016 * k, b), plain(n + ".nose", nose_color, rough=.45, shine=.4), self.head, seg=32, rings=18)
        face = self.head, lambda x, z: S.front(x, z).y, mouth * H, k if mouth_size is None else mouth_size
        self.mouth = build_mouth(n, *face, plain(n + ".mouth", "#5a1418", rough=.7), plain(n + ".lips", shade(lips, .72) if full else lips, rough=.8, shine=.1), plain(n + ".tongue", "#e0736f", rough=.5))
        if full:
            red = plain(n + ".red", lips, rough=.42, shine=.4)
            self.mouth += build_mouth(n + ".lip", *face, red, red, lift=.0022, shapes={q: (w + .003 * full, u + .004 * full, d + .0115 * full, c) for q, (w, u, d, c) in MOUTH.items()})
        if teeth:                               # only while the mouth is open
            row = plain(n + ".teeth", "#fffaf2", rough=.3)
            self.mouth += build_mouth(n + ".row", *face, row, row, lift=.0042, shapes={q: (w * .8, u * teeth, .0045, c) if d > .01 else (w * .5, .0002, .0002, c * .5) for q, (w, u, d, c) in MOUTH.items()})

    def lids(self, w, S, a, b, slant, c, white, dark, gloss=1., lash=1.):
        """an eye between two lids. It lies on the face, bulges a little, and its iris looks around under the lids"""
        n, k, i = self.name, self.face["k"], 1 if w == "L" else -1
        x0, z0 = self.face["eyes"]
        e, turn = self.eye[w], self.eye[w].matrix_basis.inverted()
        q = math.radians(slant) * i

        def edge(t, up):                        # t: -1 the inner, 1 the outer corner
            z = b * ((1.02 * (1 - abs(t) ** 2.3) ** .80 * (1 + .10 * t)) if up else -(.74 * (1 - abs(t) ** 2.0) ** .85 * (1 + .16 * t))) + .10 * b * t
            return t * a * i, z

        def on(x, z, off):
            x, z = x * math.cos(q) - z * math.sin(q), x * math.sin(q) + z * math.cos(q)
            return turn @ S.front(x0 * i + x, z0 + z, off)
        T, J = np.linspace(-1, 1, 25), 11
        V = []
        for t in T:
            (x, z1), (_, z2) = edge(t, True), edge(t, False)
            V += [on(x, z1 + (z2 - z1) * j / (J - 1), (.0020 + .0085 * (1 - t * t) * (1 - (2 * j / (J - 1) - 1) ** 2)) * k) for j in range(J)]
        at = self.iris[w] = empty(f"{n}.iris{w}", S.front(x0 * i, z0), self.head)
        at.rotation_euler = e.rotation_euler
        o = mesh(f"{n}.ball{w}", V, grid_faces(len(T), J, False), iris(f"{n}.iris{w}", c, at, 1.02 * b, white, gloss=gloss), e)
        o.visible_shadow = False
        L = [on(*edge(t, True), .0055 * k) for t in np.linspace(-1, .98, 21)] + [on(1.14 * a * i, .20 * b, .0045 * k)]
        tube(f"{n}.lash{w}", L, [x * k * lash for x in (.0016, .0040, .0062, .0066, .0058, .0016)], dark, e, seg=8)
        P = [on(*edge(t, False), .0035 * k) for t in np.linspace(-.6, .97, 15)]
        tube(f"{n}.under{w}", P, [.0006 * k, .0016 * k, .0020 * k], dark, e, seg=6)

    def make_screen(self, wide, high, y, z=0., bulge=.030, light="#8df1ff", glass="#10131d", eyes=(.43, .29), eye_size=(.036, .050), mouth=-.35, mouth_size=1.28, cheeks=None, cheek="#ff7f97", power=4.):
        """a dark screen as a face, with eyes and a mouth of light. y: where its rim lies in front of the middle of the head (negative), z: how high; bulge: how much its middle
        stands out. eyes, mouth, cheeks: parts of the half width and half height of the screen. power: 2 is an oval, 4 a rectangle with round corners"""
        n, self.lamp = self.name, plain(self.name + ".lamp", light, glow=1.7)
        coat = plain(n + ".glass", glass, rough=.12, shine=.5, coat=1.)
        if bulge:
            puffy(n + ".screen", squircle(wide, high, 96, power), bulge * 2, coat, self.head, (0, y, z), rings=12)
        else:
            flat(n + ".screen", squircle(wide, high, power=power), .050, coat, self.head, (0, y + .037, z), soft=.012)

        def front(x, z_):                       # of the glass; the lights stand a hair in front of it
            q = min(1., (abs(2 * x / wide) ** power + abs(2 * (z_ - z) / high) ** power) ** (2 / power))
            return y - bulge * math.sqrt(1 - q) - .0025
        self.face = dict(front=front, eyes=(eyes[0] * wide / 2, z + eyes[1] * high / 2))
        a, b = eye_size
        for i, w in SIDES:
            x, h = self.face["eyes"]
            e = self.eye[w] = empty(f"{n}.eye{w}", (x * i, front(x, h), h), self.head)
            ball(f"{n}.glow{w}", (0, 0, 0), (a, .0040, b), self.lamp, e, seg=36, rings=24)
            c = self.arc[w] = empty(f"{n}.arc{w}", (x * i, front(x, h) - .003, h - .004), self.head)
            tube(f"{n}.lid{w}", [(1.22 * a * t, 0, (.68 * (1 - t * t) - .24) * b) for t in np.linspace(-1, 1, 13)], [.0075, .0092, .0096, .0092, .0075], self.lamp, c, seg=8)
            slope = (front(x + .01, h) - front(x - .01, h)) / .02
            e.rotation_euler = c.rotation_euler = (0, 0, math.atan(slope) * i)
            if cheeks:
                p, q = cheeks[0] * wide / 2, z + cheeks[1] * high / 2
                self.disc("cheek" + w, .030, soft_spot(f"{n}.cheek{w}", cheek, .85, glow=.9), lambda u, v: (p * i + 1.2 * u, front(p + 1.2 * u * i, q + .8 * v) - .001, q + .8 * v))
        self.mouth = build_mouth(n, self.head, front, z + mouth * high / 2, mouth_size, self.lamp, self.lamp, lift=.001)

    # ---------- everything that moves ----------
    def pose(self, at=(0, 0), lift=0., facing=0., lean=0., squash=0., bow=0., twist=0., tilt=0., nod=0., turn=0., roll=0., R=None, L=None, elbowR=None, elbowL=None,
             palmR=None, palmL=None, gripR=.35, gripL=.35, firstR=None, firstL=None, eyes=1., glad=0., wide=0., brows=0., mouth=None, ears=(0, 0), tail=0., step=(0., 0.), knee=(0., 0.), gaze=(0., 0.)):
        """Angles in degrees. bow: forward; twist, tilt: the upper body around and to the side; nod, turn, roll: the head down, around and to the side; palm: where the palm looks to;
        grip: 0 an open hand, 1 a fist; eyes: 1 open, 0 shut; glad: the eyes become smiling arcs; wide: surprise; step: how far each leg swings, plus to the back; knee: how far it bends; gaze: eyes to the side and up"""
        d = math.radians
        self.root.location = (at[0], at[1], lift)
        self.root.rotation_euler = (0, d(lean), d(facing))
        k = self.size
        self.root.scale = (k * (1 + .5 * squash), k * (1 + .5 * squash), k * (1 - squash))
        if self.hind:                           # on four legs only the head bows
            nod, bow, tilt, twist = nod + .8 * bow, 0., 0., 0.
        self.waist.rotation_euler = (d(bow), d(tilt), d(twist))
        self.neck.rotation_euler = (d(nod), d(roll), d(turn))
        for w, s in zip("RL", step):
            if w in self.leg:
                self.leg[w].rotation_euler = (d(s), 0, 0)
            if w in self.hind:
                self.hind[w].rotation_euler = (d(-s), 0, 0)
        for w, a in zip("RL", knee):
            if w in self.knee:
                keys, shin, p = self.knee[w]
                shin.rotation_euler = (d(a), 0, 0)
                shin.location = p - Matrix.Rotation(d(a), 3, "X") @ p
                for b in keys:
                    b["bent"].value, b["turned"].value = math.cos(d(a)) - 1, math.sin(d(a))
        for w, to, elbow, palm, grip, first in (("R", R, elbowR, palmR, gripR, firstR), ("L", L, elbowL, palmL, gripL, firstL)):
            if w in self.arm:
                self.reach(w, to or self.rest[w], elbow, palm)
                self.grip(w, grip, first)
        shut = max(soft(glad * 1.5), soft((1 - eyes) * 1.3))
        seen = d(bow + nod)
        for w, g in (("R", -1), ("L", 1)) if self.eye else ():
            size = 1 + .16 * wide
            self.eye[w].scale = (size, 1, size * (1 - 1.05 * shut)) if shut < .5 else (.001,) * 3                     # half shut, then at once the arc: never an empty face
            self.arc[w].scale = (.82 + .18 * soft(shut * 2 - 1),) * 3 if shut >= .5 else (.001,) * 3
            self.look_at(w, gaze)
            level = math.atan(.44 * math.sin(seen))                                                                    # seen from above, arcs on a round face slant and look cross
            self.arc[w].rotation_euler[1] = g * level
            if w in self.brow:
                self.raise_brow(w, brows + .9 * wide, seen, g * level)
            if w in self.ear:
                self.move_ear(w, ears[0] if w == "R" else ears[1])
        if self.tail:
            self.tail.rotation_euler[2] = d(tail)
        m = dict(mouth or {})
        total = sum(m.values())
        if total > 1:
            m = {q: v / total for q, v in m.items()}
        if self.jaw:
            self.jaw.scale = (1, 1, 1 + 1.4 * sum(v * (MOUTH[q][1] + MOUTH[q][2]) for q, v in m.items()))
        for o in self.mouth:
            for b in o.data.shape_keys.key_blocks[1:]:
                b.value = m.get(b.name, 0.)

    def look_at(self, w, gaze):
        if self.face:
            i, (x, z) = (1 if w == "L" else -1), self.face["eyes"]
            u, v = math.radians(gaze[0]) * .16 * self.head_size[0], math.radians(gaze[1]) * .16 * self.head_size[2]
            if w in self.iris:                  # the eye stays, the iris goes
                self.iris[w].location = self.face["on"].front(x * i, z) + Vector((1.6 * u, 0, 1.6 * v))
                return
            self.eye[w].location = self.face["on"].front(x * i + u, z + v, -.002) if "on" in self.face else (x * i + u, self.face["front"](x * i + u, z + v), z + v)

    def raise_brow(self, w, up, seen, level):
        i, (x, z) = (1 if w == "L" else -1), self.face["brows"]
        self.brow[w].location = self.face["on"].front(x * i, z + .018 * self.face["k"] * up, .003)
        self.brow[w].rotation_euler[1] = level
        self.brow[w].scale = (max(.001, 1 - soft((math.degrees(seen) - 16) / 14)),) * 3          # seen from above they would lie on the eyes

    def move_ear(self, w, angle):
        pass

    # ---------- what the camera and the check need to know ----------
    def hand_place(self, w):
        return self.arm[w]["hand"].matrix_world @ Vector((0, 0, .05))

    def head_place(self):
        return self.head.matrix_world.translation

    @property
    def tall(self):
        return (self.build["head_at"] + self.head_size[2] + self.top) * self.size

    @property
    def grown(self):
        """its size compared with the ready-made ones"""
        return self.size * (self.build["head_at"] + self.head_size[2]) / (BUILD["head_at"] + BUILD["head"][2])

    @property
    def room(self):
        """half of the place that it needs beside others"""
        return self.size * (max(self.outline[1]) + .06 if self.outline else .31)

    top = .0                       # what stands above the head: ears, an antenna, a hat


# ---------- animals ----------

KINDS = dict(
    bear=dict(skin="#b07a4b", light="#f3dfc1", inner="#dcae80", nose="#3d2a24", ears="round", snout=(.112, .092, .086), out=.200, down=-.072, tail="ball", brow="#6b4329"),
    rabbit=dict(skin="#f6f1ea", light="#ffffff", inner="#f3a7b1", nose="#e98a97", ears="long", snout=(.098, .074, .074), out=.204, down=-.072, tail="ball", brow="#b9a99c", eye="#3a2026"),
    cat=dict(skin="#f0a354", light="#fff3e2", inner="#f6b8a6", nose="#d8707a", ears="pointed", snout=(.102, .074, .070), out=.206, down=-.074, tail="long", brow="#a5622a", mark="#c9742c"),
    dog=dict(skin="#e8c08d", light="#fdf3e3", inner="#99623c", nose="#2d2422", ears="floppy", snout=(.108, .118, .088), out=.196, down=-.072, tail="short", brow="#7a4f31", mark="#99623c"),
    fox=dict(skin="#e97535", light="#fff6ea", inner="#fff0de", nose="#33241f", ears="pointed", snout=(.092, .118, .070), out=.196, down=-.082, tail="bushy", brow="#8a3f1b", mark="#fff6ea"))


class Animal(Figure):
    """a soft toy in a pullover. kind: bear, rabbit, cat, dog, fox. `look` changes single parts of it, see KINDS: skin, light, inner, nose, eye, mark, brow (colors),
    ears (round, long, pointed, floppy, none), tail (ball, short, long, bushy, none), snout (half width, depth, half height)"""
    def __init__(self, name, kind="bear", clothes="red", trousers=None, size=1., fluffy=1., seed=0, **look):
        super().__init__(name, size, seed)
        if kind not in KINDS:
            raise SystemExit(f'there is no animal "{kind}": use one of {", ".join(KINDS)}')
        wrong = set(look) - {"skin", "light", "inner", "nose", "eye", "mark", "brow", "ears", "tail", "snout"}
        if wrong:
            raise SystemExit(f'{", ".join(sorted(wrong))}: an animal has no such part')
        self.kind, c = kind, {**KINDS[kind], **look}
        if "skin" in look and "brow" not in look:
            c["brow"] = shade(c["skin"], .40)
        self.colors, self.fluffy = c, fluffy
        felt = lambda part, col, **kw: cloth(f"{name}.{part}", col, **{**dict(vary=.04, scale=110, bump=.08, sheen=.55), **kw})
        self.skin, self.light, self.inner = felt("skin", c["skin"]), felt("light", c["light"]), felt("inner", c["inner"])
        self.mark = felt("mark", c["mark"]) if "mark" in c else None
        self.fur = {k: fur(f"{name}.fur.{k}", c[k]) for k in ("skin", "light", "inner", "mark") if k in c}
        around = c["mark"] if kind == "fox" else c["skin"]
        self.fur["cheek"] = fur(name + ".fur.cheek", [.56 * a + .44 * b for a, b in zip(color(around)[:3], color("#ff8f86")[:3])])
        self.dark = plain(name + ".dark", c.get("eye", "#17100e"), rough=.10, shine=.6, coat=1.)
        self.thread = plain(name + ".thread", c["brow"], rough=.85, shine=.1)
        self.shine = plain(name + ".shine", "#ffffff", glow=2.2)
        knitted, ribbed = knit(name + ".knit", clothes), knit(name + ".rib", shade(clothes, .82), rows=9, around=70)
        lathe(name + ".pullover", [(z - WAIST, r) for z, r in TORSO], knitted, self.waist, deep=DEEP)
        for part, z, r, thick in (("hem", .352, .212, .024), ("collar", .836, .104, .030)):
            a = np.linspace(0, TAU, 128, endpoint=False)
            tube(f"{name}.{part}", [(r * math.cos(t), DEEP * r * math.sin(t), z - WAIST) for t in a], thick, ribbed, self.waist, seg=32, closed=True, across=True)
        ball(name + ".hips", (0, 0, .335), (.192, .165, .095), felt("trousers", trousers) if trousers else self.skin, self.root)
        self.make_legs(felt("legs", trousers) if trousers else self.skin, self.skin, knees=False)
        self.make_arms(knit(name + ".sleeve", clothes, rows=26, around=20), self.skin, ribbed, shoulders=False)
        for i, w in SIDES:
            ball(f"{name}.shoulder{w}", (SHOULDER[0] * i * .88, 0, SHOULDER[2] - .004), (.066, .068, .066), knitted, self.waist, weave=(.28, .26))
            for part, n in ((f"palm{w}", 1500), (f"thumb{w}", 300)) + (() if trousers else ((f"shin{w}", 3600),)) + ((f"foot{w}", 3200),):
                self.fluff(bpy.data.objects[f"{name}.{part}"], part, n, length=.011)
        self.make_head()
        self.make_ears()
        self.make_tail()
        self.pose()

    # ---------- head ----------
    def second_color(self, P):
        """where the head has its second color, for points on it"""
        x, y, z = P[:, 0] / self.head_size[0], P[:, 1] / self.head_size[1], P[:, 2] / self.head_size[2]
        if self.kind == "fox":
            return (y < .25) & (z < -.02 - .10 * np.cos(np.abs(x) * 5.2))
        if self.kind == "dog":
            return (y < 0) & (((x - .42) / .30) ** 2 + ((z - .16) / .42) ** 2 < 1)
        if self.kind == "cat":
            return (z > .42) & (y < .35) & (np.min(np.abs(np.abs(x)[:, None] - np.array([0, .19])[None]), 1) < .042) | (np.abs(x) > .80) & (np.abs(np.abs(z + .12) - .11) < .040)
        return np.zeros(len(P), bool)

    def make_head(self):
        n, c, H = self.name, self.colors, self.head_size
        o = ball(n + ".face", (0, 0, 0), H, self.skin, self.head, seg=128, rings=84)
        if self.mark:
            o.data.materials.append(self.mark)
            mid = np.empty(len(o.data.polygons) * 3)
            o.data.polygons.foreach_get("center", mid)
            o.data.polygons.foreach_set("material_index", self.second_color(mid.reshape(-1, 3)).astype(np.int32))
        out, down, S = c["out"], c["down"], c["snout"]
        self.jaw = empty(n + ".jaw", (0, -out, down), self.head)
        ball(n + ".snout", (0, 0, 0), S, self.light, self.jaw, seg=64, rings=40)

        def front(x, z):
            q = 1 - (x / S[0]) ** 2 - (z / S[2]) ** 2
            return -S[1] * math.sqrt(max(q, .10))
        up = S[2] * .52
        ball(n + ".nose", (0, front(0, up) - .004, up), (.030, .016, .020), plain(n + ".nose", c["nose"], rough=.32, shine=.5), self.jaw, seg=32, rings=18,
             bend=lambda V: np.stack([V[:, 0] * (1 + .55 * V[:, 2] / .020), V[:, 1], V[:, 2]], 1))
        tube(n + ".lip", [(0, front(0, z) - .001, z) for z in np.linspace(up - .016, up - .040, 4)], .0030, self.thread, self.jaw, seg=6)
        inside, tongue = plain(n + ".mouth", "#5a1418", rough=.7), plain(n + ".tongue", "#e0736f", rough=.5)
        self.mouth = build_mouth(n, self.jaw, front, -.010, S[0] / .098, inside, self.thread, tongue)
        for i, w in SIDES:
            p = self.on_head(.40 * i, .13, -.002)
            e = empty(f"{n}.eye{w}", p, self.head)
            e.rotation_euler = (-.11, 0, .40 * i)
            ball(f"{n}.bead{w}", (0, 0, 0), (.0335, .016, .0425), self.dark, e, seg=36, rings=24)
            ball(f"{n}.shine{w}", (.010, -.0148, .016), (.0092, .0038, .0102), self.shine, e, seg=14, rings=10)
            ball(f"{n}.gleam{w}", (-.011, -.0145, -.015), (.0046, .0024, .0050), self.shine, e, seg=10, rings=8)
            a = empty(f"{n}.arc{w}", self.on_head(.40 * i, .13, .014), self.head)          # in front of the fur
            a.rotation_euler = e.rotation_euler
            tube(f"{n}.lid{w}", [(.046 * t, -.007 + .010 * t * t, .024 * (1 - t * t) - .009) for t in np.linspace(-1, 1, 11)], [.0035, .0076, .0082, .0076, .0035], self.dark, a, seg=8)
            b = empty(f"{n}.brow{w}", self.on_head(.42 * i, .50, .004), self.head)
            b.rotation_euler = (-.42, 0, .42 * i)
            tube(f"{n}.line{w}", [(.032 * t, .004 * t * t, .009 * (1 - t * t)) for t in np.linspace(-1, 1, 9)], [.0025, .0062, .0066, .0025], self.thread, b, seg=8)
            self.eye[w], self.arc[w], self.brow[w] = e, a, b
            self.spot("cheek" + w, .74 * i, -.20, .058, soft_spot(f"{n}.cheek{w}", "#f0716a", .55), off=.004)
        if self.kind in ("cat", "fox", "rabbit"):
            for i in (-1, 1):
                for j in range(3):
                    s = np.array((.055 * i, front(.055, -.004 - .012 * j) - .001, .004 - .014 * j))
                    tube(f"{n}.whisker{i}{j}", [s, s + (.075 * i, -.012, .010 - .012 * j), s + (.140 * i, .010, .004 - .026 * j)], [.0014, .0011, .0004], self.thread, self.jaw, seg=5, n=10)
        self.fluff(o, "face", 30000, clear=True)

    def fluff(self, o, part, n, kind="skin", clear=False, length=.017, mark=None):
        """short fur on a part; clear: not over the eyes and the snout"""
        n = int(n * self.fluffy)
        if n < 10:
            return
        S, eyes = self.colors, [self.on_head(.40 * i, .13) for i in (-1, 1)]

        def keep(P):
            if not clear:
                return np.ones(len(P), bool)
            near = np.min([np.linalg.norm((P - np.array(e)) / (1.15, 1, 1.15), axis=1) for e in eyes], 0) < .042
            snout = (P[:, 1] < 0) & ((P[:, 0] / (S["snout"][0] + .004)) ** 2 + ((P[:, 2] - S["down"]) / (S["snout"][2] + .004)) ** 2 < 1)
            return ~near & ~snout
        P, N = surface_points(o, n, self.seed + len(part), keep)
        two = self.second_color(P) if clear and self.mark else np.zeros(len(P), bool)
        red = np.zeros(len(P), bool)
        if clear:                               # the cheeks are red hairs, fewer and fewer towards their edge
            far = np.min([np.linalg.norm(P - np.array(self.on_head(.74 * i, -.20)), axis=1) for i in (-1, 1)], 0)
            red = np.random.default_rng(self.seed).random(len(P)) < .62 * np.clip(1.3 - far / .052, 0, 1)
        for col, m in ((kind, ~two & ~red), (mark or "mark", two & ~red), ("cheek", red)):
            if m.any():
                hair = threads(f"{self.name}.{part}.fur.{col}", P[m], N[m], self.fur[col], length=length, r=(.0013, .0004), k=4, parent=o.parent, seed=self.seed, lean=.42, comb=(0, .25, -.55))
                hair.location, hair.rotation_euler = o.location, o.rotation_euler

    def make_ears(self):
        n, kind, H = self.name, self.colors["ears"], self.head_size
        for i, w in SIDES:
            tip = None
            if kind == "round":
                e = empty(f"{n}.ear{w}", (.190 * i, .010, .185), self.head)
                o = ball(f"{n}.shell{w}", (0, 0, .018), (.078, .036, .076), self.skin, e, seg=40, rings=28)
                ball(f"{n}.inner{w}", (0, -.020, .014), (.048, .022, .047), self.inner, e)
                self.top = .0
            elif kind == "long":
                e = empty(f"{n}.ear{w}", (.100 * i, .020, .215), self.head)
                bend = lambda V, i=i: np.stack([V[:, 0] + .22 * i * (V[:, 2] + .17) ** 2, V[:, 1], V[:, 2]], 1)
                o = ball(f"{n}.shell{w}", (0, 0, .165), (.058, .030, .175), self.skin, e, seg=40, rings=36, bend=bend)
                ball(f"{n}.inner{w}", (0, -.017, .160), (.034, .018, .135), self.inner, e, seg=32, rings=28, bend=bend)
                self.top = .30
            elif kind == "pointed":
                big = 1.18 if self.kind == "fox" else 1.
                e = empty(f"{n}.ear{w}", (.165 * i, .010, .170), self.head)
                e.rotation_euler = (0, .30 * i, 0)
                point = lambda V: np.stack([V[:, 0] * (1 - .82 * np.clip((V[:, 2] + .04) / .14, 0, 1) ** 1.1), V[:, 1] * (1 - .6 * np.clip((V[:, 2] + .04) / .14, 0, 1)), V[:, 2]], 1)
                o = ball(f"{n}.shell{w}", (0, 0, .055 * big), (.088 * big, .036, .100 * big), self.skin, e, seg=40, rings=34, bend=point)
                ball(f"{n}.inner{w}", (0, -.016, .046 * big), (.058 * big, .026, .074 * big), self.inner, e, seg=32, rings=26, bend=point)
                self.top = .06 * big
            elif kind == "none":
                continue
            else:
                e = empty(f"{n}.ear{w}", (.165 * i, .0, .190), self.head)

                def drop(V, i=i):               # hangs along the side of the head
                    t, side = np.clip(-V[:, 2] / .145, -1, 1), H[0] * np.sqrt(np.clip(1 - ((V[:, 2] + .070) / H[2]) ** 2, .2, 1))
                    return np.stack([V[:, 0] * (1 + .35 * t) + (side + .020 + .020 * np.clip(t, 0, 1) - .165) * i, V[:, 1] * (1 + .30 * t), V[:, 2]], 1)
                o = ball(f"{n}.shell{w}", (0, -.030, -.120), (.034, .082, .145), self.inner, e, seg=40, rings=36, bend=drop)
                tip = "inner"
            e["turn"] = e.rotation_euler[1]
            self.ear[w] = e
            self.fluff(o, "ear" + w, 5200, kind=tip or "skin")

    def make_tail(self):
        n, kind = self.name, self.colors["tail"]
        if kind == "none":
            return
        t = self.tail = empty(n + ".tail", (0, .150, .33), self.root)
        if kind == "ball":
            o = ball(n + ".tail0", (0, .045, .02), (.058, .055, .055), self.light if self.kind == "rabbit" else self.skin, t)
            self.fluff(o, "tail", 4000, kind="light" if self.kind == "rabbit" else "skin", length=.024)
        else:
            line, r, many, long_ = dict(long=([(0, 0, 0), (.10, .09, .00), (.24, .10, .06), (.33, .08, .20), (.31, .06, .34)], [.034, .034, .032, .030, .020], 7000, .014),
                                        short=([(0, 0, 0), (.05, .07, .05), (.11, .08, .13), (.13, .07, .21)], [.042, .038, .032, .018], 4000, .020),
                                        bushy=([(0, 0, 0), (.11, .10, .02), (.25, .11, .10), (.34, .09, .25), (.32, .07, .40)], [.030, .070, .092, .080, .012], 12000, .034))[kind]
            o = tube(n + ".tail0", line, r, self.skin, t, seg=24, n=40)
            self.fluff(o, "tail", many, length=long_)

    def look_at(self, w, gaze):
        i = 1 if w == "L" else -1
        self.eye[w].location = self.on_head(.40 * i + math.radians(gaze[0]) * .30, .13 + math.radians(gaze[1]) * .30, -.002)

    def raise_brow(self, w, up, seen, level):
        i = 1 if w == "L" else -1
        self.brow[w].location = self.on_head(.42 * i, .455 + .075 * up, .010)
        self.brow[w].rotation_euler[1] = level
        self.brow[w].scale = (max(.001, 1 - soft((math.degrees(seen) - 16) / 14)),) * 3          # seen from above they would lie on the eyes

    def move_ear(self, w, angle):
        i = 1 if w == "L" else -1
        self.ear[w].rotation_euler[1] = self.ear[w]["turn"] + math.radians(angle) * i


# ---------- the robot ----------

class Robot(Figure):
    """a friendly robot with a screen as its face"""
    def __init__(self, name, clothes="blue", shell="white", light="#8df1ff", arms=None, size=1., antenna=True, seed=0):
        super().__init__(name, size, seed, head=(.290, .235, .225))
        n = name
        white = plain(n + ".shell", shell, rough=.32, shine=.5, coat=.5)
        main = plain(n + ".color", clothes, rough=.34, shine=.5, coat=.5)
        rubber = plain(n + ".rubber", "#5b6170", rough=.62)
        pale = plain(n + ".joint", "#c9ced8", rough=.45, shine=.5)
        # head
        rounded_box(n + ".head0", (0, 0, 0), (.58, .46, .45), .175, white, self.head, bulge=.28)
        flat(n + ".frame", squircle(.505, .355), .050, main, self.head, (0, -.203, -.004), soft=.012)
        self.make_screen(.455, .305, -.248, -.004, bulge=0, light=light, eyes=(.4308, .2885), mouth=-.354, cheeks=(.6945, -.3148))
        for i, w in SIDES:
            lathe(f"{n}.ear{w}", [(-.030, .070), (-.026, .080), (.020, .080), (.032, .068)], main, self.head, seg=40, rings=16, at=(.292 * i, 0, 0)).rotation_euler = (0, math.pi / 2 * i, 0)
            lathe(f"{n}.earlight{w}", [(.030, .034), (.037, .034), (.040, .026)], self.lamp, self.head, seg=32, rings=8, at=(.292 * i, 0, 0)).rotation_euler = (0, math.pi / 2 * i, 0)
        if antenna:
            tube(n + ".antenna", [(0, 0, .20), (0, 0, .275)], [.012, .009], pale, self.head, seg=16)
            self.bulb = ball(n + ".bulb", (0, 0, .298), .032, plain(n + ".bulb", "coral", glow=.9), self.head)
            self.top = .10
        # body
        lathe(n + ".neckring", [(.80 - WAIST, .085), (.86 - WAIST, .085)], rubber, self.waist, seg=40, rings=6)
        lathe(n + ".body", [(z - WAIST, r) for z, r in ((.335, .120), (.342, .175), (.40, .216), (.52, .232), (.66, .216), (.76, .172), (.82, .115))], main, self.waist, deep=DEEP)
        depth = lambda x, z: -DEEP * math.sqrt(max(np.interp(z + WAIST, (.34, .40, .52, .66, .76), (.175, .216, .232, .216, .172)) ** 2 - x * x, 1e-4))
        side = np.linspace(-1, 1, 41)
        inside = [(.132 * x * math.sqrt(1 - z ** 4 / 3), .121 * z * math.sqrt(1 - x ** 4 / 3)) for z in side for x in side]      # a square with round corners
        plate = mesh(n + ".plate", [(x, depth(x, z + .165) - .006, z + .165) for x, z in inside], grid_faces(41, 41, False), white, self.waist)
        s = plate.modifiers.new("thick", "SOLIDIFY")
        s.thickness, s.offset = .010, 1
        puffy(n + ".heart", heart_line(.074), .024, plain(n + ".heart", "coral", glow=.6), self.waist, (0, depth(0, .175) - .012, .172))
        lathe(n + ".hips", [(.27, .105), (.285, .140), (.34, .150), (.36, .120)], rubber, self.root, deep=DEEP)
        self.make_legs(rubber, main, white)
        light_ = arms or tuple(.65 * a + .35 * b for a, b in zip(color(clothes)[:3], color("#eef1f8")[:3]))     # white arms are lost in snow
        self.make_arms(plain(n + ".arms", light_, rough=.45, shine=.5), white, main, thick=.80, shoulders=False)
        for i in (-1, 1):
            ball(f"{n}.shoulder{i}", (SHOULDER[0] * i * .97, 0, SHOULDER[2]), (.066, .066, .066), main, self.waist)
        self.pose()


# ---------- things to wear: they fit every build ----------

def scarf(f, c="red", thick=1.):
    """a knitted scarf; its two ends hang in front"""
    a, (w, d, z) = np.linspace(0, TAU, 128, endpoint=False), f.collar
    k = w / .128
    r, m = .044 * k * thick, knit(f.name + ".scarf", c, rows=54, around=16)
    tube(f.name + ".scarf0", [(w * math.cos(t), d * math.sin(t) - .006 * k, z + .010 * k * math.sin(2 * t)) for t in a], r, m, f.waist, seg=40, closed=True)
    ball(f.name + ".knot", (.77 * w, -.95 * d, z - .012 * k), (r, .82 * r, .95 * r), m, f.waist, weave=(1, .12))
    for i, (x, long_) in enumerate(((.092 * k, .205 * k), (.140 * k, .150 * k))):
        P = []
        for t in np.linspace(0, 1, 7):
            y = -.140 * k - .075 * k * math.sin(min(1, t * 1.25) * math.pi / 2)
            if f.outline:                       # along the front of this body
                h, r_, deep = f.outline
                y = min(-d - .4 * r, -deep * math.sqrt(max(float(np.interp(z - .02 * k - long_ * t, h, r_)) ** 2 - x * x, 0)) - .3 * r)
            P.append((x + .012 * k * t * (i * 2 - 1), y - .010 * k * i, z - .02 * k - long_ * t))
        band(f"{f.name}.end{i}", P, [.050 * k, .064 * k, .070 * k], .014 * k, m, f.waist, across=(1, 0, 0), n=30, weave=(.25, long_ / k / .77))


def bow_tie(f, c="navy"):
    m, (w, d, z) = cloth(f.name + ".tie", c), f.collar
    k = w / .128
    y, z = -d - .032 * k, z - .030 * k
    for i in (-1, 1):
        ball(f"{f.name}.wing{i}", (.050 * i * k, y, z), (.052 * k, .020 * k, .036 * k), m, f.waist, bend=lambda V, i=i: np.stack([V[:, 0], V[:, 1], V[:, 2] * (.55 + .75 * np.clip(V[:, 0] * i / (.052 * k) * .5 + .5, 0, 1))], 1))
    ball(f.name + ".tieknot", (0, y - .010 * k, z), (.018 * k, .016 * k, .020 * k), m, f.waist)


def wool_hat(f, c="red", pom="white", low=.62):
    """low: where its brim lies, as a part of the half height of the head"""
    m, light = knit(f.name + ".hat", c, rows=22, around=40), fur(f.name + ".pompom", pom)
    e = empty(f.name + ".hat0", (0, .012, f.head_size[2] * low), f.head)
    w = f.head_size[0] * .83
    k = w / .232
    lathe(f.name + ".cap", [(-.01 * k, w), (.05 * k, w), (.10 * k, w * .86), (.145 * k, w * .55), (.165 * k, w * .16)], m, e, deep=.92)
    a = np.linspace(0, TAU, 128, endpoint=False)
    tube(f.name + ".brim", [(w * 1.02 * math.cos(t), .94 * w * math.sin(t), .005) for t in a], .030 * k, m, e, seg=32, closed=True, across=True)
    o = ball(f.name + ".pom", (0, 0, .195 * k), .042 * k, cloth(f.name + ".pomcore", pom), e)
    P, N = surface_points(o, 5000, 3)
    threads(f.name + ".pomfur", P, N, light, length=.030 * k, curl=.004, r=(.0016, .0006), parent=e, seed=4, lean=.3).location = o.location
    f.top = max(f.top, .16 * k)


def party_hat(f, c="yellow"):
    m, dots = plain(f.name + ".hat", c, rough=.5), plain(f.name + ".dots", "white", rough=.5)
    long_ears = getattr(f, "kind", "") == "rabbit"                    # there the hat sits in front of the ears
    k = f.head_size[0] / .275
    e = empty(f.name + ".hat0", (.0, -.085, f.head_size[2] * .84) if long_ears else (.045 * k, .010, f.head_size[2] * .90), f.head)
    e.rotation_euler = (.30, 0, 0) if long_ears else (0, .16, 0)
    e.scale = (.78 * k if long_ears else k,) * 3
    lathe(f.name + ".cone", [(0, .098), (.004, .098), (.21, .010), (.214, .002)], m, e, rings=24)
    g = np.random.default_rng(5)
    for i in range(14):
        z, a = .018 + .15 * (i / 14), i * 2.4 + g.uniform(-.2, .2)
        r = .098 * (1 - z / .222)
        ball(f"{f.name}.dot{i}", (r * math.cos(a), r * math.sin(a), z), .0105, dots, e, seg=12, rings=8)
    ball(f.name + ".pom", (0, 0, .222), .024, dots, e)
    f.top = max(f.top, .20 * k)


WEAR = dict(scarf=scarf, bow_tie=bow_tie, wool_hat=wool_hat, party_hat=party_hat)
