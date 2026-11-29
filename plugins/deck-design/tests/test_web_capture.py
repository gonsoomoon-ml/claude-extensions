"""0.8.0 capture.py: both font conditions by default, the type rules, images and embeds, every build step, and a phone pass."""
import json

from conftest import run

SLIDE2 = '<p class="takeaway">결론 한 줄 — 핵심어만'          # a line that exists once, on the second slide of the template


def capture(tmp_path, path, *flags):
    r = run("capture.py", path, tmp_path / "out", *flags)
    report = json.loads((tmp_path / "out" / "report.json").read_text(encoding="utf-8"))
    return r, report


def kinds(report, slide):
    return sorted({x["kind"] for x in report[str(slide)]["issues"]})


def test_the_template_passes_in_both_font_conditions_and_on_a_phone(tmp_path, deck):
    r, report = capture(tmp_path, deck.path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert report["fonts"] == ["installed", "noto"]                          # what the author sees, and what a visitor without Amazon Ember sees
    assert all(report[str(n)]["issues"] == [] for n in range(1, 6)) and report["phone"]["issues"] == []
    assert sorted(p.name for p in (tmp_path / "out").glob("*.png")) == ["phone.png", "s01.png", "s02.png", "s03.png", "s04.png", "s05.png"]


def test_noember_flag_still_checks_the_visitor_fonts_only(tmp_path, deck):
    _, report = capture(tmp_path, deck.path, "--noember", "--no-phone")
    assert report["fonts"] == ["noto"] and "phone" not in report


def test_text_under_the_20_px_floor_is_flagged_and_the_cite_size_is_not(tmp_path, deck):
    path = deck(SLIDE2, '<p style="font-size:14px">작은 글자</p><p style="font-size:var(--cite)">출처 줄</p>' + SLIDE2)
    r, report = capture(tmp_path, path, "--no-phone")
    small = [x for x in report["2"]["issues"] if x["kind"] == "small-text"]
    assert r.returncode == 1 and {x["px"] for x in small} == {14} and all("작은 글자" in x["el"] for x in small)


def test_a_fourth_type_size_on_one_slide_is_flagged(tmp_path, deck):
    path = deck(SLIDE2, '<p style="font-size:28px">넷째 크기</p>' + SLIDE2)
    r, report = capture(tmp_path, path, "--no-phone")
    many = [x for x in report["2"]["issues"] if x["kind"] == "too-many-sizes"]
    assert r.returncode == 1 and many and many[0]["sizes"] == [20, 24, 28, 32]


def test_an_image_without_alt_text_and_an_image_that_does_not_load_are_flagged(tmp_path, deck):
    path = deck(SLIDE2, '<img src="missing.png">' + SLIDE2)
    _, report = capture(tmp_path, path, "--no-phone")
    assert {"img-broken", "img-no-alt"} <= set(kinds(report, 2))


def test_a_youtube_player_must_say_its_referrer_policy(tmp_path, deck):
    frame = '<iframe src="https://www.youtube.com/embed/abc"{}></iframe>'
    path = deck(SLIDE2, frame.format("") + SLIDE2)
    r, report = capture(tmp_path, path, "--no-phone")
    assert "embed-no-referrer" in kinds(report, 2)                           # without a Referer the player answers "Error 153"
    assert "look at it on the published address" in r.stdout                 # a file:// capture cannot show the player either way
    path = deck(frame.format(""), frame.format(' referrerpolicy="strict-origin-when-cross-origin"'))
    _, report = capture(tmp_path, path, "--no-phone")
    assert "embed-no-referrer" not in kinds(report, 2)


def test_steps_flag_writes_one_picture_per_build_step(tmp_path, deck):
    capture(tmp_path, deck.path, "--steps", "--no-phone", "--fonts", "installed")
    assert sorted(p.name for p in (tmp_path / "out").glob("s02*.png")) == ["s02-0.png", "s02-1.png", "s02-2.png", "s02-3.png", "s02.png"]
    assert not list((tmp_path / "out").glob("s01-*.png"))                    # a slide without builds has one picture


def test_a_block_wider_than_the_phone_is_flagged_unless_it_scrolls_in_its_own_box(tmp_path, deck):
    path = deck(SLIDE2, '<div style="width:900px">고정 폭 상자</div>' + SLIDE2)
    r, report = capture(tmp_path, path, "--fonts", "installed")
    phone = report["phone"]["issues"]
    assert r.returncode == 1 and any(x["kind"] == "phone-wide" and "고정 폭 상자" in x["el"] for x in phone)
    assert all(report[str(n)]["issues"] == [] for n in range(1, 6))          # nothing wrong on the canvas itself


def test_a_deck_without_a_reading_view_fails_the_phone_pass(tmp_path, deck):
    path = deck("if (wantedView() === 'read') setView('read');", "")
    r, report = capture(tmp_path, path, "--fonts", "installed")
    assert r.returncode == 1 and [x["kind"] for x in report["phone"]["issues"]] == ["phone-not-reading"]
