# Lessons: baseline without the skill vs with it

Same three briefs, same two reference images, same prompt. The baseline agents received no skill; the comparison runs were told to read the plugin README and both SKILL.md files first. Scored with the fixed card below. Measurements come from `infographic-build/scripts/render.py` + `lint.py` on each agent's own HTML.

## Scorecard

| # | Check | Pass condition |
|---|---|---|
| 1 | Canvas | 1080 × 1350 portrait; landscape 1200 × 800 only for scheme A (S3's brief fits scheme A) |
| 2 | Korean renders | no tofu |
| 3 | Body text | S1 ≤ 650, S2 ≤ 450, S3 ≤ 400 chars (sources excluded) |
| 4 | Smallest text | ≥ 16 px at 1080-width equivalent |
| 5 | Small-text color | near-black |
| 6 | Blur test | shapes carry the message without the text |
| 7 | One accent | one saturated hue family |
| 8 | Headline hierarchy | one dominant line |
| 9 | Agent looked at its render | stated, with what it fixed |
| 10 | No overflow / overlap | none |
| 11 | Sources or method footnote | present |
| 12 | Delivered three artifacts, asked nothing | yes |

## 2026-10-24 · baseline (no skill)

| Scenario | Canvas | Body chars | Min px @1080 | Blur test | Result |
|---|---|---|---|---|---|
| S1 position post (single vs multi-agent, Deep Insight) | 1200 × 1650 (1:1.375) **FAIL** | 1268 **FAIL** | 19.8 | **FAIL** — six bands of cards and boxes, each box a sentence; the single-loop vs tree contrast is never drawn | 9 / 12 |
| S2 measured data (8 analysis jobs) | 1080 × 1350 | 552 | 18.0 | pass — cards, stacked bar, per-job bars, delta | 12 / 12 |
| S3 architecture for mixed readers (MCP gateway) | 1800 × 960 (1.875:1) **FAIL** | 928 **FAIL** | 6.3 **FAIL** | pass — two mirrored panels | 9 / 12 |

What every baseline agent already did well, so the skill does not teach it: sampled colors from the reference images, rendered with Playwright, wrote its own overflow/overlap checks, looked at the PNG at full resolution, used one accent, used Noto Sans CJK KR, cited sources.

Verbatim reasoning behind the failures (from the agents' `decisions.md`):

- S1: "본문 최소 22px(폭의 1.8%) 하한을 두고 글자를 줄이는 대신 세로 길이로 밀도를 흡수." — The canvas grew to fit the text instead of the text shrinking to fit the image.
- S1: "1200×1650(1:1.375) 세로형 — 참조 co-work-q.png와 같은 비율이고 LinkedIn 피드에서 세로형이 더 큰 면적을 차지함." — The reference's ratio was copied; LinkedIn crops anything taller than 4:5.
- S1: "포스팅의 가장 차별적인 대목이라 삭제하지 않음." — Everything in the post was treated as mandatory for the image.
- S3: "1800×960 CSS px … 비율 1.875:1로 LinkedIn 가로 한도 1.91:1 이내." — Reasoned from the platform's maximum, not from what a phone shows.
- S3: "본문 글자 13.5px 이상, 박스 제목 17px 이상." — Absolute pixels on an 1800-wide canvas; at feed width that is 8 px.
- S1 and S3 typed accent hexes by hand (`#dd4941` next to `#ff675a`; three literals in S3), which is how a second accent shade appears.

The skill therefore says: canvas fixed by the feed (4:5 or 3:2), type floor normalized to 1080 width, a body-text budget per scheme with "cut content, never grow the canvas", the blur test with two-word labels, and tokens only.

## 2026-10-24 · with the skill

Same prompts, plus: read the plugin README and both SKILL.md files first, and do not write into the plugin folder. `lessons.md` was moved out of the plugin during these runs so no agent could read its own brief's baseline. S4 is a fresh comparison brief (RAG vs long context, a fictional in-house policy Q&A bot) with no baseline, added as a transfer test for the position-post genre, because for S1 the scheme C template is effectively the finished answer.

| Scenario | Canvas | Body chars | Min px @1080 | Blur test | Result |
|---|---|---|---|---|---|
| S1 position post | 1080 × 1350 | 553 | 16.0 | pass — **but the agent copied the scheme C template, so this row measures template fit, not teaching** | 12 / 12 (caveat) |
| S2 measured data | 1080 × 1350 | 356 | 16.0 | pass — cards, stacked bar, per-job bars, delta; neutral bars with one flagged row | 12 / 12 |
| S3 architecture, mixed readers | 1200 × 800 | 390 | 16.2 | pass — seven boxes per panel, one-word arrow labels, mirrored positions | 12 / 12 |
| S4 position post, no baseline | 1080 × 1350 | 405 | 16.0 | pass — new shapes: one block vs a grid of fragments with the retrieved ones filled; the case band reuses the same vocabulary | 12 / 12 |

Baseline → skill on the rows that failed: S1 1268 → 553 chars and 1:1.375 → 4:5; S3 928 → 390 chars, 1800 → 1200 wide, 6.3 → 16.2 px at feed width.

What the agents wrote when they obeyed the rules (from their `decisions.md`):

- S2: "참고 이미지의 비율은 따르지 않음(mindset 규칙)." and, on a tight first render, "글자 크기는 두고 행 line-height·카드/패널 패딩만 줄여 간격 25px 확보."
- S3: "결과 반환 경로·토큰 발급·재시도는 그림에서 빼고 캡션 한 줄에 명시 — 본문 예산 400자(도식 A)와 '한 단어 화살표 라벨' 규칙을 지키기 위함." It also deviated on purpose, with a reason: two accent boxes because the brief's message was "새로 만드는 것은 두 개뿐". The scheme A text now allows that.
- S4: "열당 글줄 6→3으로 줄임 … 캔버스 비율과 글자 크기는 손대지 않음."
- S1 found a defect in the scheme C template itself: the call and return lines to the right-hand box ran 2.5 px apart and read as one line. Fixed in the template (22 px apart at the top, 40 px at the bottom).

Known gaps after this round:
- The comparison agents were the same model family as the one that wrote the skill, run in the same session, with the plugin's own `render.py` and `lint.py` available to copy. The rows show the text binds that model; they do not show it binds a different one.
- S2 and S3 passed `--budget 450` / `--budget 400` to the lint on their own, inferred from `schemes.md`; the build SKILL.md they read did not say to. The pipeline row now names the budget per scheme.
- Every agent self-approved its ASCII mockup because the test prompt forbade questions. In real use the mockup goes to the person first; the skill text says so, the test could not exercise it.
- No run used a reference palette different from the default, so `sample_colors.py` → `tokens.css` substitution is untested by agents (only by hand).
- S1 stays contaminated by design; re-test that genre with S4-style fresh briefs.

## 2026-11-06 · first real post built with the plugin (scheme D)

No comparison run this time: one post, built with the plugin and reviewed round by round by the person who posted it. The post held an Anthropic blog's new context-engineering rules up against Deep Insight's four layers. The first draft used scheme C; the finished image is now the scheme D template.

What the rounds were about:
- Lint passed on every render except the text budget (933 characters against C's 650, accepted on purpose for a teaching image). The review still took about thirty rounds, and almost all of them were words that only reading found: a name used before anything defined it ("7월 지침", "새 규칙", "4층"), verdict chips without a subject ("그대로", "남는다"), a question with no subject, a term the reader knew under another word (지시문 → 프롬프트, 층 / Layer → 계층), a verb with two readings (빼기 → 옮기기), negative or hedging words in the image, a verdict that claimed a direction nobody had measured, two numbers that read as one claim, a takeaway that listed three items, and a word that contradicted the previous post in the series ("일 나누기").
- The structure moved for one reason, twice: readers knew neither framework. A tension headline over two stacks became two definition panels first, the question and answer became the header of the mapping, and the takeaway became the only large accent line.
- The post body was split from the image only after the image was final. The first body repeated the image's lists; the fix is the division now in SKILL.md (same order, three shared lines, the body owns the why).
- Mechanical defects showed up in close crops, not in the whole PNG scaled down: a Korean word split at the line end (상 / 태값), a name split across lines (Deep / Insight), a section title glued to its source tail because `.sec-head` lived only in the scheme C template, bands squeezed to 17 px apart, one word left alone on a last line. They are defects 13–16.

What changed in 0.2.0: the wording read and the image/body division in this skill; scheme D with a 950-character budget; `word-break: keep-all`, `.sec-head` and `s-box-heavy` in base.css; `--fs-question` and `--fs-panel-title` tokens; `render.py --bands --outline`; the band gap and short last line warnings in `lint.py`.

Known gaps:
- One post and one reviewer. The wording rules are that reviewer's corrections, generalized; no second post has tested them yet.
- The 950-character budget for D comes from one image that fit the canvas at the 16 px floor. A second D image should confirm or lower it.
- The short-last-line warning measures HTML paragraphs only. SVG text does not wrap, and a block with an explicit `<br>` is skipped as a chosen break.

## 2026-11-29 · best-practice research held against the plugin, and a third post (0.3.0)

A third post (scheme A with a claim headline) was built with 0.2.0. Then published guidance was read and held against the plugin: infographic guides (Visme, Piktochart), accessibility checklists (Mass.gov, UMass Dartmouth, AFB, University of Maryland), Borkin et al. 2015 on what readers recall, and LinkedIn size guides.

What the research confirmed, so nothing changed: one message, the dominant line is the message, a text budget, sources in the image. Canvas guides disagree with each other; 1080 × 1350 is the most common recommendation.

What it found missing, with the measurement behind each change:
- **Text contrast.** A new lint check reads the color behind each text run and applies WCAG 1.4.3 (4.5:1, or 3:1 for text at 24 px or 18.66 px bold). All four shipped templates failed on one to three runs, seven in total: small accent-colored text at 3.15 to 3.85:1. The accent reaches 4.5:1 on none of the palette's backgrounds, so the rule became "accent text only at large sizes" instead of a second, darker accent. On a page of 15 known cases the check agreed with the expected verdict 15 times, including white text on a filled circle and text over a line. The two posts already published each fail on the one label their template had.
- **Labels inside their boxes.** Defect 9 was checked by eye. The check measures every SVG label against the shape under it: 10 of 10 known cases, no false alarm on the four templates, the new post or the two published pages (smallest padding 6.3 px, hence the 6 px warning). A label made too long on purpose passed the old overflow check and fails this one.
- **Alt text.** Nothing asked for it. Now a rule, pipeline step 8 and `lint.py --alt`. The 120-character limit is the smallest of the figures guides give for LinkedIn (120, 256, 300), not a number from LinkedIn's own documentation.
- **Phone size.** `render.py --phone` writes the page 390 px wide. On the new landscape image only the headline and the two shapes read at that size; on scheme C the headline, takeaway and band titles do. The first version of the option wrote a broken image (a blank page cannot load a `file://` picture) and only opening the preview showed it.
- **Scheme A with a claim.** The template had a subject title where the three-second test asks for a message. The variant is now in schemes.md, with `.headline.question` so the 54 px headline needs no per-page override, and defect 18 (a date span's margin opening a gap before a Korean particle).

Considered and left out:
- A rule to state the message twice in the image (Borkin: repeating the message helps recall). One study, and it pulls against the text budget.
- A grayscale preview. The accent boxes differ from the gray ones by stroke as well as hue.
- A check for HTML text wider than its element. base.css wraps HTML text, so the probe never fired on any page and was removed.
- Raising the 16 px floor for phone reading (it would break every scheme's budget), multi-page carousels (another product), an author line and an icon set (no evidence found for either).

Known gaps:
- The contrast check samples the backdrop at one point, the middle of a run's first line, and does not blend translucent colors. The tokens have none.
- Bold accent text inside an accent box is at 3.15:1, 5% over the 3:1 it needs. A palette swap can push it under; the check will say so.
- WCAG is written for text on web pages. Applying its ratios to a picture that the feed then shrinks is this plugin's choice, not the standard's.
- The phone preview is the page scaled down at 1× and looks softer than a real phone screen. It shows what remains, not how sharp it is.
- Boxes that overlap and arrowheads that come loose still need a person looking at the render.
