"""making-explainer-videos: timing, subtitles, cleaning a recording, joining and checking a film. Needs ffmpeg; no browser."""
import json
import math
import struct
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import wave
from contextlib import contextmanager
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "making-explainer-videos" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_film  # noqa: E402
import draw  # noqa: E402
import join  # noqa: E402
import timing  # noqa: E402
import voice  # noqa: E402


def run(script, *args, code=0):
    r = subprocess.run([sys.executable, str(SCRIPTS / f"{script}.py"), *map(str, args)], capture_output=True, text=True)
    assert r.returncode == code, r.stdout + r.stderr
    return r.stdout + r.stderr


def film(folder, scenes, lines):
    (folder / "film.json").write_text(json.dumps({"scenes": scenes}), "utf-8")
    (folder / "lines.json").write_text(json.dumps(lines), "utf-8")
    (folder / "voice").mkdir(exist_ok=True)
    return folder


def tone(path, parts, rate=48000):
    """parts: (seconds, loudness 0 to 1); a 180 Hz tone whose loudness swings like syllables"""
    out, n = bytearray(), 0
    for seconds, loud in parts:
        for _ in range(int(seconds * rate)):
            swing = .6 + .4 * math.sin(2 * math.pi * 3.1 * n / rate) * math.cos(2 * math.pi * .7 * n / rate)
            out += struct.pack("<h", int(32000 * loud * swing * math.sin(2 * math.pi * 180 * n / rate)))
            n += 1
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes(bytes(out))


ONE = {"id": "s01-1", "scene": "s01", "text": "AI 도구가 다르면, 다시 써야 할까요?", "spoken": "에이아이 도구가 다르면, 다시 써야 할까요?"}


# ---------- timing ----------

def test_a_film_can_be_planned_before_anybody_has_recorded(tmp_path):
    film(tmp_path, [{"id": "title", "seconds": 2}, {"id": "s01"}], [ONE])
    out = run("timing", "--film", tmp_path)
    t = json.loads((tmp_path / "timeline.json").read_text("utf-8"))
    line = t["scenes"]["s01"]["lines"][0]
    assert "no voice yet, length estimated: s01-1" in out
    assert t["scenes"]["s01"]["start"] == 2
    assert line["end"] - line["start"] == pytest.approx(len(ONE["spoken"]) / 7.9, abs=.01)
    assert [w[0] for w in line["words"]] == ONE["spoken"].split()
    assert "도구가[" in (tmp_path / "cues.txt").read_text("utf-8")


def test_scenes_without_a_drawing_are_named(tmp_path):
    folder = film(tmp_path, [{"id": "s01"}, {"id": "end", "seconds": 2}], [{"id": "s01-1", "scene": "s01", "text": "하나", "spoken": "하나"}])
    (folder / "scenes").mkdir()
    (folder / "scenes" / "s01.py").write_text("from stage import *", "utf-8")
    assert "nothing drawn yet: s01 end;" in run("timing", "--film", folder)
    for name in ("s01", "end"):
        (folder / "scenes" / f"{name}.js").write_text("SCENE(F => {})", "utf-8")
    assert "nothing drawn yet" not in run("timing", "--film", folder)


def test_measured_words_are_used_and_old_ones_stop_the_run(tmp_path):
    film(tmp_path, [{"id": "s01"}], [ONE])
    tone(tmp_path / "voice" / "s01-1.wav", [(3, .3)])
    words = [[w, i * .5, i * .5 + .4] for i, w in enumerate(ONE["spoken"].split())]
    (tmp_path / "voice" / "words.json").write_text(json.dumps({"s01-1": words}), "utf-8")
    line = timing.timeline(tmp_path)["scenes"]["s01"]["lines"][0]
    assert line["words"][2][1] == pytest.approx(line["start"] + 1.0, abs=.002)
    (tmp_path / "voice" / "words.json").write_text(json.dumps({"s01-1": words[1:]}), "utf-8")
    assert "made for other words" in run("timing", "--film", tmp_path, code=1)


def test_words_of_another_take_are_not_taken_for_this_one(tmp_path):
    """a line that was read again in 2 s once got its words at 3.4 and 4.6 s"""
    film(tmp_path, [{"id": "s01"}], [ONE])
    words = lambda step: json.dumps({"s01-1": [[w, i * step, i * step + step * .9] for i, w in enumerate(ONE["spoken"].split())]})
    tone(tmp_path / "voice" / "s01-1.wav", [(2, .3)])
    (tmp_path / "voice" / "words.json").write_text(words(.9), "utf-8")
    assert "was made for another take (its last word ends at 5.3 s, this voice is 2.0 s long); run align.py s01-1 again" in run("timing", "--film", tmp_path, code=1)
    (tmp_path / "voice" / "words.json").write_text(words(.32), "utf-8")
    assert "another take" not in run("timing", "--film", tmp_path)
    tone(tmp_path / "voice" / "s01-1.wav", [(5, .3)])
    assert "the last word ends long before the voice does" in run("timing", "--film", tmp_path)


@pytest.mark.parametrize("scenes, lines, says", [
    ([{"id": "s01"}, {"id": "s01"}], [ONE], "stands twice in film.json"),
    ([{"id": "s01"}], [ONE, ONE], "stands twice in lines.json"),
    ([{"id": "s02", "seconds": 1}], [ONE], "there is no scene 's01'"),
    ([{"id": "s01"}, {"id": "end"}], [ONE], 'scene end has no line and no "seconds"'),
    ([{"id": "s01"}], [ONE, {**ONE, "id": "s01/2"}], "'s01/2' cannot be the name of a file"),
])
def test_a_wrong_plan_is_named(tmp_path, scenes, lines, says):
    film(tmp_path, scenes, lines)
    assert says in run("timing", "--film", tmp_path, code=1)


# ---------- subtitles ----------

def spoken(text, said, start=0.0, each=.4):
    return {"text": text, "spoken": said, "words": [[w, start + i * each, start + i * each + .35] for i, w in enumerate(said.split())]}


def test_subtitles_show_the_written_words_at_the_spoken_time():
    rows = join.subtitles([(10, spoken("AI가 87개를 풀었습니다. 결과는 달랐습니다.", "에이아이가 여든일곱 개를 풀었습니다. 결과는 달랐습니다."))])
    assert [r[0] for r in rows] == ["AI가 87개를 풀었습니다.", "결과는 달랐습니다."]
    assert rows[0][1] == 10 and rows[1][1] == pytest.approx(11.6)


def test_long_sentences_are_cut_at_commas_and_never_overlap():
    text = "하나는 공개된 표준을 따르는 폴더이고, 다른 하나는 그 폴더를 설치하기 좋게 묶은 것이며, 둘은 다릅니다."
    rows = join.subtitles([(0, spoken(text, text)), (30, spoken("끝.", "끝."))])
    assert len(rows) >= 3 and all(len(r[0]) <= join.SUBTITLE or "," not in r[0][:-1] for r in rows)
    assert all(a[2] < b[1] for a, b in zip(rows, rows[1:]))
    assert rows[-1][2] - rows[-1][1] <= 1 and rows[-1][0] == "끝."


# ---------- a recording ----------

def test_cleaning_cuts_the_silence_and_keeps_the_recording(tmp_path):
    raw = tmp_path / "raw.wav"
    tone(raw, [(.8, .0004), (.12, .012), (.5, .0004), (2.0, .4), (.9, .0004)])      # room, a breath, room, speech, room
    before = raw.read_bytes()
    seconds, speech, room, peak = voice.clean(str(raw), str(tmp_path / "out.wav"))
    assert raw.read_bytes() == before
    assert seconds == pytest.approx(2.0 + voice.BEFORE + voice.AFTER, abs=.12)
    assert speech - room > 30 and peak < .5


def test_voice_says_what_to_listen_to(tmp_path):
    film(tmp_path, [{"id": "s01"}], [ONE])
    (tmp_path / "voice" / "raw").mkdir()
    tone(tmp_path / "voice" / "raw" / "s01-1.wav", [(.5, .0004), (9, .003), (.5, .0004)])
    out = run("voice", "--film", tmp_path)
    assert "LOOK" in out and "soft" in out and "much longer than its words" in out


@contextmanager
def recording_page(folder):
    """(address, the program that serves it)"""
    server = subprocess.Popen([sys.executable, str(SCRIPTS / "record.py"), "--film", str(folder), "--port", "18765", "--no-open"], stdout=subprocess.PIPE, text=True)
    try:
        yield server.stdout.readline().split()[-1], server
    finally:
        server.terminate()
        server.wait()


def test_a_line_with_any_name_can_be_recorded(tmp_path):
    """ids that timing.py takes were refused by the page, after the author had read the line"""
    film(tmp_path, [{"id": "장면1"}], [{**ONE, "id": i, "scene": "장면1"} for i in ("장면1-1", "s02.1")])
    run("timing", "--film", tmp_path)
    tone(tmp_path / "take.wav", [(.5, .3)])
    body = (tmp_path / "take.wav").read_bytes()
    with recording_page(tmp_path) as (url, _):
        for i in ("장면1-1", "s02.1"):
            address = f"{url}/take/{urllib.parse.quote(i)}"
            assert json.load(urllib.request.urlopen(urllib.request.Request(address, body, {"Origin": url}))) == {"saved": i}
            assert urllib.request.urlopen(address + ".wav").read() == body == (tmp_path / "voice" / "raw" / f"{i}.wav").read_bytes()
        for path in ("/take/other.wav", "/take/..%2F..%2Ffilm.json.wav", "/take/..%2F..%2Ftake.wav"):
            with pytest.raises(urllib.error.HTTPError) as refused:
                urllib.request.urlopen(url + path)
            assert refused.value.code == 404


def test_recording_without_a_script_is_called_by_its_name(tmp_path):
    out = run("record", "--film", tmp_path, "--no-open", code=1)
    assert "there is no lines.json" in out and "port" not in out


def test_the_film_folder_is_served_to_this_program_only(tmp_path):
    (tmp_path / "film.json").write_text("{}", "utf-8")
    port = draw.serve(str(tmp_path))
    assert urllib.request.urlopen(f"http://127.0.0.1:{port}/film.json").read() == b"{}"
    with pytest.raises(urllib.error.HTTPError) as refused:
        urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/film.json", headers={"Host": f"elsewhere.example:{port}"}))
    assert refused.value.code == 403


# ---------- which clips are out of date ----------

def test_a_clip_is_out_of_date_when_anything_that_it_shows_has_changed(tmp_path):
    film(tmp_path, [{"id": "s01"}], [ONE])
    run("timing", "--film", tmp_path)
    for f in ("scenes", "images"):
        (tmp_path / f).mkdir()
    (tmp_path / "scenes" / "s01.js").write_text("SCENE(F => { F.add(F.image('/images/the app [1].jpeg', 0, 0, 9, 9)); for (const n of [1, 2]) F.add(F.image(`images/step ${n}.png`, 0, 0, 9, 9)) })", "utf-8")
    timeline, seen = json.loads((tmp_path / "timeline.json").read_text("utf-8")), []

    def changed():
        seen.append(draw.fingerprint(str(tmp_path), "s01", timeline))
        return seen[-1] not in seen[:-1]
    assert changed() and not changed()
    for name in ("the app [1].jpeg", "step 1.png", "step 2.png"):
        (tmp_path / "images" / name).write_bytes(b"first")
        assert changed(), name
        (tmp_path / "images" / name).write_bytes(b"second")
        assert changed(), name
    (tmp_path / "images" / "not shown.png").write_bytes(b"other")
    assert not changed()
    (tmp_path / "scenes" / "s01.py").write_text("from stage import *\nlaptop('pc', (0, 0), picture='images/screen.png')\n", "utf-8")
    assert changed()
    (tmp_path / "images" / "screen.png").write_bytes(b"a picture on a screen of the 3D scene")
    assert changed()
    (tmp_path / "scenes" / "s01.py").write_text("from stage import *\n", "utf-8")
    assert changed()
    settings = json.loads((tmp_path / "film.json").read_text("utf-8"))
    (tmp_path / "film.json").write_text(json.dumps({**settings, "colors": {"accent": "#0b7285"}}), "utf-8")
    assert changed()


# ---------- the whole film ----------

def test_a_very_short_voice_is_as_loud_as_the_others(tmp_path):
    """the meter needs 0.4 s of sound; a word of 0.35 s was raised by 50 dB, and nothing else could be heard in the film"""
    for name, seconds, loud in (("long", 3, .3), ("short", .35, .3), ("nothing", 1, 0)):
        tone(tmp_path / f"{name}.wav", [(seconds, loud)])
    assert join.voice_level(str(tmp_path / "short.wav")) == pytest.approx(join.voice_level(str(tmp_path / "long.wav")), abs=3)
    with pytest.raises(SystemExit) as e:
        join.voice_level(str(tmp_path / "nothing.wav"))
    assert "nothing is to be heard in" in str(e.value)



def whole_film(folder, picture):
    """a card of 1 s and a spoken scene, with clips made by ffmpeg in place of draw.py"""
    film(folder, [{"id": "title", "seconds": 1}, {"id": "s01"}], [ONE])
    tone(folder / "voice" / "s01-1.wav", [(3, .3)])
    run("timing", "--film", folder)
    (folder / "clips").mkdir()
    for name, s in json.loads((folder / "timeline.json").read_text("utf-8"))["scenes"].items():
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"{picture}s=1920x1080:r=30", "-frames:v", str(round(s["seconds"] * 30)), "-pix_fmt", "yuv420p",
                        "-preset", "ultrafast", str(folder / "clips" / f"{name}.mp4")], check=True)
    return folder


def test_join_and_check_a_film(tmp_path):
    whole_film(tmp_path, "testsrc2=")
    tone(tmp_path / "music.wav", [(4, .2)])
    out = run("join", "--film", tmp_path, "--music", tmp_path / "music.wav")
    assert "2 scenes, 1 voices" in out
    assert "AI 도구가 다르면," in (tmp_path / "out" / "film.srt").read_text("utf-8")
    assert "PASS 0 to fix" in run("check_film", "--film", tmp_path)
    # the same film against a plan in which the voice should come half a second later
    t = json.loads((tmp_path / "timeline.json").read_text("utf-8"))
    t["scenes"]["s01"]["lines"][0]["start"] += .3
    (tmp_path / "timeline.json").write_text(json.dumps(t), "utf-8")
    assert "s01-1 comes 0.30 s too early" in run("check_film", "--film", tmp_path, code=1)


def test_a_still_picture_under_a_voice_fails(tmp_path):
    whole_film(tmp_path, "color=c=white:")
    run("join", "--film", tmp_path)
    (tmp_path / "scenes").mkdir(exist_ok=True)
    (tmp_path / "scenes" / "s01.py").write_text("from stage import *", "utf-8")
    out = run("check_film", "--film", tmp_path, code=1)
    assert "still picture" in out and "while the voice says: 에이아이 도구가" in out
    assert "last picture" in out and "it is empty" in out
    assert "pictures below" in out and "scenes/s01.py has no pictures in under/s01/ yet" in out, "a 3D scene that was never rendered"


def test_join_stops_when_a_clip_or_a_voice_is_missing(tmp_path):
    whole_film(tmp_path, "testsrc2=")
    (tmp_path / "clips" / "title.mp4").unlink()
    (tmp_path / "voice" / "s01-1.wav").unlink()
    run("timing", "--film", tmp_path)
    out = run("join", "--film", tmp_path, code=1)
    assert "title: no clip" in out and "s01-1: no voice" in out


def test_a_film_in_which_nobody_speaks_is_joined_without_sound(tmp_path):
    whole_film(tmp_path, "testsrc2=")
    film(tmp_path, [{"id": "title", "seconds": 1}], [])
    run("timing", "--film", tmp_path)
    assert "no line has a voice. --silent makes a film without sound" in run("join", "--film", tmp_path, code=1)
    assert "without sound" in run("join", "--film", tmp_path, "--silent")


def test_a_voice_is_found_where_it_is():
    curve = [math.sin(i / 3) + math.sin(i / 7) + 2 for i in range(200)]
    alike, late = check_film.place(curve[50:120], [0.1] * 5 + curve, 50 * check_film.STEP)
    assert alike > .99 and late == pytest.approx(5 * check_film.STEP)


def test_a_sandbox_that_stops_the_browser_is_called_by_its_name(monkeypatch, tmp_path):
    """Chrome that is there but closes at once must not end in the advice to install it"""
    def browser(*messages):
        left = list(messages)

        class Play:
            class chromium:
                @staticmethod
                def launch(**how):
                    raise RuntimeError(left.pop(0))
        with pytest.raises(SystemExit) as e:
            draw.Scene(Play, 1, "s01")
        return str(e.value)
    gone = "BrowserType.launch: Executable doesn't exist at /somewhere/chrome-headless-shell\nmore"
    said = browser("BrowserType.launch: Target page, context or browser has been closed\nlogs", gone)
    assert "outside of the sandbox" in said and "Install" not in said
    said = browser("BrowserType.launch: Chromium distribution 'chrome' is not found at /Applications/Google Chrome.app", gone)
    assert "Install Chrome" in said and "sandbox" not in said

    def refused(*a, **k):
        raise PermissionError(1, "Operation not permitted")
    monkeypatch.setattr(draw.http.server, "ThreadingHTTPServer", refused)
    with pytest.raises(SystemExit) as e:
        draw.serve(str(tmp_path))
    assert "outside of the sandbox" in str(e.value)
