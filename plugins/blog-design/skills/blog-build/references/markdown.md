# What the builder reads

Ordinary Markdown with a few fixed forms. What it does not read stops the build with a line number or is named by `check_text.py`.

## Settings

Optional, at the very top, one `key: value` a line:

```
---
url: https://name.github.io/my-post/
author: 홍길동
date: 2026-12-25
preview: images/preview.png
icon: 4
---
```

| Key | What it does |
|---|---|
| `url` | address of the published page; without it a feed shows no preview picture |
| `author`, `date` | read by search engines and feeds. The line that readers see is the by line below |
| `description` | one sentence for search results; without it the bold answer is used |
| `lang` | `ko` (default) or `en`: 목차 / Contents, 그림 / Figure, 표 / Table, 참고 문헌 / References |
| `preview` | picture for feeds, 1200 x 630; `make_preview.py` draws it |
| `icon` | one character for the browser tab |
| `accent` | one color, `"#3b3a98"` |
| `heading_font` | a `.woff2` file for the headings. Use a font whose license allows it on a website; a license file beside it is copied too |

## Opening

```
# 제목, 쉼표에서 줄이 나뉩니다

**부제는 줄 전체가 굵은 첫 줄입니다**

*홍길동, 2026년 12월 25일. 개인 의견입니다.*

독자의 문제를 근거와 함께 씁니다.

**답을 굵은 문장으로 씁니다.** 이어서 한두 문장으로 설명합니다.

1. **첫 번째 결정**
   한 문장 설명
2. **두 번째 결정**
   한 문장 설명

## 목차
```

A numbered list in the opening gets large round numbers. `## 목차` with nothing below it is filled from the chapters.

## Chapters

| You write | You get |
|---|---|
| `## 1. 이름` | a numbered chapter |
| `## 마치며` | a chapter without a number |
| `### 이름`, `#### 이름` | smaller headings |
| a paragraph that is bold as a whole, inside a chapter | the message of the chapter, in larger letters |
| `3장`, `그림 2`, `표 4` in a sentence | a link, when the place is in another chapter. `사진 3장`, `총 3장` and `3장짜리` count sheets and stay as they are; when another word does, write `세 장` |
| `> …` | a colored box |
| `<!-- … -->` | nothing, wherever it stands outside of code: a note to yourself |

Bold, italic, `code`, blocks of code, links, lists inside lists (indent by two spaces or more), `---` and `<br>` inside a table cell work as usual. These do not:

- HTML tags, footnotes `[^1]`, `~~strike~~`, task lists, emphasis with `_`, a title behind the address of a link
- a block of code or a picture inside a list: let it start at the left edge between two points; the numbers go on after it
- a table whose lines do not start with `|`
- a link to a file beside the post: only the page, its pictures and its font are published. A link leads to the web or to a place in the post, `[2장](#2-이름)`

## Figures and tables

```
![대체 텍스트: 그림이 보여 주는 것과 그 뜻](images/fig01.png)

*그림 1. 설명은 그림 바로 아래 한 줄로 씁니다.*

| 문제 | 해결 방법 | 적용 |
|---|---|---|
| 매주 같은 보고서를 만든다 | 예약 실행 | 월요일 아침에 초안을 만든다 |

*표 1. 설명은 표 바로 아래 한 줄로 씁니다.*
```

- Figures and tables are counted separately, each from 1.
- `---:` in the line of dashes sets a column of numbers to the right.
- A table with four or more columns gets more width than the text.
- A `|` inside a cell is written `\|`.

## Sources

Write the link in parentheses after the statement: `… 35%였습니다([EY 조사](https://…)).` Then add one line to `refs.tsv`, with tabs between the five columns:

```
https://…	EY	Work Reimagined Survey 2026	설문 조사	2026-11-10
```

`number_refs.py` turns the link into `[EY 조사 [2]](https://…)` and writes `## 참고 문헌` at the end: publisher, linked title, kind, date. Inside a table a link stays plain, because most of them open a product; for a source there write `([EY 조사 [0]](https://…))`, and it gets its number too. In the page the name opens the source and the number opens the list. The date stays empty for documentation that has none. A sentence that you write between `## 참고 문헌` and the first entry stays.
