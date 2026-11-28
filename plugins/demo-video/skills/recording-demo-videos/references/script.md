# Script: intro card, chapters, beats, summary card

Write the script before recording. It has four parts, and `make_cards.py` / `edit_demo.py` only render what is decided here.

## 1. Intro card: the message, and what the demo shows

The viewer needs two things before the first screen: **what this video says** and **what they are about to see** to back it up. Two shapes work: the full card (6–8 s, title plus 2–3 rows) when the video has no chapter cards, or a **title-only card (3 s)** when chapter cards and the summary card already carry what the demo shows (chosen for the governance demo, 2026-11).

- kicker: product or series name
- title: the message, one or two lines, 합니다체 or a short claim
- 2–3 rows: what the demo shows (the features or scenarios, in the order they appear)

```json
"card-intro": {"seconds": 7, "lines": [
  ["kicker", "Agent Platform"],
  ["title", "코드 배포 없이 에이전트를 만들고 운영합니다"],
  ["gap"],
  ["row", "채팅에서 데이터로 발표 자료를 만드는 과정"],
  ["row", "모델, 툴, 지식 베이스를 골라 에이전트를 만드는 과정"],
  ["row", "비용과 사용량을 한 화면에서 보는 관리 화면", "accent"]
]}
```

## 2. Chapters and chapter cards (간지)

A chapter is one feature or one scenario. Its title says what the feature lets the user do, its subtitle says where in the UI it happens:

| Title (what the user can do) | Subtitle (where) |
|---|---|
| 데이터만 주면 발표 자료를 받습니다 | 채팅, pptx 스킬 |
| 코드 없이 에이전트를 만듭니다 | Agent Builder |

A **chapter card** (3 s) marks the change between chapters: kicker = chapter number, title = the chapter title, one row = the subtitle. Put one before each chapter that changes the screen or the scenario; a short chapter that continues on the same screen does not need one. Order chapters so the one whose result fills the screen comes first and the management or settings view comes last.

## 3. Beats (the captions)

A beat is the **concise summary of its screen**: what happened on it and what that does for the user, in one sentence read at a glance. Naming what the frame holds is not a summary: the frame shows that already.

| ✗ Describes the frame | ✓ Summarises the screen |
|---|---|
| ✗ 설정 페이지가 열립니다 | ✓ 관리자는 사이드바 메뉴 노출 여부를 정합니다 |
| ✗ 표가 보입니다 | ✓ 에이전트별로 턴, 사용자, 토큰 비용을 나눠 봅니다 |

A video has up to three texts, and each has its own job. They need not say the same thing.

| Text | Who gets it | Its job |
|---|---|---|
| the caption, burned into the picture | everyone, with the sound on or off | the concise summary of the screen |
| the narration | whoever has the sound on | the same screen told at more length: what changed, where to look, what it means. It does not read the caption aloud |
| the subtitle file ([voice-and-highlight.md](voice-and-highlight.md), section 5) | whoever cannot hear the narration, or reads another language | the narration as text, switched on by the viewer. It is not the caption |

| ✗ The voice reads the caption | ✓ The voice tells what the caption has no room for |
|---|---|
| ✗ 자막: 관리자는 새 규칙을 기록 모드로 겁니다. 음성: 관리자는 새 규칙을 기록 모드로 겁니다. | ✓ 자막: 60초가 지나도 답이 오지 않습니다. 음성: 그동안 서버는 같은 요청을 쉬지 않고 다시 보냅니다. |

Rules for every beat, title, subtitle and card row:

- **합니다체**, one sentence, **≤ 45 characters**. Longer wraps to two lines and covers the UI; split it into two beats. Concise has a measure: about 27 Hangul letters fill one line of the large look below.
- **No em dash, middle dot or arrow** (U+2014, U+00B7, U+2192). Join with a comma or 와/과/하고.
- **Nothing that sounds generated**: no metaphors, rhetorical questions, aphorisms ("A는 B가 아니라 C다"), translationese ("~에 의해", "~하는 것이 가능합니다").
- **No speed labels and no notes about the recording** ("4배속", "이 녹화에서는 누르지 않았습니다"). Report skipped actions in the chat, not on screen.
- Anchor `at` at the second the event is visible (a click, a status text, a panel, a result). If the take did something other than planned, caption what the take shows.
- Numbers only when the number is the feature ("모델별 100만 토큰당 가격을 설정합니다"); what this take cost or how long it ran is noise.
- Every caption has one look (1.3.0: bold white on a blue box, visible on dark UIs); `"style": "insight"` is still accepted and marks the chapter's take home sentence, which becomes a row on the summary card.
- Give a caption `dur` when the next action must start clean (an exit, a new command); the default runs up to 7 s and would hang over the next screen.
- `"pos": "top"` when the lower third would sit on the evidence (a bottom table, a status bar, a terminal's prompt). At the top of the script it is the default of every beat without its own. The clip step prints `caption <n> flagged: …` for a caption that lies on text, on what changes while it shows, on the pointer or on a pressed element, and `python3 scripts/check_demo.py captions` gives the numbers for both positions ([voice-and-highlight.md](voice-and-highlight.md), section 6). Nothing moves a caption for you: what matters in a frame is not always where the most text is.
- `"captions": "large"` at the top of the script (`--captions large` on a clip without a script) draws every caption for a phone held upright, where the normal 34 px letter is under 7 pt: bold 44 px, border 20 px, one line when it is at most 1100 px of text wide, else two lines split at the space that makes the longer one shortest. A caption that still does not fit stops the clip with a length to shorten it to. With `"pos": "top"` the box's upper edge is where the normal caption's is; at the bottom the box ends a little above the normal caption's lower edge (18 px for two lines with the Nanum bold font) and grows up into the frame. Either way it covers more; the clip step says what. Cut every clip of one video with the same look. Needs Pillow.

### Pointing: boxes and a held caption

A beat can point at what its sentence is about. The frame stays untouched; a red border is drawn over it while the caption shows.

| Field | Meaning |
|---|---|
| `"box"` | `[x, y, w, h]` in frame pixels, a list of such rectangles, or `"shot:<key>[#n]"` / `"mark:<key>[#n]"` (the rectangle the recorder logged for that shot or `rec.mark`) |
| `"box_delay"` | seconds after the caption starts; default `1.4 / speed + 0.2` on a `shot:` anchor (the box waits for the camera to stop), else 0 |
| `"box_dur"` | seconds of the finished clip the box shows, from its start; without it the box shows until its caption ends |
| `"hold": true` | on the last beat only: the caption and its boxes stay to the clip's last frame, with no fade-out |

A box may not lie under the caption, and may not show while the camera moves: from a shot's time until the camera stops (1.4 s, or the shot's own `dur`), whatever the beat is anchored to; a shot that leaves the camera where it was is no move. The clip step stops with a message that says when the camera stops. If the box would start during the move, it names the `"box_delay"` that starts the box after the stop, or, when the caption ends before the camera stops, says to anchor the beat later or lengthen the caption. If the move starts while the box shows, it says to shorten the caption (the `"box_dur"`, when the beat has one) or move the box, and adds the `"box_delay"` when a delay can pass before the caption ends. The default delay of a `shot:` anchor waits for a move of the default length; a shot recorded with a longer move of its own is refused until you give a longer `"box_delay"`. A held caption stays to the end of the clip, so on a clip whose camera moves on, give the box a `box_dur` that ends before the move. One caption has one time for its boxes: to point at two things one after the other, write two beats. Rules, refusals and a worked `box_dur` are in [voice-and-highlight.md](voice-and-highlight.md).

A beat that is narrated is written for the ear as well: the narration line (one per beat or per card) is written from the caption rows of `brief --script`, says only what the frames show while it plays, at more length than the caption and without reading it aloud, and the caption stays as it is ([voice-and-highlight.md](voice-and-highlight.md), section 3).

4–15 beats per clip at 1× is a normal density; a short sped-up piece may carry a single beat. Format and anchor forms: `python3 scripts/edit_demo.py --help`.

## 4. Summary card (8–10 s): take home messages

What the viewer should remember. One row per take home message, 3–5 rows, each a 합니다체 sentence. The chapters' insight beats are the usual source; a message that no chapter showed does not belong here.

```json
"card-summary": {"seconds": 9, "lines": [
  ["kicker", "정리"],
  ["title", "한 플랫폼에서 만들고, 쓰고, 관리합니다"],
  ["gap"],
  ["row", "데이터만 주면 발표 자료와 대시보드를 채팅에서 받습니다"],
  ["row", "코드 배포 없이 에이전트를 만들고 수정합니다"],
  ["row", "비용과 사용량, 가드레일을 한 화면에서 봅니다", "accent"]
]}
```

Card line kinds: `kicker`, `title`, `row`, `gap`; colours `fg` (default), `dim`, `accent`, `alt`, `warn` or `#rrggbb`. All cards of a reel go in one `cards.json` (`{"card-intro": …, "card-ch2": …, "card-summary": …}`).

## Working order

1. Intro card and summary card first: the message and the take home messages exist end to end before any footage.
2. Chapter list with title, subtitle and the take that will show it.
3. Storyboard and recording.
4. `python3 scripts/check_demo.py brief raw/<stem>.webm --out brief/<stem>/`, then the beats per chapter, written from its rows: the frame's text for names and numbers, the stills for what happened. Then the check that each insight beat is a row on the summary card.
