"""0.9.0: links by slide name, a rail drawn from data-section, a section head and a table in the template,
a link check and a one-line check in capture.py, and a live check after a deploy."""
import json
import os
import stat
import subprocess

from conftest import SCRIPTS, TEMPLATE, WEB, run

URL = TEMPLATE.as_uri()
SLIDE2 = '<p class="takeaway">결론 한 줄 — 핵심어만'          # a line that exists once, on the second slide of the template
INSERT_BEFORE_TABLE = '  <!-- 4 · Table'                    # the comment that opens the table slide


def active(pg):
    return pg.evaluate("[...document.querySelectorAll('.slide')].findIndex(s => s.classList.contains('active')) + 1")


def rail(pg, n):
    """The rail of slide n: its words (a chip's margin is not a space, so steps and chip run together), links and bold step."""
    return pg.evaluate("""n => { const r = document.querySelectorAll('.slide')[n - 1].querySelector('.rail');
      return r ? {text: r.textContent.replace(/\\s+/g, ' ').trim(), links: [...r.querySelectorAll('a')].map(a => a.getAttribute('href')),
                  bold: [...r.querySelectorAll('b')].map(b => b.textContent)} : null; }""", n)


def capture(tmp_path, path, *flags):
    r = run("capture.py", path, tmp_path / "out", *flags)
    return r, json.loads((tmp_path / "out" / "report.json").read_text(encoding="utf-8"))


# ---- 1. a link by slide name ------------------------------------------------------------------------

def test_a_slide_with_an_id_opens_from_its_name_and_the_address_shows_its_number(desktop):
    desktop.goto(URL + "#table")
    assert active(desktop) == 5 and desktop.evaluate("location.hash") == "#5"
    assert desktop.evaluate("[window.scrollY, document.getElementById('frame').scrollTop]") == [0, 0]   # no jump to the anchor


def test_a_name_with_a_build_step_opens_that_step(desktop):
    desktop.goto(URL + "#table.1")
    assert desktop.evaluate("location.hash") == "#5.1"


def test_a_link_by_name_still_lands_on_its_slide_after_a_slide_is_inserted_before_it(desktop, deck):
    path = deck("  <!-- 1 · Answer", '  <section class="slide" data-title="끼운 장" data-section="접근"><h2>끼운 장</h2></section>\n  <!-- 1 · Answer')
    desktop.goto(path.as_uri() + "#4")                                      # the section head moved from 3 to 4
    desktop.locator('.slide.active .row a[href="#flow"]').click()
    assert active(desktop) == 5 and desktop.evaluate("document.querySelector('.slide.active').dataset.title") == "흐름 도식"


# ---- 2. the rail drawn from data-section ------------------------------------------------------------------

def test_the_rail_is_drawn_from_data_section_with_a_link_to_the_first_slide_of_each_step(desktop):
    desktop.goto(URL)
    assert rail(desktop, 1) is None                                         # the cover has no rail
    assert rail(desktop, 2) == {"text": "문제 · 접근 · 해법 · 적용", "links": ["#1", "#2", "#3", "#6"], "bold": ["접근"]}
    four = rail(desktop, 4)
    assert four["bold"] == ["해법"] and four["text"] == "문제 · 접근 · 해법 · 적용" + "기둥 2 이름"   # a chip in the source stays after the steps
    seven = rail(desktop, 7)
    assert seven["bold"] == [] and seven["text"] == "문제 · 접근 · 해법 · 적용" + "부록"             # no data-section: no step in bold


def test_a_rail_link_follows_a_slide_inserted_before_it(desktop, deck):
    path = deck(INSERT_BEFORE_TABLE, '  <section class="slide" data-title="끼운 장" data-section="해법"><h2>끼운 장</h2></section>\n' + INSERT_BEFORE_TABLE)
    desktop.goto(path.as_uri())
    assert rail(desktop, 2)["links"] == ["#1", "#2", "#3", "#7"]             # 적용 moved from 6 to 7 without an edit
    assert rail(desktop, 5)["bold"] == ["해법"]                              # the inserted slide got its rail too


def test_a_hand_written_rail_is_left_as_it_is(desktop, deck):
    path = deck('data-title="답: 두 기둥" data-section="접근">', 'data-title="답: 두 기둥" data-section="접근">\n    <p class="rail">손으로 쓴 · <b>레일</b></p>')
    desktop.goto(path.as_uri())
    assert rail(desktop, 2) == {"text": "손으로 쓴 · 레일", "links": [], "bold": ["레일"]}


def test_the_english_side_translates_each_step_name_and_keeps_the_links(desktop, deck):
    run("inject-i18n.py", deck.path, WEB / "examples" / "en.json")
    desktop.goto(deck.path.as_uri() + "?lang=en#2")
    assert rail(desktop, 2) == {"text": "Problem · Approach · Solution · Adoption", "links": ["#1", "#2", "#3", "#6"], "bold": ["Approach"]}
    assert rail(desktop, 4)["text"] == "Problem · Approach · Solution · Adoption" + "Pillar 2 name"
    desktop.keyboard.press("e")
    assert rail(desktop, 2)["text"] == "문제 · 접근 · 해법 · 적용"


# ---- 3. two layouts: a section head and a table ---------------------------------------------------------------

def test_a_table_takes_its_columns_from_cols(desktop, deck):
    path = deck('style="--cols: 200px 260px 1fr"', 'style="--cols: 172px 204px 236px 1fr"')
    desktop.goto(path.as_uri() + "#table")
    assert desktop.evaluate("getComputedStyle(document.querySelector('.tbl')).gridTemplateColumns.split(' ').length") == 4


def test_the_table_and_the_section_head_fall_to_one_column_on_a_phone_whatever_their_columns(phone, deck):
    path = deck('style="--cols: 200px 260px 1fr"', 'style="--cols: 172px 204px 236px 1fr"')
    phone.goto(path.as_uri())
    got = phone.evaluate("""({tbl: getComputedStyle(document.querySelector('.tbl')).gridTemplateColumns.split(' ').length,
      row: getComputedStyle(document.querySelector('.sechead .row a')).gridTemplateColumns.split(' ').length,
      sideways: document.documentElement.scrollWidth - 390})""")
    assert got["tbl"] == 1 and got["row"] == 2 and got["sideways"] <= 1   # the column variable never outranks the reading view


# ---- 4. capture.py: links that go nowhere ------------------------------------------------------------

def test_a_link_to_a_slide_that_does_not_exist_is_flagged(tmp_path, deck):
    links = '<p><a href="#99">없는 번호</a> <a href="#no-such">없는 이름</a> <a href="#table">있는 이름</a> <a href="#5.1">있는 번호</a></p>'
    path = deck(SLIDE2, links + SLIDE2)
    r, report = capture(tmp_path, path, "--no-phone", "--fonts", "installed")
    broken = sorted(x["href"] for x in report["2"]["issues"] if x["kind"] == "link-broken")
    assert r.returncode == 1 and broken == ["#99", "#no-such"]


# ---- 5. capture.py: a cell meant to stay on one line --------------------------------------------------------

def test_a_one_line_element_that_wraps_or_has_under_8_px_to_spare_is_flagged(tmp_path, deck):
    cells = ('<div style="width:200px" data-oneline>이 칸은 한 줄로 끝나야 하지만 너무 깁니다</div>'
             '<div style="width:400px" data-oneline>넉넉한 한 줄</div>'
             '<div style="width:max-content" data-oneline>딱 맞는 한 줄</div>')
    path = deck(SLIDE2, cells + SLIDE2)
    r, report = capture(tmp_path, path, "--no-phone", "--fonts", "installed")
    got = {x["kind"]: x for x in report["2"]["issues"] if x["kind"].startswith("oneline")}
    assert r.returncode == 1 and set(got) == {"oneline-wrapped", "oneline-tight"}
    assert "너무 깁니다" in got["oneline-wrapped"]["el"] and got["oneline-wrapped"]["by"] > 0
    assert "딱 맞는" in got["oneline-tight"]["el"] and 0 <= got["oneline-tight"]["spare"] < 8


# ---- 6. deploy --check: wait for the invalidation, then compare the live page with content.md ---------------------------

def fake_aws(tmp_path):
    """An `aws` on PATH that answers like an existing deploy and writes each call to a log."""
    bin_ = tmp_path / "bin"; bin_.mkdir()
    aws = bin_ / "aws"
    aws.write_text("""#!/usr/bin/env bash
echo "$*" >> "$AWS_LOG"
case "$1 $2" in
  "sts get-caller-identity") echo test-account ;;
  "cloudfront list-distributions") echo EDIST ;;
  "cloudfront get-distribution") echo deck.invalid ;;
  "cloudfront create-invalidation") echo IINV ;;
esac
exit 0
""")
    aws.chmod(aws.stat().st_mode | stat.S_IEXEC)
    env = dict(os.environ, PATH=f"{bin_}:{os.environ['PATH']}", AWS_LOG=str(tmp_path / "aws.log"))
    return env, tmp_path / "aws.log"


def deploy(env, *args):
    return subprocess.run(["bash", str(SCRIPTS / "deploy-s3-cloudfront.sh"), *map(str, args)], capture_output=True, text=True, env=env)


def test_check_waits_for_the_invalidation_and_fails_when_the_live_page_cannot_be_matched(tmp_path, deck):
    env, log = fake_aws(tmp_path)
    words = tmp_path / "content.md"; words.write_text("# 덱\n", encoding="utf-8")
    r = deploy(env, "name", deck.path.parent, "us-west-2", "--check", words)
    calls = log.read_text()
    assert "cloudfront wait invalidation-completed --distribution-id EDIST --id IINV" in calls
    assert r.returncode == 1 and "https://deck.invalid/" in r.stderr and str(words) in r.stderr


def test_without_check_the_deploy_does_not_wait(tmp_path, deck):
    env, log = fake_aws(tmp_path)
    r = deploy(env, "name", deck.path.parent)
    assert r.returncode == 0 and "wait" not in log.read_text()


def test_check_needs_a_words_file_and_says_so_before_any_aws_call(tmp_path, deck):
    env, log = fake_aws(tmp_path)
    r = deploy(env, "name", deck.path.parent, "--check", tmp_path / "missing.md")
    assert r.returncode == 2 and "missing.md" in r.stderr and not log.exists()
    r = deploy(env, "name", deck.path.parent, "--check")
    assert r.returncode == 2 and not log.exists()
