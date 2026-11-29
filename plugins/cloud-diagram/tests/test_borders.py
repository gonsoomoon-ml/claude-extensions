"""2.4.1 border lines: every box has a border a reader can see, at a weight that survives a slide."""
import re
import sys

import pytest
from conftest import SCRIPTS

PYGEN = SCRIPTS / "pygen"
sys.path.insert(0, str(PYGEN))
import awsdiag  # noqa: E402
from awsdiag import Canvas  # noqa: E402


def rects(svg: str, *needles: str) -> list[str]:
    """Every <rect .../> element of the SVG that contains all needles (several rects may share one line)."""
    return [r for r in re.findall(r"<rect [^>]*/>", svg) if all(n in r for n in needles)]


def attr(el: str, name: str) -> str:
    return el.split(f'{name}="')[1].split('"')[0]


# ---- zones --------------------------------------------------------------------------------------

def test_generic_zone_border_is_a_solid_opaque_line():
    """The old generic zone drew rgba(35,47,62,0.12) at 0.8 px: on a slide the box had no visible edge."""
    c = Canvas(600, 300, "t", "T", "D", "en")
    c.zone(40, 40, 300, 200, "Customer IdP", kind="generic")
    zone = rects(c.svg(), 'width="300"', 'height="200"')
    assert len(zone) == 1
    assert attr(zone[0], "stroke") == awsdiag.SOFT and float(attr(zone[0], "stroke-width")) >= 1
    assert "stroke-dasharray" not in zone[0]


def test_generic_zone_takes_a_border_color():
    c = Canvas(600, 300, "t", "T", "D", "en")
    c.zone(40, 40, 300, 200, "Amazon EKS", kind="generic", icon="EKS", color="#ED7100")
    assert attr(rects(c.svg(), 'width="300"', 'height="200"')[0], "stroke") == "#ED7100"


@pytest.mark.parametrize("bad", ["orange", "#ED71", "ED7100"])
def test_generic_zone_border_color_must_be_rrggbb(bad):
    c = Canvas(600, 300, "t", "T", "D", "en")
    with pytest.raises(ValueError, match="#RRGGBB"):
        c.zone(40, 40, 300, 200, "Zone", kind="generic", color=bad)


def test_aws_group_zone_keeps_its_identity_color_and_rejects_another():
    c = Canvas(600, 300, "t", "T", "D", "en")
    with pytest.raises(ValueError, match="identity"):
        c.zone(40, 40, 300, 200, "VPC", kind="vpc", color="#ED7100")


@pytest.mark.parametrize("target, width", [("doc", 1), ("slide", 2)])
def test_zone_borders_are_one_weight_per_target_for_groups_and_generic_alike(target, width):
    """A slide picture is shown at about 0.7 pt per px, so 1 px borders land under 0.7 pt: slide borders are 2 px."""
    c = Canvas(900, 400, "t", "T", "D", "en", target=target)
    c.zone(20, 20, 400, 300, "VPC", kind="vpc")
    c.zone(440, 20, 400, 300, "Amazon EKS", kind="generic")
    svg = c.svg()
    for x in ('x="20"', 'x="440"'):
        assert float(attr(rects(svg, x, 'width="400"')[0], "stroke-width")) == width


def test_dashed_zone_border_scales_its_dashes_with_the_border_weight():
    doc = Canvas(600, 300, "t", "T", "D", "en"); doc.zone(20, 20, 300, 200, "us-east-1", kind="region")
    slide = Canvas(600, 300, "t", "T", "D", "en", target="slide"); slide.zone(20, 20, 300, 200, "us-east-1", kind="region")
    assert attr(rects(doc.svg(), 'width="300"')[0], "stroke-dasharray") == "4,4"
    assert attr(rects(slide.svg(), 'width="300"')[0], "stroke-dasharray") == "8,6"


# ---- nodes --------------------------------------------------------------------------------------

def test_tile_plate_draws_a_bordered_square_behind_the_icon_where_connectors_attach():
    """A monochrome icon (a pod, a server) is an outline with no box of its own: plate=True gives it one."""
    c = Canvas(400, 300, "t", "T", "D", "en")
    box = c.tile(200, 100, "admin-api", "3–10 pods", icon="pod", plate=True)
    plate = rects(c.svg(), f'stroke="{awsdiag.INK}"')
    assert len(plate) == 1
    assert (attr(plate[0], "x"), attr(plate[0], "y"), attr(plate[0], "width"), attr(plate[0], "height")) == ("170", "94", "60", "60")
    assert (box.left, box.right) == (170, 230)                            # the plate's own edges


def test_tile_without_plate_has_no_box():
    c = Canvas(400, 300, "t", "T", "D", "en")
    c.tile(200, 100, "ALB", "Gateway", icon="ALB")
    assert rects(c.svg(), f'stroke="{awsdiag.INK}"') == []


def test_focal_plate_wins_over_plate_and_is_as_heavy_as_the_other_borders():
    c = Canvas(400, 300, "t", "T", "D", "en", target="slide")
    c.tile(200, 100, "gateway-proxy", icon="pod", focal=True, plate=True)
    svg = c.svg()
    assert rects(svg, f'stroke="{awsdiag.INK}"') == []
    assert float(attr(rects(svg, f'stroke="{awsdiag.ACCENT}"')[0], "stroke-width")) == 2


def test_bare_plate_frames_the_icon_only():
    c = Canvas(400, 300, "t", "T", "D", "en")
    box = c.bare(100, 100, "scheduler", "1 pod", icon="pod", size=32, plate=True)
    plate = rects(c.svg(), f'stroke="{awsdiag.INK}"')
    assert len(plate) == 1
    assert (attr(plate[0], "x"), attr(plate[0], "y"), attr(plate[0], "width"), attr(plate[0], "height")) == ("94", "94", "44", "44")
    assert box.left == 94


@pytest.mark.parametrize("target, width", [("doc", 1), ("slide", 2)])
def test_plate_and_boxed_node_borders_follow_the_target_weight(target, width):
    c = Canvas(700, 300, "t", "T", "D", "en", target=target)
    c.tile(100, 100, "admin-api", icon="pod", plate=True)
    c.node(300, 100, 240, 64, "Amazon Cognito", "user pool", icon="Cognito")
    svg = c.svg()
    assert float(attr(rects(svg, 'width="60"', f'stroke="{awsdiag.INK}"')[0], "stroke-width")) == width
    assert float(attr(rects(svg, 'width="240"', f'stroke="{awsdiag.INK}"')[0], "stroke-width")) == width


def test_plates_closer_than_their_borders_allow_are_flagged_as_overlapping_nodes():
    """A plate stands 6 px outside its icon: two 32 px icons 8 px apart would draw overlapping boxes."""
    c = Canvas(400, 300, "t", "T", "D", "en")
    c.bare(40, 100, "a", icon="pod", size=32, plate=True)
    c.bare(40, 140, "b", icon="pod", size=32, plate=True)                 # plates span y 94-138 and 134-178
    assert any("nodes overlap: 'a' and 'b'" in w for w in c.check())
    d = Canvas(400, 300, "t", "T", "D", "en")
    d.bare(40, 100, "a", icon="pod", size=32); d.bare(40, 140, "b", icon="pod", size=32)
    assert d.check() == []                                                # the same icons without plates are apart


def test_bare_plate_moves_the_text_clear_of_the_box_and_bare_w_counts_it():
    c = Canvas(400, 300, "t", "T", "D", "en")
    c.bare(100, 100, "scheduler", icon="pod", size=32, plate=True)
    line = [l for l in c.svg().splitlines() if ">scheduler</text>" in l][0]
    assert 'x="148"' in line                                              # 100 + 32 icon + 10 gap + 6 plate
    assert awsdiag.bare_w("scheduler", None, 32, plate=True) == awsdiag.bare_w("scheduler", None, 32) + 6


# ---- nothing a spec draws is left with a hairline ---------------------------------------------------

def test_no_box_border_in_the_flow_example_is_thinner_than_the_slide_weight(tmp_path):
    import subprocess
    out = subprocess.run([sys.executable, str(PYGEN / "build.py"), str(PYGEN), "--only", "gateway-flows", "--langs", "en", "--out", str(tmp_path), "--strict"],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
    svg = next(tmp_path.glob("*-en.svg")).read_text(encoding="utf-8")
    body = svg.split("</defs>")[1]
    boxes = [r for r in re.findall(r"<rect [^>]*/>", body) if 'stroke="' in r and 'stroke="none"' not in r]
    assert boxes, "the example draws zones"
    thin = [r for r in boxes if float(attr(r, "stroke-width")) < 2 or "rgba" in attr(r, "stroke")]
    assert thin == []


def test_catalogue_says_how_to_box_a_monochrome_icon():
    import subprocess
    out = subprocess.run([sys.executable, str(PYGEN / "awsdiag.py")], capture_output=True, text=True).stdout
    assert "plate=True" in out and "border weight" in out
