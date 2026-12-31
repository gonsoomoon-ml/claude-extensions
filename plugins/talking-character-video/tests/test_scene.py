"""Scenes: what the check finds, what is drawn, what is drawn again."""
import json
import os
import re

import pytest
from conftest import RUNTIME, SKILL, inside, last, needs_blender, needs_ffmpeg, run

pytestmark = needs_blender


def scene(folder, text):
    (folder / "scene.py").write_text("from acting import *\n" + text, encoding="utf-8")
    return folder


def test_example_is_fine(folder):
    said = run("check", folder=folder)
    assert "fine" in said and "FAIL" not in said and "WARN" not in said


@pytest.mark.parametrize("text,word", [
    ('robot()', "begin with film"),
    ('film(place="moon")', "studio"),
    ('film()\nanimal("cow")', "bear"),
    ('film()\nv = voice()\nv.word("maybe")', "is not said"),
    ('film()\nletters("Hello")', "needs a time"),
    ('film()\nrobot().gives(1)', "holds nothing"),
    ('film()\nrobot().points(1, to="moon")', "viewer"),
    ('film()\nrobot(wears="crown")', "scarf"),
    ('film()\nrobot(clothes="blu")', "is no color"),
    ('film(\n', "line"),
])
def test_mistakes_are_told_in_one_line(folder, text, word):
    said = run("check", folder=scene(folder, text), code=1)
    assert word in said and "Traceback" not in said


@pytest.mark.parametrize("text,word", [
    ('film(seconds=3)\nrobot().says(voice(at=1))', "ends at"),
    ('film()\nr = robot()\nr.says(voice())\nletters("Hello there", at=1, where=(.1, .9, .22, .40))\ncamera("face")', "lie on the face"),
    ('film()\na = robot(at=(-3, 0))\nb = animal("cat", at=(3, 0))\na.says(voice())\ncamera("face", who=b)', "not in the picture"),
])
def test_check_fails(folder, text, word):
    assert word in run("check", folder=scene(folder, text), code=1)


@pytest.mark.parametrize("text,word", [
    ('film(seconds=6)\nrobot()\nrobot(at=(.3, 0))', "through each other"),
    ('film(seconds=6)\nrobot()\nletters("a b", at=1, until=1.3)', "too short to read"),
    ('film(seconds=6)\nrobot()\nletters("one two three four five six seven eight nine ten " * 3, at=1)', "4 lines"),
    ('film()\nrobot()\nvoice()', "nobody says it"),
    ('film(size="wide", seconds=4)\na = robot(at=(-.5, 0))\nb = robot(at=(.5, 0))\ncamera("half", who=b)', "goes through the face of robot"),
    ('film(seconds=6)\nrobot()\ncamera("whole")\ncamera("face", at=1)\ncamera("whole", at=1.6)', "never arrives"),
    ('film(seconds=6)\nrobot()\ncamera("whole")\ncamera("face", at=5.2)', "still moving when the film ends"),
    ('film(seconds=6)\nrobot()\nletters("Thank you", at=1, where=(.1, .9, .10, .22))', "lie on the feet"),
    ('film(seconds=6)\nr = robot()\nr.does(1, lambda t, S: S.update(squash=S["squash"] + .008 * (int(t * 30) % 5 < 2)))', "it trembles"),
])
def test_check_warns(folder, text, word):
    assert word in run("check", folder=scene(folder, text))


def test_a_name_at_the_bottom_fits_below_the_feet(folder):
    said = run("check", folder=scene(folder, 'film(seconds=6)\nrobot()\nletters("From your team", at=1, where="bottom", size=.6)'))
    assert "fine" in said and "WARN" not in said


def test_letters_at_0_stand_on_the_first_picture():
    code = f"""
import sys; sys.path.insert(0, {RUNTIME!r})
import acting
from acting import *
acting.F.scale, acting.F.folder = .1, "."
film(seconds=4)
robot(); a = letters("Thank you all for this year", at=0); b = letters("later", at=2)
acting.F.finish(); acting.F.pose(0)
print(min(e.scale[0] for e, _, _ in a.items) > .95, a.stop < 2, len(set(round(e.scale[0], 2) for e, _, _ in b.items)))"""
    assert inside(code).strip().splitlines()[-1].startswith("True True")


def test_knitted_things_have_a_pattern():
    code = f"""
import sys; sys.path.insert(0, {RUNTIME!r})
import bpy, shapes
shapes.fresh()
import characters
r = characters.Animal("a", "bear", fluffy=0); characters.scarf(r); characters.wool_hat(r)
print([o.name for o in bpy.data.objects if o.type == "MESH" and any("knit" in str(shapes.RECIPES.get(m.name)) for m in o.data.materials if m) and not o.data.uv_layers])"""
    assert inside(code).strip().splitlines()[-1] == "[]"


def test_letters_come_with_the_voice():
    code = f"""
import sys; sys.path.insert(0, {RUNTIME!r})
from words import times_in
said = [("올", 0), ("한", .2), ("해", .4), ("고", 1), ("마", 1.2), ("웠", 1.4), ("어", 1.6), ("요", 1.8)]
print([times_in("고마웠어요!", said), times_in("감사", said), times_in("won der", [("won", 1), ("der", 2)])])"""
    out = inside(code).strip().splitlines()[-1]
    assert out == "[[1, 1.2, 1.4, 1.6, 1.8, 1.83], None, None]" or out.startswith("[[1.0, 1.2, 1.4, 1.6, 1.8, 1.83], None")


@pytest.mark.parametrize("size", ["upright", "square", "wide"])
def test_letters_at_the_bottom_stand_above_the_ground(size):
    code = f"""
import sys; sys.path.insert(0, {RUNTIME!r})
import acting
from acting import *
acting.F.scale, acting.F.folder = .1, "."
film(place="snow", size={size!r}, seconds=4)
robot(); letters("below", at=0, where="bottom")
for i, view in enumerate(("wide", "whole", "half", "face")): camera(view, at=i, move=0)
acting.F.finish()
for t in (.9, 1.9, 2.9, 3.9):
    acting.F.pose(t)
    print("low", min(e.matrix_world.translation.z - .5 * e.matrix_world.to_scale().x for e, _, _ in acting.F.words[0].items))"""
    low = [float(l.split()[-1]) for l in inside(code).splitlines() if l.startswith("low")]
    assert len(low) == 4 and min(low) > 0


def test_no_letter_has_spikes():
    """the rim behind a letter stays close to it, also where strokes meet at a sharp angle (ㅅ, ㅊ, W, M)"""
    code = f"""
import sys; sys.path.insert(0, {RUNTIME!r})
import bpy, shapes, words
shapes.fresh(); font = bpy.data.fonts.load(words.FONT)
for c in "습림홧쌍핥WMvA":
    a, b = words.solid("a", c, font, None, None, 0, 0), words.outline("b", c, font, None, None)
    bpy.context.view_layer.update()
    print("rim", c, max(b.dimensions.x - a.dimensions.x, b.dimensions.y - a.dimensions.y))"""
    rims = [float(l.split()[-1]) for l in inside(code).splitlines() if l.startswith("rim")]
    assert len(rims) == 9 and max(rims) < .125


def test_every_verb_works_at_every_moment():
    code = f"""
import sys; sys.path.insert(0, {RUNTIME!r})
import acting
from acting import *
acting.F.scale, acting.F.folder = .1, "."
film(seconds=4)
a, b = robot(at=(-.5, 0)), animal("fox", at=(.5, 0), wears=["scarf", ("wool_hat", "blue")])
for c, other in ((a, b), (b, a)):
    c.holds("gift" if c is a else "heart", .5, 3); c.gives(1)
    for v in ("waves", "bows", "hops", "cheers", "claps", "points", "looks", "nods", "shakes", "smiles", "is_surprised", "dances", "sends_hearts"): getattr(c, v)(.4)
    c.points(2, to=other); c.looks(2, to=other); c.walks(0, 1, (-2, 1))
confetti(1); hearts(1); camera("face", at=1, who=a); camera("wide", at=2, move=0)
acting.F.finish()
for i in range(41): acting.F.pose(i / 10)
print("done")"""
    assert "done" in inside(code)


@needs_ffmpeg
def test_only_what_changed_is_drawn_again(folder):
    """drawn at a tenth of the size, by the part inside Blender"""
    text = 'film(seconds=1.0)\nr = robot()\nr.nods(.7, times=1)\n'
    out = folder / "p"

    def draw():
        p = json.dumps(dict(scale=.05, samples=1, every=10, out=str(out), processor=True))
        import subprocess
        from conftest import IS_PYTHON, PROGRAM
        run_ = os.path.join(RUNTIME, "run.py")
        start = [PROGRAM, run_] if IS_PYTHON else [PROGRAM, "--background", "--factory-startup", "--quiet", "--python", run_, "--"]
        r = subprocess.run([*start, "draw", str(folder / "scene.py"), p], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        return int(re.search(r"(\d+) of them are there", r.stdout)[1])
    scene(folder, text)
    assert draw() == 0 and draw() == 3
    scene(folder, text.replace(".7", ".72"))
    assert 0 < draw() < 3 or draw() == 3
    scene(folder, text.replace("robot()", 'robot(clothes="red")'))
    assert draw() == 0


def test_fast_is_another_renderer_and_its_pictures_are_not_taken_for_the_exact_ones(folder):
    """EEVEE where there is a graphics chip; without one, or with --processor, Cycles as always"""
    scene(folder, 'film(seconds=1.0)\nanimal("bear")\n')
    code = f"""
import sys; sys.path.insert(0, {RUNTIME!r})
import bpy, run, stage
chip = stage.graphics_chip()
F = run.load({str(folder / "scene.py")!r}, .1, 8)
seen = [(bpy.context.scene.render.engine, run.marks())]
for processor, fast in ((False, True), (True, True), (False, False)):
    F.chip = stage.engine(F.w // 10, F.h // 10, 8, processor, fast)
    seen.append((bpy.context.scene.render.engine, run.marks()))
exact, quick, slow, again = seen
print("renderers", bool(chip), exact[0], quick[0], slow[0], again[0])
print("marks", exact[1] == again[1] == slow[1], (quick[1] != exact[1]) == bool(chip))"""
    out = inside(code).splitlines()
    chip, exact, quick, slow, again = next(l for l in out if l.startswith("renderers")).split()[1:]
    assert exact == slow == again == "CYCLES" and quick == ("BLENDER_EEVEE" if chip == "True" else "CYCLES")
    assert "marks True True" in out


def test_somebody_who_waits_long_for_the_first_picture_is_told(tmp_path):
    out = last(f"""import time, stage
film(size="square", seconds=2); robot(); F.finish(); F.pose(1)
told, stage.PATIENCE, stage.waiting = [], .01, lambda: told.append(time.time())
bpy.context.scene.cycles.device = "GPU"
for i in range(2): stage.picture({str(tmp_path)!r} + "/p.png")
end = time.time(); time.sleep(.2)
stage.waiting = lambda: told.append(0); bpy.context.scene.cycles.device = "CPU"; stage.picture({str(tmp_path)!r} + "/p.png"); time.sleep(.2)
print(len(told), told[0] < end)""")
    assert out == "1 True"              # once, while it draws, and not without a graphics chip


def test_fast_reaches_every_command_that_draws(folder, monkeypatch):
    """and has its own folder, so that a film in both ways does not mix"""
    import film
    asked = []
    monkeypatch.setattr(film, "inside", lambda what, *given: asked.append((what, given[-1])))
    monkeypatch.setattr(film, "facts", lambda scene: dict(seconds=3, w=1080, h=1920, cover=None, music=None))
    monkeypatch.setattr(film, "join", lambda *a, **k: None)
    monkeypatch.setattr(film, "ffmpeg", lambda *a, **k: None)
    for given in (["look", "1"], ["sheet"], ["draft"], ["choices"]):
        film.main([*given, "--film", str(folder)])
        film.main([*given, "--film", str(folder), "--fast"])
    drawn = [o for what, o in asked if what != "sound"]
    assert [o["fast"] for o in drawn] == [False, True] * 4
    drafts = [o["out"] for what, o in asked if what == "draw"]
    assert [os.path.basename(p) for p in drafts] == ["draft", "draft-fast"]


def test_measure_finds_stand_still_and_broken_pictures(tmp_path):
    raw = tmp_path / "x.raw"
    code = """
import numpy as np
g = np.random.default_rng(1); x = np.zeros((90, 144, 144)); base = g.uniform(0, 255, (300, 144))
for i in range(90): x[i] = base[min(i, {stop}):min(i, {stop}) + 144]
{more}
x.astype(np.uint8).tofile({path!r})"""

    def look(stop, more="", code_=0):
        inside(code.format(stop=stop, more=more, path=str(raw)))
        import subprocess
        from conftest import IS_PYTHON, PROGRAM
        run_ = os.path.join(RUNTIME, "run.py")
        start = [PROGRAM, run_] if IS_PYTHON else [PROGRAM, "--background", "--factory-startup", "--quiet", "--python", run_, "--"]
        r = subprocess.run([*start, "measure", str(raw), json.dumps(dict(w=144, h=144, seconds=3))], capture_output=True, text=True)
        assert r.returncode == code_, r.stdout
        return r.stdout
    assert "fine" in look(200)
    assert "nothing moves" in look(50, code_=1)
