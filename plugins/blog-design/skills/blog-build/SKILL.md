---
name: blog-build
description: Turn an approved Markdown post into one web page and put it online. Its scripts, not hand-written HTML, make the page - they number the sources like a paper, check the words, draw the link preview picture, build the page (light and dark, tables that become cards on a phone) and check it at eleven screen widths. A guide explains publishing on GitHub Pages. Use when a blog post or article in Markdown must become a page, when references need numbering, when a published post needs a correction, or when a page breaks on a phone. Do not use to write the text (blog-mindset), for slides or for a web application. Korean triggers - 블로그 HTML로 만들어줘, 블로그 게시해줘, GitHub Pages에 올려줘, 참고 문헌 번호 매겨줘, 블로그 페이지 점검, 게시한 글 고쳐줘.
---

# Blog Build

[blog-mindset](../blog-mindset/SKILL.md) says what the post is. This skill makes the page.

**Do not write the HTML, the reference numbers or a check yourself, not even for a short post: run the scripts below.** They give every post the same page and find what reading misses. Your work is what a script cannot judge.

## Files

```
my-post/
  post.md        the text, the only file edited by hand (copy templates/post.md)
  refs.tsv       one line per source
  words.txt      words the author corrected (optional)
  images/        figures and preview.png
  site/          made by build_page.py; this is what gets published
```

## Pipeline

Run the commands from the folder of the post; `scripts/` stands for the scripts folder of this skill.

| # | Step | Command | Stop if |
|---|---|---|---|
| 1 | Text | copy `templates/post.md`; what the builder reads is in [references/markdown.md](references/markdown.md) | the author has not approved the text |
| 2 | Sources | `python3 scripts/number_refs.py post.md refs.tsv` | an address has no line in `refs.tsv`: open the page, then add publisher, title, kind and date. Never invent them |
| 3 | Words | `python3 scripts/check_text.py post.md --since 2026 --words words.txt` | any FAIL: change the text until none is left. A source that is too old goes out together with its sentence; never change its date. Read every WARN |
| 4 | Preview | `python3 scripts/make_preview.py post.md` | the title is reported as too long |
| 5 | Page | `python3 scripts/build_page.py post.md --site site` | it names a line it cannot read |
| 6 | Screens | `python3 scripts/check_page.py site/index.html --shots shots` | any FAIL |
| 7 | Look | open every picture in `shots/`; read the figures at phone size | you are reading code instead of the picture |
| 8 | Links | `python3 scripts/check_links.py post.md`, once, on the day of publishing | a link is dead. Open the ones marked `look` by hand |
| 9 | Publish | [references/publish.md](references/publish.md) | the author has not said yes to making it public |
| 10 | Compare | `python3 scripts/check_page.py <address> --same site --shots live` | a file at the address differs |

After any change to the text, start again at step 2. All scripts can run again without harm.

## Rules that save a second round

- **Change `post.md`, never the page.** The next build overwrites the page.
- **`--since`** takes the year of the post. Leave out `--words` when there is no `words.txt`.
- **When the author corrects a word**, add it to `words.txt` (pattern, tab, reason) and run step 3 again. The list names every other place.
- **A figure stands on a line of its own**, with alt text, and its caption right below: `*그림 1. …*`. Pictures under 2 MB.
- **The first column of a table names the row.** On a phone the row becomes a card with that name on top, and every other cell carries its column heading.
- **Links to sources stay ordinary** in the text, `([publisher](address))`. The script adds the numbers.
- **The look** is in `templates/blog.css`. For another color set `accent:` in the post; steps that stay readable are worked out from it.

## What the scripts cannot see

- whether a sentence is true, or whether a source says what the text says
- whether small words inside a picture can be read on a phone
- whether the preview picture looks right in the feed: paste the address into a draft post and look

## Environment

Python 3.9 or later. Steps 2, 3, 5 and 8 need nothing else. Steps 4, 6 and 10 need `playwright` and Chrome or its Chromium (`python3 -m pip install playwright`, `python3 -m playwright install chromium`). Without them say which steps were skipped; do not report them as passed. Step 8 and publishing need the network.
