---
name: deck-web
description: Build a slide deck as one HTML file in the deck-mindset house style — aurora-black tokens on a 1280×720 canvas, click builds, speaker notes, keys, an optional 한|EN toggle driven by one JSON map — then check every slide for overflow with a Chromium capture and publish it as a link on S3 + CloudFront. Use when the deck must be a URL (a LinkedIn post, a page to send) or when a web deck needs an English side; the pptx twin is deck-build.
---

# Deck Web

`deck-mindset` says *what* a good slide is. `deck-build` makes the .pptx. This skill makes the same deck as
**one HTML file** that opens from a link: the thumbnail is the cover, clicks build each slide, notes sit under
it, one button flips the whole deck to English, and a phone gets a reading view it can scroll.

Born from a 13-slide deck shipped 2026-10-30/31 — Korean with an English toggle, public on CloudFront, with a
pptx twin built from the same coordinates.

## The pipeline

| # | Step | Output | Stop if |
|---|---|---|---|
| 1 | **Lock the content** | `content.md` — the agreed words, one line per block of text, with clicks and notes, approved one slide at a time | wording still moving |
| 2 | **Copy the template** | `templates/deck.html` → `web/index.html` | you start from a blank page |
| 3 | **Fill the slides** | one `<section class="slide">` per slide, layout classes from the template, `data-section` for the rail, an `id` on every slide a link goes to, `data-step` for click order, notes in `<template class="notes-src">` | a literal size or hex outside `:root`; a new layout when a template one fits; a link by number |
| 4 | **Check the words, capture and look** | `python3 scripts/content.py check web/index.html content.md`, then `python3 scripts/capture.py web/index.html out/` → `out/sNN.png`, `out/phone.png` + issues | any issue — or you are reading code instead of the render |
| 5 | **Cover image** | `cp out/s01.png web/cover.png` — the og:image, the preview card on LinkedIn | the question is not readable at thumbnail size |
| 6 | **English (optional)** | `capture.py --inventory keys.json` → write `en.json` → `inject-i18n.py` → `capture.py --lang en --noember` | any issue in the Noto-only render |
| 7 | **Publish** | `bash scripts/deploy-s3-cloudfront.sh <name> web [--without-notes] --check content.md` — the first run creates a public surface, so the person runs it | notes that are for the speaker only still in the page; the live page does not match content.md |

## The file

- **Canvas** 1280×720 px = 13.333×7.5 in at 96 px/in, scaled to the window. Every coordinate is a canvas px,
  so the pptx build can reuse it as is.
- **Tokens** in `:root`: the aurora-black colors (coral = pillar 1, blue = pillar 2, gray = everything else) and
  the type scale 53 / 40 / 32 / 24 / 20 / 13.3 px (= 40 / 30 / 24 / 18 / 15 / 10 pt). Three sizes per slide at
  most, 20 px floor, 13.3 px for sources only.
- **Color on terms, not sentences**: in the title and the takeaway, the one to three terms that carry the
  slide take the pillar color (`<span class="p1">` coral, `<span class="p2">` blue); box titles take their
  pillar's color; everything else stays white or gray. A whole sentence in color reads as decoration.
- **Layouts in the template**: question cover · rail + title + takeaway · pillar cards (question ▼ answer) and
  option cards (badge · lines · verdict) · bridge chip · section head (`.sechead`: the step's name, one line, a
  linked row per slide of the step) · flow diagram (absolute nodes + one SVG of connectors) · table (`.tbl`: header
  row + cells, columns from `--cols`) · step grid · glossary rows · figure with overlays. Each is one CSS block —
  delete the ones the deck does not use.
- **Links go by slide name.** Give a slide an `id` and link to it as `href="#table"` (or `#table.2` for a build
  step); the engine finds the slide wherever it now is and the address shows its number. A link by number
  (`#5`) breaks the day a slide is inserted before it.
- **The rail is drawn from `data-section`.** Each slide names its step (`data-section="해법"`); the engine lists
  the steps in the order they first appear, each a link to its first slide, the slide's own step in bold. A
  `.chip` written in a `<p class="rail">` stays after the steps; a rail written by hand is left alone; the cover
  gets none. In English each step name is one key of `en.json`.
- **Columns come from a variable.** A table's columns are `style="--cols: 200px 1fr 190px"`, never
  `grid-template-columns` in a class or a style attribute: either outranks the reading view's one-column rule,
  and the table runs off a phone. Mark a cell that must stay on one line `data-oneline`.
- **Builds**: `data-step="n"` shows at click n. Move with ←/→, PageUp/Down, Space, Home/End, a click or tap on the
  slide, or one finger across it. The address follows as `#slide.step`, so a copied link opens the same state.
- **Two views**: the slide view scales the canvas to the window. Under 700 px wide that draws 20 px text at 6 px,
  so a phone opens the **reading view**: slides stacked on one scrolling page, every build shown, type on a
  reading scale, grids in one column. A block drawn at canvas coordinates (`.diag`, `.fig`, `.bridge`, or anything
  you mark `data-wide`, such as a wide table) keeps its scale and scrolls sideways in its own box. `?view=read` /
  `?view=slide` and R choose the view. A layout you add needs its own `body.read` rules, after the template's.
- **Notes and footnotes**: `<template class="notes-src">` / `refs-src` inside each slide; N shows them under it.
  Notes are part of the page: a visitor reads them with N. Write them for the audience, or publish `--without-notes`.
- **Controls row** under the slide: ← 이전 · 다음 → · 한|EN · 읽기 보기 (R) · 노트 (N) · 전체 화면 (F) · count.
  Fullscreen hides the row, so every control also has a key (E for language).
- **No chrome**: no page numbers, no logo, no footer. The rail (문제 · 접근 · 해법 · 적용, current step in coral,
  each step a link) is the only furniture.

## Korean wording — rules from the first deck's text review

The render check finds overflow; it does not find a strange word. Read every slide's words box by box before
the first capture, and apply these (each one replaced a word a reader stumbled on):

- **Box names are the concept diagram's names.** Coin nothing: no 카탈로그 or 관문 when the diagram says
  Agent Registry and 도구 게이트웨이. A product name stays as the diagram writes it (Agent Registry, not 등록부).
- **Say the names, not the frame.** No 기둥 · 축 · 트랙 on a slide — the two names themselves carry the structure.
- **Plain words over jargon and transliteration.** 토큰 → 호출자 검증 / 로그인 정보 · CI → 올리면 자동 보안 검사 ·
  넷 → 네 가지 · 길 → 절차 / 경로 · 퍼짐 → 공유. Only product and protocol names stay in English.
- **Say the effect, not the actor.** "IT 가 넣어 둠" → "직원은 못 고침 / 미리 들어 있음".
- **One enforcement point per type, not layers.** 두 겹 · 1차/2차 · 거름망 → 막는 곳은 유형마다 하나.
- **No literal or awkward phrases.** Read each line aloud in 합니다체; "한 문으로" kinds of phrases go.
- **Count with 가지, and keep measured numbers off the slide** — they go to the notes with their source.
- **Say what changes.** A verb of change names its subject: "평소보다 갑자기 늘면" → "에이전트의 토큰·호출이 자기 평소보다
  갑자기 늘면". A row in a list or a section head says what its slide says, as a sentence, not only the slide's name.
- **A box name in a table gets its product beside it** — the same pair as the glossary (에이전트 게이트웨이 ·
  AgentCore Gateway), so the reader never has to guess which product a box is.

## English side

One file, two languages. The key is the Korean `innerHTML` of each leaf element (whitespace-normalized); the
value is the English `innerHTML` with the same tags. `<title>`, `alt`, `aria-label` and `data-title` use the
same map. The engine swaps text in place and re-applies the build step; layout stays. `?lang=en` beats the
remembered choice, and the button hides itself when the map is empty.

- English runs 10–20% longer. The `html[lang=en]` block steps the dense blocks down one size (never under
  18 px); shorten the English before touching sizes.
- A visitor's browser has no Amazon Ember, so Latin renders in Noto Sans KR, which is wider: `capture.py` checks
  that condition too, in both languages (`[noto]` marks an issue only it shows).
- The og:image and the thumbnail stay Korean — one image.

## The words file

`python3 scripts/content.py extract web/index.html -o content.md` writes the deck's words: `## N. title` per
slide, one `- ` line per block of text (a grid row reads `a | b | c`, a line break ` / `, `클릭 k` after what a
click reveals), `> 노트:` and `> 각주:` lines. `content.py check web/index.html content.md` names the slide and both
wordings when the deck and the file differ. The file is what was agreed: change it first, or `extract` again
after an agreed change — words that live only in a conversation are gone when the conversation is.

## What capture.py checks

Each slide is rendered with every step on (`#N.99`) at scale 1, once with the fonts installed here and once with
Noto only (`--fonts both`, the default). Exit 1 on any issue.

- **Fit**: `past-right` / `past-bottom` (off the canvas, 22 px bottom margin), `nowrap-clip` (a one-line label
  clipped), `past-box-right` / `past-box-bottom` (text outside its nearest bordered or filled box).
- **Type rules**: `small-text` (under 20 px, 18 px in English; the `--cite` size is exempt), `too-many-sizes`
  (more than three sizes on a slide besides `--cite`).
- **Links and one-line cells**: `link-broken` (a link to `#5`, `#5.2` or `#name` with no such slide), and for an
  element marked `data-oneline`: `oneline-wrapped` (it breaks into two lines) and `oneline-tight` (under 8 px to
  spare — the visitor fonts may break it).
- **Images and players**: `img-no-alt`, `img-broken`, `embed-no-referrer` — a YouTube player needs
  `referrerpolicy="strict-origin-when-cross-origin"` or it answers "Error 153". From a `file://` page it answers
  that either way: look at the player on the published address.
- **Phone** (390×844, `out/phone.png`): `phone-not-reading`, `phone-sideways` (the page scrolls sideways),
  `phone-wide` (a block past the right edge outside a `.wide` box), `phone-small-text` (under 14 px).

`--steps` also writes `sNN-k.png` for every build step. It cannot see a detached arrowhead or two boxes
overlapping — look at the PNGs.

## Publish

`deploy-s3-cloudfront.sh <name> [web-dir] [region] [--without-notes] [--check content.md]`: bucket
`<name>-<account>` with public access blocked, an Origin Access Control named `<name>`, a CloudFront distribution
with `index.html` as root. Later runs upload and invalidate only. `--check content.md` waits until the invalidation
is complete and compares the live page with the words file — exit 1 when it says something else. What it uploads is a copy made by `public-copy.py`: `og:image` rewritten to the absolute URL,
notes kept or — with `--without-notes` — removed. The web folder is only read, so the source keeps `cover.png`.

## Environment

`python3` with `playwright` and its Chromium (`python3 -m playwright install chromium`); Noto Sans KR or Noto
Sans CJK KR installed; the `aws` CLI with S3 + CloudFront rights for publishing. No Pillow, no Node.

`reference/lessons.md` holds what the first deck taught; `examples/` has the template rendered in both languages
and the `en.json` that drives the English side.
