"""0.8.0 deck engine: touch and click, the address keeps the build step, and a reading view for narrow screens."""
from conftest import TEMPLATE

URL = TEMPLATE.as_uri()


def state(pg):
    return pg.evaluate("({hash: location.hash, read: document.body.classList.contains('read'),"
                       " on: [...document.querySelectorAll('.slide.active [data-step].on')].length})")


def swipe(pg, dx):
    """One finger across the slide: dx < 0 is a swipe to the left."""
    pg.evaluate("""dx => { const f = document.getElementById('frame'), r = f.getBoundingClientRect();
      const at = x => new Touch({identifier: 1, target: f, clientX: x, clientY: r.top + r.height / 2});
      const x0 = r.left + r.width / 2, a = at(x0), b = at(x0 + dx);
      f.dispatchEvent(new TouchEvent('touchstart', {touches: [a], changedTouches: [a], bubbles: true}));
      f.dispatchEvent(new TouchEvent('touchend', {touches: [], changedTouches: [b], bubbles: true})); }""", dx)


# ---- slide view: every way to move ---------------------------------------------------------------

def test_click_on_the_slide_shows_the_next_build_step(desktop):
    desktop.goto(URL + "#2"); assert state(desktop)["on"] == 0
    desktop.locator("#frame").click(position={"x": 640, "y": 700})          # the empty band under the cards
    assert state(desktop) == {"hash": "#2.1", "read": False, "on": 1}


def test_click_on_a_link_or_a_control_inside_a_slide_does_not_move_the_deck(desktop, deck):
    path = deck('<p class="takeaway">결론 한 줄 — 핵심어만', '<p class="takeaway"><a id="lnk" href="#2">링크</a> 결론 한 줄 — 핵심어만')
    desktop.goto(path.as_uri() + "#2")
    desktop.locator("#lnk").click()
    assert state(desktop)["on"] == 0


def test_swipe_left_goes_forward_and_swipe_right_goes_back(browser):
    ctx = browser.new_context(viewport={"width": 844, "height": 390}, is_mobile=True, has_touch=True)   # a phone on its side
    pg = ctx.new_page(); pg.goto(URL + "#2")
    assert not state(pg)["read"]
    swipe(pg, -120); assert state(pg)["hash"] == "#2.1"
    swipe(pg, +120); assert state(pg)["hash"] == "#2"
    swipe(pg, +120); assert state(pg)["hash"] == "#1"
    swipe(pg, -10); assert state(pg)["hash"] == "#1"                        # a touch that barely moves is not a swipe
    ctx.close()


def test_the_address_keeps_the_build_step_so_a_link_opens_the_same_state(desktop):
    desktop.goto(URL + "#2")
    desktop.keyboard.press("ArrowRight"); desktop.keyboard.press("ArrowRight")
    assert state(desktop)["hash"] == "#2.2"
    desktop.reload()
    assert state(desktop) == {"hash": "#2.2", "read": False, "on": 2}
    desktop.keyboard.press("ArrowLeft"); desktop.keyboard.press("ArrowLeft")
    assert state(desktop)["hash"] == "#2"                                    # step 0 writes no ".0"


def test_a_short_wide_window_gives_the_slide_the_whole_height(browser):
    ctx = browser.new_context(viewport={"width": 844, "height": 390})
    pg = ctx.new_page(); pg.goto(URL + "#2")
    assert round(pg.evaluate("document.getElementById('frame').getBoundingClientRect().height")) == 390
    ctx.close()


def test_notes_button_is_hidden_when_no_slide_carries_notes(desktop, deck):
    import re
    text = deck.path.read_text(encoding="utf-8")
    deck.path.write_text(re.sub(r'<template class="notes-src">.*?</template>', "", text, flags=re.S), encoding="utf-8")
    desktop.goto(deck.path.as_uri())
    assert not desktop.locator("#toggle-notes").is_visible()
    desktop.goto(URL); assert desktop.locator("#toggle-notes").is_visible()


# ---- reading view ----------------------------------------------------------------------------------

def test_a_phone_held_upright_opens_the_reading_view(phone):
    phone.goto(URL)
    got = phone.evaluate("""({read: document.body.classList.contains('read'),
      slides: document.querySelectorAll('.slide').length,
      shown: [...document.querySelectorAll('.slide')].filter(s => s.offsetHeight > 0).length,
      hiddenSteps: [...document.querySelectorAll('.slide [data-step]')].filter(e => getComputedStyle(e).visibility === 'hidden').length,
      sideways: document.documentElement.scrollWidth - window.innerWidth,
      body: parseFloat(getComputedStyle(document.querySelector('.card .appr')).fontSize),
      title: parseFloat(getComputedStyle(document.querySelector('.slide h2')).fontSize)})""")
    assert got["read"] and got["shown"] == got["slides"] and got["hiddenSteps"] == 0
    assert got["sideways"] <= 1                                              # the page itself never scrolls sideways
    assert got["body"] >= 16 and got["title"] > got["body"]                  # readable without zooming (6 px before 0.8.0)


def test_blocks_drawn_at_canvas_coordinates_scroll_sideways_inside_the_reading_view(phone):
    phone.goto(URL)
    got = phone.evaluate("""(() => { const d = document.querySelector('.diag'), w = d.closest('.wide');
      return {wrapped: !!w, scrolls: w ? w.scrollWidth > w.clientWidth + 50 : false, overflow: w ? getComputedStyle(w).overflowX : '',
              node: parseFloat(getComputedStyle(d.querySelector('.node')).fontSize)}; })()""")
    assert got["wrapped"] and got["scrolls"] and got["overflow"] == "auto"
    assert got["node"] == 20                                                 # the diagram keeps its canvas type scale: its boxes are sized for it


def test_the_address_and_the_r_key_choose_the_view(desktop, phone):
    desktop.goto(URL + "?view=read"); assert state(desktop)["read"]
    desktop.keyboard.press("r"); assert not state(desktop)["read"]
    desktop.keyboard.press("r"); assert state(desktop)["read"]
    assert desktop.locator("#toggle-view").get_attribute("aria-pressed") == "true"
    phone.goto(URL + "?view=slide"); assert not state(phone)["read"]


def test_keys_and_clicks_do_not_move_slides_in_the_reading_view(desktop):
    desktop.goto(URL + "?view=read#2")
    desktop.locator("#frame").click(position={"x": 300, "y": 200})
    assert state(desktop)["hash"] in ("#2", "#1", "")                        # scrolling may name the slide in view; nothing was advanced
    assert desktop.evaluate("[...document.querySelectorAll('.slide [data-step]')].every(e => getComputedStyle(e).visibility === 'visible')")


def test_a_link_to_a_slide_scrolls_the_reading_view_to_it(phone):
    phone.goto(URL + "#4")
    top = phone.evaluate("document.querySelectorAll('.slide')[3].getBoundingClientRect().top")
    assert abs(top) < 80                                                     # slide 4 starts at the top of the screen


def test_a_block_marked_data_wide_is_treated_like_a_diagram(phone, deck):
    path = deck('<p class="takeaway">결론 한 줄 — 핵심어만', '<div data-wide id="tbl" style="width:1136px">넓은 표</div><p class="takeaway">결론 한 줄 — 핵심어만')
    phone.goto(path.as_uri())
    assert phone.evaluate("!!document.getElementById('tbl').closest('.wide') && document.documentElement.scrollWidth <= 391")


def test_the_english_side_of_the_template_has_a_word_for_every_control(tmp_path, deck):
    """examples/en.json drives the template's English side: a control added to the template needs its line there."""
    import json
    from conftest import WEB, run
    run("inject-i18n.py", deck.path, WEB / "examples" / "en.json")
    r = run("capture.py", deck.path, tmp_path / "out", "--lang", "en", "--inventory", tmp_path / "keys.json")
    hangul = lambda s: any("가" <= ch <= "힣" for ch in s)                   # a mark such as ▼ needs no translation
    keys = {k["key"] for k in json.loads((tmp_path / "keys.json").read_text(encoding="utf-8")) if hangul(k["key"])}
    have = set(json.loads((WEB / "examples" / "en.json").read_text(encoding="utf-8"))["text"])
    assert keys - have == set(), keys - have
    assert r.returncode == 0, r.stdout                                       # English: both font conditions and the phone pass
