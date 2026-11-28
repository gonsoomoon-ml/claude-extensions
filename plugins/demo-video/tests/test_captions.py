"""Captions (1.7.0): the large look, what lies under a caption on the raw take, the rule that chooses a position, and
what the clip step says about it. Needs ffmpeg/ffprobe and Pillow."""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

PLUGIN = Path(__file__).resolve().parents[1]
SCRIPTS = PLUGIN / "skills" / "recording-demo-videos" / "scripts"
EDIT, CHECK = SCRIPTS / "edit_demo.py", SCRIPTS / "check_demo.py"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module     # captions.py imports edit_demo: both must be the one module
    spec.loader.exec_module(module)
    return module


edit_demo = sys.modules.get("edit_demo") or _load("edit_demo")
try:
    captions = sys.modules.get("captions") or _load("captions")
except FileNotFoundError:      # before Task 1: the tests below say so one by one
    captions = None

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
BLUE = (31, 111, 235)          # the caption box, 0x1f6feb
LONG = "Claude Code는 로그와 코드에서 재시도 횟수 제한이 없다는 원인을 찾습니다"   # 45 characters: two lines in the large look


def take(path: Path, filters: str = "", seconds: float = 10, camlog: list | None = None, rate: int = 30) -> Path:
    """A raw take of a grey page with ffmpeg filters on it. A camlog is written beside a .webm only when one is given."""
    vf = f"color=c=0x808080:size=1920x1080:rate={rate}:duration={seconds}" + (f",{filters}" if filters else "")
    codec = ["-c:v", "libvpx", "-b:v", "4M"] if path.suffix == ".webm" else ["-c:v", "libx264", "-crf", "18"]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", vf, *codec, "-pix_fmt", "yuv420p", str(path)], check=True)
    if camlog is not None:
        path.with_suffix("").with_suffix(".camlog.json").write_text(json.dumps({"log": camlog}))
    return path


def frame_of(video: Path, t: float) -> Image.Image:
    png = video.parent / f"{video.stem}-{t:.2f}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", str(png)], check=True)
    return Image.open(png).convert("RGB")


def near(pixel, colour, by: int = 40) -> bool:
    return all(abs(a - b) <= by for a, b in zip(pixel, colour))


BOX_ALPHA = float(edit_demo.BEAT_BOX.split("@")[1])


def blue_on_grey(pixel) -> bool:
    """The caption box (0x1f6feb at its opacity) drawn over the take's grey."""
    return near(pixel, tuple(round(BOX_ALPHA * c + (1 - BOX_ALPHA) * 128) for c in BLUE))


def clip(raw: Path, script: dict, out: Path, *more) -> subprocess.CompletedProcess:
    path = out.with_suffix(".json")
    path.write_text(json.dumps(script, ensure_ascii=False))
    return subprocess.run([sys.executable, str(EDIT), "clip", str(raw), "--script", str(path), "--out", str(out), *more],
                          capture_output=True, text=True)


# ---------------------------------------------------------------- the large look

def test_a_script_that_chooses_nothing_keeps_the_normal_caption_where_and_as_large_as_it_was():
    f = edit_demo.drawtext(Path("b.txt"), font="F", size=edit_demo.BEAT_SIZE, x="96", y=edit_demo.caption_y(None), start=1, end=3)
    assert "boxborderw=18" in f and "line_spacing" not in f and ":y=h-150:" in f and "fontsize=34" in f
    assert edit_demo.caption_band(None) == (912, 992) and edit_demo.caption_band("top") == (102, 182)


def test_the_caption_box_is_as_transparent_as_white_letters_on_a_white_page_allow():
    """The user asked for a box that hides less (2026-11-28). Measured on a light page and on a terminal: at 0.75 white
    letters on the box over a white page are still 3.1:1 (3:1 is the floor for large bold text); at 0.65 they are 2.6:1,
    and what lies under the box is not readable at any opacity that keeps the caption readable."""
    assert edit_demo.BEAT_BOX == "0x1f6feb@0.75"
    f = edit_demo.drawtext(Path("b.txt"), font="F", size=34, x="96", y="h-150", start=1, end=3)
    assert "boxcolor=0x1f6feb@0.75" in f
    def luminance(rgb):
        lin = [(c / 255 / 12.92) if c / 255 <= 0.03928 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    over_white = [BOX_ALPHA * c + (1 - BOX_ALPHA) * 255 for c in BLUE]
    assert 1.05 / (luminance(over_white) + 0.05) >= 3.0, "white letters against the box on a white page"


def test_the_large_look_keeps_the_box_edge_where_the_normal_one_is():
    # 44 px since the user saw the first sample at 54 px and asked for a slightly smaller caption (2026-11-28)
    assert edit_demo.caption_metrics("large") == (44, 20, 10) and edit_demo.caption_metrics("normal") == (34, 18, 0)
    assert edit_demo.caption_band(None, 1, "large") == (992 - 57 - 40, 992)        # one line: 57 px of text, 20 px border twice
    assert edit_demo.caption_band(None, 2, "large") == (992 - 124 - 40, 992)       # two lines: 57 + 10 + 57
    assert edit_demo.caption_band("top", 2, "large") == (102, 102 + 124 + 40)
    assert edit_demo.caption_y(None, 2, "large") == f"h-{1080 - (992 - 124 - 20)}" and edit_demo.caption_y("top", 2, "large") == "122"


def test_a_large_caption_is_one_line_when_it_fits_and_two_balanced_lines_when_not():
    assert captions.wrap("정책을 기록 모드로 겁니다") == ["정책을 기록 모드로 겁니다"]
    two = captions.wrap(LONG)
    assert two == ["Claude Code는 로그와 코드에서 재시도", "횟수 제한이 없다는 원인을 찾습니다"]
    assert max(captions.text_width(line, edit_demo.LARGE_SIZE) for line in two) <= 1100


def test_a_large_caption_that_needs_a_third_line_is_refused_with_a_length():
    with pytest.raises(SystemExit, match=r"about \d+ characters"):
        captions.wrap("가" * 60)                       # no space to break at
    with pytest.raises(SystemExit, match=r"about \d+ characters"):
        captions.wrap(" ".join(["가나다라마바사"] * 9))  # three lines' worth


def test_the_look_comes_from_the_script_or_the_option_and_they_may_not_differ():
    assert edit_demo.caption_look(None, None) == "normal" and edit_demo.caption_look({"captions": "large"}, None) == "large"
    assert edit_demo.caption_look(None, "large") == "large" and edit_demo.caption_look({"captions": "large"}, "large") == "large"
    with pytest.raises(SystemExit, match="captions"):
        edit_demo.caption_look({"captions": "large"}, "normal")
    with pytest.raises(SystemExit, match="huge"):
        edit_demo.caption_look({"captions": "huge"}, None)


def test_a_script_level_pos_is_the_default_of_its_beats():        # Review Focus 5
    log = [{"t": 1.0, "kind": "shot", "key": "a"}, {"t": 9.0, "kind": "shot", "key": "b"}]
    beats = [{"at": "shot:a", "text": "one"}, {"at": "shot:b", "text": "two", "pos": "bottom"}]
    layout = edit_demo.beat_layout(beats, log, start=0, end=20, speed=1, title=None, pos="top")
    assert [item["pos"] for item in layout] == ["top", "bottom"] and [item["lines"] for item in layout] == [["one"], ["two"]]
    plain = edit_demo.beat_layout(beats, log, start=0, end=20, speed=1, title=None)
    assert [item["pos"] for item in plain] == ["bottom", "bottom"]


def test_a_box_under_a_two_line_large_caption_is_refused():
    log = [{"t": 1.0, "kind": "shot", "key": "a"}]
    beat = {"at": "shot:a", "text": "x", "box": [400, 800, 400, 60], "box_delay": 2.0}   # clear of the normal band (912-992), inside the two-line large one (828-992)
    edit_demo.beat_layout([beat], log, start=0, end=20, speed=1, title=None)
    with pytest.raises(SystemExit, match="crosses the caption band"):
        edit_demo.beat_layout([beat], log, start=0, end=20, speed=1, title=None, look="large", wrap=lambda text: ["x", "y"])


@needs_ffmpeg
def test_a_clip_draws_a_long_caption_large_and_in_two_lines(tmp_path):
    raw = take(tmp_path / "t.webm", seconds=6, camlog=[{"t": 0.5, "kind": "shot", "key": "hero"}])
    script = {"captions": "large", "speed": 1, "start": 0, "beats": [{"at": 1.0, "text": LONG}]}
    run = clip(raw, script, tmp_path / "large.mp4")
    assert run.returncode == 0, run.stderr
    assert "caption 1: two lines" in run.stderr
    shown = frame_of(tmp_path / "large.mp4", 3.0)
    assert blue_on_grey(shown.getpixel((80, 880))), "the box's left border, inside the two-line band (828-992)"
    assert near(shown.getpixel((80, 800)), (128, 128, 128)), "and nothing above it"
    other = clip(raw, script, tmp_path / "clash.mp4", "--captions", "normal")
    assert other.returncode != 0 and "captions" in other.stderr


@needs_ffmpeg
def test_a_clip_without_a_look_draws_the_caption_as_before(tmp_path):
    raw = take(tmp_path / "t.webm", seconds=6, camlog=[{"t": 0.5, "kind": "shot", "key": "hero"}])
    run = clip(raw, {"speed": 1, "start": 0, "beats": [{"at": 1.0, "text": LONG}]}, tmp_path / "normal.mp4")
    assert run.returncode == 0, run.stderr
    assert "two lines" not in run.stderr and "one line" not in run.stderr
    shown = frame_of(tmp_path / "normal.mp4", 3.0)
    assert blue_on_grey(shown.getpixel((84, 950))) and near(shown.getpixel((84, 890)), (128, 128, 128)), "one line in the band 912-992"


# ---------------------------------------------------------------- what lies under a caption

CAP = "a caption of some length"
FONT = edit_demo.FONT_BOLD
WORDS = "lorem ipsum dolor sit amet consectetur"


def lines_low(enable: str = "") -> str:
    """Three lines of small white text in the lower caption band (y 912-992), nothing in the upper one."""
    on = f":enable='{enable}'" if enable else ""
    return ",".join(f"drawtext=fontfile={FONT}:text='{WORDS}':fontsize=18:fontcolor=white:x=100:y={y}{on}" for y in (920, 944, 968))


TEXT_LOW = lines_low()
TEXT_LATE = lines_low("gte(t,8.5)")
CHANGING_LOW = "drawbox=x=100:y=915:w=700:h=70:color=white:t=fill:enable='gte(t,4)'"


def check(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(CHECK), *map(str, args)], capture_output=True, text=True)


def report(tmp_path: Path, raw: Path, script: dict, name: str = "s") -> tuple[subprocess.CompletedProcess, dict]:
    path, out = tmp_path / f"{name}.json", tmp_path / f"{name}.captions.json"
    path.write_text(json.dumps(script, ensure_ascii=False))
    run = check("captions", path, "--raw", raw, "--out", out)
    return run, json.loads(out.read_text()) if out.exists() else {}


def beat_script(*beats, **more) -> dict:
    return {"start": 0, "speed": 1, "beats": list(beats), **more}


@needs_ffmpeg
def test_cover_tells_text_from_a_flat_band(tmp_path):
    im = frame_of(take(tmp_path / "t.webm", TEXT_LOW, seconds=4), 2.0)
    low, top = captions.caption_rect([CAP], "bottom", "normal"), captions.caption_rect([CAP], "top", "normal")
    assert low[1] == 912 and low[3] == 80 and top[1] == 102 and low[0] == 96 - 18, "the box with its border"
    assert captions.cover(im, low) > 3 and captions.cover(im, top) < 0.2


@needs_ffmpeg
def test_change_tells_a_band_that_changed_from_one_that_did_not(tmp_path):
    raw = take(tmp_path / "t.webm", CHANGING_LOW, seconds=6)
    a, b = frame_of(raw, 3.0), frame_of(raw, 5.0)
    low, top = captions.caption_rect([CAP], "bottom", "normal"), captions.caption_rect([CAP], "top", "normal")
    assert captions.change(a, b, low) > 30 and captions.change(a, b, top) < 0.5 and captions.change(a, a, low) == 0


def test_a_caption_wider_than_the_frame_is_measured_on_what_the_frame_holds():
    x, y, w, h = captions.caption_rect(["가" * 80], "bottom", "normal")
    assert x == 78 and x + w == 1920 and (y, h) == (912, 80)


def test_the_pointer_is_where_the_last_press_that_reached_put_it():
    log = [{"t": 2.0, "kind": "tap", "point": [500, 950]}, {"t": 4.0, "kind": "hover", "point": [900, 100], "outside": True},
           {"t": 6.0, "kind": "tap", "point": [300, 140]}]
    assert captions.pointer_place(log, 1.0) is None and captions.pointer_place(log, 5.0) == (500, 950)
    assert captions.pointer_place(log, 6.5) == (300, 140)


@needs_ffmpeg
def test_the_report_flags_a_caption_that_lies_on_text_and_not_one_moved_off_it(tmp_path):
    raw = take(tmp_path / "t.webm", TEXT_LOW, camlog=[])
    run, low = report(tmp_path, raw, beat_script({"at": 1.0, "text": CAP}))
    assert run.returncode == 0, run.stderr
    summary = json.loads(run.stdout.strip().splitlines()[-1])
    assert summary["captions"] == 1 and summary["flagged"] == 1
    (c,) = low["captions"]
    assert c["flags"] == ["covers"] and c["pos"] == "bottom" and c["other"]["cover"] < 0.2 < 3 < c["cover"]
    assert c["rect"][:2] == [78, 912] and c["beat"] == 1 and c["text"] == CAP and low["look"] == "normal" and low["frame"] == [1920, 1080]
    assert c["clip"][0] == 1.0 and c["raw"][0] == 1.0
    run, top = report(tmp_path, raw, beat_script({"at": 1.0, "text": CAP, "pos": "top"}), "top")
    (c,) = top["captions"]
    assert c["flags"] == [] and c["pos"] == "top" and c["rect"][1] == 102 and c["other"]["cover"] > 3, "the text it avoids is in the other band"


@needs_ffmpeg
def test_the_report_flags_a_caption_over_what_appears_while_it_shows(tmp_path):
    raw = take(tmp_path / "t.webm", CHANGING_LOW, camlog=[])
    run, got = report(tmp_path, raw, beat_script({"at": 3.6, "text": CAP}))
    assert run.returncode == 0, run.stderr
    (c,) = got["captions"]
    assert "changing" in c["flags"] and c["change"] > 30 and c["other"]["change"] < 0.5


@needs_ffmpeg
@pytest.mark.parametrize("outside", [False, True])
def test_the_report_knows_the_pointer_and_the_pressed_element_from_the_camlog(tmp_path, outside):
    tap = {"t": 2.0, "kind": "tap", "key": "go", "point": [300, 950], "rect": [250, 930, 200, 40], **({"outside": True} if outside else {})}
    raw = take(tmp_path / "t.webm", camlog=[tap])
    run, got = report(tmp_path, raw, beat_script({"at": 1.0, "text": CAP}))
    assert run.returncode == 0, run.stderr
    flags = got["captions"][0]["flags"]
    assert ("pointer" in flags, "pressed" in flags) == ((False, False) if outside else (True, True))


@needs_ffmpeg
def test_a_held_caption_is_measured_to_the_clips_last_frame(tmp_path):
    raw = take(tmp_path / "t.webm", TEXT_LATE, camlog=[])
    run, held = report(tmp_path, raw, beat_script({"at": 1.0, "text": CAP, "hold": True}, end=9.5), "held")
    assert run.returncode == 0, run.stderr
    assert held["captions"][0]["clip"][1] == 9.5 and "covers" in held["captions"][0]["flags"], "the text that came at 8.5 s"
    run, free = report(tmp_path, raw, beat_script({"at": 1.0, "text": CAP}, end=9.5), "free")
    assert free["captions"][0]["clip"][1] == 8.0 and free["captions"][0]["flags"] == [], "a caption that ended before it"


@needs_ffmpeg
def test_a_recording_without_a_camlog_is_measured_from_its_pixels_alone(tmp_path):        # Review Focus 1
    raw = take(tmp_path / "screen.mp4", TEXT_LOW)
    run, got = report(tmp_path, raw, beat_script({"at": 1.0, "text": CAP}))
    assert run.returncode == 0, run.stderr
    assert got["captions"][0]["flags"] == ["covers"] and isinstance(got["captions"][0]["change"], (int, float))


@needs_ffmpeg
def test_a_caption_that_shows_only_while_the_camera_moves_has_no_change_to_report(tmp_path):   # Review Focus 2
    shot = {"t": 1.0, "kind": "shot", "key": "a", "camera": {"x": 0, "y": 0, "k": 1}, "move": 3.0}   # the camera moves until 4.0 s; the caption ends at 2.5 s
    raw = take(tmp_path / "t.webm", CHANGING_LOW.replace("gte(t,4)", "gte(t,1.5)"), camlog=[shot])
    run, got = report(tmp_path, raw, beat_script({"at": "shot:a", "text": CAP, "dur": 1.2}))
    assert run.returncode == 0, run.stderr
    (c,) = got["captions"]
    assert c["change"] is None and "changing" not in c["flags"] and c["other"]["change"] is None


@needs_ffmpeg
def test_the_report_refuses_a_script_the_clip_step_refuses(tmp_path):
    raw = take(tmp_path / "t.webm", camlog=[])
    run, got = report(tmp_path, raw, beat_script({"at": 1.0, "text": CAP, "box": [400, 920, 400, 40]}))
    assert run.returncode == 1 and "crosses the caption band" in run.stderr and got == {}


@needs_ffmpeg
def test_a_camera_move_while_a_caption_shows_is_not_a_change_under_it(tmp_path):
    """Found on the sixty captions of a finished video (2026-11-28): a caption that stays through the next shot was
    compared across the camera's move, so the whole frame counted as changed under it."""
    log = [{"t": 0.2, "kind": "shot", "key": "a", "camera": {"x": 0, "y": 0, "k": 1}, "move": 0.3},
           {"t": 4.0, "kind": "shot", "key": "b", "camera": {"x": 0, "y": 400, "k": 1}}]          # the camera moves from 4.0 to 5.4 s
    raw = take(tmp_path / "t.webm", CHANGING_LOW.replace("gte(t,4)", "gte(t,4.5)"), camlog=log)  # what the new view shows there
    run, got = report(tmp_path, raw, beat_script({"at": 1.0, "text": CAP, "dur": 7}))
    assert run.returncode == 0, run.stderr
    (c,) = got["captions"]
    assert c["clip"] == [1.0, 8.0], "the caption outlives the move"
    assert c["change"] < 1 and "changing" not in c["flags"], "each view is compared with itself only"


def test_the_baselines_are_the_ones_the_table_gave():
    """superpowers/notes/demo-video-1.7.0-caption-table.md: sixty captions of a finished video, labelled by eye."""
    assert (captions.COVER_LINE, captions.CHANGE_LINE, captions.STEP, captions.BEFORE) == (1.0, 5.0, 40, 0.5)


# ---------------------------------------------------------------- the clip step says which captions cover

def without_pillow(raw: Path, script: dict, out: Path) -> subprocess.CompletedProcess:
    """The clip step run by a Python that has no Pillow."""
    path = out.with_suffix(".json")
    path.write_text(json.dumps(script, ensure_ascii=False))
    argv = ["edit_demo.py", "clip", str(raw), "--script", str(path), "--out", str(out)]
    code = f"import sys, runpy; sys.modules['PIL'] = None; sys.argv = {argv!r}; runpy.run_path({str(EDIT)!r}, run_name='__main__')"
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)


@needs_ffmpeg
def test_the_clip_step_names_a_caption_that_lies_on_text_and_leaves_it_where_it_is(tmp_path):
    raw = take(tmp_path / "t.webm", TEXT_LOW, seconds=6, camlog=[])
    run = clip(raw, beat_script({"at": 1.0, "text": CAP}), tmp_path / "low.mp4")
    assert run.returncode == 0, run.stderr
    assert "clip: caption 1 flagged: covers (bottom: text " in run.stderr and repr(CAP) in run.stderr
    assert blue_on_grey(frame_of(tmp_path / "low.mp4", 3.0).getpixel((84, 950))), "the caption is not moved"
    plain = clip(take(tmp_path / "p.webm", seconds=6, camlog=[]), beat_script({"at": 1.0, "text": CAP}), tmp_path / "plain.mp4")
    assert plain.returncode == 0 and "flagged" not in plain.stderr and "not measured" not in plain.stderr


@needs_ffmpeg
def test_without_pillow_a_clip_is_cut_as_before_and_says_its_captions_were_not_measured(tmp_path):
    raw = take(tmp_path / "t.webm", TEXT_LOW, seconds=6, camlog=[])
    script = beat_script({"at": 1.0, "text": CAP})
    bare = without_pillow(raw, script, tmp_path / "bare.mp4")
    assert bare.returncode == 0, bare.stderr
    assert "clip: captions not measured (Pillow is not installed)" in bare.stderr and "flagged" not in bare.stderr
    full = clip(raw, script, tmp_path / "full.mp4")
    a, b = frame_of(tmp_path / "bare.mp4", 3.0), frame_of(tmp_path / "full.mp4", 3.0)
    assert a.getpixel((84, 950)) == b.getpixel((84, 950)) and blue_on_grey(a.getpixel((84, 950))), "the same clip either way"
    filters = lambda run: next(line for line in run.stderr.splitlines() if line.startswith("+ ffmpeg")).split(" -vf ")[1].split(" -c:v ")[0]
    strip = lambda text: __import__("re").sub(r"/[^ :']*/beat0\.txt", "beat0.txt", text)
    assert strip(filters(bare)) == strip(filters(full)), "and the same filter string"


@needs_ffmpeg
def test_without_pillow_the_large_look_stops_and_says_what_to_install(tmp_path):
    raw = take(tmp_path / "t.webm", seconds=6, camlog=[])
    run = without_pillow(raw, beat_script({"at": 1.0, "text": CAP}, captions="large"), tmp_path / "large.mp4")
    assert run.returncode != 0 and "Pillow" in run.stderr and "pip install pillow" in run.stderr
    assert not (tmp_path / "large.mp4").exists()


@needs_ffmpeg
@pytest.mark.parametrize("error", [SystemExit("cannot read a frame of the take"), KeyError("rect"), AttributeError("getlength")])
def test_a_take_that_cannot_be_measured_is_still_cut(tmp_path, monkeypatch, capsys, error):
    """The warning is advice: whatever goes wrong in it (a frame that cannot be read, a camlog of another shape, an
    older Pillow) must not cost a clip that 1.6.0 cut."""
    raw = take(tmp_path / "t.webm", seconds=6, camlog=[])
    script = tmp_path / "s.json"
    script.write_text(json.dumps(beat_script({"at": 1.0, "text": CAP})))
    def broken(*args, **kwargs):
        raise error
    monkeypatch.setattr(captions, "measure", broken)
    edit_demo.build_clip(raw, tmp_path / "out.mp4", None, None, None, None, True, None, script)
    assert (tmp_path / "out.mp4").exists() and "clip: captions not measured" in capsys.readouterr().err


def test_a_pos_that_is_not_top_is_the_lower_position_as_before():
    """"pos": "auto" was built and measured against sixty captions set by eye and is not in 1.7.0: like any value
    that is not "top" it is the lower position, and a box under it is refused."""
    log = [{"t": 1.0, "kind": "shot", "key": "a"}]
    (item,) = edit_demo.beat_layout([{"at": "shot:a", "text": "x", "pos": "auto"}], log, start=0, end=20, speed=1, title=None)
    assert item["pos"] == "bottom"
    with pytest.raises(SystemExit, match="crosses the caption band"):
        edit_demo.beat_layout([{"at": "shot:a", "text": "x", "pos": "auto", "box": [400, 920, 400, 40], "box_delay": 2.0}], log,
                              start=0, end=20, speed=1, title=None)
    assert not hasattr(captions, "choose")


# ---------------------------------------------------------------- found by the review of the whole change

@needs_ffmpeg
def test_a_clip_is_cut_by_a_module_loaded_by_its_path_alone(tmp_path):
    """edit_demo.py loaded from its file and registered nowhere (as a build script or a test may load it) cuts a clip."""
    raw = take(tmp_path / "t.webm", TEXT_LOW, seconds=6, camlog=[])
    script = tmp_path / "s.json"
    script.write_text(json.dumps(beat_script({"at": 1.0, "text": CAP})))
    code = f"""
import importlib.util, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("edit_demo", {str(EDIT)!r})
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
assert "edit_demo" not in sys.modules
module.build_clip(Path({str(raw)!r}), Path({str(tmp_path / "o.mp4")!r}), None, None, None, None, True, None, Path({str(script)!r}))
"""
    run = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=tmp_path)
    assert run.returncode == 0, run.stderr[-600:]
    assert (tmp_path / "o.mp4").exists() and "caption 1 flagged: covers" in run.stderr


@needs_ffmpeg
def test_the_checks_lay_captions_out_as_the_clip_step_does(tmp_path):
    """boxes and brief refuse what the clip step refuses and nothing else: they must know the script's own "pos" and
    its caption look."""
    raw = take(tmp_path / "t.webm", seconds=6, camlog=[])
    def runs(script: dict, name: str):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(script, ensure_ascii=False))
        return (clip(raw, script, tmp_path / f"{name}.mp4"), check("boxes", path, "--raw", raw, "--out", tmp_path / f"{name}.boxes.json"),
                check("brief", raw, "--script", path, "--out", tmp_path / f"brief-{name}"))
    # every caption at the top: a box in the lower band is under no caption
    for run in runs(beat_script({"at": 1.0, "text": CAP, "box": [400, 920, 400, 40]}, pos="top"), "top"):
        assert run.returncode == 0, run.stderr[-400:]
    # the large look's two lines reach up to y 828: a box from y 800 to 860 lies under the caption
    for run in runs(beat_script({"at": 1.0, "text": LONG, "box": [400, 800, 400, 60]}, captions="large"), "large"):
        assert run.returncode != 0 and "crosses the caption band" in run.stderr, run.stderr[-400:]


@needs_ffmpeg
def test_a_held_caption_is_measured_on_the_last_frame_the_take_has(tmp_path):
    """At speed 1 on a 25 fps take (what a browser records) the caption's last moment lay after the last frame, the
    report stopped and the clip step lost every caption's warning."""
    raw = take(tmp_path / "t.webm", TEXT_LOW, seconds=6, camlog=[], rate=25)
    script = beat_script({"at": 1.0, "text": CAP, "hold": True})          # held to the take's end
    run, got = report(tmp_path, raw, script)
    assert run.returncode == 0, run.stderr
    assert got["captions"][0]["flags"] == ["covers"] and got["captions"][0]["clip"][1] == 6.0
    cut = clip(raw, script, tmp_path / "held.mp4")
    assert cut.returncode == 0 and "caption 1 flagged: covers" in cut.stderr and "not measured" not in cut.stderr


@needs_ffmpeg
def test_a_recording_whose_sound_outlasts_its_picture_is_measured_on_its_picture(tmp_path):
    raw = tmp_path / "screen.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x808080:size=1920x1080:rate=30:duration=6,{TEXT_LOW}",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=8", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", str(raw)], check=True)
    cut = clip(raw, beat_script({"at": 1.0, "text": CAP, "hold": True}), tmp_path / "long-sound.mp4")
    assert cut.returncode == 0, cut.stderr[-400:]
    assert "caption 1 flagged: covers" in cut.stderr and "not measured" not in cut.stderr


@needs_ffmpeg
def test_one_caption_that_cannot_be_read_does_not_cost_the_others(tmp_path):
    raw = take(tmp_path / "t.webm", TEXT_LOW, seconds=8, camlog=[])
    layout = edit_demo.beat_layout([{"at": 1.0, "text": CAP, "dur": 2}, {"at": 4.0, "text": CAP, "dur": 2}], [], start=0, end=8, speed=1, title=None)
    def frame(t):
        if t > 3.5:
            raise SystemExit("cannot read a frame of the take")
        return captions.take_frame(raw, t)
    rows = captions.measure(raw, layout, [], start=0, speed=1, frame=frame)
    assert [r["beat"] for r in rows] == [1] and rows[0]["bands"]["bottom"]["cover"] > 3
