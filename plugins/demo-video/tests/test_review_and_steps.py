"""1.8.0: the scene-by-scene review, diagram builds ("steps"), the clip's flags file, "top_y" and the terminal row helpers.

From a terminal demo reviewed scene by scene on 2026-12-01 (see CHANGELOG.md 1.8.0). The reel test needs ffmpeg.
"""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
SCRIPTS = PLUGIN / "skills" / "recording-demo-videos" / "scripts"
sys.path.insert(0, str(SCRIPTS))

spec = importlib.util.spec_from_file_location("edit_demo", SCRIPTS / "edit_demo.py")
edit_demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(edit_demo)

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")


# ---------------------------------------------------------------- "top_y"

def test_top_y_moves_the_top_caption_and_resets_for_the_next_script():
    edit_demo.set_top_y(24)
    assert edit_demo.caption_y("top") == "24"
    assert edit_demo.caption_band("top")[0] == 24 - edit_demo.BEAT_BORDER
    assert edit_demo.caption_y(None).startswith("h-"), "the bottom caption does not move"
    edit_demo.story_layout({"beats": []}, [], start=0, end=10, speed=1)   # a script without "top_y"
    assert edit_demo.caption_y("top") == "120"


@pytest.mark.parametrize("bad", [5, 500, "24", True])
def test_top_y_out_of_range_is_refused(bad):
    with pytest.raises(SystemExit, match="top_y"):
        edit_demo.set_top_y(bad)
    edit_demo.set_top_y(None)


# ---------------------------------------------------------------- "steps"

def test_a_build_is_written_out_as_picture_segments():
    cfg = {"fade": 0.4, "segments": [
        {"image": "card.png", "seconds": 2},
        {"steps": ["s1.png", "s2.png", "s3.png"], "voices": ["v1.mp3", "v2.mp3", "v3.mp3"], "seconds": 1, "voice_at": 0.3}]}
    segs = edit_demo.expand_steps(cfg)["segments"]
    assert segs[0] == {"image": "card.png", "seconds": 2}
    s1, s2, s3 = segs[1:]
    assert s1 == {"image": "s1.png", "seconds": 1, "voice": "v1.mp3", "voice_at": 0.3, "fade_out": 0}
    assert s2 == {"image": "s2.png", "seconds": 1, "voice": "v2.mp3", "voice_at": 0, "fade_in": 0, "fade_out": 0,
                  "dissolve_from": "s1.png", "dissolve": edit_demo.STEP_DISSOLVE}
    assert s3["dissolve_from"] == "s2.png" and "fade_out" not in s3, "the build's own fade-out stays on its last picture"


def test_a_hard_cut_build_and_its_refusals():
    segs = edit_demo.expand_steps({"segments": [{"steps": ["a.png", "b.png"], "dissolve": 0}]})["segments"]
    assert "dissolve_from" not in segs[1] and segs[1]["fade_in"] == 0
    for bad, said in (({"steps": ["a.png"]}, "two or more"),
                      ({"steps": ["a.png", "b.png"], "voices": ["v.mp3"]}, "one voice a step"),
                      ({"steps": ["a.png", "b.png"], "voice": "v.mp3"}, "takes \"voices\""),
                      ({"steps": ["a.png", "b.png"], "seconds": 1, "dissolve": 2}, "dissolve")):
        with pytest.raises(SystemExit, match=said):
            edit_demo.expand_steps({"segments": [bad]})


@needs_ffmpeg
def test_a_build_dissolves_from_one_picture_into_the_next(tmp_path):
    from PIL import Image
    for name, colour in (("a.png", (0, 0, 0)), ("b.png", (240, 240, 240))):
        Image.new("RGB", (320, 180), colour).save(tmp_path / name)
    manifest = tmp_path / "reel.json"
    manifest.write_text(json.dumps({"fade": 0, "voice_tail": 0.2, "segments": [
        {"steps": [str(tmp_path / "a.png"), str(tmp_path / "b.png")], "seconds": 1, "dissolve": 0.5}]}))
    out = tmp_path / "reel.mp4"
    edit_demo.build_reel(manifest, out)

    def luma(t: float) -> float:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t}", "-i", str(out), "-frames:v", "1", "-vf", "scale=8:8",
                              "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
        return sum(raw) / len(raw)
    assert luma(0.5) < 30, "the first step is shown as it is"
    assert 60 < luma(1.25) < 200, "half way through the dissolve, the two pictures are mixed"
    assert luma(1.8) > 200, "the dissolve has ended on the second picture"
    plan = json.loads(out.with_suffix(".voice.json").read_text())
    assert [s["name"] for s in plan["segments"]] == ["a", "b"]


# ---------------------------------------------------------------- the clip's flags file, counted by the reel

def test_the_reel_warns_about_a_clip_cut_with_flags(tmp_path):
    clip, clean, unmeasured = tmp_path / "chB.mp4", tmp_path / "chA.mp4", tmp_path / "chC.mp4"
    clip.with_suffix(".flags.json").write_text(json.dumps(
        {"captions_measured": True, "boxes_measured": True, "captions": [{"beat": 3}], "boxes": [{"box": 1}, {"box": 2}]}))
    clean.with_suffix(".flags.json").write_text(json.dumps(
        {"captions_measured": True, "boxes_measured": True, "captions": [], "boxes": []}))
    unmeasured.with_suffix(".flags.json").write_text(json.dumps(
        {"captions_measured": False, "boxes_measured": True, "captions": [], "boxes": []}))
    segs = [{"src": clean, "name": "chA", "image": False}, {"src": clip, "name": "chB", "image": False},
            {"src": tmp_path / "card.png", "name": "card", "image": True}, {"src": unmeasured, "name": "chC", "image": False}]
    warnings = edit_demo.clip_flag_warnings(segs)
    assert warnings[0] == "segment 2 (chB): 1 caption(s) and 2 box(es) flagged when the clip was cut (chB.flags.json)"
    assert warnings[1].startswith("segment 4 (chC): its captions or boxes were not measured")
    assert len(warnings) == 2


def test_a_clip_without_a_script_leaves_no_stale_flags_file(tmp_path):
    out = tmp_path / "clip.mp4"
    out.with_suffix(".flags.json").write_text("{}")
    edit_demo.write_clip_flags(out, None, tmp_path / "raw.webm", None, None)
    assert not out.with_suffix(".flags.json").exists()


def test_a_scripted_clip_writes_its_flags_file(tmp_path):
    out = tmp_path / "clip.mp4"
    edit_demo.write_clip_flags(out, None, tmp_path / "raw.webm", {"beats": [{"at": 1, "text": "x"}]},
                               [{"beat": 1, "text": "x", "flags": ["covers"]}])
    report = json.loads(out.with_suffix(".flags.json").read_text())
    assert report["captions"][0]["flags"] == ["covers"] and report["boxes"] == [] and report["captions_measured"]


# ---------------------------------------------------------------- review

def test_review_joins_one_name_into_one_scene_and_keeps_each_build_step():
    check_spec = importlib.util.spec_from_file_location("check_demo", SCRIPTS / "check_demo.py")
    check_demo = importlib.util.module_from_spec(check_spec)
    check_spec.loader.exec_module(check_demo)
    plan = {"segments": [{"name": "card-intro", "start": 0, "seconds": 7.5}, {"name": "card-intro", "start": 7.5, "seconds": 7.4},
                         {"name": "chA", "start": 14.9, "seconds": 12, "window": [0, 12]},
                         {"name": "flow-step1", "start": 26.9, "seconds": 3}, {"name": "flow-step2", "start": 29.9, "seconds": 3}],
            "voices": [{"segment": 0, "file": "v/intro1.mp3"}, {"segment": 1, "file": "v/intro2.mp3"},
                       {"segment": 2, "file": "v/chA.mp3"}]}
    scenes = check_demo.review_scenes(plan)
    assert [s["name"] for s in scenes] == ["card-intro", "chA", "flow-step1", "flow-step2"]
    assert scenes[0]["end"] == pytest.approx(14.9) and scenes[0]["voices"] == [0, 1]
    assert scenes[1]["picture"] is False and scenes[2]["picture"] is True


# ---------------------------------------------------------------- terminal helpers

def test_term_helpers_handle_xterm_5_and_measure_rows():
    term = (SCRIPTS / "term.mjs").read_text()
    assert "t.options[k] = v" in term, "xterm 5 (ttyd 1.7.x) has no setOption"
    for name in ("export const rowBoxes", "export const sideNotes", "lineHeight", "padLeft"):
        assert name in term
    if shutil.which("node"):
        subprocess.run(["node", "--check", str(SCRIPTS / "term.mjs")], check=True)
