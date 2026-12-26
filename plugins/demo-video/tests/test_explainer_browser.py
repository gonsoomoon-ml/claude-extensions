"""making-explainer-videos: drawing the example and recording through the page, in a real browser. Skipped without playwright for Python."""
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

import pytest

sync_api = pytest.importorskip("playwright.sync_api")
SKILL = Path(__file__).resolve().parents[1] / "skills" / "making-explainer-videos"
SCRIPTS = SKILL / "scripts"


def run(script, *args, code=0):
    r = subprocess.run([sys.executable, str(SCRIPTS / f"{script}.py"), *map(str, args)], capture_output=True, text=True)
    assert r.returncode == code, r.stdout + r.stderr
    return r.stdout + r.stderr


@pytest.fixture(scope="module")
def example(tmp_path_factory):
    folder = tmp_path_factory.mktemp("film") / "one-skill"
    shutil.copytree(SKILL / "examples" / "one-skill", folder)
    run("timing", "--film", folder)
    return folder


def scene(folder, name, code):
    (folder / "scenes" / f"{name}.js").write_text(code, "utf-8")


def test_the_example_has_no_fault_and_draws_the_same_picture_twice(example):
    out = run("draw", "--film", example, "--check")
    assert "FAIL" not in out and "nothing new" not in out, out
    picture = example / "look" / "s02_03.00.png"
    run("draw", "s02", "--film", example, "--at", 3)
    first = picture.read_bytes()
    run("draw", "s02", "--film", example, "--at", "1,3")
    assert picture.read_bytes() == first


def test_a_check_that_passes_asks_for_a_look_until_somebody_looked(example):
    """a model once handed over two scenes that it had never looked at, because the check had said PASS"""
    out = run("draw", "title", "s01", "--film", example, "--check")
    assert "PASS  title" in out and "NEXT  title s01  a check measures, it does not see" in out, out
    run("draw", "s01", "--film", example, "--sheet", 4)
    assert "NEXT  title  a check" in run("draw", "title", "s01", "--film", example, "--check")
    sheet, file = example / "look" / "s01_sheet.png", example / "scenes" / "s01.js"
    os.utime(file, (sheet.stat().st_mtime + 5,) * 2)
    assert "NEXT  s01  a check" in run("draw", "s01", "--film", example, "--check"), "it changed after that"


def test_a_clip_has_every_frame_and_is_drawn_again_only_after_a_change(example):
    out = run("draw", "title", "--film", example)
    assert "78 frames" in out
    others = [s["id"] for s in json.loads((example / "film.json").read_text("utf-8"))["scenes"] if s["id"] != "title"]
    for name in others:      # stands in for clips that are up to date
        (example / "clips" / f"{name}.mp4").write_bytes(b"")
        sys.path.insert(0, str(SCRIPTS))
        import draw
        (example / "clips" / f"{name}.key").write_text(draw.fingerprint(str(example), name, json.loads((example / "timeline.json").read_text("utf-8"))))
    assert "nothing, every clip is up to date" in run("draw", "--film", example)
    scene(example, "title", (example / "scenes" / "title.js").read_text("utf-8").replace("356", "350"))
    assert "to draw: title" in run("draw", "--film", example)


def test_faults_are_named(example, tmp_path):
    folder = tmp_path / "film"
    shutil.copytree(example, folder)
    scene(folder, "title", "SCENE(F => { F.add(F.text(100, 500, '첫 줄입니다', 60) + F.text(120, 510, '겹친 줄', 60) + F.text(100, 800, '작은 글', 20) + F.text(1800, 900, '밖으로 나간 글', 60)) })")
    out = run("draw", "title", "--film", folder, "--check", code=1)
    for what in ("words on words", "too small to read (20 px)", "near or over the edge"):
        assert what in out, out
    rows = lambda gap: f"SCENE(F => {{ F.enter(F.add(F.text(300, 500, '겹침 감소', 36, {{ bold: true }})), .1, 'pop'); F.enter(F.add(F.text(300, {500 + gap}, '아직 남은 과제', 34)), .2, 'up') }})"
    scene(folder, "title", rows(30))      # the lines of letters touch, although the middle of each is free
    assert 'words on words: "겹침 감소" and "아직 남은 과제"' in run("draw", "title", "--film", folder, "--check", code=1)
    scene(folder, "title", rows(46))
    assert "words on words" not in run("draw", "title", "--film", folder, "--check")
    half, whole = "F.rect(300, 440, 700, 90, 'accent')", "F.rect(60, 400, 1200, 160, 'accent')"
    scene(folder, "title", f"SCENE(F => {{ F.add(F.text(100, 500, '반쯤 가려진 긴 글입니다', 60)); F.add({half}) }})")
    assert 'words partly under a shape: "반쯤 가려진 긴 글입니다"' in run("draw", "title", "--film", folder, "--check", code=1)
    scene(folder, "title", f"SCENE(F => {{ F.add(F.text(100, 500, '새 상자가 덮은 글입니다', 60)); F.add({whole} + F.text(100, 500, '새 글입니다', 60)) }})")
    assert "partly under" not in run("draw", "title", "--film", folder, "--check", code=1)
    scene(folder, "title", "SCENE(F => { })")
    assert "nothing on the picture" in run("draw", "title", "--film", folder, "--check", code=1)
    scene(folder, "s01", "SCENE(F => { F.cue('s01-1', '없는 말') })")
    assert '"없는 말" is not in s01-1' in run("draw", "s01", "--film", folder, "--check", code=1)
    word = json.loads((folder / "timeline.json").read_text("utf-8"))["scenes"]["s01"]["lines"][0]["words"][0][0]
    scene(folder, "s01", f"SCENE(F => {{ F.cue('s01-1', '{word}', 'start', 3) }})")
    assert f'"{word}" is not 3 times in s01-1' in run("draw", "s01", "--film", folder, "--check", code=1), "it once gave the first one"
    scene(folder, "s01", "SCENE(F => { F.add(F.image('/images/none.png', 0, 0, 90, 90)) })")
    assert "s01: the picture /images/none.png is missing or cannot be read" in run("draw", "s01", "--film", folder, "--check", code=1)
    settings = json.loads((folder / "film.json").read_text("utf-8"))
    (folder / "film.json").write_text(json.dumps({**settings, "fonts": {"700": "fonts/none.woff2"}}), "utf-8")
    assert "the font fonts/none.woff2 that film.json names is missing" in run("draw", "s01", "--film", folder, "--check", code=1)
    (folder / "film.json").write_text(json.dumps(settings), "utf-8")
    scene(folder, "s01", "SCENE(F => {")
    assert "did not call SCENE" in run("draw", "s01", "--film", folder, "--check", code=1)


def test_words_can_be_read_on_what_they_stand_on(example, tmp_path):
    folder = tmp_path / "film"
    shutil.copytree(example, folder)
    scene(folder, "title", "SCENE(F => { F.add(F.tag(200, 200, '노란 상자', 42, { cls: 'yellow' }) + F.tag(200, 400, '진한 상자', 42) + F.number(900, 430, 3, 40, 'yellow') + F.number(1100, 430, 4, 40)) })")
    assert "PASS  title" in run("draw", "title", "--film", folder, "--check")      # tags and numbers choose the color of their letters
    scene(folder, "title", "SCENE(F => { F.add(F.rect(200, 300, 700, 200, 'yellow') + F.text(240, 420, '흰 글자', 60, { cls: 't-white' })) })")
    assert 'hard to read on the color behind it: "흰 글자"' in run("draw", "title", "--film", folder, "--check", code=1)
    scene(folder, "title", "SCENE(F => { F.add(F.text(240, 420, '흰 글자', 60, { cls: 't-white' })) })")
    assert 'hard to read on the color of the page: "흰 글자"' in run("draw", "title", "--film", folder, "--check", code=1)


def test_a_name_that_the_drawing_does_not_know_is_an_error(example, tmp_path):
    folder = tmp_path / "film"
    shutil.copytree(example, folder)
    for wrong, told in (("F.add(F.tag(300, 300, '20건 겹침', 42, { color: '#c9342b' }))", 'F.tag does not know "color"; it knows anchor, cls, tcls. A color is a class: cls: \'red\''),
                        ("F.enter(F.add(F.text(300, 300, '겹침', 60)), .5, 'zoom')", 'F.enter does not know "zoom"; it knows up, down,'),
                        ("F.move(F.add(F.text(300, 300, '겹침', 60)), 1, .5, { scale: 2 })", 'F.move does not know "scale"; it knows x, y, s, o'),
                        ("F.cover('middle', 400)", 'F.cover does not know "middle"; it knows left, right, top, bottom')):
        scene(folder, "title", f"SCENE(F => {{ {wrong} }})")
        assert told in run("draw", "title", "--film", folder, "--check", code=1), wrong
    scene(folder, "title", "SCENE(F => { const a = F.add(F.lines(300, 300, ['첫 줄', '둘째 줄'], 60, { lh: 2, bold: true }), { fixed: true }); F.enter(a, .1); F.leave(a, 2, 'up'); F.move(a, 1, .5, { x: 20 }) })")
    assert "PASS  title" in run("draw", "title", "--film", folder, "--check")


def test_a_card_that_waits_for_its_words_is_named(example, tmp_path):
    folder = tmp_path / "film"
    shutil.copytree(example, folder)
    card = lambda words: f"SCENE(F => {{ F.add(F.rect(300, 400, 700, 300)); F.enter(F.add(F.text(360, 560, '카드의 말', 60)), {words}); F.add(F.rect(1200, 400, 90, 300, 'accent')) }})"
    scene(folder, "title", card(1.9))
    out = run("draw", "title", "--film", folder, "--check")
    assert "WARN  title  0.6 to 2.0 s  a card of 700 x 300 px stands empty" in out and "PASS  title" in out, out
    scene(folder, "title", card(.3))
    assert "stands empty" not in run("draw", "title", "--film", folder, "--check"), "a bar needs no words"


def test_a_number_that_nobody_says_is_named_unless_it_is_called_an_example(example, tmp_path):
    folder = tmp_path / "film"
    shutil.copytree(example, folder)
    lines = json.loads((folder / "lines.json").read_text("utf-8"))
    lines[0]["text"] = lines[0]["spoken"] = "예약 1,200건 가운데 20건이 겹쳤습니다."
    (folder / "lines.json").write_text(json.dumps(lines, ensure_ascii=False), "utf-8")
    run("timing", "--film", folder)
    body = "const n = F.add(F.text(100, 300, '0', 60)); F.count(n, 1, 1.5, 0, 1200); F.add(F.text(100, 500, '1,200건 가운데 20건, 회의실 3개', 60) + F.text(100, 700, '14:00 예약', 60))"
    scene(folder, "s01", f"SCENE(F => {{ {body}; F.source('출처: 달력, 2026년 12월 25일') }})")
    out = run("draw", "s01", "--film", folder, "--check")
    assert "WARN  s01  no line of the script says 14:00. Said in words? Then write 14:00 in \"text\"" in out and "PASS  s01" in out, out
    scene(folder, "s01", f"SCENE(F => {{ {body}; F.source('시간은 설명을 위한 예입니다') }})")
    assert "WARN" not in run("draw", "s01", "--film", folder, "--check")


def test_speech_over_a_picture_that_does_not_change_is_named(example, tmp_path):
    folder = tmp_path / "film"
    shutil.copytree(example, folder)
    timeline = json.loads((folder / "timeline.json").read_text("utf-8"))["scenes"]["s01"]["lines"]
    words = [w for line in timeline for w, *_ in line["words"]]
    scene(folder, "s01", "SCENE(F => { F.head('제목입니다') })")
    out = run("draw", "s01", "--film", folder, "--check")
    assert "nothing new comes while the voice says:" in out and words[4] in out and "PASS  s01" in out, "the slow drift is no news\n" + out
    scene(folder, "s01", "SCENE(F => { F.head('제목입니다'); for (const l of F.scene.lines) for (const [w, at] of l.words) F.enter(F.add(F.circle(100 + 200 * at, 500, 30)), at, 'pop') })")
    assert "nothing new" not in run("draw", "s01", "--film", folder, "--check")


def test_recording_through_the_page(tmp_path):
    folder = tmp_path / "film"
    shutil.copytree(SKILL / "examples" / "one-skill", folder)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = subprocess.Popen([sys.executable, str(SCRIPTS / "record.py"), "--film", str(folder), "--port", str(port), "--no-open"], stdout=subprocess.PIPE, text=True)
    try:
        assert f"http://127.0.0.1:{port}" in server.stdout.readline()
        url = f"http://127.0.0.1:{port}"
        for request in (urllib.request.Request(url + "/take/s01-1", b"RIFF", {"Origin": "http://elsewhere.example"}), urllib.request.Request(url + "/lines", headers={"Host": "elsewhere.example"})):
            with pytest.raises(urllib.error.HTTPError) as refused:
                urllib.request.urlopen(request)
            assert refused.value.code == 403
        with sync_api.sync_playwright() as p:
            args = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
            try:
                browser = p.chromium.launch(channel="chrome", args=args)
            except Exception:
                browser = p.chromium.launch(args=args)
            page = browser.new_page()
            page.goto(url)
            page.wait_for_selector("#list button")
            for take in (1, 2):
                page.evaluate("$('rec').click(); " * (3 - take))      # two clicks at once open the microphone once
                page.wait_for_function("recording")
                time.sleep(3.2)
                page.click("#rec")
                page.wait_for_function("document.querySelector('#msg').textContent.startsWith('저장했습니다')")
            assert page.locator("#list .done").count() == 1
            page.click("#rec")      # the program ends while somebody reads
            page.wait_for_function("recording")
            server.terminate()
            server.wait()
            time.sleep(3.2)
            page.click("#rec")
            page.wait_for_function("document.querySelector('#msg').textContent.startsWith('저장하지 못했습니다')")
            assert page.locator("#nxt").is_enabled() and page.locator("#rec").inner_text() == "녹음 시작"
            browser.close()
        raw = folder / "voice" / "raw"
        takes = [raw / "s01-1.wav", *(raw / "takes").glob("s01-1_*.wav")]
        assert len(takes) == 2, "the first take is kept"
        for path in takes:
            with wave.open(str(path)) as w:
                assert w.getframerate() == 48000 and 2.5 * 48000 < w.getnframes() < 5 * 48000, f"{path.name}: {w.getnframes() / 48000} s"
    finally:
        server.terminate()
        server.wait()
