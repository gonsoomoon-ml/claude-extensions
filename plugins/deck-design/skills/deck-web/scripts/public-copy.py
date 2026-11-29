#!/usr/bin/env python3
"""Write the copy of a deck that gets published: index.html with the speaker notes kept or removed and og:image absolute.

usage: python3 public-copy.py <web-dir> <out-dir> [--without-notes] [--og-image https://host/cover.png]

  --without-notes   remove every <template class="notes-src"> — the 노트 (N) button hides itself in a deck with no notes.
                    Notes are part of the page: without this flag any visitor reads them with N or in the page source.
                    Footnotes (refs-src) stay: they belong to the slide.
  --og-image        the absolute address of the preview image (a link preview ignores a relative one)

The source folder is only read. deploy-s3-cloudfront.sh calls this and uploads the copy.
"""
import pathlib
import re
import sys

NOTES = re.compile(r'[ \t]*<template class="notes-src">.*?</template>\n?', re.S)
OG = re.compile(r'<meta property="og:image" content="[^"]*">')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__); sys.exit(2)
    og = sys.argv[sys.argv.index("--og-image") + 1] if "--og-image" in sys.argv else None
    if og: args.remove(og)
    src, out = pathlib.Path(args[0]) / "index.html", pathlib.Path(args[1])
    html = src.read_text(encoding="utf-8")
    n = len(NOTES.findall(html))
    if "--without-notes" in sys.argv:
        html = NOTES.sub("", html)
        print(f"notes: removed from {n} slides (the public page has no speaker notes)")
    elif n:
        print(f"notes: {n} slides carry speaker notes and they stay in the public page — anyone can read them with N. "
              f"Publish with --without-notes to keep them private.")
    if og:
        html, k = OG.subn(f'<meta property="og:image" content="{og}">', html)
        if not k: print("og:image: no <meta property=\"og:image\"> in index.html, nothing rewritten", file=sys.stderr)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
