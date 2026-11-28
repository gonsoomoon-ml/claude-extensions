"""edit_demo.py subtitles (1.7.0): the voice of a narrated reel as a SubRip file, one cue a sentence, timed by the
pauses in each voice file. Needs ffmpeg/ffprobe."""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
SCRIPTS = PLUGIN / "skills" / "recording-demo-videos" / "scripts"
EDIT = SCRIPTS / "edit_demo.py"

spec = importlib.util.spec_from_file_location("edit_demo_subtitles", EDIT)
edit_demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(edit_demo)

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
TIME = re.compile(r"(\d\d):(\d\d):(\d\d),(\d\d\d)")


def voice(path: Path, bursts: list[tuple[float, float]], length: float) -> Path:
    """A voice file: a tone during each (start, end) of `bursts`, silence elsewhere, `length` s long."""
    on = "+".join(f"between(t,{a},{b})" for a, b in bursts)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"aevalsrc='0.5*sin(2*PI*440*t)*({on})':s=24000:d={length}",
                    "-ac", "1", str(path)], check=True)
    return path


def cli(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(EDIT), "subtitles", *map(str, args)], capture_output=True, text=True)


def seconds(stamp: str) -> float:
    h, m, s, ms = map(int, TIME.fullmatch(stamp).groups())
    return h * 3600 + m * 60 + s + ms / 1000


def cues(path: Path) -> list[tuple[int, float, float, str]]:
    found = []
    for block in path.read_text(encoding="utf-8").strip().split("\n\n"):
        number, times, *text = block.split("\n")
        start, arrow, end = times.split(" ")
        assert arrow == "-->"
        found.append((int(number), seconds(start), seconds(end), "\n".join(text)))
    return found


# ---------------------------------------------------------------- the parts

def test_sentences_split_after_a_full_stop_and_a_space_only():                 # Review Focus 3
    assert edit_demo.sentences("버전 2.3.0을 올립니다. 심사가 끝났습니까? 네!") == ["버전 2.3.0을 올립니다.", "심사가 끝났습니까?", "네!"]
    assert edit_demo.sentences("끝에 마침표가 없는 한 문장") == ["끝에 마침표가 없는 한 문장"]
    assert edit_demo.sentences("  앞뒤의 빈칸은 없습니다.  \n 줄이 바뀌어도 나눕니다. ") == ["앞뒤의 빈칸은 없습니다.", "줄이 바뀌어도 나눕니다."]


def test_cues_follow_the_pauses_when_there_is_one_stretch_of_speech_a_sentence():
    times, by_pauses = edit_demo.cue_times([(0.3, 1.3), (1.9, 3.4)], ["하나입니다.", "둘입니다."])
    assert by_pauses and times == [(0.3, 1.3), (1.9, 3.4)]


def test_cues_share_the_sound_by_characters_when_the_pauses_do_not_match():
    times, by_pauses = edit_demo.cue_times([(0.5, 4.5)], ["가나다라.", "마바사아자차카타파하가나."])     # 4 and 12 letters: 1 s and 3 s
    assert not by_pauses and times[0] == (0.5, pytest.approx(1.5, abs=0.01)) and times[1] == (pytest.approx(1.5, abs=0.01), 4.5)
    times, by_pauses = edit_demo.cue_times([(0.5, 1.5), (2.0, 3.0), (3.5, 4.5)], ["가나다라.", "마바사아."])      # three stretches, two sentences
    assert not by_pauses and times == [(0.5, pytest.approx(2.5, abs=0.01)), (pytest.approx(2.5, abs=0.01), 4.5)]


def test_srt_time_is_hours_minutes_seconds_and_milliseconds():
    assert edit_demo.srt_time(3723.0456) == "01:02:03,046" and edit_demo.srt_time(0) == "00:00:00,000"
    assert edit_demo.srt_time(59.9996) == "00:01:00,000"


# ---------------------------------------------------------------- the command

@pytest.fixture
def reel(tmp_path):
    """A plan of three voices (two share their clip's name), the voice files, and the lines file."""
    voices = tmp_path / "voice"
    voices.mkdir()
    intro = voice(voices / "intro.mp3", [(0.3, 1.3), (1.9, 3.4)], 3.7)
    rec = voice(voices / "rec.mp3", [(0.2, 1.2)], 1.5)
    gone = voice(voices / "gone-line.mp3", [(0.2, 1.2)], 1.5)
    plan = tmp_path / "reel.voice.json"
    plan.write_text(json.dumps({"segments": [], "voices": [
        {"segment": 0, "name": "clip-a", "file": str(intro), "start": 10.0, "end": 13.7},
        {"segment": 1, "name": "clip-a", "file": str(rec), "start": 14.5, "end": 16.0},
        {"segment": 2, "name": "clip-b", "file": str(gone), "start": 17.0, "end": 18.5}]}))
    lines = tmp_path / "lines.json"
    lines.write_text(json.dumps({"intro": "하나입니다. 둘입니다.", "rec": {"audio": "rec.mp3"}}, ensure_ascii=False), encoding="utf-8")
    return plan, lines, intro


@needs_ffmpeg
def test_subtitles_writes_one_cue_a_sentence_at_the_voices_own_pauses(tmp_path, reel):
    plan, lines, _ = reel
    out = tmp_path / "reel.srt"
    run = cli(plan, "--lines", lines, "--out", out)
    assert run.returncode == 0, run.stderr
    said = json.loads(run.stdout.strip().splitlines()[-1])
    assert {k: said[k] for k in ("cues", "voices", "by_pauses", "by_share", "skipped")} == \
        {"cues": 2, "voices": 1, "by_pauses": 1, "by_share": 0, "skipped": ["rec", "gone-line"]}
    assert "rec" in run.stderr and "gone-line" in run.stderr and "no text" in run.stderr and "no line" in run.stderr
    found = cues(out)
    assert [(n, text) for n, _, _, text in found] == [(1, "하나입니다."), (2, "둘입니다.")]
    assert found[0][1] == pytest.approx(10.3, abs=0.06) and found[0][2] == pytest.approx(11.3, abs=0.06)
    assert found[1][1] == pytest.approx(11.9, abs=0.06) and found[1][2] == pytest.approx(13.4, abs=0.06)
    assert out.read_bytes().decode("utf-8").endswith("둘입니다.\n") and b"\r" not in out.read_bytes()
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,codec_type", "-of", "csv=p=0", str(out)],
                           capture_output=True, text=True)
    assert probe.stdout.strip() == "subrip,subtitle", probe.stderr


@needs_ffmpeg
def test_cues_do_not_overlap_and_run_in_time_order(tmp_path):
    voices = tmp_path / "voice"
    voices.mkdir()
    a, b = voice(voices / "a.mp3", [(0.2, 2.2)], 2.5), voice(voices / "b.mp3", [(0.2, 1.2)], 1.5)
    plan = tmp_path / "reel.voice.json"      # the second voice is planned 0.5 s before the first one's sound ends
    plan.write_text(json.dumps({"voices": [{"segment": 1, "name": "y", "file": str(b), "start": 1.5, "end": 3.0},
                                           {"segment": 0, "name": "x", "file": str(a), "start": 0.0, "end": 2.5}]}))
    lines = tmp_path / "lines.json"
    lines.write_text(json.dumps({"a": "처음입니다.", "b": "다음입니다."}, ensure_ascii=False), encoding="utf-8")
    run = cli(plan, "--lines", lines, "--out", tmp_path / "o.srt")
    assert run.returncode == 0, run.stderr
    (n1, s1, e1, t1), (n2, s2, e2, t2) = cues(tmp_path / "o.srt")
    assert (n1, t1, n2, t2) == (1, "처음입니다.", 2, "다음입니다.") and s1 < e1 <= s2 < e2, "the earlier cue ends where the later one starts"


@needs_ffmpeg
def test_a_voice_file_that_is_gone_stops_subtitles_and_nothing_is_written(tmp_path, reel):      # Review Focus 4
    plan, lines, intro = reel
    intro.unlink()
    out = tmp_path / "reel.srt"
    run = cli(plan, "--lines", lines, "--out", out)
    assert run.returncode == 1 and "intro.mp3" in run.stderr and len(run.stderr.strip().splitlines()) <= 3
    assert not out.exists()


@needs_ffmpeg
@pytest.mark.parametrize("plan_text, lines_text, word", [
    ('{"segments": []}', '{"a": "x."}', "voices"),
    ('{"voices": []}', '["x."]', "lines"),
    ("not json", '{"a": "x."}', "plan"),
])
def test_wrongly_shaped_input_stops_with_one_line(tmp_path, plan_text, lines_text, word):
    plan, lines = tmp_path / "p.json", tmp_path / "l.json"
    plan.write_text(plan_text)
    lines.write_text(lines_text)
    run = cli(plan, "--lines", lines, "--out", tmp_path / "o.srt")
    assert run.returncode == 1 and word in run.stderr and "Traceback" not in run.stderr
    assert not (tmp_path / "o.srt").exists()
