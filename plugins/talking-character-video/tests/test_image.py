"""A film from an image: the camera, figures of your own, the kit, what image and beside make, and the code in the texts."""
import os
import re
import shutil

import pytest
from conftest import RUNTIME, SKILL, START, inside, last, needs_blender, needs_ffmpeg, picture, run

pytestmark = needs_blender
# ---------- the image and its camera ----------

@pytest.mark.parametrize("numbers", ["horizon=.52, feet=.09, top=.55, tall=1.72, lens=50", "horizon=.80, feet=.10, top=.40, tall=1.4, lens=30", "horizon=.30, feet=.05, top=.60, tall=1.2, lens=85"])
def test_places_of_the_image_become_places_of_the_world_and_back(numbers):
    out = last(f"""
film(place="empty", seconds=4); image_camera({numbers})
n = dict({numbers})
see = lambda p: F.camera.seen(Vector(p))                      # the camera stands there from the first line on: whoever builds asks it what is seen
far = 0
for x in (.1, .5, .9):
    for y in (.02, n["feet"], n["horizon"] - .06):
        u, v, _ = see((*ground(x, y), 0)); far = max(far, abs(u - x), abs(v - y))
    for y in (.1, .5, .95):
        for d in (-1, 0, 5, 60):
            p = at_depth(x, y, d); u, v, _ = see(p); far = max(far, abs(u - x), abs(v - y), abs(p.y - d) / 100)
x, y = ground(.5, n["feet"])
u, v, _ = see((0, 0, n["tall"]))
wide, high = metres(.5, .5, 3)
a, b = see(at_depth(.5, .5, 3)), see(at_depth(.5, .5, 3) + Vector((wide, 0, 0)))
print("far", far < 1e-4, "stands at 0", abs(y) < 1e-4, "is as high as said", abs(v - n["top"]) < .002, "wide", abs(b[0] - a[0] - .5) < 1e-4)""")
    assert out == "far True stands at 0 True is as high as said True wide True"


def test_a_film_has_the_form_of_its_image():
    out = last("""
print([acting.like(*s) for s in ((90, 160), (1728, 2304), (1000, 1000), (1600, 900), (941, 1672), (1500, 1000))])""")
    assert out == "[('upright', 1080, 1920), ('upright', 1080, 1440), ('square', 1080, 1080), ('wide', 1920, 1080), ('upright', 1080, 1920), ('wide', 1620, 1080)]"


def test_the_camera_goes_to_a_part_of_the_image():
    """the part fills the picture; with other proportions than the picture all of it is seen, in the middle"""
    out = last("""
film(place="empty", seconds=8); image_camera(horizon=.52, feet=.09, top=.55, tall=1.72)
camera("image"); camera((.2, .6, .1, .5), at=1, move=1); camera((.3, .5, .2, .8), at=3, move=1); camera("image", at=5, move=1); F.finish()
def right(t, part, want):
    F.pose(t); l, r, b, y = part
    return max(abs(p - q) for p, q in zip([q for x, h in ((l, b), (r, y)) for q in F.camera.seen(at_depth(x, h))[:2]], want)) < .02
print(right(0, (0, 1, 0, 1), (0, 0, 1, 1)), right(2.8, (.2, .6, .1, .5), (0, 0, 1, 1)), right(4.8, (.3, .5, .2, .8), (1 / 3, 0, 2 / 3, 1)), right(7, (0, 1, 0, 1), (0, 0, 1, 1)))""")
    assert out == "True True True True"


@pytest.mark.parametrize("text,word", [
    ('film(image="other.png")', "film.py image"),
    ('film(place="empty", seconds=4)\ncamera((.1, .5, .1, .5))', "image_camera"),
    ('film(image="image.png")\nimage_camera(horizon=.5, feet=.1, top=.5)\ncamera((.5, .1, .1, .5))', "(left, right, bottom, top)"),
    ('film(image="image.png")\nimage_camera(horizon=.5, feet=.1, top=.5)\ncamera("near")', "wide, whole, half, face"),
    ('film(image="image.png")\nground(.5, .1)', "image_camera"),
    ('film(image="image.png")\nimage_camera(horizon=.5, feet=.1, top=.5)\nground(.5, .7)', "above the horizon"),
    ('film(image="image.png")\nimage_camera(horizon=.5, feet=.6, top=.5)', "lower than"),
    ('film(place="empty", seconds=4)\nfrom figures import Dog\nfigure(Dog()).waves(1)', "has no arms"),
    ('film(place="empty", seconds=4)\nfrom figures import Dog\nfigure(Dog(), smiling=1)', "use facing"),
    ('film(place="empty", seconds=4)\nfrom characters import Figure\nFigure("a", arms=2)', "a build has"),
    ('film(place="empty", seconds=4)\nrobot().holds("cake")', "an object of your own"),
    ('film(place="empty", seconds=4)\nletters("Hello", at=1, accent=("you", "red"))', "not in the letters"),
])
def test_mistakes_are_told_in_one_line(two, text, word):
    (two / "scene.py").write_text("from acting import *\n" + text, encoding="utf-8")
    said = run("check", folder=two, code=1)
    assert word in said and "Traceback" not in said


def test_a_file_with_the_name_of_one_of_ours_is_told(two):
    (two / "scene.py").write_text("from acting import *\nfilm(seconds=4)\nrobot()", encoding="utf-8")
    (two / "shapes.py").write_text("", encoding="utf-8")
    assert "belongs to the skill" in run("check", folder=two, code=1)


@needs_ffmpeg
def test_another_image_does_not_replace_the_first(two):
    picture(two / "other.png", 90, 160, ((10, 20, 30), (200, 10, 10)))
    before = (two / "image.png").read_bytes()
    assert "is another picture" in run("image", two / "other.png", folder=two, code=1)
    assert (two / "image.png").read_bytes() == before
    os.rename(two / "image.png", two / "first.png")
    for _ in range(2):                                      # the same picture again is no loss
        run("image", two / "other.png", folder=two)


def test_a_wrong_folder_is_told_and_not_made(tmp_path):
    assert "no such folder" in run("check", folder=tmp_path / "typo", code=1)
    assert not (tmp_path / "typo").exists()


@needs_blender
def test_an_old_blender_is_told():
    out = inside(f"import sys; sys.path.insert(0, {RUNTIME!r}); import run; print(run.too_old((4, 5, 3)), run.too_old((5, 0, 0)), run.too_old((6, 1, 0)))")
    assert "this is Blender 4.5.3" in out and out.strip().endswith("None None")


@needs_ffmpeg
def test_image_and_beside_make_their_pictures(two):
    os.rename(two / "image.png", two / "given.png")
    assert "1080x1920" in run("image", two / "given.png", folder=two)
    said = run("image", "--at", ".5,1", ".5,0", folder=two)
    assert "#f0c8a0" in said.lower() and re.search("#7[789]8[123]b[345]", said.lower())
    run("image", "--part", .2, .6, .3, .7, folder=two)
    (two / "scene.py").write_text("""from acting import *
from shapes import *
w = film(image="image.png", seconds=4)
image_camera(horizon=.5, feet=.1, top=.5)
w.backdrop([(0, "#b4a5aa"), (1, "#f0c8a0")], low=0, high=70)
w.wide_ground("#7882b4")
letters("Hello", at=0)
""", encoding="utf-8")
    said = run("beside", folder=two)
    assert "beside.jpg" in said and "without its letters" in said
    run("beside", "--part", .2, .6, .3, .7, "--grid", folder=two)
    for f in ("image-grid.jpg", "image-part.jpg", "beside.jpg", "beside-before.jpg"):
        assert (two / "out" / f).stat().st_size > 2000, f


# ---------- the texts and the example ----------

@pytest.mark.parametrize("name,start,before,extra", [
    ("SKILL.md", 'film(image="image.png"', "", ""),
    ("references/from-image.md", "image_camera(horizon", "", ""),
    ("references/from-image.md", "def wind", 'from acting import *\nfilm(image="image.png", seconds=4)\nimage_camera(horizon=.52, feet=.09, top=.55)\n', ""),
    ("references/kit.md", "def roof", 'from acting import *\nfrom shapes import *\nfilm(place="empty", seconds=4)\n', ""),
    ("references/kit.md", "np.zeros", 'from acting import *\nfrom shapes import *\nfilm(place="empty", seconds=4)\n', ""),
    ("references/characters.md", "class Clerk", "", 'from acting import *\nfilm(place="empty", seconds=4)\nfigure(Clerk()).waves(1)\n'),
    ("references/characters.md", "figure(Clerk()", "", ""),
    ("references/characters.md", 'name="panda"', "from acting import *\nfilm()\n", ""),
    ("references/acting.md", "def shrugs", 'from acting import *\nfilm(seconds=5)\nbear = animal("bear")\n', ""),
])
def test_code_in_the_texts_runs(two, name, start, before, extra):
    blocks = lambda n: re.findall(r"```python\n(.*?)```", open(os.path.join(SKILL, n), encoding="utf-8").read(), re.S)
    code = [c for c in blocks(name) if start in c]
    assert len(code) == 1
    code = code[0]
    if "Clerk()" in code:                       # it comes from the block before
        before += [c for c in blocks(name) if "class Clerk" in c][0]
    if name == "references/characters.md" and "class Clerk" in code + before and not extra:
        code = code.replace("film(image=", "film(seconds=4, image=")
    code = code.replace('a.word("Friday")', 'a.word("금요일")').replace('b.word("thank")', 'b.word("건강")')
    (two / "scene.py").write_text(before + code + extra, encoding="utf-8")
    said = run("check", folder=two)
    assert "fine" in said and "FAIL" not in said


def test_the_example_with_two_people_is_fine(two):
    shutil.copy(os.path.join(SKILL, "examples", "people", "scene.py"), two / "scene.py")
    said = run("check", folder=two)
    assert "fine" in said and "FAIL" not in said and "WARN" not in said and "3 characters" in said


def test_the_kit_is_described_as_it_is():
    """every call in the tables of kit.md has the arguments that the function really has"""
    text = open(os.path.join(SKILL, "references", "kit.md"), encoding="utf-8").read()
    calls = [c for l in text.splitlines() if l.startswith("|") for c in re.findall(r"`((?:w\.)?[a-z_]+\([^`]*\))`", l) if "(...)" not in c]
    assert len(calls) > 30
    out = last(f"""
import ast, inspect, shapes, stage, places, words
for c in {calls!r}:
    call = ast.parse(c.replace("...", "0").replace("[0, ", "[")).body[0].value
    name = call.func.attr if isinstance(call.func, ast.Attribute) else call.func.id
    fn = getattr(places.Place, name) if isinstance(call.func, ast.Attribute) else getattr(shapes, name, None) or getattr(stage, name, None) or getattr(words, name, None) or getattr(acting, name)
    known = inspect.signature(fn).parameters
    for k in call.keywords:
        assert k.arg in known, (c, k.arg)
        d = known[k.arg].default
        try: v = ast.literal_eval(k.value)
        except ValueError: continue
        assert d is inspect.Parameter.empty or d is None or v == d or isinstance(v, tuple) and len(v) == 3 or isinstance(v, list) or name in ("rows",), (c, k.arg, v, d)
    need = [p for p in known.values() if p.default is p.empty and p.name != "self" and p.kind != p.VAR_POSITIONAL]
    assert len(call.args) >= len(need) - len(call.keywords), c
print("all", len({calls!r}))""")
    assert out.startswith("all")


# ---------- figures of your own ----------

def test_places_for_hands_do_not_move_for_the_ready_made_build():
    out = last("""
film(seconds=4); a = animal("bear"); far = 0
for p in ((.4, -.2, .57), (-.02, -.3, .16), (.17, 0, .32), (-.3, -.1, 0)):
    far = max(far, max(abs(x - y) for x, y in zip(a.f.fit(p), p)))
print(far < 1e-6)""")
    assert out == "True"


@pytest.mark.parametrize("who", ["Person('a', 1.75)", "Person('a', 1.05, head=dict(cheeks=1.25))", "Dog('a')"])
def test_every_gesture_works_with_another_build(who):
    out = last(f"""
from figures import Dog, Person
film(place="empty", seconds=4)
a, b = figure({who}, at=(-.6, 0), facing=12), robot(at=(.6, 0))
for v in ("bows", "hops", "looks", "nods", "shakes", "smiles", "is_surprised", "dances"): getattr(a, v)(.4)
if a.f.arm:
    a.holds("gift", .5, 3); a.gives(1); a.points(2, to=b)
    for v in ("waves", "cheers", "claps", "points", "sends_hearts"): getattr(a, v)(.6)
a.walks(0, 1, (-2, 1)); b.looks(1, to=a); camera("face", at=1, who=a)
F.finish(); ok = True
for i in range(41):
    F.pose(i / 10)
    P = [a.f.head_place()] + [a.f.hand_place(w) for w in a.f.arm]
    ok = ok and all(math.isfinite(x) for p in P for x in p) and all(p.z > -.02 for p in P)
print(ok)""")
    assert out == "True"


def test_everybody_speaks_with_the_own_voice(two):
    out = inside(START + f"""
F.folder = {str(two)!r}
from figures import Person
film(place="empty")
m, j = figure(Person("mina"), at=(-.4, 0)), figure(Person("joon"), at=(.4, 0))
a = voice("mina.json", at=1); b = voice("joon.json", at=a.stop + .5)
m.says(a); j.says(b); F.finish()
def open_(who):
    return sum(k.value for o in who.f.mouth for k in o.data.shape_keys.key_blocks[1:] if k.name != "smile")
A = [(m.speaking(t), j.speaking(t)) for t in (a.start + .3, (a.stop + b.start) / 2, b.start + .3)]
W = []
for v in (a, b):
    best = [0, 0]
    for i in range(12):
        F.pose(v.start + .1 + i * .15); best = [max(x, open_(q)) for x, q in zip(best, (m, j))]
    W.append(best)
print(A, W[0][0] > .3 > W[0][1], W[1][1] > .3 > W[1][0])""").strip().splitlines()[-1]
    assert out == "[(True, False), (False, False), (False, True)] True True"


def test_who_does_not_speak_turns_to_the_one_who_does_unless_told_otherwise(two):
    out = inside(START + f"""
F.folder = {str(two)!r}
from figures import Person
film(place="empty")
m, j, k = figure(Person("mina"), at=(-.8, 0)), figure(Person("joon"), at=(0, 0)), figure(Person("suji"), at=(.8, 0))
v = voice("mina.json", at=1); m.says(v); k.listens = False; F.finish()
F.pose((v.start + v.stop) / 2)
way = lambda who: math.degrees(who.f.head.matrix_world.to_euler().z)
print(way(j) < -15, abs(way(k)) < 8)""").strip().splitlines()[-1]
    assert out == "True True"


def test_hands_that_hold_each_other_stay_together_and_let_go_for_a_wave():
    out = last("""
from figures import Person
film(place="empty", seconds=9)
a, b = figure(Person("a", 1.7), at=(-.35, 0), hands=dict(L=(0, -.15, .70))), figure(Person("b", 1.1, head=dict(cheeks=1.2)), at=(.35, 0), hands=dict(R=(0, -.15, .70)))
hand_in_hand(a, b)
bag = empty("bag", (-.65, -.12, .70)); ball("bag.body", (0, 0, -.1), .06, "blue", bag); a.holds(bag, hand="R")
b.hops(1); a.bows(2.5); a.waves(5, 1.7, hand="L")
F.finish()
def apart(t):
    F.pose(t); return (a.f.hand_place("L") - b.f.hand_place("R")).length, (bag.matrix_world.translation - a.f.hand_place("R")).length
rest, bag0 = apart(0)
D = [apart(i / 10) for i in range(48)]
print("together", max(d for d, _ in D) < rest + .02, "waves", apart(5.8)[0] > .4, "again", abs(apart(8)[0] - rest) < .02, "bag", max(abs(d - bag0) for _, d in D) < .02)""")
    assert out == "together True waves True again True bag True"


# ---------- the kit ----------

def test_clay_is_closed_and_as_big_as_told():
    out = last("""
import bmesh
film(place="empty", seconds=4)
T = []
for name, parts, size in (("a", [egg((0, 0, 0), .1)], (.2, .2, .2)), ("b", [limb((0, 0, 0), (0, 0, .3), .05, .05)], (.1, .1, .4)), ("c", [slab((0, 0, 0), (.3, .1, .2), .01)], (.3, .1, .2)),
                          ("d", [egg((0, 0, 0), .1), cut(egg((0, -.1, 0), .05))], (.2, .19, .2)), ("e", [egg((0, 0, 0), .1), *lumps(egg((0, 0, 0), .1), .04)], (.25, .25, .25))):
    o = clay(name, parts, "red"); b = bmesh.new(); b.from_mesh(o.data)
    T.append((all(e.is_manifold for e in b.edges), max(abs(x - y) for x, y in zip(o.dimensions, size)) < .03))
print(T)""")
    assert out == str([(True, True)] * 5)


def test_letters_find_a_font_that_has_them():
    out = last("""
import words
film(place="empty", seconds=4)
print(words.font_for("새해 2027") == words.FONT, words.signs(words.FONT) >= set(map(ord, "복가Az09")), ord("福") in words.signs(words.FONT))""")
    assert out == "True True False"


def test_everything_of_the_kit_gets_into_the_fingerprint(two):
    """a picture is drawn again when a form, a material, a printed picture, a modifier or a lamp is another one"""
    out = inside(START + f"""
import run
F.folder = {str(two)!r}
def film_with(**k):
    k = {{**dict(c="#a03020", ring=.3, thick=.02, power=200, haze=.5, size=.3, seed=0), **k}}
    w = film(place="empty", seconds=4)
    g = np.zeros((20, 20, 3)); g[5:9] = k["ring"]
    sheet("cloth", lambda u, v: (u, 0, v), printed("cloth", g), n=(4, 4))
    sheet("floor", lambda u, v: (4 * u - 2, 4 * v, 0), paved("stones", ["#999999", k["c"]], size=k["size"]), n=(2, 2))
    b = ball("ball", (0, 1, .5), .3, "blue"); layer(b, "#ffffff", thick=k["thick"], seed=k["seed"])
    halo("glow", (1, 2, 1), .4, "#ffe0a0"); lamp((-2, -4, 3), (0, 0, 1), 1.5, k["power"], "#ffffff"); w.haze("#f0b0a0", most=k["haze"])
    pinned(ball("pin", (0, 0, 0), .05, "gold"), .1, .9); camera("face", at=2)
    F.finish(); F.pose(0)
    return run.mark(run.marks())
same = film_with()
print(same == film_with(), [same != film_with(**{{k: v}}) for k, v in dict(c="#a03021", ring=.4, thick=.03, power=201, haze=.6, size=.31).items()])""").strip().splitlines()[-1]
    assert out == "True [True, True, True, True, True, True]"


def test_a_pinned_thing_stays_at_its_place_of_the_picture():
    out = last("""
film(place="empty", seconds=6)
robot(); p = pinned(ball("pin", (0, 0, 0), .05, "gold"), .1, .9, .5)
camera("whole"); camera("face", at=2); F.finish(); far = 0
for t in (0, 1, 2.6, 4, 5.9):
    F.pose(t); u, v, d = F.camera.seen(p.matrix_world.translation)
    far = max(far, abs(u - .1), abs(v - .9), abs(p.scale.x / F.camera.height(d) - .5))
print(far < .002)""")
    assert out == "True"
