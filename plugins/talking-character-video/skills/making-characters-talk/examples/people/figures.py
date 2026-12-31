"""Two colleagues and a dog, built with the kit: figures of your own to copy and to change. Nothing here knows about time."""
from characters import *
from shapes import *


class Person(Figure):
    """somebody in a pullover with a card around the neck. tall: metres up to the crown; hair, head, face: what is different from the others"""
    def __init__(self, name, tall=1.66, tone="#f6cfb4", hair_color="#3a2620", top="#3f7f8c", legs="#4b5066", shoes="#6b4a3a", hair={}, head={}, face={}, bun=False):
        k = tall / 1.66
        super().__init__(name, hip=.80 * k, waist=.92 * k, shoulder=(.128 * k, 1.225 * k), neck=1.345 * k, head_at=1.485 * k, head=(.120, .130, .150), arm=(.250 * k, .235 * k), stance=.082 * k)
        s = skin(name + ".skin", tone)
        o = self.make_head(s, **head)
        self.make_hair(plain(name + ".hair", hair_color, rough=.5, shine=.35), *([egg(self.at(0, 1.02, -.30), self.at(.46, .40, .36))] if bun else []), **hair)
        self.make_face(o, **{**dict(white="#fbf6f1", eye="#4a2c20", eyes=(.41, -.05), eye_size=(.047, .029), brow=shade(hair_color, .8), brows=.24, brow_size=(1.05, .85), cheeks=(.60, -.38),
                                    cheek="#ef8f82", mouth=-.55, mouth_size=.52, lips="#b4544a"), **face})
        wool, rib = knit(name + ".wool", top, rows=30, around=46), knit(name + ".rib", shade(top, .8), rows=9, around=60)
        body = self.make_body([(z * k, r * k) for z, r in ((.755, .160), (.80, .166), (.94, .154), (1.10, .160), (1.20, .163), (1.27, .138), (1.315, .092), (1.35, .062))], wool, deep=.70)
        w = self.build["waist"]
        for part, z, r, thick in (("hem", .768, .160, .016), ("collar", 1.345, .058, .017)):
            tube(f"{name}.{part}", [(r * k * math.cos(t), .74 * r * k * math.sin(t) + (.012 if part == "collar" else 0), z * k - w) for t in np.linspace(0, TAU, 72, endpoint=False)], thick * k, rib, self.waist, seg=20, closed=True, across=True)
        self.make_arms(knit(name + ".sleeve", top, rows=26, around=20), s, rib, thick=.80, fingers=4, big=.82)
        cloth_ = cloth(name + ".trousers", legs)
        ball(name + ".seat", (0, 0, .775 * k), (.128 * k, .092 * k, .070 * k), cloth_, self.root)
        self.make_legs(cloth_, plain(name + ".shoes", shoes, rough=.45), "#f4efe6", thick=.74, big=.92)
        front = Surface(body)                                   # the ribbon and the card lie on the pullover
        P = [(.050 * i * k, -.02, 1.335 * k - w) for i in (-1, 1)], (0, -.12, 1.02 * k - w)
        for i, p in enumerate(P[0]):
            front.strip(f"{name}.ribbon{i}", [p, (p[0] * 1.15, -.10, 1.24 * k - w), P[1]], .016, "#e9b949", self.waist, .003, .004, n=40)
        rounded_box(name + ".card", front.front(0, 1.00 * k - w, .008) - Vector((0, 0, .050)), (.078, .006, .104), .003, "#ffffff", self.waist)
        self.pose()


class Dog(Figure):
    """stands on four legs: its body hangs on the root, only the head moves, and self.hind are the legs behind"""
    def __init__(self, name="dog", coat="#e3b27c", light="#fbf0df", dark="#a9713f"):
        super().__init__(name, hip=.25, waist=.32, neck=.47, head_at=.585, head=(.112, .105, .098))
        self.neck.location = (0, -.235, .47 - .32)              # where the head turns: over the front legs
        fell = lambda n, c: cloth(f"{name}.{n}", c, vary=.06, scale=160, bump=.18, sheen=.5)
        coat, light, dark = fell("coat", coat), fell("light", light), fell("dark", dark)
        clay(name + ".body", [egg((0, .16, .335), (.105, .185, .105)), egg((0, -.12, .345), (.112, .135, .125)), limb((0, -.18, .39), (0, -.235, .52), .078, .064)], coat, self.root, soft=.07)
        clay(name + ".chest", [egg((0, -.205, .345), (.070, .062, .090))], light, self.root)
        for i, w in SIDES:
            for legs, y in ((self.leg, -.16), (self.hind, .24)):
                e = legs[w] = empty(f"{name}.hip{w}{y}", (.066 * i, y, .27), self.root)
                clay(f"{name}.leg{w}{y}", [limb((0, 0, 0), (0, 0, -.215), .046, .031), egg((0, -.020, -.240), (.038, .052, .030))], coat, e, soft=.03)
        at = self.at
        skull = clay(name + ".skull", [egg(at(0, .05, .10), at(.96, .92, .90)), egg(at(0, -.10, -.35), at(.86, .84, .60))], coat, self.head, soft=.05)
        snout = clay(name + ".snout", [egg(at(0, -.86, -.36), at(.46, .66, .42)), egg(at(0, -1.0, -.62), at(.34, .44, .26))], light, self.head, soft=.03)
        self.make_face(skull, snout, eyes=(.42, .16), eye_size=(.034, .042), brows=.56, brow="#8a5c36", cheeks=None, nose=-.16, nose_color="#2d2422", nose_size=(.040, .028), mouth=-.62, mouth_size=.62, lips="#5a3b2c")
        for i, w in SIDES:
            e = self.ear[w] = empty(f"{name}.ear{w}", at(.80 * i, .10, .62), self.head)
            clay(f"{name}.flap{w}", [egg((.030 * i, 0, -.060), (.022, .050, .082), (0, -.30 * i, 0))], dark, e)
        self.tail = empty(name + ".tail", (0, .315, .40), self.root)
        clay(name + ".brush", [rope([(0, 0, 0), (0, .07, .05), (0, .09, .14)], [.030, .034, .014])], coat, self.tail)
        self.pose()
