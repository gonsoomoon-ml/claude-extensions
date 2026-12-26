#!/usr/bin/env python3
"""Open a page in a browser, measure it at phone and desktop widths, and take pictures of it to look at.

usage: python3 check_page.py page.html [--shots folder]
       python3 check_page.py https://name.github.io/repository/ --same folder [--shots folder]

  --shots   write pictures here: desk.png, dark.png, phone-1-top.png, phone-2-figure.png, phone-3-table.png, phone-4-end.png. Open them
  --same    after publishing: every file of this folder (site) must be the same at the address

FAIL (exit 1): the page scrolls sideways; words run off the screen; a picture does not load; a link inside the page leads nowhere;
the page loads something from another site; text contrast under 4.5:1 (3:1 for large text); text under 13 px;
a published file that differs from the local one.
WARN: a table that scrolls sideways at some width.
What it cannot see: whether a picture says the right thing, whether small words in a picture can be read on a phone. Look at the pictures.
Needs: python3 with playwright, and Chrome or the Chromium of playwright (python3 -m playwright install chromium).
"""
import argparse, os, re, sys, urllib.parse, urllib.request
from pathlib import Path

LIGHT = (320, 360, 390, 430, 600, 700, 701, 820, 1024, 1280, 1920)
DARK = (390, 1280)

MEASURE = r"""() => {
  const W = innerWidth, nums = c => c.match(/[\d.]+/g).map(Number);
  const lum = c => { const v = c.slice(0, 3).map(x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4 }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2] };
  const ground = e => { for (; e; e = e.parentElement) { const c = nums(getComputedStyle(e).backgroundColor); if (c.length < 4 || c[3] > 0) return c } return [255, 255, 255] };
  const hidden = e => { for (; e && e !== document.body; e = e.parentElement) { const s = getComputedStyle(e); if (s.clipPath !== 'none' || s.display === 'none' || s.visibility === 'hidden') return true } return false };
  const off = new Set(), low = new Set(), tiny = new Set();
  const walk = document.createTreeWalker(document.querySelector('main') || document.body, NodeFilter.SHOW_TEXT);
  for (let n; n = walk.nextNode();) {
    const words = n.data.trim(), e = n.parentElement; if (!words || hidden(e)) continue;
    const s = getComputedStyle(e), px = parseFloat(s.fontSize), a = lum(nums(s.color)), b = lum(ground(e)), ratio = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
    const large = px >= 24 || (px >= 18.66 && parseInt(s.fontWeight) >= 700), show = words.slice(0, 24);
    if (px < 13) tiny.add(show + ' ' + px + 'px'); if (ratio < (large ? 3 : 4.5)) low.add(show + ' ' + ratio.toFixed(2));
    if (!e.closest('pre, .scroll')) { const r = document.createRange(); r.selectNodeContents(n); for (const q of r.getClientRects()) if (q.right > W + 1 || q.left < -1) off.add(show) }
  }
  const tables = [...document.querySelectorAll('.scroll')].filter(d => d.scrollWidth > d.clientWidth + 1).map(d => (d.closest('figure') || {}).id || 'a table');
  return { side: document.documentElement.scrollWidth - W, off: [...off], low: [...low], tiny: [...tiny], tables };
}"""
DEAD = """() => [...document.querySelectorAll('a[href^="#"]')].map(a => decodeURIComponent(a.getAttribute('href').slice(1))).filter(i => i && !document.getElementById(i))"""


def published(folder):
    """the files of a site that have to be at its address: not .nojekyll, .git/ or a README"""
    name = lambda path: path.relative_to(folder).as_posix()
    return [p for p in sorted(Path(folder).rglob("*")) if p.is_file() and not any(part.startswith(".") for part in name(p).split("/")) and not name(p).lower().startswith("readme")]


def open_browser(p):
    for how in ({"channel": "chrome"}, {}):
        try:
            return p.chromium.launch(**how)
        except Exception as e:
            last = e
    sys.exit(f"no browser could be started: {str(last).splitlines()[0]}\nInstall Chrome, or run: python3 -m playwright install chromium")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page")
    ap.add_argument("--shots")
    ap.add_argument("--same")
    a = ap.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("playwright is not installed for this python3, so the page was not checked in a browser.\n"
                 "Install it (python3 -m pip install playwright), or open the page yourself on a phone and a computer.")
    web = a.page.startswith("http")
    url = a.page if web else Path(a.page).resolve().as_uri()
    if a.same:
        if not web:
            sys.exit("--same compares a folder with an address on the web: https://...")
        if not any(p.name == "index.html" for p in published(a.same)):
            sys.exit(f"--same: {Path(a.same).resolve()} holds no index.html, so there is nothing to compare. Run this in the folder of the post, with --same site")
        if not re.search(r"/$|\.html?$", url):      # without the last slash the name of the repository would be left out
            url += "/"
    home = urllib.parse.urlsplit(url).netloc
    rows = []

    def judge(name, bad, good, level="FAIL"):
        bad = list(dict.fromkeys(bad))
        rows.append((level if bad else "PASS", name, "; ".join(bad[:5]) + (f"; and {len(bad) - 5} more" if len(bad) > 5 else "") if bad else good))

    with sync_playwright() as p:
        browser = open_browser(p)
        side, off, low, tiny, tables = [], [], [], [], []
        for scheme, widths in (("light", LIGHT), ("dark", DARK)):
            g = browser.new_page(viewport={"width": widths[0], "height": 900}, color_scheme=scheme)
            g.goto(url, wait_until="load")
            g.evaluate("document.fonts.ready")
            for w in widths:
                g.set_viewport_size({"width": w, "height": 900})
                m, at = g.evaluate(MEASURE), f"{w} px{' dark' if scheme == 'dark' else ''}"
                side += [f"{at}: {m['side']} px too wide"] if m["side"] > 1 else []
                off += [f"{at}: {x}" for x in m["off"]]
                low += [f"{x} ({scheme})" for x in m["low"]]
                tiny += m["tiny"]
                tables += [f"{at}: {x}" for x in m["tables"]]
            g.close()
        judge("no sideways scrolling", side, f"at {len(LIGHT)} widths from {LIGHT[0]} to {LIGHT[-1]} px")
        judge("words on the screen", off, "nothing runs off")
        judge("contrast", low, "all text reaches 4.5:1, large text 3:1, light and dark")
        judge("size of text", tiny, "nothing under 13 px")
        judge("tables that scroll", tables, "none", "WARN")

        phone = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        g = phone.new_page()
        asked, failed = [], []
        g.on("request", lambda r: asked.append(r.url))
        g.on("requestfailed", lambda r: failed.append(r.url))
        g.on("response", lambda r: failed.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        g.goto(url, wait_until="load")
        blank, n = [], g.locator("img").count()
        for i in range(n):
            picture = g.locator("img").nth(i)
            picture.scroll_into_view_if_needed()
            try:
                g.wait_for_function("i => { const p = document.images[i]; return p.complete && p.naturalWidth > 0 }", arg=i, timeout=15000)
            except Exception:
                blank.append(picture.get_attribute("src"))
        judge("pictures", blank + failed, f"{n} pictures load")
        inner = g.locator("a[href^='#']").count()
        judge("links inside the page", ["#" + x for x in g.evaluate(DEAD)], f"{inner} links, all lead somewhere")
        judge("nothing from other sites", [u for u in asked if u.startswith("http") and urllib.parse.urlsplit(u).netloc != home], "the page brings everything itself")

        if a.shots:
            os.makedirs(a.shots, exist_ok=True)
            save = lambda page, name: page.screenshot(path=os.path.join(a.shots, name))
            g.evaluate("scrollTo(0, 0)")
            g.wait_for_timeout(200)
            save(g, "phone-1-top.png")
            for name, what in (("phone-2-figure.png", "figure.fig"), ("phone-3-table.png", "figure.tbl")):
                if g.locator(what).count():
                    g.locator(what).first.evaluate("e => e.scrollIntoView()")
                    g.wait_for_timeout(200)
                    save(g, name)
            g.evaluate("scrollTo(0, document.documentElement.scrollHeight)")
            g.wait_for_timeout(200)
            save(g, "phone-4-end.png")
            for name, scheme in (("desk.png", "light"), ("dark.png", "dark")):
                d = browser.new_page(viewport={"width": 1280, "height": 900}, color_scheme=scheme)
                d.goto(url, wait_until="load")
                d.evaluate("document.fonts.ready")
                save(d, name)
        browser.close()

    if a.same:
        differ = []
        for path in published(a.same):
            rel = path.relative_to(a.same).as_posix()
            try:
                if urllib.request.urlopen(urllib.parse.urljoin(url, urllib.parse.quote(rel)), timeout=30).read() != path.read_bytes():
                    differ.append(f"{rel} is another one")
            except Exception as e:
                differ.append(f"{rel}: {e}")
        judge("published files", differ, f"{len(published(a.same))} files at the address are the same as here")

    wide = max(len(r[1]) for r in rows)
    for level, name, detail in rows:
        print(f"{level:4}  {name:<{wide}}  {detail}")
    fails = sum(r[0] == "FAIL" for r in rows)
    print("FAIL" if fails else "PASS", f"{fails} to fix" + (f"; now open the pictures in {a.shots}" if a.shots else ""))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
