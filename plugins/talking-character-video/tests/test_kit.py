"""What a film from a drawing needed: ways through time, wind, things that hang, sparks, letters that hop, thousands of small forms, light for some things only, the sky of an image, knees, held hands, collars, hair."""
import os

import pytest
from conftest import SKILL, START, inside, last, needs_blender, needs_ffmpeg, run

pytestmark = needs_blender
SEEN = """
def points(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh()
    V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V); e.to_mesh_clear()
    return V.reshape(-1, 3)
def in_world(o):
    M = np.array(o.matrix_world); return points(o) @ M[:3, :3].T + M[:3, 3]
"""


# ---------- through time ----------

def test_along_goes_softly_from_one_value_to_the_next():
    out = last("""
w, p = along((2, 10), (1, 0), (4, 10), (5, -2)), along((0, (0, 0, 0)), (2, (1, 2, 3)))
print([round(float(w(t)), 3) for t in (0, 1, 1.5, 2, 3, 9)], [round(float(x), 3) for x in p(1)], [float(x) for x in p(5)])""")
    assert out == "[0.0, 0.0, 5.0, 10.0, 10.0, -2.0] [0.5, 1.0, 1.5] [1.0, 2.0, 3.0]"


def test_plays_adds_angles_and_sets_the_face():
    out = last("""
def film_with(**ways):
    film(place="empty", seconds=6); a = robot(); a.nods(1)
    if ways: a.plays(**ways)
    return lambda t: a.state(t)[0]
A, B = film_with(), film_with(turn=[(1, 0), (2, -20)], smile=[(0, .2), (3, .8)], L=[(0, (0, 0, 0)), (2, (0, 0, .1))])
print([round(B(t)["turn"] - A(t)["turn"], 3) for t in (.5, 1.5, 4)], round(B(4)["smile"], 3), round(B(4)["L"][2] - A(4)["L"][2], 3), B(1.4)["nod"] == A(1.4)["nod"], end=" ")
try: robot().plays(nose=[(0, 1)])
except SystemExit as e: print("told" if "nose" in str(e) and "turn" in str(e) else e)""")
    assert out == "[0.0, -10.0, -20.0] 0.8 0.1 True told"


def test_wind_moves_the_far_end_and_not_where_it_is_fastened():
    out = last(SEEN + """
film(place="empty", seconds=6)
flag = sheet("flag", lambda u, v: (u, 0, .5 * v), "red", n=(20, 6))
V = points(flag); flutters(flag, [(0, 0, 0), (0, 0, .5)], far=.1, side=(0, 1, 0)); F.finish(); D = []
for i in range(40):
    F.pose(i * .1); bpy.context.view_layer.update(); D.append(points(flag) - V)
D = np.abs(np.array(D)).max(2)
print("begins as built", D[0].max() < 1e-5, "fastened", D[:, V[:, 0] < .03].max() < .006, "far end", .05 < D[:, V[:, 0] > .97].max() < .13)""")
    assert out == "begins as built True fastened True far end True"


def test_what_hangs_stays_plumb_in_a_bow_and_in_front_of_the_body():
    out = last("""
from figures import Person
film(place="empty", seconds=6)
a = figure(Person("a", 1.7), at=(0, 0), facing=10)
def tassel(name, x):
    return tube(name, [(x, -.16, .10), (x, -.16, -.10)], .008, "red", a.f.waist)
free, fast = tassel("free", .05), tassel("fast", -.05)
hangs(free, (.05, -.16, .10)); a.bows(1, 1.7, deep=30); F.finish()
def leans(o):
    M = o.matrix_world.to_3x3(); d = (M @ Vector((0, 0, 1))).normalized(); return math.degrees(math.acos(min(1, d.z)))
F.pose(0); bpy.context.view_layer.update(); rest = leans(free); F.pose(1.85); bpy.context.view_layer.update()
print("rest", rest < 3, "hangs", leans(free) < 8, "fastened", leans(fast) > 22)""")
    assert out == "rest True hangs True fastened True"


def test_sparks_are_there_for_their_time():
    out = last("""
film(place="empty", seconds=8); a = robot(); sparks(2, (0, -.5, 1.), seconds=1.); sparks(5, a, up=0, wide=.4); F.finish()
S = [o for o in bpy.data.objects if ".star" in o.name or o.name.startswith("sparks")]
def big(t):
    F.pose(t); bpy.context.view_layer.update(); return [o for o in S if o.scale.x > .004]
print(len(big(1.9)), len(big(2.8)) > 10, len(big(4.9)), len(big(5.3)) > 10, len(big(7)))""")
    assert out == "0 True 0 True 0"


# ---------- letters ----------

def test_letters_come_at_their_own_seconds_and_hop_when_they_are_said(two):
    out = inside(START + f"""
F.folder = {str(two)!r}
film(place="empty", seconds=8); robot(); v = voice("mina.json", at=1)
said = " ".join(v.data["text"].split()[:1])
a = letters("가나 다", at=[1, 2, 3], where="bottom"); b = letters(said, at=0, hops="said"); c = letters("새해", at=0, hops=[4, 5], where="middle"); F.finish()
def size(l, t):
    F.pose(t); return [0. if e.children[0].hide_render else round(e.scale.x, 1) for e, _, _ in l.items]
def high(l, i, t):
    F.pose(t); return l.items[i][0].location.y - l.items[i][1].y
print(size(a, .5), size(a, 1.8), size(a, 3.8), size(b, 0) == [1.] * len(b.items), abs(b.hops[0] - v.start) < .3,
      [high(c, 0, 4.1) > .08, abs(high(c, 0, 5.1)) < .02, high(c, 1, 5.1) > .08])
for k in (dict(at=[1, 2]), dict(at=0, hops=[1]), dict(at=0, hops="said")):
    try: letters("이것은", **k)
    except SystemExit as e: print("told")""").strip().splitlines()
    assert out[-4] == "[0.0, 0.0, 0.0] [1.0, 0.0, 0.0] [1.0, 1.0, 1.0] True True [True, True, True]"
    assert out[-3:] == ["told"] * 3


def test_letters_are_sharp_in_every_view_and_in_front_of_everybody():
    """in a face view they once were as soft as the background"""
    out = last("""
R = []
for view in ("whole", "half", "face"):
    for where in ("top", "bottom"):
        film(size="upright", seconds=4); a = robot(); b = animal("dog", at=(.5, -.6)); a.waves(1); letters("새해 복", at=0, where=where); camera(view, who=a); F.finish(); F.pose(1.6)
        c, s = F.camera.o.data, F.camera.o.data.dof.focus_distance; f, A = c.lens / 1000, c.lens / 1000 / c.dof.aperture_fstop
        soft = lambda d: A * f / (s - f) * abs(d - s) / d / .036 * 1920                      # pixels of a point
        d = F.camera.seen(F.words[0].root.matrix_world.translation)[2]
        u, v, h = F.camera.seen(a.f.hand_place("R")); l, r, lo, up = F.words[0].zone
        R.append((soft(d) < 1.5, soft(30) > 1.5, d < h or not (l < u < r and lo < v < up)))
print(R)""")
    assert out == str([(True, True, True)] * 6)


def test_fur_stands_on_the_skin_whatever_an_animal_does():
    """the feet of all animals once were bald, their fur stood under the ground"""
    out = last("""
from mathutils.bvhtree import BVHTree
R = []
for k in ("bear", "rabbit", "cat", "dog", "fox"):
    film(size="upright", seconds=3); a = animal(k); a.hops(at=1); a.waves(at=.2); camera("whole"); F.finish()
    for t in (0., .6, 1.2):
        F.pose(t); bpy.context.view_layer.update(); G = bpy.context.evaluated_depsgraph_get()
        for h in [o for o in bpy.data.objects if o.type == "CURVES" and ".fur." in o.name]:
            skin = [(BVHTree.FromObject(o, G), o.matrix_world.inverted() @ h.matrix_world) for o in h.parent.children if o.type == "MESH"]
            n = h.data.curves[0].points_length; P = h.data.attributes["position"].data
            R.append((round(max(min(T.find_nearest(M @ P[i * n].vector)[3] for T, M in skin) for i in range(0, len(h.data.curves), 40)), 3), h.name, t))
print(len(R), [r for r in R if r[0] > .004][:4])""")
    n, bald = out.split(" ", 1)
    assert int(n) > 150 and bald == "[]"


def test_a_body_does_not_tremble_while_it_speaks():
    """it once became longer with every syllable: the head went up and down by five pixels, six times a second. In single pictures nobody sees that"""
    out = last(f"""
F.folder = {os.path.join(SKILL, "examples", "voices")!r}
film(place="empty", size="upright", seconds=9); a = robot(); v = voice("bright-ko.json", at=1); a.says(v, hands=False); F.finish(); Z = []
for i in range(int(30 * v.start), int(30 * v.stop)):
    F.pose(i / 30); bpy.context.view_layer.update(); Z.append(a.f.head.matrix_world.translation.z * 1000)
print(len(Z), round(np.abs(np.diff(Z, 2)).max(), 2), round(np.ptp(Z), 1))""")
    n, harsh, way = map(float, out.split())
    assert n > 60 and harsh < 1.5 and way > 1.5                      # millimetres: it moves, but softly


# ---------- forms ----------

def test_a_heap_is_one_thing_with_a_color_for_every_form_and_every_change_draws_again():
    out = last("""
import run
from heap import Heap, colored
def wall(c="#884422", glow=0.):
    film(place="empty", seconds=4); h = Heap()
    for i in range(200): h.box((i % 20 * .1, 0, i // 20 * .1), (.09, .05, .09), c if i == 7 else h.vary("#999999"))
    h.ball((0, 0, 2), .2, "red"); h.tube([(0, 0, 0), (0, 0, 2)], .02, "blue"); h.beam((0, 0, 1), (1, 0, 1), .1, .1, "green")
    h.sweep([(0, 0, 3), (1, 0, 3)], [(-.1, 0), (.1, 0), (0, .1)], "gold"); h.grid([[(0, 0, 0), (1, 0, 0)], [(0, 1, 0), (1, 1, 0)]], "white")
    o = h.make("wall", colored("wall", glow=glow)); F.finish(); F.pose(0)
    return run.mark(run.marks()), len(o.data.polygons)
a = wall()
print(a[1] > 1200, a == wall(), a[0] != wall("#884423")[0], a[0] != wall(glow=.1)[0])""")
    assert out == "True True True True"


def test_cloth_between_two_edges_looks_to_the_viewer():
    out = last(SEEN + """
film(place="empty", seconds=4)
a, b = ruled("a", [(-1, 0, 1), (1, 0, 1)], [(-1, 0, 0), (1, 0, 0)], "red", bulge=.05), ruled("b", [(-1, 0, 0), (1, 0, 0)], [(-1, 0, 1), (1, 0, 1)], "red", bulge=.05)
bpy.context.view_layer.update()
print([(round(float(points(o)[:, 1].min()), 2), round(float(points(o)[:, 2].max()), 2)) for o in (a, b)])""")
    assert out == "[(-0.05, 1.0), (-0.05, 1.0)]"


def test_a_lamp_for_some_things_only():
    out = last("""
film(place="empty", seconds=4)
for n in ("wall.a", "wall.b", "roof"): ball(n, (0, 0, 0), .1, "red")
one, other = lamp((0, -4, 3), (0, 0, 1), 1, 100, "#ffffff", only="wall"), lamp((0, -4, 3), (0, 0, 1), 1, 100, "#ffffff", but=("wall",), shadow=False)
names = lambda l: sorted(o.name for o in l.light_linking.receiver_collection.objects)
print(names(one), [c.light_linking.link_state for c in other.light_linking.receiver_collection.collection_objects], other.data.use_shadow)
try: lamp((0, -4, 3), (0, 0, 1), 1, 100, "#ffffff", only="house")
except ValueError as e: print(names(one) == ["wall.a", "wall.b"] and [c.light_linking.link_state for c in other.light_linking.receiver_collection.collection_objects] == ["EXCLUDE"] * 2 and not other.data.use_shadow and "house" in str(e))""")
    assert out == "True"


# ---------- the sky of an image ----------

def test_the_sky_is_found_behind_what_stands_in_front_of_it():
    out = last("""
import places
h, w = 400, 300
y, x = np.mgrid[0:h, 0:w]
sky_ = np.stack([.9 - .3 * y / h, .6 + .1 * x / w, .5 + .3 * y / h], 2)
a = sky_.copy(); a[60:110, 40:90] = (.05, .06, .1); a[150:153, :] = .1; a[200:, 220:] = (.3, .1, .05)             # a kite, a string, a house
c = places.sky_of(a, .2, without=[(.7, 1, .2, .55)]); k = h // c.shape[0]
far = np.abs(c - sky_[k // 2::k, k // 2::k][: c.shape[0], : c.shape[1]]).max(2)[: int(.75 * c.shape[0])]
seen = np.ones(far.shape, bool); seen[int(.45 * c.shape[0]):, int(.7 * c.shape[1]):] = False                   # behind the house nobody knows it
try: places.sky_of(a, 1.)
except SystemExit as e: print("no sky" in str(e), far[seen].max() < .03, far.max() < .15)""")
    assert out == "True True True"


@needs_ffmpeg
def test_the_sky_comes_out_in_the_colors_of_the_image(two):
    (two / "scene.py").write_text('from acting import *\nfrom stage import sky\nfilm(image="image.png", seconds=4)\nimage_camera(horizon=.05, feet=.02, top=.6)\nimage_sky(low=0)\nsky("#203050", .2)\n')
    said = run("beside", "--fast", folder=two)
    assert float(said.split("colors: ")[1].split()[0]) < 1.5, said


# ---------- figures ----------

FIGURES = SEEN + """
from characters import *
class One(Figure):
    def __init__(self, name, k=1., **hair):
        n = name
        super().__init__(n, hip=.80 * k, waist=.92 * k, shoulder=(.13 * k, 1.22 * k), neck=1.34 * k, head_at=1.48 * k, head=(.12 * k, .13 * k, .15 * k), arm=(.25 * k, .235 * k), stance=.08 * k)
        self.tone = skin(n + ".skin", "#f3c8a6"); self.skull = self.make_head(self.tone, corners=.7, nose_at=-.3, ears_at=-.2); self.make_hair("#3a2620", **hair)
        self.make_face(self.skull, white="#fbf6f1", eye="#4a2c20", teeth=.4, full=.7, gloss=.15, lash=1.5)
        self.body = self.make_body([(z * k, r * k) for z, r in ((.76, .16), (.94, .155), (1.12, .165), (1.22, .16), (1.29, .11), (1.34, .06))], "blue", deep=.7)
        self.make_arms("blue", self.tone, None, thick=.8 * k, fingers=4, big=.8 * k); self.make_legs("grey", "brown", thick=.75 * k, big=.9 * k); self.pose()
"""


def test_knees_bend_in_a_hop_and_the_shoe_stays_on_the_leg():
    out = last(FIGURES + """
film(place="empty", seconds=4); a = figure(One("a")); a.hops(1); F.finish()
o, shin = bpy.data.objects["a.shinR"], a.f.knee["R"][1]
def at(t):
    F.pose(t); bpy.context.view_layer.update(); return in_world(o), shin.matrix_world.copy(), math.degrees(shin.rotation_euler.x)
(V, M, rest), (W, N, bent) = at(0), at(1.36)
low = V[:, 2] < V[:, 2].min() + .02                     # where the trouser leg ends
p, q = V[low].mean(0), W[low].mean(0)
print("rest", abs(rest) < 1, "bent", 30 < bent < 60, "cloth goes with the shin", np.linalg.norm(np.array(N @ M.inverted() @ Vector(p)) - q) < 1e-3, "shoe", len(shin.children) > 0, "back", q[1] > p[1] + .08)""")
    assert out == "rest True bent True cloth goes with the shin True shoe True back True"


@pytest.mark.parametrize("place", ["(.05, -.08, .80)", "(.05, -.1, .45)"])
def test_two_hands_meet_palm_to_palm_wherever_the_arms_come_from(place):
    out = last(FIGURES + f"""
film(place="empty", seconds=4)
a, b = figure(One("a"), at=(-.28, 0), hands=dict(L={place})), figure(One("b", .62), at=(.30, 0), hands=dict(R={place}))
hand_in_hand(a, b); b.hops(1); F.finish(); D = []
for i in range(31):
    F.pose(i / 10); bpy.context.view_layer.update()
    P = [q.f.arm[w]["hand"].matrix_world @ Vector((0, 0, .05 * q.f.arm[w]["big"])) for q, w in ((a, "L"), (b, "R"))]
    D.append((P[0] - P[1]).length)
print("palm to palm", max(D) < .06, "in front", P[0].y < P[1].y)""")
    assert out == "palm to palm True in front True"


def test_hair_has_the_edge_that_the_image_shows():
    out = last(FIGURES + """
from mathutils.bvhtree import BVHTree
film(place="empty", seconds=4)
line = [(-1.05, -.3), (-.86, 0), (-.7, .3), (-.3, .62), (.1, .46), (.3, .31), (.6, .21), (.9, .04), (1.1, -.26)]
f = One("a", line=line, parting=-.28, volume=.10)
bpy.context.view_layer.update()
hair = [o for o in bpy.data.objects if o.name.startswith("a.hair")][0]
tree = BVHTree.FromObject(hair, bpy.context.evaluated_depsgraph_get())
hit = lambda x, z: tree.ray_cast(Vector((x * .12, -1, z * .15)), Vector((0, 1, 0)), .92)[0] is not None
S = smooth_line([(x, 0, z) for x, z in line], 100)
print([[hit(x, float(np.interp(x, [p[0] for p in S], [p[2] for p in S])) + d) for x in (-.4, -.1, .2, .5)] for d in (.16, -.16)])""")
    assert out == "[[True, True, True, True], [False, False, False, False]]"


def test_a_collar_lies_on_the_body_and_its_second_side_on_the_first():
    out = last(FIGURES + """
film(place="empty", seconds=4); f = One("a")
f.make_collar(f.body, [[(-.05, 1.33), (-.03, 1.29), (.01, 1.22)], [(.05, 1.33), (.03, 1.29), (-.05, 1.17)]], [(.02, "white"), (.03, "navy")], inside=f.tone)
bpy.context.view_layer.update(); S = Surface(f.body)
C = {o.name: in_world(o) - np.array((0, 0, .92)) for o in bpy.data.objects if ".collar" in o.name}
chest = {n: V[(V[:, 2] < .33) & (V[:, 1] < -.05)] for n, V in C.items()}
far = {n: max((S.near(tuple(p), 0) - Vector(p)).length for p in V[::7]) for n, V in chest.items()}
# where both sides cross, seen from the front, the second one is nearer to the viewer
near = lambda n: min(V[:, 1][(np.abs(V[:, 0] + .012) < .012) & (np.abs(V[:, 2] - .285) < .012)].min(initial=9) for m, V in chest.items() if m.startswith(n))
print(len(C) == 4, max(far.values()) < .03, near("a.collar1") < near("a.collar0") - .003)""")
    assert out == "True True True"
