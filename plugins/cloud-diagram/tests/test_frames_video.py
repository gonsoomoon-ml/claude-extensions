"""2.5.0: target="video", frames (a figure built up one step a picture), phase bands, and the zone title check.

From a terminal demo video (2026-12-01): its figures, drawn at doc size, filled half of a 1920 x 1080 frame; its sequence
diagram was redrawn by hand as five pictures, one request more each; a zone title ran past its zone with no warning.
"""
import re
import subprocess
import sys

import pytest
from conftest import SCRIPTS, load_script

PYGEN = SCRIPTS / "pygen"
sys.path.insert(0, str(PYGEN))
import awsdiag  # noqa: E402
from awsdiag import Canvas  # noqa: E402

fz = load_script("finalize")


def warns(c: Canvas, word: str) -> list[str]:
    return [w for w in c.check() if w.startswith(word + " ")]


# ---- target="video" ----------------------------------------------------------------------------

def test_video_target_draws_slide_type_and_wants_a_16_by_9_canvas():
    c = Canvas(1024, 576, "v", "t", "d", target="video")
    assert (c.name_size, c.sub_size, c.label_size, c.border_w) == (18, 16, 16, 2)
    assert warns(c, "size") == []
    assert "not 16:9" in warns(Canvas(1024, 600, "v", "t", "d", target="video"), "size")[0]


def test_video_canvas_too_wide_for_28_px_names_is_flagged():
    issue = warns(Canvas(1600, 900, "v", "t", "d", target="video"), "size")
    assert len(issue) == 1 and "land at 22 px" in issue[0] and "within 1234 wide" in issue[0]


def test_doc_and_slide_canvases_are_not_checked_as_video():
    assert warns(Canvas(1600, 700, "d", "t", "d"), "size") == []


# ---- zone titles --------------------------------------------------------------------------------

def test_a_zone_title_wider_than_its_zone_is_flagged_and_a_wide_enough_zone_is_not():
    label = "Amazon ECS cluster (orders API)"
    narrow = Canvas(800, 400, "z", "t", "d")
    narrow.zone(40, 40, 200, 160, label, icon="ECS", color="#EC7211")
    issue = warns(narrow, "layout")
    assert len(issue) == 1 and "runs past its zone's right border" in issue[0]
    need = int(re.search(r">= (\d+)", issue[0]).group(1))
    wide = Canvas(800, 400, "z", "t", "d")
    wide.zone(40, 40, need, 160, label, icon="ECS", color="#EC7211")
    assert warns(wide, "layout") == []


# ---- frames -------------------------------------------------------------------------------------

def framed_canvas() -> Canvas:
    c = Canvas(1024, 576, "f", "t", "d", target="video")
    c.lifeline(100, 80, 500)
    c.lifeline(900, 80, 500)
    for k, y in ((1, 150), (2, 230), (3, 310)):
        c.path(c.hline(100, y, 900), style="link", frames=k)
        c.label(500, y - 10, f"request {k}", frames=k)
    c.phase(12, 100, 1000, 120, "On connect", frames=(1, 2))
    return c


def test_without_frames_the_figure_is_drawn_as_before():
    c = Canvas(400, 200, "plain", "t", "d")
    c.path(c.hline(10, 50, 300))
    c.label(150, 40, "call")
    assert "data-frame" not in c.svg() and c.frame_count == 0


def test_a_frame_draws_its_own_elements_fades_the_earlier_and_leaves_out_the_later():
    c = framed_canvas()
    assert c.frame_count == 3
    full, f2 = c.svg(), c.svg(frame=2)
    assert all(f">request {k}</text>" in full for k in (1, 2, 3)) and "opacity" not in full
    assert ">request 3</text>" not in f2, "a later frame is left out"
    assert re.search(r'<g data-frame="1-1" opacity="0\.28">[^<]*<path', f2), "an earlier frame is faint"
    assert '<g data-frame="2-2">' in f2, "the current frame is drawn as it is"
    assert '<g data-frame="1-2">' in f2 and '<g data-frame="1-2" opacity' in c.svg(frame=3), "a phase fades after its last frame"


def test_a_phase_title_paints_over_lifelines_on_a_mask():
    svg = framed_canvas().svg()
    assert svg.index(">On connect</text>") > svg.index('stroke-dasharray="4,4"'), "the title paints after the lifelines"
    assert 'font-weight="700"' in [l for l in svg.splitlines() if ">On connect</text>" in l][0]


@pytest.mark.parametrize("bad", [0, (3, 2), "1", True])
def test_bad_frames_are_refused(bad):
    c = Canvas(400, 200, "b", "t", "d")
    with pytest.raises(ValueError, match="frames"):
        c.path(c.hline(10, 50, 300), frames=bad)


def test_a_frame_outside_the_canvas_frames_is_refused():
    with pytest.raises(ValueError, match="outside"):
        framed_canvas().svg(frame=4)


def test_build_frames_writes_one_picture_a_frame_at_1920_by_1080(tmp_path):
    r = subprocess.run([sys.executable, str(PYGEN / "build.py"), str(PYGEN), "--out", str(tmp_path), "--only", "frames-example",
                        "--langs", "en", "--strict", "--frames"], capture_output=True, text=True)
    assert r.returncode == 0 and "WARN" not in r.stderr, r.stderr
    assert sorted(p.name for p in tmp_path.glob("*.svg")) == ["frames-example-en.svg"] + [f"frames-example-f{k}-en.svg" for k in range(1, 6)]
    for p in tmp_path.glob("*.svg"):
        assert fz.run_checks(p) == [], p.name
    pytest.importorskip("playwright")
    r = subprocess.run([sys.executable, str(PYGEN / "build.py"), str(PYGEN), "--out", str(tmp_path), "--only", "frames-example",
                        "--langs", "en", "--frames", "--png"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert fz.png_size(tmp_path / "frames-example-f3-en.png") == (1920, 1080)
