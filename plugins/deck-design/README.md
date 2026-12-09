# deck-design plugin

Four complementary skills for building slide decks that survive critic review:

| Skill | Type | Purpose |
|---|---|---|
| **[deck-mindset](skills/deck-mindset/SKILL.md)** | Static rules | The vocabulary, hierarchy, and layouts. *What* a good slide is. |
| **[deck-build](skills/deck-build/SKILL.md)** | Build tools | Style tokens, pptxgenjs patterns, QA loop. *How* to produce the file. |
| **[deck-web](skills/deck-web/SKILL.md)** | Build tools | One-file HTML deck — click builds, notes, 한\|EN toggle, a reading view for phones — with capture QA and S3 + CloudFront publish. *How* to ship the deck as a link. |
| **[deck-agent-team](skills/deck-agent-team/SKILL.md)** | Execution tools | Parallel critic agents + orchestrator. *How* to verify a deck against the rules. |

You can use them **independently or together**. They share design intent but have no hard runtime dependency.

## When to use which

| Scenario | Skill to use |
|---|---|
| Designing a new deck from scratch | **deck-mindset** (read SKILL.md, pick layouts, allocate colors) |
| Producing the .pptx once content is locked | **deck-build** (tokens → build script → validate → render → look) |
| A Korean-language deck | **deck-build** (font stack, render artifacts, NFD filenames) |
| Making an existing deck animatable piece by piece | **deck-build** `scripts/split_for_animation.py` (ungroup, split name/description boxes, keep animations) |
| Building on the AWS black template | **deck-mindset** `profiles/aurora-black/` (base template, tokens, named layout builders) + **deck-build** QA loop |
| Building on a plain white background | **deck-mindset** `profiles/light/` (no template file; role table, helpers, build check) + **deck-build** QA loop |
| Auditing rules manually (no automation) | **deck-mindset** (squint test, hierarchy check, color-cap audit) |
| Reviewing a deck programmatically before ship | **deck-agent-team** (run `orchestrator.py`, dispatch critics, gate check) |
| Inheriting an undocumented deck | **both** (mindset to learn what to look for, agent-team to surface violations) |
| The deck must be a link (LinkedIn post, a page to send), or needs an English toggle | **deck-web** (template → capture → cover → English → deploy); **deck-build** for the pptx twin from the same coordinates |
| A deck the reader reads without you (a written answer to questions) | **deck-mindset** `lessons.md` → "Written-answer decks" (important content on the slide, every promoted sentence checked) + **deck-build** QA loop |
| Reusing a template's one content slide per section (e.g., a product feature map) | **deck-mindset** `lessons.md` → "Written-answer decks" (copy the shape tree, recolor per section) |
| Upgrading a deck the presenter has edited by hand | **deck-mindset** `lessons.md` → "Process lessons" (build on a snapshot of their file, apply each edit to its kind, new filename) |
| Building a non-pptx deck (Reveal.js / Marp / Figma) | **deck-mindset** rules apply directly; **deck-agent-team** orchestrator needs renderer adaptation |

## Origin

Born from a 31-slide module (M1 — AI Developer Reinforcement) that shipped after a 3-iter critic-driven cycle. The principles that **survived all 3 iterations** were extracted into deck-mindset; the **infrastructure** that drove the cycle was extracted into deck-agent-team.

A second deck — 53 slides on the AWS black template (2026-09) — added template profiles and the dated lessons in [skills/deck-mindset/lessons.md](skills/deck-mindset/lessons.md); see [skills/deck-mindset/examples/aurora_case_study.md](skills/deck-mindset/examples/aurora_case_study.md).

The full case study lives in [skills/deck-mindset/examples/M1_case_study.md](skills/deck-mindset/examples/M1_case_study.md) — frequency data, what survived vs. didn't, and why.

A third deck — 13 slides as one HTML page, Korean with an English toggle, published on CloudFront (2026-10) — added deck-web and its lessons in [skills/deck-web/reference/lessons.md](skills/deck-web/reference/lessons.md).

A second web deck — 11 slides for a customer, read on a phone (2026-11) — added deck-web 0.8.0: the reading view, tap and swipe, publishing without notes, the phone and visitor-font checks, and the words file.

A third web deck — 19 slides of a proposal that grew a slide at a time after review (2026-12) — added deck-web 0.9.0: links by slide name and a rail drawn from each slide's step (no renumbering when a slide is inserted), a section head and a table layout whose columns cannot break the phone view, `link-broken` and `data-oneline` checks, `--check content.md` after a deploy, and two wording rules (a verb of change names its subject; a box in a table gets its product).

A fourth deck — 39 slides answering a customer's architecture questions, built on a one-slide AWS template and then on the presenter's hand-edited copy (2026-11) — added the [written-answer lessons](skills/deck-mindset/lessons.md#written-answer-decks): who reads the deck sets the text budget, a sentence moved from the notes is a new claim to check, a template slide reused once per section, and how to upgrade a deck the presenter has edited.

## Quick start

### Use deck-mindset only (rules / manual review)

```bash
cd skills/deck-mindset

# 1. Read the skill entry
cat SKILL.md

# 2. Pick a layout from the 5 named layouts
cat layout_naming.md

# 3. Allocate the 3-4 colors per slide from the profile's palette
cat color_vocabulary.md

# 4. Apply the 3-tier × 3-axis hierarchy
cat hierarchy_framework.md

# 5. (Optional) Read the M1 case study for concrete examples
cat examples/M1_case_study.md
```

### Use deck-agent-team for review (after deck builds)

```bash
# 1. Set env vars (or pass via CLI flags)
export DECK_AGENT_BUILD_SCRIPT=/abs/path/to/build_deck.py
export DECK_AGENT_MOCKUP_MD=/abs/path/to/mockup.md
export DECK_AGENT_QA_VALIDATOR=/abs/path/to/deck-build/scripts/qa.py    # optional

# 2. Render PNGs + extract canonical text + write handoff bundle
python3 skills/deck-agent-team/orchestrator.py --target /abs/path/to/deck.pptx

# 3. Open the timestamped reports/ subdir; follow RUN.md
#    (parent Claude Code session dispatches critics, runs synthesizer,
#     saves report.md)

# 4. Mark [x] on items to apply (or run --auto-mark-mechanical)
python3 skills/deck-agent-team/orchestrator.py --auto-mark-mechanical reports/<timestamp>/report.md

# 5. Apply patches and rebuild
python3 skills/deck-agent-team/orchestrator.py --apply reports/<timestamp>/report.md
```

### Use deck-web (the deck as a link)

```bash
cp skills/deck-web/templates/deck.html web/index.html          # 1. fill the slides
python3 skills/deck-web/scripts/content.py check web/index.html content.md   # 2. the deck still says the agreed words
python3 skills/deck-web/scripts/capture.py web/index.html out/  # 3. render + checks (two font conditions, a phone), look at out/sNN.png
cp out/s01.png web/cover.png                                    # 4. thumbnail = cover
bash skills/deck-web/scripts/deploy-s3-cloudfront.sh my-deck web --check content.md   # 5. public URL, then the live page vs content.md
#    (first run: by hand; --without-notes keeps notes private)
```

### Use both together (recommended for new decks)

1. Read **skills/deck-mindset/SKILL.md** to understand the design vocabulary.
2. Build your deck following those rules.
3. Run **skills/deck-agent-team/orchestrator.py** to surface violations.
4. The critics in deck-agent-team are *grounded against* the rules in deck-mindset — they enforce the same vocabulary that deck-mindset documents.

## Why four skills inside one plugin?

Three modes of use, but they share a strong cross-reference graph:

| Mode | Skills used |
|---|---|
| Rules-only (no Python, no automation) | deck-mindset alone |
| Build-only (produce the .pptx from locked content) | deck-build alone |
| Tools-only (rules embedded in your own CLAUDE.md) | deck-agent-team alone |
| Web-only (ship the deck as a link) | deck-web alone |
| Full cycle (rules → build → automated review) | all three, composed |

Bundling them as **one plugin with four skills** keeps install simple while still letting users invoke either skill independently. The cross-reference link graph (critics → vocabulary, layouts → critics) stays unbroken because both skills ship together.

If you only want one of them, you can copy a single `skills/<name>/` subtree into your own setup — each skill is self-contained inside its own folder.

## Plugin directory structure

```
plugins/deck-design/
├── .claude-plugin/
│   └── plugin.json                       ← plugin manifest
├── README.md                             ← this file
└── skills/
    ├── deck-mindset/                     ← static rules (Tier-1)
    │   ├── SKILL.md                      ← skill entry; describes when to use
    │   ├── color_vocabulary.md           ← fixed color roles, a palette per background
    │   ├── hierarchy_framework.md        ← 3-tier × 3-axis system
    │   ├── layout_naming.md              ← 5 named layouts + 8 card families
    │   ├── lessons.md                    ← dated lessons from rendered slides and presenter reviews
    │   ├── examples/
    │   │   ├── M1_case_study.md          ← evidence: what worked across 31 slides
    │   │   └── aurora_case_study.md      ← evidence: 53 slides on the AWS black template, tried and dropped
    │   └── profiles/
    │       ├── aurora-black/             ← profile: AWS black master (13.333 × 7.5 in)
    │       │   ├── PROFILE.md            ← tokens, type scale, named layouts, chrome and cite rules
    │       │   ├── format_aurora.py      ← tokens + text/shape helpers (python-pptx)
    │       │   ├── layouts_aurora.py     ← named layout builders
    │       │   ├── example_build.py      ← five layouts
    │       │   ├── example_build_v6.py   ← the eight v6 layouts + finalize_notes()
    │       │   └── make_base.py          ← slim base template from an AWS deck (never commit the result)
    │       └── light/                    ← profile: plain white background, no template file
    │           ├── PROFILE.md            ← colors, role table, shapes, animation-ready build, checks
    │           ├── format_light.py       ← tokens + helpers + check_slides() (python-pptx)
    │           └── example_build.py      ← three slides
    │
    ├── deck-build/                       ← build tools
    │   ├── SKILL.md                      ← pipeline, tokens, table-or-cards, Korean gotchas, QA loop
    │   ├── scripts/
    │   │   ├── style.js                  ← tokens + slide helpers (pptxgenjs)
    │   │   ├── qa.py                     ← validate → PDF → per-slide JPEG
    │   │   ├── set_ea_font.py            ← Korean face into ea/cs after a pptxgenjs build
    │   │   ├── split_for_animation.py    ← existing deck → every piece animatable (ungroup, split boxes)
    │   │   └── gradient_bg.py            ← dark gradient background PNG
    │   ├── examples/
    │   │   └── example_deck.js           ← cover · comparison table · boundary diagram
    │   └── reference/
    │       └── korean-deck-notes.md      ← font stack, render artifacts, NFD filenames
    │
    ├── deck-web/                         ← web deck (one HTML file)
    │   ├── SKILL.md                      ← pipeline, the file, English side, capture checks, publish
    │   ├── templates/deck.html           ← tokens + engine + five skeleton slides (cover · cards · diagram · steps · glossary)
    │   ├── scripts/
    │   │   ├── capture.py                ← per-slide PNG + fit, type, image and phone checks + translatable-string inventory
    │   │   ├── content.py                ← the deck's words as content.md, and a check that the deck still says them
    │   │   ├── inject-i18n.py            ← en.json → <script id="i18n-en"> in index.html
    │   │   ├── public-copy.py            ← the index.html a deploy uploads: og:image absolute, notes kept or removed
    │   │   └── deploy-s3-cloudfront.sh   ← private bucket + OAC + CloudFront; re-run = upload + invalidate
    │   ├── examples/                     ← en.json for the template, two renders (Korean cards, English diagram)
    │   └── reference/lessons.md          ← what the first web deck taught (fonts, English length, toggle placement, og:image)
    │
    └── deck-agent-team/                  ← execution tools (Tier-2)
        ├── SKILL.md                      ← skill entry; architecture + workflow
        ├── orchestrator.py               ← render + extract + apply (no LLM)
        ├── extractors/
        │   └── mockup_parser.py          ← deterministic md → canonical text
        ├── schemas/
        │   └── issue.py                  ← Issue + DiffPatch dataclasses
        ├── prompts/
        │   ├── critic_visual.md          ← Critic A (active by default)
        │   ├── critic_accuracy.md        ← Critic B (active by default)
        │   ├── critic_cognitive.md       ← Critic C (on-demand)
        │   ├── critic_compliance.md      ← Critic D (on-demand)
        │   └── synthesizer.md            ← merge + score + gate logic
        └── reports_template/
            └── README.md                 ← per-session report.md structure
```

## Prerequisites

### deck-mindset

None. Pure markdown — read and apply.

### deck-build

- Node.js + `pptxgenjs` (JS path) **or** Python 3.10+ + `python-pptx` (Python path, e.g. the aurora-black profile)
- `libreoffice` headless + `poppler-utils` (`pdftoppm`) for `scripts/qa.py`
- Fonts for faithful QA renders: `Noto Sans CJK KR` (Latin is rendered in Noto too with `RENDER_CHECK=1`)

### deck-web

- `python3` + `playwright` (Chromium: `python3 -m playwright install chromium`)
- Fonts: `Noto Sans KR` or `Noto Sans CJK KR`
- `aws` CLI with S3 + CloudFront rights, for publishing

### deck-agent-team

- Python 3.10+ (`from __future__ import annotations` + dataclass features)
- `python-pptx` (for `extract_text_per_slide` and any `.pptx` work)
- `libreoffice` headless (for PDF rendering)
- `poppler-utils` (`pdftoppm`) (for PDF → PNG)
- A parent Claude Code session (to dispatch the critic agents — orchestrator does *not* call LLMs itself)
- (Optional) A Phase-1 validator script for `--qa-validator` — e.g., deck-build `scripts/qa.py`

## Adapting to other backgrounds

The color roles are background-independent; the hex values are not. Palettes exist for dark NAVY `#232F3E`, the dark
aurora-black gradient and plain white (`profiles/light`). For any other background:

1. Read [skills/deck-mindset/color_vocabulary.md → "Adaptation to other backgrounds"](skills/deck-mindset/color_vocabulary.md)
2. Recalculate hex values for ≥4.5:1 contrast against your background
3. Keep the *semantic* role binding (the accent = active focus, etc.) even if hex changes

The hierarchy framework, layout names, and card families are background-agnostic.

## Adapting to non-pptx decks

The deck-mindset rules apply to any slide format (Reveal.js, Marp, Figma, Beamer, react-pdf, Google Slides). Only the *enforcement code* in deck-agent-team is pptx-specific:

- `render_previews()` calls `libreoffice` → swap for your renderer
- `extract_text_per_slide()` uses `python-pptx` → swap for your text source
- `apply_patches()` does `str.replace` on a Python build script → swap for your build mechanism

The **architecture** (orchestrator → handoff → critics → synthesizer → gate → apply) generalizes. The **prompt files** in `prompts/` work as-is — they receive PNG paths + text dicts.

## Versioning

These skills are extracted from shipped decks — M1 (2026-05-23), the aurora-black session deck (2026-09-08), a 12-slide build-up deck on a light template (2026-10) and a 39-slide written answer on an AWS template (2026-11). Treat the rules as *empirically validated on these decks*; each lesson names the deck it came from. The extract-after-ship discipline means everything in deck-mindset has at least one production-deck precedent. As more decks accumulate, the patterns either reinforce or get refined.

If your usage discovers a pattern these skills don't cover, follow [skills/deck-mindset/layout_naming.md → "Building a new named layout"](skills/deck-mindset/layout_naming.md) or open an issue with concrete slide examples.

## License

MIT (inherits from the parent claude-extensions repo).

## Related

- Anthropic Claude Code documentation on skills and the `Skill` tool
