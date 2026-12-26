"""making-explainer-videos over pictures: labels hold on to things, words are checked against what lies below them, old pictures are refused.
The pictures are made here by hand, so no Blender is needed; skipped without playwright for Python."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sync_api = pytest.importorskip("playwright.sync_api")
Image = pytest.importorskip("PIL.Image")
SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "making-explainer-videos" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import draw  # noqa: E402

COUNT = 30      # ten pictures a second, as in a preview


@pytest.fixture()
def film(tmp_path):
    """three seconds; the left half of every picture is dark. "car" runs from 400 to 1400 px, the other three cannot be seen"""
    (tmp_path / "scenes").mkdir()
    under = tmp_path / "under" / "s01"
    under.mkdir(parents=True)
    (tmp_path / "film.json").write_text(json.dumps({"scenes": [{"id": "s01", "seconds": 3}]}), "utf-8")
    (tmp_path / "lines.json").write_text("[]", "utf-8")
    subprocess.run([sys.executable, str(SCRIPTS / "timing.py"), "--film", str(tmp_path)], check=True, capture_output=True)
    picture = Image.new("RGB", (960, 540), "#f7f7f5")
    picture.paste("#20242c", (0, 0, 480, 540))
    for n in range(COUNT):
        picture.save(under / f"{n:05d}.jpg", quality=92)
    names = ["car", "car.foot", "away", "hidden", "gone"]
    at = [[x, 600, x, 700, 2200, 500, 1200, 500, 1300, 500] for x in (400 + 1000 * n / (COUNT - 1) for n in range(COUNT))]
    (under / "frames.json").write_text(json.dumps({"fps": 30, "step": 3, "count": COUNT, "points": names, "at": at, "seen": ["00123"] * COUNT}), "utf-8")
    return tmp_path


def scene(folder, code):
    (folder / "scenes" / "s01.js").write_text(f"SCENE(F => {{ F.drift = false; {code} }})", "utf-8")


def check(folder, code, wrong=True):
    scene(folder, code)
    r = subprocess.run([sys.executable, str(SCRIPTS / "draw.py"), "s01", "--film", str(folder), "--check"], capture_output=True, text=True)
    assert r.returncode == (1 if wrong else 0), r.stdout + r.stderr
    return r.stdout + r.stderr


def test_a_label_goes_along_with_its_thing(film):
    scene(film, "F.pin('car', '방문자', 0, { dy: -120 }); F.follow(F.add(F.text(0, 0, '아래 글', 40, { anchor: 'middle' })), 'car.foot', 0, 60)")
    with sync_api.sync_playwright() as play:
        s = draw.Scene(play, draw.serve(film), "s01")
        middle = lambda n: s.page.evaluate("n => { const b = document.querySelectorAll('.item text')[n].getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2] }", n)
        for t, x in ((1.0, 400 + 1000 * 10 / 29), (2.5, 400 + 1000 * 25 / 29)):
            s.page.evaluate("t => seek(t)", t)
            assert middle(0) == pytest.approx([x, 480], abs=6), t
            assert middle(1) == pytest.approx([x, 748], abs=12), t
        s.browser.close()


def test_labels_of_things_that_nobody_sees_are_reported(film):
    out = check(film, "F.pin('away', '밖', .3, { dx: -900 }); F.pin('hidden', '뒤', .3); F.pin('gone', '없음', .3, { dy: 200 })")
    for what in ('"밖" points at "away", which is outside the picture', '"뒤" points at "hidden", which is hidden behind something', '"없음" points at "gone", which is not there'):
        assert what in out, out
    assert 'there is no point "bus"; there are: car, away, hidden, gone' in check(film, "F.pin('bus', '버스')")


def test_a_label_does_not_come_before_its_thing(film):
    info = film / "under" / "s01" / "frames.json"
    frames = json.loads(info.read_text("utf-8"))
    frames["seen"] = ["00123" if n < 10 else "00120" for n in range(COUNT)]      # the last thing comes after one second
    info.write_text(json.dumps(frames), "utf-8")
    assert '"없음" points at "gone", which is not there' in check(film, "F.pin('gone', '없음', .4, { dy: 200 })")
    check(film, "F.pin('gone', '없음', .9, { dy: 200 })", wrong=False)


def test_words_have_to_be_readable_on_the_picture(film):
    words = "F.add(F.text(200, 300, '어두운 곳의 검은 글', 50))"
    assert 'hard to read on the picture below: "어두운 곳의 검은 글"' in check(film, words)
    assert "hard to read" not in check(film, words.replace("F.text(200", "F.text(1100"), wrong=False)
    assert "hard to read" not in check(film, "F.add(F.rect(180, 220, 800, 120) + F.text(200, 300, '어두운 곳의 검은 글', 50))", wrong=False), "a card lies behind them"
    assert "hard to read" not in check(film, "F.cover('left', 1000);" + words, wrong=False), "the page color lies behind them"


def test_a_thing_under_a_card_is_reported_when_it_stays_there(film):
    info = film / "under" / "s01" / "frames.json"
    frames = json.loads(info.read_text("utf-8"))
    frames["points"][1] = "car.middle"
    frames.update(things=["car"], boxes=[[row[0] - 100, 550, row[0] + 100, 700] for row in frames["at"]])
    info.write_text(json.dumps(frames), "utf-8")
    card = lambda x, w: f"F.add(F.rect({x}, 520, {w}, 220) + F.text({x + 40}, 640, '글', 50))"
    said = '"car" of the picture below lies under what is drawn over it'
    assert said in check(film, card(700, 900), wrong=False)
    assert said not in check(film, card(1700, 180), wrong=False), "the car never comes there"
    assert said not in check(film, card(860, 90), wrong=False), "the car only passes by"
    assert said not in check(film, "F.follow(F.add(F.circle(0, 0, 90)), 'car.middle')", wrong=False), "a mark that belongs to the car"


def still(film, **more):
    """the car stands at 900 px for the whole scene, 200 px wide and 150 high"""
    info = film / "under" / "s01" / "frames.json"
    frames = json.loads(info.read_text("utf-8"))
    frames.update(points=["car", "car.foot", "car.middle"], at=[[900, 560, 900, 700, 900, 625]] * COUNT, seen=["000"] * COUNT,
                  things=["car"], boxes=[[800, 550, 1000, 700]] * COUNT, **more)
    info.write_text(json.dumps(frames), "utf-8")


def test_a_label_in_the_wrong_place_is_reported(film):
    still(film)
    own, touch = 'the label "방문자" lies on "car" itself', 'the label "방문자" touches "지난달"'
    pin, tag = "F.pin('car', '방문자', 0, { dy: %d });", "F.add(F.tag(%d, 460, '지난달', 32));"
    assert own in check(film, pin % 60, wrong=False)
    assert own in check(film, "F.pin('car.foot', '방문자', 0, { dy: -60 })", wrong=False), "a label at the foot of the car"
    assert touch in check(film, pin % -80 + tag % 955, wrong=False)
    late = "F.enter(F.add(F.tag(955, 460, '지난달', 32)), 1.7, 'fade', .1);"
    assert touch in check(film, pin % -80 + late, wrong=False), "the end of a scene is what stays in mind"
    out = check(film, pin % -80 + tag % 1000 + "F.add(F.rect(600, 380, 900, 160))", wrong=False)
    assert own not in out and "touches" not in out, out


def test_a_thing_with_a_label_may_be_covered_less(film):
    still(film)
    strip = "F.add(F.rect(780, 545, 240, 50) + F.text(820, 585, '글', 30));"      # over the upper third of the car
    said = '"car" of the picture below lies under what is drawn over it'
    assert said in check(film, "F.pin('car', '방문자', 0, { dy: -200 });" + strip, wrong=False)
    assert said not in check(film, strip, wrong=False), "without a label it is part of the scenery"


def test_two_tags_that_touch_are_reported(film):
    tags = "F.add(F.tag(100, %d, '예약 120건 중 20건 겹침', 42)); F.add(F.tag(100, 250, '예약 창구가 두 곳', 38));"
    said = 'the tags "예약 120건 중 20건 겹침" and "예약 창구가 두 곳" touch'
    assert said in check(film, tags % 180, wrong=False)
    assert said not in check(film, tags % 160, wrong=False)


def test_a_side_that_is_kept_free_for_nothing_is_reported(film):
    still(film, free=[[0, "top"]])
    said = 'the top of the picture is kept free for words (free="top"), and none but labels stand there'
    assert said in check(film, "F.pin('car', '방문자', 0, { dy: -300 }); F.add(F.text(1100, 1034, '기록을 직접 셈', 29))", wrong=False)
    assert said not in check(film, "F.enter(F.add(F.text(1100, 132, '예약이 겹치는 까닭', 60)), 1)", wrong=False), "the heading may take its time"
    still(film, free=[[0, "top"], [.5, None]])
    assert said not in check(film, "", wrong=False), "the camera went on to a view that fills the picture"


def test_pictures_of_a_3d_scene_have_to_be_there_new_and_whole(film):
    ok = "F.pin('car', '방문자', 0)"
    timeline = json.loads((film / "timeline.json").read_text("utf-8"))
    assert draw.below(str(film), "s01", timeline) is None, "pictures without a 3D scene file are taken as they are"
    (film / "scenes" / "s01.py").write_text("from stage import *\n", "utf-8")
    assert "are older than scenes/s01.py" in check(film, ok)
    info = film / "under" / "s01" / "frames.json"
    whole = json.loads(info.read_text("utf-8"))
    whole["made_from"] = draw.made_from(str(film), "s01", timeline)
    info.write_text(json.dumps({**whole, "preview": True}), "utf-8")
    assert "WARN  s01  the pictures in under/s01/ are a preview" in check(film, ok, wrong=False)
    info.write_text(json.dumps(whole), "utf-8")
    assert "WARN" not in check(film, ok, wrong=False)
    info.unlink()
    assert "has no pictures in under/s01/ yet" in check(film, ok)
