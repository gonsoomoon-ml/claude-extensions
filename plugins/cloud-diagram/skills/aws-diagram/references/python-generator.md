# Programmatic generation — `scripts/pygen/`

Python generator that bakes the skill's mandatory rules into code. A spec supplies layout coordinates and
text; the library paints everything else the way SKILL.md §5–§7 prescribe. Load this file when the user
wants **many diagrams in one house style**, a **ko/en pair from one layout**, **repeatable rebuilds** when
content changes, or **PNG deliverables for docs** (Workshop Studio, Hugo, MkDocs, wikis) instead of a
hand-drawn SVG.

Hand-written SVG (SKILL.md §10) still wins for a single hero diagram or the types the library does not model
(radar, Venn, Gantt, charts). The generator covers block-style types: architecture, data flow, process, flowchart
(decision diamonds), sequence (lifelines), layers, nested zones.

## Workflow

```
python3 <skill>/scripts/pygen/awsdiag.py                                   # 1. catalogue: node/zone kinds, icon names
cp <skill>/scripts/pygen/spec_example.py docs/diagrams/spec_<group>.py     # 2. start from the working example
python3 <skill>/scripts/pygen/build.py docs/diagrams --out docs/diagrams/out --strict --png --png-dir static/images/diagrams
                                                                             # 3. SVG per slug/lang; finalize → check, fonts, PNG @2x
```

`<skill>` is this skill's directory (plugin cache path, `~/.claude/skills/aws-diagram`, or a clone).
`build.py` puts `scripts/pygen` on `sys.path`, so specs import with `from awsdiag import Canvas, T`.
Embed the PNG in the doc and delete the Mermaid source it replaces. Open the PNG and read every label before
declaring done; a diagram that needs zooming has too much text.

Spec contract:

```python
from awsdiag import Canvas, T
def build(lang):                       # called once per language in --langs (default ko,en)
    t = lambda ko, en: T(lang, ko, en)
    c = Canvas(960, 464, "slug", t("제목", "Title"), t("한 문장 설명", "One sentence"), lang)
    ...
    return [("slug", c)]               # several diagrams per spec are fine
```

## Layout recipe

Every diagram is built the same way. Follow the steps in order; the numbers are on the 4px grid.

1. **Canvas.** Width 960 for body-width docs, 1280 for wide pages or slides. Height = content + 40 margin top and
   bottom. No legend by default; only if the user asks for a key add 56 and keep the lowest node or zone edge at or above `h - 60`.
2. **Columns and rows.** Nodes sit on a grid: column x starts at 40, node widths from the table below, gaps of 40
   between columns, or `text_w(label, LABEL_SIZE) + 24` rounded to 4 when the connector carries a label (so the
   mask clears both boxes by 8 px; 56–96 at the presentation ramp), 40 between rows. A connector longer than 96 px
   across open canvas is slack in the layout — move the nodes closer instead of stretching the arrow; nested zone
   borders (24 px each) are the one legitimate reason for a longer run. Put the primary flow left→right (or top→bottom)
   and side services (registry, storage, monitoring) on a second row or column, never floating in a corner.
3. **Node sizes.** Pick from the table; `awsdiag.min_node_w(name, sub, icon=True, h=56)` returns the minimum width
   for a given text — use it instead of a generous fixed width. Design for the longer language, then use the same box for both.

   | Content | w × h | Icon |
   |---|---|---|
   | name + sublabel, AWS service | `min_node_w(...)` × 56, typically 176–224 | 24px |
   | name + sublabel, short | 160 × 56 | 24px |
   | name only | 144 × 48 | 24px |
   | compact step in a row of 5+ | 128 × 48, no sublabel | 24px |
   | actor / user | `min_node_w(...)` × 56, `kind="input"`, icon `User` or `Users` | 24px |
   | hero / focal that must dominate | up to 64 tall | 32px |

4. **Zones.** `kind` chooses the official group badge: `cloud` (AWS Cloud, the outermost box only), `account`,
   `region` (dashed), `vpc`, `public` / `private` subnet, `ec2` (instance contents), `greengrass`, `server`,
   `corporate` (on-prem), `autoscaling`. A *service* or a *cluster* is not a group: draw EKS, CloudFront, or a
   team as `kind="generic"` with `icon="EKS"` in the eyebrow, or as a node. Zone padding: 40px top (badge row),
   24px sides and bottom. Every zone border is a solid, opaque line at the canvas border weight (1 px; 2 px with
   `target="slide"`): an AWS group in its identity color, a generic zone in gray `#7D8998` or `color="#RRGGBB"`.
5. **Arrows attach to edges.** Compute endpoints from the nodes, never by eye: right edge `(x + w, y + h/2)`, left
   edge `(x, y + h/2)`, bottom `(x + w/2, y + h)`, top `(x + w/2, y)`. Two arrows on one edge sit ≥12px apart
   (`y + h/3`, `y + 2h/3`). Paths: `hline`/`vline` when endpoints share an axis, `L_hv`/`L_vh` for one bend,
   `elbow_hvh`/`elbow_vhv` for two bends with `mid=` pinning the middle leg so parallel connectors stay ≥12px apart.
   An arrow never stops in open canvas and never crosses a node that is not its endpoint.
6. **Labels.** Horizontal segment at `Y`: `c.label(mid_x, Y - 12, "READ")`. Vertical segment at `X`:
   `c.label(X + 16, mid_y, "PULL", anchor="start")`. Labels are ≤14 characters, uppercase for verbs, Amazon Ember 14px muted (sublabel style one px smaller), and sit on
   a straight run that clears both boxes by ≥8px; a mask that overlaps a node is clipped by the node fill.
7. **Focal.** `kind="focal"` on 1–2 nodes. Everything else `step` (default), `store`, `input`, `external`, `optional`,
   `security`.
8. **Legend (opt-in).** Off by default — icons and sublabels carry the meaning. Only when the user asks for a key:
   one entry per node kind and arrow style actually used, nothing else. Keys: a node kind, `arrow`,
   `arrow:accent`, `arrow:link`, `arrow-dashed`, `arrow:link-dashed`, or an icon name.

## Flow mode — numbered, colored flows

Turn it on when requests move through the system in an order the reader should follow (sign in → get a key →
call the model). Leave it off for diagrams that show structure only (network topology, before/after, layers):
numbers on a diagram with no order are noise. Working example: `scripts/pygen/spec_flow_example.py`.

1. **Flows.** `c.flow(key, title, color)` once per route, color from `FLOW_COLORS` (blue, green, orange, purple,
   magenta). Draw its connectors with `c.path(d, flow=key)`: thick, in that color. Connectors that belong to no
   flow stay thin and gray. Keep to five flows or fewer.
2. **Steps.** `c.step(n, flow=key, title=True)` puts a numbered badge on the flow's line. Numbers give the reading
   order across the whole diagram (1..N, nine at most); the color says which flow a step is in.
3. **Where the step text goes.** Beside the badge (`title=`, `side=`) when there are few steps; a row under the
   picture (`c.steps_key(x, y)`); or outside the picture (`build.py --steps` writes `<slug>-<lang>.steps.txt`) for
   the slide's own text box.
4. **Drop arrow labels.** The flow title and the sublabels already say it.
5. **Slide budget.** `Canvas(..., target="slide")` draws names 18 · sublabels 16 · labels 15, and `check()` reports
   a canvas over 1440 x 630: beyond that, names land under 12 pt on a titled 16:9 slide.
6. **Borderless nodes.** `c.tile(cx, y, ...)` (icon above) is about 20% narrower than a boxed node and about 1.7x
   taller: use it for the main path. `c.bare(x, y, ...)` (icon left) is as wide as a boxed node but only as tall as
   its icon: use it for supporting services and background workers. Both return the `Box` that connectors attach to.
   An AWS service icon is a filled square and reads as a box. A monochrome icon (a pod, a server) is an outline:
   give it `plate=True`, a bordered square behind the icon, so no node is left without a border.
7. **Fan out without crossing.** Flows leaving one node attach 12 px apart; the flow that turns away first takes
   the attach point nearest the turn.

## Video and frames — a figure for a narrated video, built up step by step (2.5.0)

From a terminal demo (2026-12-01): its figures, drawn at doc size and placed on a 1920 x 1080 frame, filled half of it
and the viewer called them spacious; its sequence diagram was redrawn by hand as five pictures, one request more each, so
the narration could walk through ① to ⑤. Working example: `scripts/pygen/spec_frames_example.py`.

1. **Video canvas.** `Canvas(w, h, ..., target="video")` with h = w x 9/16 (1024 x 576 fills the frame with names at
   34 px). It draws the slide's type (18 / 16 / 16 / 15) and 2 px borders; `check()` reports a canvas that is not 16:9
   and one too wide for names to land at 28 px in 1920 x 1080 (wider than 1234 for 18 px names). `build.py --png`
   exports it at exactly 1920 x 1080, whatever `--scale` says.
2. **Frames.** `frames=n` on `path()`, `label()`, `node()` or `zone()` makes the element part of frame n; `frames=(a, b)`
   keeps it as drawn from frame a to b. `svg(frame=k)` draws frame k: its elements as drawn, the earlier ones at 0.28
   opacity, the later ones left out; elements without `frames` are always drawn. `build.py --frames` writes
   `<slug>-f<k>-<lang>.svg` (and PNG) for k = 1 .. N beside the full figure. Number the frames as the narration's
   sentences: one request (its call and its return) a frame.
3. **Phases.** `phase(x, y, w, h, title, size=24, frames=(a, b))` is a light band with a large bold title at its top left
   ("Sign in" over requests 1-2, "Order" over 3-5). The title paints on a mask above the lifelines. Leave
   size + 16 above the band's first row for it.
4. **One message a step.** In demo-video, a reel's `"steps"` segment pairs the frame pictures with one voice a step and
   dissolves each into the next.

## API (Canvas)

| Call | Draws | Notes |
|---|---|---|
| `Canvas(w,h,slug,title,desc,lang,target="doc")` | One diagram | `target="slide"`: larger type and the slide-size check (Flow mode step 5); `target="video"`: 16:9, names >= 28 px, PNG at 1920 x 1080 |
| `phase(x,y,w,h,title,*,size=24,frames=None)` | Band with a large title behind a run of rows | Video and frames step 3 |
| `zone(x,y,w,h,label,kind="generic",icon=None,color=None)` | Group container | `kind` from step 4; unknown kind raises. `color="#RRGGBB"`: border of a generic zone (an AWS group keeps its own) |
| `node(x,y,w,h,name,sub=None,icon=None,kind="step",tag=None)` | Block node | `name` may be a 2-item list for two lines; `tag` is a 10px eyebrow (module number), no width check |
| `stack(x,y,w,h,name,...,depth=2)` | Node with ghost outlines | Replicas, workers |
| `tile(cx,y,name,sub=None,icon=None,*,size=48,focal=False,plate=False)` | Borderless node, icon above | `plate=True`: bordered square behind a monochrome icon. Returns the `Box` (`left` `right` `top` `bottom` `cx` `cy`) connectors attach to; space neighbours with `tile_w()` |
| `bare(x,y,name,sub=None,icon=None,*,size=36,plate=False)` | Borderless node, icon left | `plate=True` as for `tile()`. Returns a `Box`; width from `bare_w(..., plate=True)` |
| `decision(cx,cy,w,h,text)` | Flowchart diamond | |
| `lifeline(x,y1,y2)` | Sequence lifeline | Pair with `hline` messages + `label` |
| `path(d,style="default",dashed=False,head=True,flow=None)` | Connector | `style`: `default` `accent` `link` `soft`; dashed = optional / async / return; `flow=key` draws it thick in that flow's color |
| `flow(key,title,color="blue")` | Declares a flow | `color`: a `FLOW_COLORS` name or `#RRGGBB` |
| `step(n,x=None,y=None,*,flow,title=False,side="right",desc=None)` | Numbered badge on a flow | On a straight run of that flow; no `x, y` = middle of its first straight run; `title=True` writes the flow title |
| `steps_key(x,y)` · `steps_text()` | Step list in the picture · as text | Optional; `build.py --steps` writes the text to a file |
| `hline(x1,y,x2)` `vline(x,y1,y2)` `L_hv` `L_vh` `elbow_hvh(x1,y1,x2,y2,mid=)` `elbow_vhv(...)` | Path strings | All orthogonal, r=8 arcs |
| `label(x,y,text,*,anchor="middle")` | Arrow label on an opaque mask | `y` is the baseline; `size=`/`color=` keyword-only; `\n` for two lines |
| `note(x,y,text,anchor="middle")` | Mono annotation above nodes | |
| `legend([(key,text), ...])` | Optional bottom strip | Off unless called; see step 8 |
| `svg(frame=None)` | Output | Standalone SVG with `local()` @font-face; `build.py --png` finalizes it. `frame=k`: one frame (Video and frames step 2) |
| `frames=n` or `(a, b)` on `path` `label` `node` `zone` `phase` | The frame(s) an element belongs to | `build.py --frames` writes one picture a frame |

Icon names: `icon=` accepts an alias from `awsdiag.AWS` (`S3`, `EKS`, `SageMaker`, `User`, …), any file stem from
`assets/aws-icons/INDEX.md` (`Amazon-Route-53`, `Res_Amazon-EC2_Instance_48`), or a generic monochrome name from
`references/primitive-icons.md` (`robot`, `python`, `docker`, `kubernetes`, `file`). `python3 awsdiag.py` prints all
three lists. An unknown name raises `KeyError` with the same hint. Paint order is fixed (zones → arrows → labels →
nodes → overlay → legend), so spec statement order does not matter.

## Rules the library enforces, and what the spec still decides

Baked in (plus the layout checks listed under WARN policy): white paper, squid-ink `#232F3E`, smile-orange accent tint/stroke for `focal`, Amazon Ember with Noto Sans
KR / NanumBarunGothic fallback for Hangul, presentation type ramp (name 16 · sublabel 15 · arrow label 14, all the same Ember face · zone 14 ·
tag 10), icon-left pattern (32px icon in a ≥64px node, 24px in ≥48px, 16px below), opaque node mask, four arrow
markers, accessible `<title>`/`<desc>` with slug-prefixed ids, PNG at 2x with the paper rect as background.

The spec owns the text budget: one name line (or two via a list) plus one short sublabel. Parameters, lists, and
caveats go in the document prose or a table, not in the box. Keep AWS service names in English in both languages.

**WARN policy.** `build.py` prints one `WARN` line per violation and, with `--strict`, exits 1. Zero WARNs before
export. Four families:

- `WARN name|sub [slug-lang] '<text>' needs w>=N`: a label wider than its box. Widen to the printed width, shorten
  the text, or drop the sublabel. The estimate has no font metrics, so a sublabel flagged by ≤10px may render
  fine; confirm on the PNG rather than assuming.
- `WARN layout [slug-lang] ...` from `Canvas.check()`: two nodes overlap; a node straddles a zone border; a node sits
  on a zone's badge row (`y < zone.y + 36`); a node or zone runs into a declared legend strip (`> h - 60`, only when `legend()` was called); an arrow endpoint
  touches nothing (no node edge, zone edge, lifeline, or other connector). Each message names the element and the
  coordinate to change.
- `WARN flow [slug-lang] ...`: step numbers do not run 1..N; a flow has no connector or no badge; a badge is not on a
  straight run of its own flow; a badge covers another connector; a badge or its title overlaps a node (icon or
  label) or another badge or title; a custom flow color leaves white badge numbers under 4.5:1.
- `WARN size [slug-lang] ...` (only with `target="slide"`): the canvas is over 1440 x 630, so names land under 12 pt
  on a titled 16:9 slide. The message says whether width or height is the limit.

## Common mistakes

| Symptom | Fix |
|---|---|
| Label text clipped to a fragment on a node border | Mask overlapped the node; move the label to the straight run outside the box or lengthen the arrow |
| Arrow ends in empty space or starts inside a box | Endpoints were guessed; compute them from node geometry (step 5) |
| AWS Cloud badge on a service box | `cloud` is the outer boundary only; a service or cluster is a `generic` zone with `icon=` or a node |
| Korean renders as boxes | PNG shell loads Noto Sans KR from Google Fonts; offline, install NanumBarunGothic or Noto Sans KR |
| `KeyError: unknown AWS icon` | Run `python3 awsdiag.py` for the alias list, or use a stem from `assets/aws-icons/INDEX.md` |
| `TypeError` on `label(...)` | `anchor`, `size`, `color` are keyword-only: `label(x, y, "TEXT", anchor="start")` |
| Two arrows merge into one stroke | Different `mid=` for each `elbow_*`, or fan the attach points along the edge |
| Legend overlaps the diagram (only if you declared one) | Increase canvas `h`; the strip is anchored at `h - 40`, content must end by `h - 60` |
| `WARN flow ... covers another connector` | Slide the badge along its own line until it is clear, or move the other line |
| `WARN flow ... title of step N overlaps node` | Put the title on another side, or move the badge to a run with open canvas beside it |
| `WARN size ... names land at N pt` | Too wide or too tall for a slide: `tile()` for the main path, `bare()` rows for the rest, no arrow labels. Do not shrink type |
| `WARN layout ... straddles zone` | Nodes are fully inside or fully outside a zone; an actor outside AWS goes left of the `cloud` zone, not on its border |
