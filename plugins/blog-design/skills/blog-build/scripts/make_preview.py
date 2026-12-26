#!/usr/bin/env python3
"""Draw the picture that feeds such as LinkedIn show for a link: 1200 x 630, the title in large letters.

usage: python3 make_preview.py post.md [--out images/preview.png]

Title, subtitle, author, accent and heading font come from the post. Without --out the picture goes where the post's
`preview:` setting says. A title that does not fit gets smaller letters; under 44 px the title is too long for a feed.
Needs: python3 with playwright, and Chrome or the Chromium of playwright.
"""
import argparse, html, os, re, sys
from pathlib import Path
from build_page import Page, read_post, readable, rgb

STYLE = """
@font-face{font-family:Heading;src:url("%(font)s") format("woff2");font-weight:700}
*{box-sizing:border-box;margin:0}
body{width:1200px;height:630px;background:#f7f7f5;color:#16181d;font-family:"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR","Noto Sans CJK KR",system-ui,sans-serif;
  word-break:keep-all;padding:76px 88px 64px;display:flex;flex-direction:column;border-left:20px solid %(pin)s}
h1{font:700 76px/1.28 Heading,"Apple SD Gothic Neo","Noto Sans CJK KR",sans-serif;letter-spacing:-.02em}
h1 span{display:inline-block;text-wrap:balance}
p{font-size:32px;line-height:1.5;color:#3f4552;margin-top:28px;text-wrap:balance}
b{margin-top:auto;font-size:30px;color:%(pin)s}
"""
FIT = """() => { const h = document.querySelector('h1'); let px = 76;
  const over = () => document.body.scrollHeight > 630 || h.scrollWidth > h.clientWidth || h.getClientRects()[0].height > 340;
  while (over() && px > 30) h.style.fontSize = (px -= 2) + 'px'; return px }"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("post")
    ap.add_argument("--out")
    a = ap.parse_args()
    settings, lines, first = read_post(a.post)
    folder = os.path.dirname(os.path.abspath(a.post))
    out = a.out or (os.path.join(folder, settings["preview"]) if settings.get("preview") else None)
    if not out:
        sys.exit("say where the picture goes: --out images/preview.png, or `preview: images/preview.png` at the top of the post")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("playwright is not installed for this python3: python3 -m pip install playwright")
    from check_page import open_browser
    post = Page(lines, first, folder, settings.get("lang", "ko"), lambda src: src)
    font = Path(folder, settings["heading_font"]).resolve().as_uri() if settings.get("heading_font") else ""
    pin = "#%02x%02x%02x" % readable(rgb(settings.get("accent", "#3b3a98")), rgb("#f7f7f5"))
    say = lambda s: html.escape(s or "")
    title = " ".join(f"<span>{say(part)}</span>" for part in re.split(r"(?<=,) ", post.title))      # a long title breaks at its comma
    page = (f'<!DOCTYPE html><meta charset="utf-8"><style>{STYLE % dict(font=font, pin=pin)}</style><body><h1>{title}</h1>'
            f'<p>{say(post.subtitle)}</p><b>{say(settings.get("author"))}</b></body>')
    draft = Path(folder, ".preview.html")
    draft.write_text(page, encoding="utf-8")      # a file of its own, so that the font beside the post may be loaded
    try:
        with sync_playwright() as p:
            browser = open_browser(p)
            g = browser.new_page(viewport={"width": 1200, "height": 630})
            g.goto(draft.resolve().as_uri())
            g.evaluate("document.fonts.ready")
            px = g.evaluate(FIT)
            os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
            g.screenshot(path=out)
            browser.close()
    finally:
        draft.unlink()
    print(f"{out}: 1200 x 630, title at {px} px" + ("  WARN: too long for a feed, shorten the title" if px < 44 else ""))


if __name__ == "__main__":
    main()
