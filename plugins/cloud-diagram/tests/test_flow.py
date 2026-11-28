"""2.4.0 flow mode: slide type ramp, borderless nodes, numbered colored flows, and their layout checks."""
import sys

import pytest
from conftest import SCRIPTS

PYGEN = SCRIPTS / "pygen"
sys.path.insert(0, str(PYGEN))
import awsdiag  # noqa: E402
from awsdiag import Canvas  # noqa: E402


def font_size_of(svg: str, text: str) -> str:
    """font-size attribute of the <text> element whose content is exactly `text`."""
    line = [l for l in svg.splitlines() if f">{text}</text>" in l]
    assert len(line) == 1, f"{text!r} appears {len(line)} times"
    return line[0].split('font-size="')[1].split('"')[0]


def warns(c: Canvas, word: str) -> list[str]:
    return [w for w in c.check() if w.startswith(word + " ")]


# ---- target="slide": larger type, and a check that it stays readable on a slide -----------------

def test_slide_target_draws_names_sublabels_labels_and_zone_titles_larger():
    c = Canvas(900, 400, "t", "T", "D", "en", target="slide")
    c.zone(20, 20, 400, 200, "Private zone", kind="generic")
    c.node(40, 80, 240, 56, "Amazon S3", "bucket", icon="S3")
    c.label(600, 300, "UPLOAD")
    svg = c.svg()
    assert (font_size_of(svg, "Amazon S3"), font_size_of(svg, "bucket")) == ("18", "16")
    assert (font_size_of(svg, "UPLOAD"), font_size_of(svg, "Private zone")) == ("15", "15")


def test_doc_target_keeps_the_presentation_ramp_even_after_a_slide_canvas_was_built():
    Canvas(900, 400, "s", "T", "D", "en", target="slide").node(40, 80, 240, 56, "Amazon S3", "bucket", icon="S3")
    c = Canvas(900, 400, "t", "T", "D", "en")
    c.zone(20, 20, 400, 200, "Private zone", kind="generic")
    c.node(40, 80, 240, 56, "Amazon S3", "bucket", icon="S3")
    c.label(600, 300, "UPLOAD")
    svg = c.svg()
    assert (font_size_of(svg, "Amazon S3"), font_size_of(svg, "bucket")) == ("16", "15")
    assert (font_size_of(svg, "UPLOAD"), font_size_of(svg, "Private zone")) == ("14", "14")


def test_unknown_target_is_rejected():
    with pytest.raises(ValueError, match="target"):
        Canvas(900, 400, "t", "T", "D", "en", target="poster")


@pytest.mark.parametrize("w,h,limit", [
    (1840, 776, "width"),    # 18 px * 960/1840 = 9.4 pt
    (1440, 800, "height"),   # 18 px * 420/800  = 9.5 pt
])
def test_slide_canvas_too_large_for_12pt_names_is_flagged_with_the_limiting_side(w, h, limit):
    issues = warns(Canvas(w, h, "t", "T", "D", "en", target="slide"), "size")
    assert len(issues) == 1 and limit in issues[0] and "1440" in issues[0] and "630" in issues[0]


def test_slide_canvas_within_1440_by_630_has_no_size_warning():
    assert warns(Canvas(1440, 630, "t", "T", "D", "en", target="slide"), "size") == []


def test_doc_canvas_is_never_checked_against_the_slide_budget():
    assert warns(Canvas(1840, 776, "t", "T", "D", "en"), "size") == []


# ---- borderless nodes: tile() = icon above, bare() = icon left ----------------------------------

def test_tile_w_is_the_wider_of_icon_and_text():
    assert awsdiag.tile_w("ALB") == 48                                   # 3 caps at 16 px = 31.7 < 48 px icon
    assert awsdiag.tile_w("ALB", "Gateway") == 59                        # "Gateway" at 15 px = 58.5
    assert awsdiag.tile_w("ALB", "Gateway", name_size=18, sub_size=16) == 63   # "Gateway" at 16 px = 62.4


def test_bare_w_is_icon_plus_gap_plus_text():
    assert awsdiag.bare_w("CloudWatch", "logs · metrics") == 145         # 36 + 10 + 99.0 ("logs · metrics" at 15 px)


def test_tile_centres_icon_and_text_on_cx_and_returns_where_connectors_attach():
    c = Canvas(400, 300, "t", "T", "D", "en")
    box = c.tile(200, 100, "ALB", "Gateway", icon="ALB")
    assert (box.left, box.right, box.top, box.bottom, box.cy) == (170, 230, 100, 148, 124)
    svg = c.svg()
    assert "translate(176,100)" in svg                                    # 48 px icon centred on x=200
    for text in ("ALB", "Gateway"):
        line = [l for l in svg.splitlines() if f">{text}</text>" in l][0]
        assert 'x="200"' in line and 'text-anchor="middle"' in line
    assert 'rx="6"' not in svg                                            # no node box (node() draws an rx=6 rect)


def test_focal_tile_gets_an_accent_plate_behind_its_icon():
    c = Canvas(400, 300, "t", "T", "D", "en")
    c.tile(200, 100, "gateway-proxy", icon="Lambda", focal=True)
    plate = [l for l in c.svg().splitlines() if "<rect" in l and awsdiag.ACCENT in l]
    assert len(plate) == 1 and 'x="170"' in plate[0] and 'width="60"' in plate[0]


def test_bare_puts_text_right_of_the_icon_and_returns_where_connectors_attach():
    c = Canvas(400, 300, "t", "T", "D", "en")
    box = c.bare(100, 50, "CloudWatch", "logs · metrics", icon="CloudWatch")
    assert (box.left, box.right, box.top, box.bottom, box.cy) == (94, 251, 50, 86, 68)
    svg = c.svg()
    assert "translate(100,50)" in svg and 'rx="6"' not in svg
    line = [l for l in svg.splitlines() if ">CloudWatch</text>" in l][0]
    assert 'x="146"' in line and "text-anchor" not in line


def test_borderless_nodes_follow_the_canvas_type_ramp():
    c = Canvas(400, 300, "t", "T", "D", "en", target="slide")
    c.tile(200, 100, "ALB", "Gateway", icon="ALB")
    assert (font_size_of(c.svg(), "ALB"), font_size_of(c.svg(), "Gateway")) == ("18", "16")


def test_connector_may_end_on_a_tile_attach_edge_but_not_inside_its_icon():
    c = Canvas(600, 300, "t", "T", "D", "en")
    a = c.tile(100, 100, "ALB", icon="ALB"); b = c.tile(400, 100, "Lambda", icon="Lambda")
    c.path(c.hline(a.right, a.cy, b.left))
    assert warns(c, "layout") == []
    c.path(c.hline(a.right, a.cy + 10, 400))                              # x=400 is the middle of the second icon
    assert len(warns(c, "layout")) == 1 and "arrow endpoint (400,134)" in warns(c, "layout")[0]


def test_tiles_whose_labels_run_into_each_other_are_flagged_even_when_icons_are_apart():
    c = Canvas(600, 300, "t", "T", "D", "en")
    c.tile(100, 100, "gateway-proxy", icon="Lambda")                      # label spans x 44..156
    c.tile(170, 100, "admin-api", icon="Lambda")                          # label spans x 135..205, icons 16 px apart
    assert any("nodes overlap: 'gateway-proxy' and 'admin-api'" in w for w in warns(c, "layout"))


def test_tile_label_wider_than_its_zone_is_flagged():
    c = Canvas(600, 400, "t", "T", "D", "en")
    c.zone(100, 60, 100, 200, "Zone", kind="generic")
    c.tile(150, 110, "gateway-proxy", icon="Lambda")                      # icon fits (126..174), label spans 94..206
    assert any("'gateway-proxy' straddles zone 'Zone'" in w for w in warns(c, "layout"))


# ---- flows: a named, colored path with numbered step badges ------------------------------------

def flow_canvas():
    """Two tiles joined by one 'call' flow along y=124, from x=130 to x=370."""
    c = Canvas(600, 300, "t", "T", "D", "en")
    a = c.tile(100, 100, "ALB", "Gateway", icon="ALB"); b = c.tile(400, 100, "Lambda", icon="Lambda")
    c.flow("call", "Call LLM", "orange")
    c.path(c.hline(a.right, a.cy, b.left), flow="call")
    return c, a, b


def line_with(svg: str, *needles: str) -> str:
    hits = [l for l in svg.splitlines() if all(n in l for n in needles)]
    assert len(hits) == 1, f"{needles} matched {len(hits)} lines"
    return hits[0]


def white_contrast(hex_color: str) -> float:
    """WCAG contrast ratio of white text on `hex_color`."""
    def lin(v): return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(int(hex_color[i:i + 2], 16) / 255) for i in (1, 3, 5))
    return 1.05 / (0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05)


def test_flow_path_is_thick_in_the_flow_color_with_an_arrowhead_of_the_same_color():
    c, _, _ = flow_canvas()
    svg = c.svg()
    path = line_with(svg, "<path", 'd="M 130,124 H 370"')
    assert 'stroke="#C7510A"' in path and 'stroke-width="2.5"' in path and 'marker-end="url(#flow-1)"' in path
    assert 'fill="#C7510A"' in line_with(svg, '<marker id="flow-1"')


def test_dashed_flow_path_is_thinner_and_dashed():
    c, a, b = flow_canvas()
    c.path(c.hline(a.right, a.cy + 12, b.left), flow="call", dashed=True)
    path = line_with(c.svg(), "<path", 'd="M 130,136 H 370"')
    assert 'stroke-width="2"' in path and "stroke-dasharray" in path


def test_path_on_an_undeclared_flow_is_rejected():
    c, a, b = flow_canvas()
    with pytest.raises(KeyError, match="unknown flow 'login'"):
        c.path(c.hline(a.right, a.cy + 12, b.left), flow="login")


def test_flow_with_an_unknown_color_name_is_rejected():
    c, _, _ = flow_canvas()
    with pytest.raises(KeyError, match="unknown flow color 'pink'"):
        c.flow("login", "Sign in", "pink")


@pytest.mark.parametrize("name", ["blue", "green", "orange", "purple", "magenta"])
def test_every_palette_color_keeps_white_badge_numbers_readable(name):
    assert white_contrast(awsdiag.FLOW_COLORS[name]) >= 4.5


def test_custom_flow_color_too_light_for_white_numbers_is_flagged():
    c, a, b = flow_canvas()
    c.flow("pale", "Pale", "#EC7211")                                     # AWS orange: 3.0:1 against white
    c.path(c.hline(a.right, a.cy + 20, b.left), flow="pale"); c.step(2, 320, a.cy + 20, flow="pale"); c.step(1, flow="call")
    issues = warns(c, "flow")
    assert len(issues) == 1 and "'pale'" in issues[0] and "3.0:1" in issues[0]


def test_step_draws_a_badge_in_the_flow_color_with_a_white_number_and_no_title_by_default():
    c, _, _ = flow_canvas()
    c.step(1, 250, 124, flow="call")
    svg = c.svg()
    assert line_with(svg, "<circle", 'cx="250"', 'cy="124"', 'r="12"', 'fill="#C7510A"')
    assert 'fill="#FFFFFF"' in line_with(svg, ">1</text>")
    assert "Call LLM" not in svg.split("</desc>")[1]


def test_step_title_true_writes_the_flow_title_and_a_string_replaces_it():
    c, _, _ = flow_canvas()
    c.step(1, 200, 124, flow="call", title=True, side="above"); c.step(2, 300, 124, flow="call", title="Retry", side="above")
    svg = c.svg()
    assert 'font-weight="700"' in line_with(svg, ">Call LLM</text>") and line_with(svg, ">Retry</text>")


def test_step_without_coordinates_sits_in_the_middle_of_its_flow_first_straight_run():
    c, _, _ = flow_canvas()
    c.step(1, flow="call")
    assert line_with(c.svg(), "<circle", 'cx="250"', 'cy="124"', 'fill="#C7510A"')


def test_well_formed_flow_has_no_warnings():
    c, _, _ = flow_canvas()
    c.step(1, flow="call", title=True, side="above")
    assert c.check() == []


def test_step_numbers_with_a_gap_are_flagged():
    c, _, _ = flow_canvas()
    c.step(1, 200, 124, flow="call"); c.step(3, 300, 124, flow="call")
    issues = warns(c, "flow")
    assert len(issues) == 1 and "1..N" in issues[0] and "[1, 3]" in issues[0]


def test_flow_with_no_path_and_flow_with_no_step_are_each_flagged():
    c, a, b = flow_canvas()                                               # 'call' has a path, no step yet
    c.flow("login", "Sign in", "blue")                                    # no path, no step
    issues = warns(c, "flow")
    assert sorted(i.split("flow '")[1].split("'")[0] + (" path" if "no path" in i else " step") for i in issues) == ["call step", "login path", "login step"]


def test_badge_placed_off_its_own_flow_line_is_flagged():
    c, _, _ = flow_canvas()
    c.step(1, 250, 150, flow="call")
    issues = warns(c, "flow")
    assert len(issues) == 1 and "step 1 at (250,150)" in issues[0] and "straight run of flow 'call'" in issues[0]


def test_badge_covering_another_connector_is_flagged():
    c, a, b = flow_canvas()
    c.path(c.hline(a.right, a.cy + 10, b.left))                           # a second connector 10 px below the flow
    c.step(1, 250, 124, flow="call")                                      # badge radius 12 + 3 px halo reaches it
    issues = warns(c, "flow")
    assert len(issues) == 1 and "step 1" in issues[0] and "covers another connector" in issues[0]


def test_step_title_running_into_a_node_label_is_flagged():
    c, _, _ = flow_canvas()                                               # ALB label spans x 70.5..129.5 under its icon
    c.flow("key", "Get key", "green")
    c.path("M 150,60 V 260", flow="key")
    c.step(2, 150, 180, flow="key", title=True, side="left")              # title spans x 71..130 at y=180
    c.step(1, flow="call")
    issues = warns(c, "flow")
    assert len(issues) == 1 and "title of step 2" in issues[0] and "overlaps node 'ALB'" in issues[0]


def test_badge_sitting_on_a_node_label_is_flagged():
    c, _, _ = flow_canvas()
    c.flow("key", "Get key", "green")
    c.path("M 100,154 V 260", flow="key")                                 # runs down through the ALB label
    c.step(2, 100, 172, flow="key")
    c.step(1, flow="call")
    issues = warns(c, "flow")
    assert len(issues) == 1 and "badge of step 2" in issues[0] and "overlaps node 'ALB'" in issues[0]


def test_steps_text_lists_steps_in_number_order_with_their_descriptions():
    c, a, b = flow_canvas()
    c.flow("login", "Sign in", "blue"); c.path(c.hline(a.right, a.cy + 16, b.left), flow="login")
    c.step(2, 300, 124, flow="call", desc="through the gateway"); c.step(1, 250, 140, flow="login")
    assert c.steps_text() == "1. Sign in\n2. Call LLM: through the gateway"


def test_steps_key_draws_one_badge_and_title_per_step_in_a_row():
    c, _, _ = flow_canvas()
    c.step(1, flow="call")
    c.steps_key(40, 260)
    svg = c.svg()
    assert svg.count(">1</text>") == 2                                    # on the path and in the key
    assert line_with(svg, "<circle", 'cy="260"', 'fill="#C7510A"') and 'font-weight="700"' in line_with(svg, ">Call LLM</text>")


def test_catalogue_lists_the_flow_colors_and_borderless_node_styles():
    """`python3 awsdiag.py` is how a spec author looks up the names a spec may use."""
    import subprocess
    out = subprocess.run([sys.executable, str(PYGEN / "awsdiag.py")], capture_output=True, text=True).stdout
    assert "flow colors: blue green orange purple magenta" in out
    assert "node styles: node (boxed) | tile (icon above, borderless) | bare (icon left, borderless)" in out


@pytest.mark.parametrize("bad", ["#F60", "#GGGGGG", "#12345"])
def test_flow_color_given_as_hex_must_be_rrggbb(bad):
    c, _, _ = flow_canvas()
    with pytest.raises(ValueError, match="#RRGGBB"):
        c.flow("x", "X", bad)
