# Lessons — from the first web deck (13 slides, Korean + English, 2026-10-30/31)

Each one came from a render, the live page or the author's remark, not from theory. Font-stack and Korean-render
lessons live in `../../deck-build/reference/korean-deck-notes.md` and apply here unchanged.

- **The deck is one file.** Fonts (Google Fonts link), the English map and the engine are inline; only images
  sit beside it. A deploy uploads index.html plus the images; the link is the deliverable.
- **Public visitors do not have Amazon Ember.** The font stack starts with Ember, so the author's machine renders
  narrow Latin; a visitor gets Noto Sans KR, which is wider. The first English render overflowed on 10 of 13
  slides, worst in the Noto-only render — every English check runs with `--noember`.
- **English runs 10–20% longer than Korean.** Fix in this order: shorter English, then the `html[lang=en]` size
  step (one size down, never under 18 px), then wider columns (glossary name column 180 → 200 px). Keep the rules
  under `html[lang=en]` and diff the Korean captures against the pre-change set — they stayed pixel-identical.
- **Translate by element, not by page.** Keying the map on each leaf's Korean innerHTML lets one JSON cover
  slides, notes templates, title, alt and aria text; the markup stays Korean-only, and a missing key leaves
  Korean on screen where the inventory diff catches it.
- **A fixed pill in the corner is invisible.** The first 한|EN toggle was pinned bottom-right; the author said it
  was not easily visible. It moved into the controls row beside ← 이전 / 다음 → with the same button look (current
  language bold).
- **Color the key terms, not the sentence.** The author's rule on the first deck: the title and the takeaway
  carry one to three pillar-colored terms per slide (`.p1` / `.p2`), box titles take their pillar's color and
  only the focus box doubles its border. Everything else stays white or gray, so the colored term is the
  thing the eye lands on.
- **The strange words were found by reading, not by rendering.** The first deck's wording changed in a box-by-box
  read (등록부 → Agent Registry, 넷 → 네 가지, 토큰 → 호출자 검증, 거름망 → 막는 곳은 유형마다 하나 …) after the
  slides already rendered clean. The rules are in SKILL.md, "Korean wording"; do that read before the first capture.
- **Fullscreen hides the controls row.** Every control needs a key: N notes, F fullscreen, E language.
- **og:image must be absolute.** The preview card ignores a relative `cover.png`; the deploy script rewrites it to
  `https://<distribution>/cover.png` on every run, so the source file keeps the relative path.
- **The thumbnail is the cover slide.** One question in three lines and nothing else; the preview card shows those
  lines at thumbnail size. Capture s01.png and ship it as cover.png.
- **One canvas, two outputs.** The 1280×720 px coordinates double as the pptx coordinates (python-pptx at
  96 px/in) and `data-step` numbers double as click-animation steps. Build the HTML first, derive the pptx.
- **A one-line label needs slack.** `white-space: nowrap` labels (chips, sub-boxes, diagram labels) clip without
  a visible wrap; capture.py flags `nowrap-clip`. Mixed Korean/Latin labels run wider than they measure.
- **3–7 px past-box reports on two-line sub-boxes are the Korean descender, not text loss — fix the box anyway.**
  The first deck accepted them; the template's sub-box height went 58 → 62 px so a fresh deck starts at zero issues.
- **No page numbers, no measured numbers on slides** — the author's rule for this deck; numbers live in the notes
  with their source.
- **A phone held upright drew the deck at 6 px.** The second web deck (11 slides for a customer, 2026-11-29) was
  published and then measured at 390 px: the canvas scales to 0.305, body text to 6.1 px, and a tap did nothing.
  The reading view (stacked slides, 17 px body, canvas blocks scrolling sideways at 72%) and tap / swipe came
  from that measurement; `capture.py` now takes the phone picture every run.
- **Notes were public and nobody had decided that.** `notes-src` templates ship inside the page, so N shows them
  to every visitor. The first deck's notes were written for readers; a customer deck's are not. The deploy now
  says which it did, and `--without-notes` leaves them out of the copy it uploads.
- **Korean needs the visitor's fonts too.** "Claude Code / Cowork" fit its 250 px box in Amazon Ember and wrapped
  in Noto Sans KR. `--noember` had been an English-only habit; both conditions are now the default.
- **The agreed words lived only in the conversation.** Eleven slides approved one at a time were recovered from
  the session transcript before the HTML could be built. `content.py` keeps them as `content.md` and names the
  slide when the deck drifts from it.
- **A new check finds old faults.** The first phone pass on the template's English side reported
  `phone-sideways` by 206 px: the English glossary columns outranked the reading view's one-column rule (same
  specificity, later in the file). The reading-view block now sits last in the stylesheet — keep it there.
- **A YouTube player answers "Error 153" without a Referer.** A `file://` page sends none, so every local capture
  shows the error; on the published address the same markup plays. Say `referrerpolicy` on the iframe and look
  at the live page.
- **The first deploy creates a public surface, and a tool-approval classifier blocked it from the session.**
  Bucket + distribution were created by the author's hand; re-deploys (upload + invalidate) ran from the session
  afterward with an explicit go. Keep the script idempotent so the second run is routine.
- **Three slides inserted, links renumbered three times.** The third web deck (19 slides, a proposal, 2026-12-09)
  grew a slide at a time after review. Every insert shifted the rail on every slide, the links in a table and the
  rows of two section heads: one scripted pass each time, checked by clicking every link. Slides now carry an `id`
  and links go by name (`#table`); the rail is drawn from `data-section`; `capture.py` flags `link-broken`.
- **Being last in the file does not beat a longer selector.** The reading view sits last so that it wins ties, but a
  table variant `.pgrid.where.svc4` (three classes) outranked `body.read .pgrid` and kept four columns on a phone.
  The fix that holds for any variant: a layout reads its columns from a variable (`--cols`) and never sets
  `grid-template-columns` itself, so the reading view's rule is the only one that names the property.
- **One word wrapped a row.** Table cells meant to be one line were measured by hand (a `nowrap` span, its width
  over the cell's); adding 스스로 to a sentence pushed it from one line to two, and another cell fit with 3 px to
  spare. `data-oneline` makes that a check: `oneline-wrapped`, and `oneline-tight` under 8 px.
- **The live check was a loop written by hand at every publish.** CloudFront takes minutes; each re-deploy was
  followed by a polling loop around `content.py check <url>`. `--check content.md` waits for the invalidation and
  runs the comparison once.
- **A row of spans with no spaces reads as one word.** Section-head rows written as `<a class="row"><span>이름</span>
  <span>문장</span>` without spaces came out of `content.py` as "전체 구조 1허브 한 곳이 …", and the whole list was one
  key for English. Rows are now `<p class="row"><a>` with a space between the spans: one line, one key each.
- **"What is increased?"** A reader stopped at 평소보다 갑자기 늘면 알림 — the verb had no subject. The line became
  에이전트의 토큰·호출이 자기 평소보다 갑자기 늘면 바로 알립니다; the section-head rows were rewritten the same way, each
  saying what its slide says. Both are now wording rules in SKILL.md.
- **"Which AWS service is that box?"** The table of where each call is stopped named the boxes only (에이전트
  게이트웨이, 도구 게이트웨이); the author asked for the services, and a column with the glossary's pair (AgentCore
  Gateway, Amazon CloudWatch) went in. A box name in a table now gets its product beside it.
