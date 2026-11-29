#!/usr/bin/env python3
"""The words of a deck as a file, and a check that the deck still says them.

usage: python3 content.py extract <index.html> [-o content.md]     write the words (stdout without -o)
       python3 content.py check   <index.html> <content.md>         exit 1 when the deck and the file differ

The file is what was agreed: one "## N. title" per slide, one "- " line per block of text in reading order
(`클릭 k` after a block that a click reveals), "- 그림: " for an image's alt text, "> 노트: " and "> 각주: " for
speaker notes and footnotes. Lock the wording in this file slide by slide, build index.html from it, and run
`check` before every capture: a word changed on a slide but not in the file (or the other way) is named with both
wordings. After an agreed change, write the file again with `extract`.
Needs: python3 with playwright and its Chromium (the same as capture.py).
"""
import difflib
import os
import sys

from playwright.sync_api import sync_playwright

WORDS_JS = r"""
() => {
  const INLINE = {SPAN:1,B:1,BR:1,A:1,I:1,EM:1,STRONG:1,SUP:1,SUB:1};
  const norm = t => t.replace(/\s+/g, ' ').trim();
  const words = el => { const c = el.cloneNode(true); c.querySelectorAll('br').forEach(b => b.replaceWith(' / ')); return norm(c.textContent); };
  function walk(root, out) {
    if (!root || root.tagName === 'TEMPLATE' || root.tagName === 'svg' || root.tagName === 'SCRIPT') return;
    if (root.tagName === 'IMG') { if (root.getAttribute('alt')) out.push({text: '그림: ' + norm(root.getAttribute('alt')), step: 0}); return; }
    const kids = [...(root.children || [])];
    if (kids.every(k => INLINE[k.tagName]) && (root.textContent || '').trim()) {
      const st = root.closest('[data-step]'), step = st ? parseInt(st.dataset.step, 10) || 0 : 0;
      const cs = getComputedStyle(root), cells = kids.filter(k => k.tagName !== 'BR');
      if (cells.length > 1 && cs.display.includes('grid')) {      // a grid of spans is a table: one line per row, cells joined with " | "
        const cols = cs.gridTemplateColumns.split(' ').filter(Boolean).length || cells.length;
        for (let k = 0; k < cells.length; k += cols) {
          const row = cells.slice(k, k + cols).map(words).filter(Boolean).join(' | ');
          if (row) out.push({text: row, step});
        }
        return;
      }
      if (cells.length > 1 && cs.display.includes('flex')) { out.push({text: cells.map(words).filter(Boolean).join(' '), step}); return; }
      out.push({text: words(root), step}); return;
    }
    kids.forEach(k => walk(k, out));
  }
  const items = (s, cls) => { const t = s.querySelector('template.' + cls); return t ? [...t.content.querySelectorAll('li')].map(words) : []; };
  return {title: document.title, slides: [...document.querySelectorAll('.slide')].map((s, i) => {
    if (window.deck && window.deck.show) window.deck.show(i, 99); else s.classList.add('active');   // a hidden slide has no layout: its grids report no columns
    const lines = []; walk(s, lines);
    return {n: i + 1, title: s.dataset.title || '', lines, notes: items(s, 'notes-src'), refs: items(s, 'refs-src')};
  })};
}
"""
HEAD = "<!-- The agreed words of the deck, one line per block of text. `content.py check index.html content.md` compares them with the deck. -->"


def read_deck(path):
    url = path if path.startswith("http") else "file://" + os.path.abspath(path)
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page()
        pg.goto(url + ("&" if "?" in url else "?") + "view=slide"); pg.wait_for_load_state("domcontentloaded")
        data = pg.evaluate(WORDS_JS); b.close()
    return data


def slide_lines(s):
    out = [f"- {l['text']}" + (f" `클릭 {l['step']}`" if l["step"] else "") for l in s["lines"]]
    return out + [f"> 노트: {t}" for t in s["notes"]] + [f"> 각주: {t}" for t in s["refs"]]


def to_md(data):
    parts = [f"# {data['title']}", "", HEAD]
    for s in data["slides"]:
        parts += ["", f"## {s['n']}. {s['title']}", ""] + slide_lines(s)
    return "\n".join(parts) + "\n"


def parse_md(text):
    """{slide number: (title, [lines])} from a words file; anything before the first "## " is ignored."""
    slides, cur = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            num, _, title = line[3:].partition(". ")
            cur = int(num) if num.isdigit() else len(slides) + 1
            slides[cur] = (title.strip(), [])
        elif cur is not None and line.strip() and not line.startswith("<!--"):
            slides[cur][1].append(line.rstrip())
    return slides


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("extract", "check"):
        print(__doc__); sys.exit(2)
    data = read_deck(sys.argv[2])
    if sys.argv[1] == "extract":
        md = to_md(data)
        if "-o" in sys.argv:
            out = sys.argv[sys.argv.index("-o") + 1]
            open(out, "w", encoding="utf-8").write(md)
            print(f"{len(data['slides'])} slides → {out}")
        else:
            sys.stdout.write(md)
        return
    if len(sys.argv) < 4:
        print(__doc__); sys.exit(2)
    want = parse_md(open(sys.argv[3], encoding="utf-8").read())
    have = {s["n"]: (s["title"], slide_lines(s)) for s in data["slides"]}
    bad = 0
    for n in sorted(set(want) | set(have)):
        if n not in want:
            print(f"slide {n} · {have[n][0]}: on the deck, not in content.md"); bad += 1; continue
        if n not in have:
            print(f"slide {n} · {want[n][0]}: in content.md, not on the deck"); bad += 1; continue
        rows = []
        if want[n][0] != have[n][0]:
            rows += [f"  content.md : ## {want[n][0]}", f"  index.html : ## {have[n][0]}"]
        for d in difflib.ndiff(want[n][1], have[n][1]):
            if d.startswith("- "): rows.append(f"  content.md : {d[2:]}")
            elif d.startswith("+ "): rows.append(f"  index.html : {d[2:]}")
        if rows:
            bad += 1; print(f"slide {n} · {have[n][0]}"); print("\n".join(rows))
    if bad:
        print(f"{bad} slide(s) differ. Agree on the wording, then change the other side (or `extract` again).")
        sys.exit(1)
    print(f"{len(have)} slides match content.md")


if __name__ == "__main__":
    main()
