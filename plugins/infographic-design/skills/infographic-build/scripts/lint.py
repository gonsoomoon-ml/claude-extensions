#!/usr/bin/env python3
"""Judge a render report against the infographic rules that a script can check.

usage: python3 lint.py report.json [--budget 650] [--min-font 16] [--small 20] [--light 0.30] [--source page.html]
                       [--gap 12] [--short 0.25] [--contrast 4.5] [--contrast-large 3.0] [--pad 6]
                       [--alt alt.txt] [--alt-max 120]

Checks: no overflow, visible-text budget, smallest text size (normalized to 1080 width),
no light color on small text, text contrast against the color behind it (WCAG 1.4.3: 4.5:1,
or 3:1 for large text, which is 24px or 18.66px bold at 1080 width), every diagram label
inside its box (SVG text against the shape under it; HTML text wraps, so it is not checked),
one accent hue family,
no literal hex in the page source (colors belong in tokens.css), and with --alt, an alt text
file that exists and fits --alt-max characters. Exit 1 on any FAIL.
Warnings: a diagram label closer than --pad px to the edge of its box, bands closer than --gap px
(content grew into the spacing), and wrapped paragraphs
whose last line is shorter than --short of their longest line (one word left alone).
Judgment calls (does the shape carry the meaning, is there one dominant headline, can a reader
place every word) stay with the person looking at the PNG and reading render.py --outline.
"""
import argparse, colorsys, json, re, sys

def rgb(c):
    m = re.findall(r"\d+(?:\.\d+)?", c or ""); return tuple(float(x) for x in m[:3]) if len(m) >= 3 else None

def hue_bucket(c):
    v = rgb(c)
    if not v: return None
    h, l, s = colorsys.rgb_to_hls(*(x/255 for x in v))
    if s < 0.25 or l > 0.92 or l < 0.08: return None   # neutrals, near-white, near-black
    return int(h * 12)                                   # 30-degree buckets

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report"); ap.add_argument("--budget", type=int, default=650)
    ap.add_argument("--min-font", type=float, default=16); ap.add_argument("--small", type=float, default=20)
    ap.add_argument("--light", type=float, default=0.30); ap.add_argument("--source")
    ap.add_argument("--gap", type=float, default=12); ap.add_argument("--short", type=float, default=0.25)
    ap.add_argument("--contrast", type=float, default=4.5); ap.add_argument("--contrast-large", type=float, default=3.0)
    ap.add_argument("--pad", type=float, default=6)
    ap.add_argument("--alt"); ap.add_argument("--alt-max", type=int, default=120)
    a = ap.parse_args()
    rep = json.load(open(a.report, encoding="utf-8"))
    scale = 1080 / rep["viewport"]["w"]
    fails, rows = [], []
    def check(name, ok, detail):
        rows.append((name, "PASS" if ok else "FAIL", detail))
        if not ok: fails.append(name)

    check("overflow", not rep["overflow"], f"maxBottom {rep['maxBottom']}/{rep['viewport']['h']}, maxRight {rep['maxRight']}/{rep['viewport']['w']}")
    runs = rep["runs"]
    FOOTER_ROLES = ("source", "caption", "s-text-3")
    has_roles = any(any(k in r.get("roles", "") for k in FOOTER_ROLES) for r in runs)
    if has_roles:   # pages built on base.css: footers are the elements with footer roles
        body = sum(r["chars"] for r in runs if not any(k in r.get("roles", "") for k in FOOTER_ROLES))
        note = f"{body} body chars (budget {a.budget}); {rep['totalChars']} incl. source/caption roles"
    else:           # no role classes: count everything, so a wide canvas cannot hide text as 'footer'
        body = rep["totalChars"]
        note = f"{body} chars, no source/caption roles found so footers are included (budget {a.budget})"
    check("text budget", body <= a.budget, note)
    small = [r for r in runs if r["fontPx"] * scale < a.min_font]
    check("min font", not small, f"smallest {min(r['fontPx'] for r in runs) * scale:.1f}px at 1080 width" + (f"; too small: {[r['text'][:18] for r in small[:4]]}" if small else ""))
    small_runs = [r for r in runs if r["fontPx"] * scale <= a.small and (r["lum"] or 0) > a.light]
    white = [r for r in small_runs if (r["lum"] or 0) > 0.95]          # white on a filled badge is fine; verify by eye
    light = [r for r in small_runs if (r["lum"] or 0) <= 0.95]
    check("small text color", not light, "all small text near-black" if not light else f"light small text: {[(r['text'][:18], r['color']) for r in light[:4]]}")
    if white: rows.append(("white small text", "WARN", f"verify these sit on a filled shape: {[r['text'][:12] for r in white[:4]]}"))
    if any(r.get("contrast") is not None for r in runs):   # reports from render.py 0.3+
        def need(r):   # WCAG large text: 24px, or 18.66px bold
            px = r["fontPx"] * scale
            return a.contrast_large if px >= 24 or (r.get("bold") and px >= 18.66) else a.contrast
        low = [r for r in runs if r.get("contrast") is not None and r["contrast"] < need(r)]
        shown = [(r["text"][:14], "%.0fpx" % (r["fontPx"] * scale), r["contrast"]) for r in low[:4]]
        check("contrast", not low, f"every text run reaches {a.contrast:g}:1 ({a.contrast_large:g}:1 for large text)" if not low else
              f"{len(low)} run(s) under the ratio: {shown}; accent text is for large sizes, small labels near-black")
    if "labels" in rep:   # reports from render.py 0.3+
        # a label crosses its box sideways at padX < 0; the text box is taller than the glyphs, so allow 2px up and down
        out = [l for l in rep["labels"] if l["padX"] < 0 or l["padY"] < -2]
        check("label fit", not out, f"{len(rep['labels'])} diagram labels stay inside their shapes" if not out else
              f"{len(out)} label(s) cross the edge of their box: {[l['text'][:16] for l in out[:4]]}; shorten the text or widen the box")
        tight = [l for l in rep["labels"] if l not in out and l["padX"] * scale < a.pad]
        if tight: rows.append(("label padding", "WARN", f"{len(tight)} label(s) within {a.pad:g}px of the box edge: {[(l['text'][:14], l['padX']) for l in tight[:4]]}"))
    hues, sat = {}, set()
    for c in [r["color"] for r in runs] + list(rep.get("shapeColors", {}).keys()):
        hb = hue_bucket(c)
        if hb is not None: hues.setdefault(hb, set()).add(c); sat.add(c)
    check("one accent", len(hues) <= 1, f"{len(hues)} saturated hue families in text and shapes: {[sorted(v)[0] for v in hues.values()]}")
    if len(sat) > 2: rows.append(("accent shades", "WARN", f"{len(sat)} distinct saturated colors (stroke + fill is 2): {sorted(sat)[:5]}"))
    if a.source:
        src = open(a.source, encoding="utf-8").read()
        body = re.sub(r"<style.*?</style>", "", src, flags=re.S)
        hexes = sorted(set(re.findall(r"#[0-9A-Fa-f]{6}\b", body)))
        check("no literal hex", not hexes, "colors come from tokens.css" if not hexes else f"literal colors in page: {hexes[:6]}")
    if a.alt:   # the text a screen reader speaks in place of the image
        try: alt = " ".join(open(a.alt, encoding="utf-8").read().split())
        except OSError: alt = ""
        check("alt text", 0 < len(alt) <= a.alt_max, f"{len(alt)} chars (limit {a.alt_max})" if alt else
              f"{a.alt} is missing or empty: say the message and what the shapes show, in one or two sentences")
    secs = sorted(rep.get("sections", []), key=lambda x: x["top"])
    gaps = [(q["top"] - p_["bottom"], p_["name"], q["name"]) for p_, q in zip(secs, secs[1:])]
    if gaps:
        g, n1, n2 = min(gaps, key=lambda x: x[0])
        if g * scale < a.gap: rows.append(("band gap", "WARN", f"{g}px between {n1} and {n2} (want >= {a.gap:g}); cut a line before shrinking type"))
        else: rows.append(("band gap", "PASS", f"bands at least {min(x[0] for x in gaps)}px apart"))
    if "blocks" in rep:   # reports from render.py 0.2+
        tails = [b for b in rep["blocks"] if b.get("lines", 0) >= 2 and b.get("lastLineRatio", 1) < a.short]
        if tails: rows.append(("short last line", "WARN", f"{len(tails)} wrapped line(s) end in a short tail: {[b['text'][-12:] for b in tails[:4]]}; rephrase or move a word"))
        else: rows.append(("short last line", "PASS", "no wrapped line ends with a word left alone"))
    w = max(len(n) for n, _, _ in rows)
    for n, s, d in rows: print(f"{s}  {n:<{w}}  {d}")
    print("RESULT:", "FAIL" if fails else "PASS")
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
