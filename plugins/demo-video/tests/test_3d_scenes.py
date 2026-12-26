"""building-3d-scenes: scenes are built, checked and rendered in a real Blender. Skipped where scene3d.py finds none
(BLENDER=/path/to/blender names one, see `python3 scene3d.py --blender`)."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[1] / "skills"
SKILL, FILMS = SKILLS / "building-3d-scenes", SKILLS / "making-explainer-videos"
SCRIPT = SKILL / "scripts" / "scene3d.py"
pytestmark = pytest.mark.skipif(subprocess.run([sys.executable, str(SCRIPT), "--blender"], capture_output=True).returncode != 0, reason="no Blender")


def scene3d(folder, *args, code=0, script=SCRIPT):
    r = subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True, cwd=folder)
    assert r.returncode == code, r.stdout + r.stderr
    return r.stdout


def film(folder, code, seconds=3, spoken=None):
    """a film with one 3D scene; without words it is `seconds` long"""
    (folder / "scenes").mkdir(parents=True, exist_ok=True)
    (folder / "scenes" / "s01.py").write_text("from stage import *\n" + code, "utf-8")
    (folder / "film.json").write_text(json.dumps({"scenes": [{"id": "s01", **({} if spoken else {"seconds": seconds})}]}), "utf-8")
    (folder / "lines.json").write_text(json.dumps([{"id": "s01-1", "scene": "s01", "text": spoken, "spoken": spoken}] if spoken else []), "utf-8")
    subprocess.run([sys.executable, str(FILMS / "scripts" / "timing.py"), "--film", str(folder)], check=True, capture_output=True)
    return folder


def single(folder, code, name="one.py"):
    (folder / name).write_text("from stage import *\n" + code, "utf-8")
    return name


def test_the_example_scene_from_check_to_pictures(tmp_path):
    folder = tmp_path / "film"
    shutil.copytree(SKILL / "examples" / "one-folder", folder)
    subprocess.run([sys.executable, str(FILMS / "scripts" / "timing.py"), "--film", str(folder)], check=True, capture_output=True)
    assert "PASS  s01" in scene3d(folder, "--check")
    assert "to render: s01" in scene3d(folder, "--preview")
    info = json.loads((folder / "under" / "s01" / "frames.json").read_text("utf-8"))
    pictures = sorted((folder / "under" / "s01").glob("[0-9]*.jpg"))
    assert info["preview"] and info["step"] == 3 and len(pictures) == info["count"] == len(info["at"]) == len(info["seen"])
    assert all(len(row) == 2 * len(info["points"]) for row in info["at"])
    assert "nothing, the pictures of every 3D scene are up to date" in scene3d(folder, "--preview")

    (folder / "under" / "s01" / "frames.json").unlink()      # as if it had been cut off; these three lie in a movement, so they all differ
    for p in pictures[40:43]:
        p.unlink()
    often = shutil.copytree(SKILL / "scripts", tmp_path / "scripts") / "scene3d.py"      # a long rendering says every 15 seconds how far it is; this one after every picture
    text = often.read_text("utf-8")
    assert text.count("TELL = 15 ") == 1
    often.write_text(text.replace("TELL = 15 ", "TELL = 0 "), "utf-8")
    out = scene3d(folder, "s01", "--preview", script=often)
    assert "3 rendered now" in out and re.search(rf"s01: \d+ of {info['count']}, about \d+ s left", out), out
    assert len(list((folder / "under" / "s01").glob("[0-9]*.jpg"))) == info["count"]

    sys.path.insert(0, str(FILMS / "scripts"))
    import draw
    timeline = json.loads((folder / "timeline.json").read_text("utf-8"))
    assert draw.below(str(folder), "s01", timeline)[0] == "WARN", "a preview is good enough for trying the words"
    (folder / "scenes" / "s01.py").write_text((folder / "scenes" / "s01.py").read_text("utf-8") + "\n", "utf-8")
    assert "are older than scenes/s01.py" in draw.below(str(folder), "s01", timeline)[1]
    assert not list(SKILL.rglob("__pycache__")), "nothing is written into the folder of the skill"


def test_a_single_picture_and_the_places_for_its_labels(tmp_path):
    shutil.copy(SKILL / "examples" / "gate.py", tmp_path)
    assert "PASS  gate" in scene3d(tmp_path, "gate.py", "--check")
    scene3d(tmp_path, "gate.py", "--still", "gate.jpg", "--quick", "--size", "800x500")
    found = json.loads((tmp_path / "gate.json").read_text("utf-8"))
    assert found["size"] == [800, 500] and (tmp_path / "gate.jpg").stat().st_size > 5000
    for name in ("visitor", "gate", "company", "guard", "permit"):
        p = found["points"][name]
        assert p["seen"] == "yes" and 0 < p["x"] < 800 and 0 < p["y"] < 500, (name, p)
    assert found["points"]["visitor"]["x"] < found["points"]["gate"]["x"] < found["points"]["company"]["x"]


@pytest.mark.skipif(sys.platform == "win32", reason="the stand-in is a shell script")
def test_without_the_graphics_chip_drafts_are_made_on_the_processor(tmp_path, monkeypatch):
    """In a sandbox the system stops the fast engine without a word. A stand-in for Blender does the same here."""
    real, kind = re.match(r"(.*) \((.*)\)", subprocess.run([sys.executable, str(SCRIPT), "--blender"], capture_output=True, text=True).stdout).groups()
    stand_in = tmp_path / ("python-that-stops" if "Python" in kind else "blender-that-stops")
    stand_in.write_text(f'#!/bin/sh\ncase "$*" in *"--engine cycles"*) exec "{real}" "$@";; *) kill -SEGV $$;; esac\n', "utf-8")
    stand_in.chmod(0o755)
    monkeypatch.setenv("BLENDER", str(stand_in))
    out = scene3d(tmp_path, single(tmp_path, 'box("b", (0, 0))'), "--still", "b.jpg", "--quick", "--size", "320x200")
    assert "going on with the processor" in out and (tmp_path / "b.jpg").exists()
    folder = film(tmp_path / "film", 'box("b", (0, 0))', seconds=1)
    out = scene3d(folder, "s01", code=1)
    assert "Run this command outside of it, or add --engine cycles" in out and not (folder / "under").exists()


@pytest.mark.parametrize("page", ["#f7f7f5", "#10223a"])
def test_the_ground_has_the_color_of_the_page(tmp_path, page):
    from PIL import Image
    (tmp_path / "film.json").write_text(json.dumps({"colors": {"bg": page}}), "utf-8")
    scene3d(tmp_path, single(tmp_path, 'box("b", (0, 0), color="accent")\ncamera(0, view("b", room=3))'), "--still", "b.png", "--quick", "--size", "320x200")
    picture = Image.open(tmp_path / "b.png").convert("RGB")
    goal = [int(page[i:i + 2], 16) for i in (1, 3, 5)]
    for spot in ((3, 3), (316, 3), (3, 196)):
        assert all(abs(a - b) <= 1 for a, b in zip(picture.getpixel(spot), goal)), (spot, picture.getpixel(spot))


def test_the_film_and_a_single_picture_show_the_same_colors(tmp_path):
    """the fast engine of the film has to light a front as the exact one does, also after recolor()"""
    single(tmp_path, 'box("a", (-1, 0)); box("b", (1, 0), color="yellow"); recolor("b", 0, "red")\ncamera(0, view("all", side=0, height=20))')
    Image = pytest.importorskip("PIL.Image")
    seen = {}
    for engine in ("eevee", "cycles"):
        scene3d(tmp_path, "one.py", "--still", f"{engine}.png", "--at", "2", "--size", "300x200", "--quick", "--engine", engine)
        places = json.loads((tmp_path / f"{engine}.json").read_text())["points"]
        picture = Image.open(tmp_path / f"{engine}.png").convert("RGB")
        seen[engine] = [picture.getpixel((int(places[n]["x"]), int(places[n]["y"]))) for n in ("a.middle", "b.middle")]
    (white, red), (white2, red2) = seen["eevee"], seen["cycles"]
    assert min(white) > 225 and red[0] > 170 and max(red[1:]) < 90, seen
    assert all(abs(p - q) <= 9 for p, q in zip(white + red, white2 + red2)), seen


def test_every_thing_can_be_built_and_stands_well(tmp_path):
    code = """
plate("yard", (-14, -8), (14, 8))
road("street", [(-60, -5), (0, -5), (60, -7)])
made = [person, robot, building, car, gate, table, chair, shelf, laptop, phone, calendar, paper, stack, folder, database, drop, tree, flag, box, cylinder, ball, ring, cutout]
for i, make in enumerate(made):
    make(make.__name__, (-12 + i % 7 * 4, -2 + i // 7 * 3.4))
person("sitting", (-12, 7), sits=True)
paper("lying", (-9, 7), lying=True)
for i, kind in enumerate(("no entry", "ok", "pause")):
    sign(kind, (-6 + i * 2, 7.2), kind)
letters("name", "이름 Name", (2, 7), size=.6)
phone("messenger", (13.4, 7), chat=True)
paper("page", on="table", scale=.4)
pipe("pipe", [(4, 7), (6, 7), (6, 5.6)])
arrow("arrow", [(8, 7), (10, 7)])
with thing("printer", (11, 6.6), color="accent"):
    box("body", (0, 0), (1.2, .9, .7), "accent", round=.08)
    paper("sheet", on="printer", scale=.5, lying=True)
"""
    out = scene3d(tmp_path, single(tmp_path, code), "--check")
    assert "PASS" in out and "FAIL" not in out


def test_code_in_the_texts_runs(tmp_path):
    blocks = lambda f: re.findall(r"```python\n(.*?)```", (SKILL / f).read_text("utf-8"), re.S)
    scene = blocks("SKILL.md")[0].replace("s02-1", "s01-1").replace("from stage import *\n", "")
    folder = film(tmp_path / "film", scene, spoken="방문자가 정문에 오면 직원이 허가하고, 방문자는 안으로 들어옵니다.")
    assert "PASS" in scene3d(folder, "s01", "--check")
    for code in blocks("references/objects.md"):
        assert "PASS" in scene3d(tmp_path, single(tmp_path, code), "--check")


def test_things_are_where_the_motions_send_them(tmp_path):
    """the scene file looks at its own pictures: an assertion that fails stops the check with its line"""
    code = """
import math, stage
person("kim", (0, 0)); person("lee", (3, 0)); person("sue", (-8, 0)); car("van", (-6, 5)); gate("gate", (0, 6)); box("cube", (9, 0), color="accent", air=True)
pipe("pipe", [(-4, -4), (4, -4)]); ball("drop", (-4, -4, .3), .2)
move("kim", 1, (1, 2), .5); turn("lee", 1, "right"); hop("lee", 3, h=.5, seconds=1); shake("kim", 3, seconds=1); leave("sue", 2, "sink")
resize("cube", 1, 2); recolor("cube", 1, "yellow"); swing("gate", 1); draw("pipe", 0, 1); travel("drop", 1, "pipe", 2)
move("van", 1, (-3, 3), 2)
tween(5, 1, lambda p: pose("cube", lift=2 * p)); each(lambda t: pose("lee", scale=1 + .1 * t))
stage.bake()
at = lambda t, n: stage.Picture(t).poses[n]
near = lambda a, b: abs(a - b) < .01
assert near(at(0, "kim").place.x, 0) and near(at(2, "kim").place.x, 1) and near(at(2, "kim").place.y, 2)
assert near(at(0, "lee").turn, 0) and near(at(2, "lee").turn, 90) and near(at(4, "lee").scale, 1.4)
assert near(at(3.5, "lee").aside.z, .5) and near(at(4.1, "lee").aside.z, 0)
assert abs(at(3.1, "kim").turn) > 3 and near(at(4.1, "kim").turn, 0) and near(at(4.1, "kim").aside.x, 0)
assert at(2, "sue").shown and not at(3, "sue").shown
assert near(at(.5, "cube").scale, 1) and near(at(2, "cube").scale, 2) and near(at(5.5, "cube").aside.z, 1)
assert at(.5, "cube").color is None and near(at(2, "cube").color[0], stage.shade("yellow")[0])
assert near(at(.5, "gate").swing, 0) and near(at(2, "gate").swing, 1) and near(at(.5, "pipe").drawn, .5) and near(at(2, "pipe").drawn, 1)
assert near(at(1, "drop").place.x, -4) and near(at(2, "drop").place.x, 0) and near(at(3, "drop").place.x, 4)
assert near(at(3, "van").place.y, 3) and 40 < at(3, "van").turn % 360 < 140, "a car ends with its front in its direction"
"""
    out = scene3d(tmp_path, single(tmp_path, code), "--check")
    assert "Error" not in out, out
    assert "AssertionError" in scene3d(tmp_path, single(tmp_path, code.replace("near(at(2, \"kim\").place.x, 1)", "near(at(2, \"kim\").place.x, 9)")), "--check", code=1)


def test_things_come_again_change_back_and_go_along(tmp_path):
    code = """
import bpy, stage
person("kim", (0, 0)); enter("kim", 1); leave("kim", 3); enter("kim", 5)
person("lee", (3, 0)); leave("lee", 2); enter("lee", 5); resize("lee", .5, 2); resize("lee", 6, 1)
table("desk", (0, 5)); box("cup", (-3, 5), (.2, .2, .2), "red"); move("desk", 1, (4, 5)); turn("desk", 1, "right"); resize("desk", 1, 1.5); move("cup", 3, (.5, 5), on="desk", arc=1)
with thing("printer", (8, 0), color="accent"):
    box("body", (0, 0), (1.2, .9, .7), "accent"); paper("page", (0, .3, .7), color="accent", scale=.5); box("sign", (0, -.5, .2), (.3, .1, .1), "yellow")
enter("page", 2, "rise"); recolor("printer", 4, "mid"); recolor("page", 6, "red")
camera(0, view("printer")); camera(8, view("page"), 1)
stage.bake()
at = lambda t: stage.Picture(t)
near = lambda a, b: all(abs(x - y) < .01 for x, y in zip(a, b))
there = lambda n: [at(t).there(n) for t in (.5, 2, 2.6, 4, 7)]
assert there("kim") == [False, True, True, False, True], "it comes, leaves and comes again"
assert there("lee") == [True, True, False, False, True], "one that was there from the beginning"
assert near([at(t).poses["lee"].scale for t in (0, 1.5, 7)], (1, 2, 1)), "a size counts from the one it was built with"
assert near(at(6).poses["cup"].place, (4, 5.75, 1.2)), "the desk had gone to another place, turned and grown"
def shown(t):
    at(t).show()
    return [stage.THINGS["page"].meshes[0].hide_render, stage.THINGS["printer"].meshes[0].hide_render]
assert shown(1) == [True, False] and shown(4) == [False, False], "what is inside a thing comes at its own time"
def colors(t):
    at(t).show()
    return [stage._color(stage._paints[n, c, "matte"]).default_value[:3] for n, c in (("printer", "accent"), ("page", "accent"), ("printer", "yellow"))]
assert all(near(a, stage.shade(c)) for a, c in zip(colors(1), ("accent", "accent", "yellow"))), "as built"
assert all(near(a, stage.shade(c)) for a, c in zip(colors(5), ("mid", "mid", "yellow"))), "the color of a thing is that of what is inside it"
assert all(near(a, stage.shade(c)) for a, c in zip(colors(7), ("mid", "red", "yellow"))), "until that gets its own"
assert abs(at(10).camera[0][0] - 8) < .5 and at(10).camera[0][2] > at(1).camera[0][2] + .1, "the camera goes to the page in the printer"
"""
    out = scene3d(tmp_path, single(tmp_path, code), "--check")
    assert "Error" not in out, out


def test_a_label_holds_on_to_the_thing_and_not_to_the_air_beside_it(tmp_path):
    code = """
import stage
with thing("calendar", (0, 0), color="accent"):
    box("board", (0, 0), (3, .2, 2), "white")
    for x in (-1, 1):
        box(f"ring {x}", (x, 0, 2), (.1, .1, .2), "ink")
with thing("fork", (5, 0), color="accent"):
    for x in (-1, 1):
        box(f"horn {x}", (x, 0), (.2, .2, 2), "ink")
laptop("pc", (9, 0)); person("kim", (12, 0))
stage.bake()
top = {n: stage.THINGS[n].top for n in ("calendar", "fork", "pc", "kim")}
assert abs(top["calendar"].z - 2) < .01 and abs(top["calendar"].x) < .1, top["calendar"]
assert abs(top["fork"].z - 2) < .01 and .85 < abs(top["fork"].x) < 1.15, top["fork"]
assert top["pc"].z > .9 * stage.THINGS["pc"].box[1][2] and top["pc"].y > 0, top["pc"]
assert abs(top["kim"].z - stage.THINGS["kim"].box[1][2]) < .03
"""
    assert "PASS" in scene3d(tmp_path, single(tmp_path, code), "--check")


def test_pictures_and_letters_of_ones_own(tmp_path):
    from PIL import Image
    Image.new("RGB", (450, 975), "#c0392b").save(tmp_path / "app.png")
    fonts = [Path(p) for p in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf") if Path(p).exists()]
    if fonts:
        (tmp_path / "film.json").write_text(json.dumps({"fonts": {"700": str(fonts[0])}}), "utf-8")
    code = 'phone("phone", (0, 0), picture="app.png"); letters("name", "Name", (2, 0))\ncamera(0, view("phone", side=0, height=12))'
    scene3d(tmp_path, single(tmp_path, code), "--still", "p.png", "--quick", "--size", "300x300")
    r, g, b = Image.open(tmp_path / "p.png").convert("RGB").getpixel((150, 150))
    assert r > 120 and g < 110 and b < 110, (r, g, b)


def test_names_in_any_language_and_names_of_our_own(tmp_path):
    """a Korean name in a material stopped the rendering on the graphics chip of a Mac; a part called "label" or "cutter" was taken for one of the tool"""
    from PIL import Image
    (tmp_path / "그림").mkdir()
    Image.new("RGB", (64, 40), "#c0392b").save(tmp_path / "그림" / "앱 화면.png")
    code = """
import bpy, stage
person("방문자", (0, 0)); laptop("화면", (2, 0), picture="그림/앱 화면.png"); car("차", (6, 0))
with thing("parcel", (-3, 0), color="yellow"):
    box("label", (0, 0), (1, .8, .7), "yellow"); box("cutter", (0, 0, .7), (.4, .4, .4), "red")
box("sheet", (-5, 0)); hop("방문자", 1)
stage.bake()
assert all(m.name.isascii() for m in bpy.data.materials), [m.name for m in bpy.data.materials]
assert stage.THINGS["parcel"].box[1][2] > 1, "every part is still there"
assert not [o for o in bpy.data.objects if "cutter" in o], "what cut out the arches of the wheels is gone"
"""
    scene3d(tmp_path, single(tmp_path, code), "--still", "k.png", "--quick", "--size", "320x200")
    scene3d(tmp_path, "one.py", "--sheet", "2")
    assert Image.open(tmp_path / "look" / "one_3d_sheet.jpg").size == (2 * 646, 366)
    scene3d(tmp_path, single(tmp_path, 'box("label", (0, 0))'), "--sheet", "12")
    assert Image.open(tmp_path / "look" / "one_3d_sheet.jpg").size == (646, 366), "nothing moves, so one picture is enough"


def test_files_of_the_author_are_not_overwritten(tmp_path):
    folder = film(tmp_path, 'person("kim", (0, 0)); hop("kim", .5)', seconds=1)
    settings = (folder / "film.json").read_bytes()
    assert "that is a file of your own" in scene3d(folder, "s01", "--still", "film.png", "--quick", code=1)
    assert (folder / "film.json").read_bytes() == settings and not (folder / "film.png").exists()
    assert "ends with .png or .jpg" in scene3d(folder, "s01", "--still", "a.webp", code=1)
    for _ in range(2):      # its own list of places is written anew
        scene3d(folder, "s01", "--still", "a.png", "--quick", "--size", "160x100")
    own = folder / "under" / "s01" / "00001.jpg"
    own.parent.mkdir(parents=True)
    own.write_bytes(b"a photo")
    assert "holds pictures that this script did not make" in scene3d(folder, "s01", "--preview", code=1)
    assert own.read_bytes() == b"a photo" and len(list(own.parent.iterdir())) == 1
    own.rename(own.with_name("20250101.jpg"))      # not one of ours: it stays where it is
    scene3d(folder, "s01", "--preview")
    (folder / "scenes" / "s01.py").write_text('from stage import *\nperson("lee", (0, 0))\n', "utf-8")
    scene3d(folder, "s01", "--preview")
    assert own.with_name("20250101.jpg").read_bytes() == b"a photo"


def test_the_settings_of_a_film_count_and_are_named_when_they_are_wrong(tmp_path):
    from PIL import Image
    folder = film(tmp_path / "film", 'person("kim", (0, 0)); enter("kim", 7)', seconds=3)
    assert '"kim" is never there in these 3.0 s' in scene3d(folder, "--check", code=1)      # and so the picture is empty
    assert "is a scene of a film: name it without the folder and without .py, s01" in scene3d(folder, "scenes/s01.py", "--check", code=1)
    single(folder, 'box("b", (0, 0), color="accent")\ncamera(0, view("b", room=3))')
    for color, seen in (("#fff", 255), ("white", None)):
        (folder / "film.json").write_text(json.dumps({"colors": {"bg": color}}), "utf-8")
        out = scene3d(tmp_path, "film/one.py", "--still", "b.png", "--quick", "--size", "160x100", code=0 if seen else 1)      # called from another folder
        if seen:
            assert min(Image.open(tmp_path / "b.png").convert("RGB").getpixel((2, 2))) >= 253
        else:
            assert "film.json: the color \"bg\" is 'white'; write it as a code" in out, out


TWO = 'person("kim", (0, 0)); person("lee", (2, 0))\n'
GATE = 'gate("gate", (0, 0), facing="right"); car("visitor", (-5, 0), facing="right")\n'


@pytest.mark.parametrize("code, what", [
    ('ball("balloon", (0, 0, 2))', 'FAIL  one  "balloon" floats 2.00 m above what is under it, and hangs on nothing. The third number of a place is the height of the foot, not of the middle: give "balloon" 0.00 there instead of 2.00. Or put it'),
    ('box("board", (0, 0, .3), (1.4, .1, 1.6)); box("card", (0, -.07, 1), (.4, .04, .3))', 'FAIL  one  "board" (with "card" on it) floats 0.30 m above what is under it'),
    ('box("board", (0, 0, 1.35), (1.8, .12, 1.6)); box("card", (-.5, -.09, 1.38), (.4, .1, .4))', 'give "board" 0.00 there instead of 1.35, and lower what is on it as much'),      # the card stands in the board, the board hangs on the card: neither is held
    ('box("frame", (0, 0, 1.8), (2, .1, 1.6)); box("face", (0, -.08, 1.8), (1.8, .06, 1.5), air=True)', 'floats 1.80 m above what is under it'),      # what flies does not carry what is larger
    ('box("board", (0, 0, 1.8), (2, .1, 1.6), air=True)', 'WARN  one  "board" stays 1.80 m up in the air, because air=True allows it'),
    ('box("low", (0, 0, -.4))', 'FAIL  one  "low" is sunk 0.40 m into the ground'),
    ('person("kim", (0, 0)); person("lee", (.3, 0))', '"kim" and "lee" go through each other'),
    ('person("kim", (0, .4)); building("house", (0, 0))', '"kim" and "house" go through each other'),
    (TWO + 'move("kim", 1, (0, 4), .02)', '"kim" jumps 4.0 m from one picture to the next'),
    ('person("kim", (0, 3)); building("house", (0, 0))\ncamera(0, view(["kim", "house"], side=0, height=12))', '"kim" is hidden behind "house"'),
    ('robot("bot", (0, 1)); sign("ok", (.1, 0), "ok"); enter("bot", 1, "right")\ncamera(0, view("all", side=0, height=20))', 'more than half of "bot" is hidden behind "ok"'),      # it comes to be seen, and one sees a sign
    ('person("kim", (0, 0)); person("lee", (2.3, 0))\ncamera(0, view("kim", side=0, width=4))', '"lee" is cut off by the right edge'),
    ('person("kim", (0, 0)); leave("kim", 1)', "nothing is on the picture"),
    ('box("server", (0, 0), (1, 1, 1.6)); box("bot", (3, 0))', 'WARN  one  nobody recognises a plain box: "server", "bot".'),
    ('box("list", (0, 0), (1.3, .08, 1.7)); arrow("way", [(-.3, -.6), (.2, .8)])', 'WARN  one  "way" runs through "list"'),
    ('person("kim", (0, 0)); arrow("way", [(-1, 0), (.5, 0)])', '"way" runs through "kim"'),
    ('calendar("plan", (0, 0)); arrow("way", [(-.4, .8), (.4, .8)])\ncamera(0, view("all", side=0, height=12))', 'WARN  one  "way" is hidden behind "plan"'),
    ('calendar("plan", (0, 0)); arrow("way", [(-2.2, 1), (.3, 1)])\ncamera(0, view("all", side=0, height=12))', 'WARN  one  "way" is hidden behind "plan"'),      # half of it, with the head
    (GATE + 'move("visitor", 2, (4, 0), 2)', 'FAIL  one  3.0 to 3.2 s  "gate" and "visitor" go through each other'),      # through the shut gate, in a third of a second
    (TWO + 'move("kim", 1, (0, -14), 2)\ncamera(0, view("all"))', 'WARN  one  3.2 to 9.5 s  "kim" went out of the picture: view("all") shows the places where things were built'),
    ('arrow("way", [(0, 0), (.6, 0)])', 'WARN  one  "way" is 0.6 m long, and its head takes 0.6 m of that: nobody sees an arrow. Let it run from thing to thing, 1.8 m or longer'),
])
def test_faults_are_found(tmp_path, code, what):
    r = subprocess.run([sys.executable, str(SCRIPT), single(tmp_path, code), "--check"], capture_output=True, text=True, cwd=tmp_path)
    assert what in r.stdout, r.stdout
    assert r.returncode == (1 if "FAIL" in r.stdout else 0)


def test_what_is_meant_is_no_fault(tmp_path):
    code = TWO + """
ball("balloon", (0, 2, 2), air=True)
car("van", (6, 0)); person("driver", (6, 0), scale=.6); allow("van", "driver")
plate("yard", (8, -2), (12, 2)); move("kim", 1, (10, 0)); move("lee", 3, on="van", arc=2)
box("parcel", (0, -4)); box("wall", (3, -4), (3, .1, 2)); table("desk", (-4, -4)); shelf("shelf", (-8, -4))
board("list", (-12, -4), rows=("red", "accent"), picked=1); box("note", (-12, -4.16, .9), (.2, .03, .2)); box("lid", (-4, -4, .8), (.5, .5, .1)); box("cup", (-4, -4, .9), (.2, .2, .2))
calendar("plan", (12, 4)); box("slip", field("plan", 3, 2), (.28, .04, .24), "yellow"); box("poster", (3, -4.09, 1), (.8, .04, .6)); box("sticker", (3, -4.13, 1.2), (.2, .03, .2))
arrow("in", [(.8, -4), (1.6, -4)]); arrow("under", [(-5.4, -4), (-2.6, -4)]); arrow("out", [(-8, -4), (-6.4, -4)]); arrow("meant", [(3, -5), (3, -3)]); allow("meant", "wall")
"""
    out = scene3d(tmp_path, single(tmp_path, code), "--check")
    assert "PASS" in out and not [said for said in ("plain box", "runs through", "nobody sees an arrow") if said in out], out
    assert "up in the air" not in out, out
    opens = GATE + 'swing("gate", 1); move("visitor", 2, (0, 0), 1)\n'      # it stops below the bar, and goes on
    out = scene3d(tmp_path, single(tmp_path, opens + 'move("visitor", 6, (5, 0), 1.5)\ncamera(0, view(["gate", "visitor"]))'), "--check")
    assert "PASS" in out and "FAIL" not in out and "went out" not in out, out
    assert '"gate" and "visitor" go through each other' in scene3d(tmp_path, single(tmp_path, opens + 'swing("gate", 5, 0)'), "--check", code=1), "the bar comes down on it"


def test_a_still_picture_comes_with_its_faults(tmp_path):
    """a model once drew the picture, did not check it, and handed over a board that hung in the air"""
    out = scene3d(tmp_path, single(tmp_path, 'person("kim", (0, 0)); box("board", (2, 0, 1), (1.8, .1, 1.6))'), "--still", "b.png", "--quick", "--size", "320x200")
    assert (tmp_path / "b.png").exists() and '"board" floats 1.00 m' in out and "draw it again" in out, out
    out = scene3d(tmp_path, single(tmp_path, 'person("kim", (0, 0)); board("list", (2, 0))'), "--still", "b.png", "--quick", "--size", "320x200")
    assert "FAIL" not in out and "draw it again" not in out and "NEXT  open b.png" in out, out


def test_scenery_may_be_half_hidden_and_a_table_is_seen_on_a_white_floor(tmp_path):
    from PIL import Image
    code = 'robot("bot", (0, 1)); sign("ok", (.1, 0), "ok")\ncamera(0, view("all", side=0, height=20))'
    assert "hidden" not in scene3d(tmp_path, single(tmp_path, code), "--check")
    code = 'person("kim", (1, 0)); box("slip", (0, 0), (.6, .4, .04)); box("clash", (-.05, 0, .04), (.62, .5, .04), "red"); enter("slip", 1); enter("clash", 2)\ncamera(0, view("all", side=0, height=60))'
    assert "hidden" not in scene3d(tmp_path, single(tmp_path, code), "--check"), "one slip was laid over the other to show that they clash"
    code = 'plate("floor", (-3, -2), (3, 2)); table("desk", (0, 0))\ncamera(0, view("floor", side=0, height=40))'
    scene3d(tmp_path, single(tmp_path, code), "--still", "t.png", "--quick", "--size", "320x200")
    points = json.loads((tmp_path / "t.json").read_text("utf-8"))["points"]
    picture = Image.open(tmp_path / "t.png").convert("L")
    top = picture.getpixel((round(points["desk"]["x"]), round(points["desk"]["y"]) + 2))
    floor = picture.getpixel((round(points["desk"]["x"] + 80), round(points["desk"]["y"]) + 2))
    assert floor - top > 15, (floor, top)


def test_a_thing_that_turns_its_back_is_named(tmp_path):
    code = 'robot("bot", (0, 0), facing="{}"); person("kim", (2, 0), facing="{}")\ncamera(0, view("all", side={}))'
    for to, side, back in (("right", -24, "left"), ("left", 24, "right"), ("back", 0, "right")):
        assert f'"bot" turns its back to the viewer, who looks from the {back}' in scene3d(tmp_path, single(tmp_path, code.format(to, to, side)), "--check"), (to, side)
    for to, side in (("left", -24), ("front", -24), ("right", 24), ("right", 0)):
        assert "turns its back" not in scene3d(tmp_path, single(tmp_path, code.format(to, to, side)), "--check"), (to, side)
    passing = film(tmp_path / "passing", 'robot("bot", (0, 0)); turn("bot", 1, "back"); turn("bot", 2.2, "front")\ncamera(0, view("all"))')
    assert "turns its back" not in scene3d(passing, "--check"), "it only looks round"


def test_a_film_scene_that_is_only_a_picture_is_called_so(tmp_path):
    """a model once built two scenes without a movement and without a word on them, and its checks said PASS"""
    folder = film(tmp_path / "still", TWO)
    out = scene3d(folder, "--check")
    assert "WARN  s01  nothing moves in this scene" in out and "PASS  s01" in out, out
    for how in (["--check"], ["s01", "--preview"]):
        assert "NEXT  s01  write scenes/s01.js" in scene3d(folder, *how)
    (folder / "scenes" / "s01.js").write_text("SCENE(F => {})", "utf-8")
    assert "NEXT" not in scene3d(folder, "--check") and "NEXT" not in scene3d(folder, "s01", "--preview")
    assert "nothing moves" not in scene3d(film(tmp_path / "moving", TWO + 'move("kim", 1, (0, 2))'), "--check")
    assert "nothing moves" not in scene3d(film(tmp_path / "camera", TWO + 'camera(0, view("all"))\ncamera(1, view("kim"))'), "--check")
    assert "nothing moves" not in scene3d(tmp_path, single(tmp_path, TWO), "--check"), "a single picture need not move"


def test_an_arrow_is_an_arrow_from_every_side(tmp_path):
    """a cone seen from behind looks like a mushroom: the head is flat, broad at its foot and sharp at its tip, and its broad side lies up"""
    code = """
import numpy as np, stage
arrow("away", [(0, 0), (0, 2)]); arrow("over", [(2, 0, .4), (3, 0, 1.6), (4, 0, .5)]); pipe("wire", [(6, 0, .3), (6, 1, 1.2)]); arrow("up", [(8, 0, .1), (8, 0, 1.5)])
stage.bake()
def head(name):
    h = stage.THINGS[name].heads[0]
    return np.array([h.matrix_world @ v.co for v in h.data.vertices])
v = head("away")
tip, foot = v[v[:, 1] > v[:, 1].max() - .02], v[v[:, 1] < v[:, 1].min() + .02]
assert np.ptp(foot[:, 0]) > .5 and np.ptp(tip[:, 0]) < .1 and np.ptp(v[:, 2]) < .2, (np.ptp(foot[:, 0]), np.ptp(tip[:, 0]), np.ptp(v[:, 2]))
assert abs(v[:, 1].max() - 2) < .03 and v[:, 2].min() > -.01, "it ends where it was sent, on the ground"
assert stage.Picture(0).corners("over")[:, 2].max() > 1.3, "points with a height go through the air"
assert np.ptp(head("up")[:, 0]) > .5 and np.ptp(head("up")[:, 1]) < .2, "an arrow that goes up turns its broad side to the front"
"""
    assert "PASS" in scene3d(tmp_path, single(tmp_path, code), "--check")


def test_a_slip_hangs_in_its_field_of_the_calendar(tmp_path):
    code = """
import stage
calendar("plan", (3, 1), facing="right", scale=2)
slip = lambda name, *f: box(name, field("plan", *f), (.04, .5, .4), "yellow", air=True)
slip("first", 1, 1); slip("last", 5, 3)
stage.bake()
places = [stage.THINGS[n].at for n in ("first", "last")]
board = stage.Picture(0).corners("plan")
assert all((board.min(0) - .3 < tuple(p)).all() and (board.max(0) + .3 > tuple(p)).all() for p in places), places
assert places[0].z > places[1].z + 1 and places[0].y < places[1].y - 2, "seen from the right, the first field is the one nearer to the viewer"
"""
    assert "PASS" in scene3d(tmp_path, single(tmp_path, code), "--check")


def test_no_two_surfaces_lie_in_the_same_place(tmp_path):
    """they would come out black, or as stripes"""
    code = """
import stage
plate("yard", (-5, -3), (5, 3)); plate("room", (-4, -2), (0, 2)); person("kim", (-2, 0))
with thing("board", (2, 0)):
    box("a", (0, 0), (1.7, .24, 1.3), "white"); box("z", (0, 0, .98), (1.7, .24, .32), "accent"); box("b", (0, 0, .5), (1.7, .24, .2), "red")
paper("page 2", (2, -1.5), lying=True); paper("page 1", (2.3, -1.5), lying=True); allow("page 1", "page 2")
stage.bake()
board, tops = stage.THINGS["board"], {}
for o in board.meshes:
    tops[o.parent.name.split(".")[0]] = max((o.matrix_world @ v.co).z for v in o.data.vertices), min((o.matrix_world @ v.co).y for v in o.data.vertices)
assert tops["z"][0] > tops["a"][0] + 3e-4 and tops["b"][1] < tops["z"][1] - 3e-4 < tops["a"][1] - 6e-4, f"what is built later lies over what was there: {tops}"
top = lambda n: stage.Picture(0).corners(n)[:, 2].max()
assert abs(top("yard") - .08) < .001 and abs(top("room") - .16) < .001 and abs(stage.THINGS["kim"].at.z - .16) < .001, "a plate on a plate is a step"
assert .015 < top("page 1") - top("page 2") < .025, "of two papers the one built later lies on top"
"""
    assert "PASS" in scene3d(tmp_path, single(tmp_path, code), "--check")


@pytest.mark.parametrize("code, line, what", [
    ('person("kim", (0, 0))\nmove("kin", 1, (2, 0))', 3, 'there is no thing called "kin"; there are: kim'),
    ('box("desk", (0, 0), width=2)', 2, "it is called like this: box(name, at=None, size=(1, 1, 1)"),
    ('person("kim", (0, 0))\ncube("x")', 3, "references/objects.md"),
    ('person("kim", (0, 0)', 2, "SyntaxError"),
    ('person("kim", (0, 0)); person("kim", (2, 0))', 2, 'two things are called "kim"'),
    ('person("kim", (0, 0)); cue("s01-1", "x")', 2, "cue() needs a film"),
    ('box("a", (0, 0), color="blue")', 2, 'there is no color "blue"'),
    ('laptop("a", (0, 0), picture="no.png")', 2, "there is no such file"),
    ('calendar("a", (0, 0)); box("b", field("a", 0, 1))', 2, "use column 1 to 5 and row 1 to 3"),
    ('person("a", (0, 0)); box("b", field("a", 1, 1))', 2, "only a calendar() has fields"),
    ('person("kim", (0, 0)); move("kim", 5, (6, 0))\nmove("kim", 1, (3, 0))', 3, 'move("kim") at 1.00 s stands below move("kim") at 5.00 s'),
    ('person("kim", (0, 0)); enter("kim", 1); enter("kim", 4)', 2, "it is there since 1.00 s. Let it leave() first"),
    ('arrow("way", [(0, 0), (3, 0)]); draw("way", 1); draw("way", 4)', 2, "it is drawn already"),
    ('table("desk", (-3, 0))\nwith thing("printer", (3, 0)):\n    box("body", (0, 0)); paper("page", (0, 0, 1))\nmove("page", 1, on="desk")', 5, 'it was built inside "printer" and stays with it'),
    ('person("kim", (0, 0)); resize("kim", 1, 0)', 2, "nobody would see it; let it leave()"),
])
def test_mistakes_are_told_with_their_line(tmp_path, code, line, what):
    out = scene3d(tmp_path, single(tmp_path, code), "--check", code=1)
    assert f"one.py, line {line}: " in out and what in out, out


def test_labels_know_where_things_are_and_whether_they_can_be_seen(tmp_path):
    code = """
person("kim", (-4, 0)); person("goal", (0, 0), "red"); leave("goal", .4, seconds=.1)
move("kim", 1, (0, 0), .6)
building("house", (6, 0)); person("behind", (6, 2.4)); person("far", (60, 0)); person("late", (-2, -2)); enter("late", 2, seconds=.1)
mark("door", (0, -1.2, .5), of="house")
camera(0, view(["goal", "house"], side=0, height=20, room=1.8))
"""
    folder = film(tmp_path, code)
    scene3d(folder, "s01", "--preview")
    info = json.loads((folder / "under" / "s01" / "frames.json").read_text("utf-8"))
    place = lambda name, picture: info["at"][picture][2 * info["points"].index(name):][:2]
    state = lambda name, picture: int(info["seen"][picture][info["points"].index(name)])
    assert place("kim.foot", 0)[0] < place("goal.foot", 0)[0] - 100
    assert place("kim.foot", 20) == pytest.approx(place("goal.foot", 0), abs=1), "it has arrived where the other one stood"
    assert [state(n, 25) for n in ("kim", "far", "behind.middle", "goal", "late", "door")] == [0, 1, 2, 3, 0, 0]
    assert state("late", 10) == 3 and state("goal", 0) == 0
    box = lambda name, picture: info["boxes"][picture][4 * info["things"].index(name):][:4]
    left, top, right, bottom = box("kim", 20)
    x, y = place("kim.middle", 20)
    assert left < x < right and top < y < bottom and 20 < right - left < 400, "the whole thing, for the check of what is drawn over it"
    assert box("late", 10) == [0, 0, 0, 0] and len(info["boxes"]) == info["count"]
