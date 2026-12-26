# Lessons: where the rules come from

Each rule in [SKILL.md](SKILL.md) was added after a real post needed it. Newest first.

## 2026-12-26: the scripts are read by somebody else before the first release

Another agent read the scripts of [blog-build](../blog-build/SKILL.md) and tried to break them. All tests had passed until then. Every row is a test now.

| What was wrong | What was changed |
|---|---|
| Numbering the sources a second time deleted a list that the author had written below them | Only entries that the script made itself are written anew. One that leaves the list is named |
| A note to oneself (`<!-- ... -->`) with an empty line in it stood on the public page | Notes are taken out before anything else is read. One that is never closed stops the building with its line |
| "지표 3개" became a link to table 3, "사진 3장" a link to chapter 3 | A number counts as a mention only where it can be one |
| The comparison of the public page with an empty folder said PASS | Nothing to compare is an error |
| Web addresses with Korean letters were called dead | They are sent as a browser sends them |

## 2026-12-25 · One text for the models of two families

Both skills were written with a Claude model. Does a Gemini model need its own version? The same nine notes (one source from 2025 and one open gap among them) and the same request went to four models, each in the tool of its maker: write a short Korean post with a table and build the page, without asking anything.

| Model | Tool | First text | After corrections |
|---|---|---|---|
| Claude Opus 5.6 | Claude Code | 2 of 2 | 1 of 1 |
| Claude Haiku 5.5 | Claude Code | 1 of 2 | 6 of 6 |
| Gemini 4 Neon | Antigravity CLI 1.6.1 | 2 of 2 | 1 of 1 |
| Gemini 4 Hydrogen | Antigravity CLI 1.6.1 | 1 of 2 | 6 of 6 |

Counted are the runs in which the scripts made the page and `check_text.py` and `check_page.py`, run again afterwards, found nothing to fix. The same request without the skills, twice to Opus and twice to Neon: the page passed once in four, a source from 2025 was used three times, and all four posts told the reader what the author had not read. Those runs did not know these rules, so this shows what the rules add, not how good a model is.

| What went wrong | Where | What was changed in the common text | After that |
|---|---|---|---|
| the page was written by hand, no script ran | Haiku, 1 of its first 2 runs | both skills say in their first lines that the scripts make the page | never again in 14 runs |
| the source from 2025 stayed although the check had failed it | Hydrogen, 1 of its first 2 runs | "change the text until none is left" | never again |
| companies in the order of the notes | 6 of the first 8 runs, all four models | "also when the notes have another order" | tables always alphabetical, by company or by product; in 5 of 14 posts one sentence still followed the notes |
| "세 도구가 모두 같은 절차를 읽습니다", from the documentation of one tool | Hydrogen, 4 of its first 6 runs | a line in the table of red flags changed nothing; "Last pass, before the page is built" tells it which sentences to look at | not in the 2 runs since |
| "이 글은 초록만 읽었습니다" | Haiku, all 8 runs | `check_text.py` names such a sentence | it wrote the same thing in other words; the pattern was widened after the last run |

What follows from it:

- **One text is enough.** Where a script decides, all four models arrive at the same result.
- **Move into a script what a script can judge.** For the rest write a step ("go to every sentence that says all") rather than a principle: in these runs the lighter models followed a step more often than a principle.
- **Where judgement decides, the lighter models of both families need a closer reader.** The two larger ones made neither of the last two mistakes in their 6 posts.
- **Correct the common text, then run every model again.** No version per model.

Limits: one request, one day, 26 runs, and the posts were judged by a Claude model. Codex was not tried.

## 2026-12-25 · "쏟아지는 AI 에이전트, 제품을 고르기 전에 정할 네 가지"

Published at <https://gonsoomoon-ml.github.io/ai-agents-four-decisions/>. A post for companies: five chapters, 12 tables, 7 figures, 119 sources. It was written one section at a time with the author; the author then reviewed the finished page and sent 12 points. None of the 12 was about how the page looked on a screen. They were about words, claims and what a picture says, which no script finds. This is why the rules come before the tools.

| What the draft had | What was wrong with it | Rule |
|---|---|---|
| "고객과 직원의 에이전트", "들일까" | the reader cannot tell who uses what, and the verb can be read in several ways | say who uses what for what; verbs with one reading |
| "(영업팀 문의, 2월)", "(…에 문의)" | a price list inside a blog | leave out how to buy and whom to ask |
| "…문서에서는 찾지 못했다" | a research log inside a blog | write what the reader should check |
| "그래서 고칠 수 없는 옛 프로그램에만 씁니다", drawn from one company's test | a general rule from one case; other uses were left out | one test is one case; show several uses |
| a leased car as the picture of a managed service | the user of the real service chooses the engine, the driver of a leased car does not | an analogy matches part by part |
| products ranked last because they were previews | some companies can start now, with data that is not confidential | a preview is not a reason to wait |
| "계약해서 쓸 수 있습니다" | the word brings signing papers to mind; the text meant using a service | check the picture a word brings |
| a survey carried out in August 2025 | last year's numbers; a newer article about them does not make them new | the date the survey was carried out counts |
| two rows of the overview table that both said "4장", and a first column that repeated the questions above the table | the table added nothing | each row starts from a concrete problem at work |
| a product fact taken from a marketing sentence | the documentation said something narrower | product facts come from the documentation |
| a grey car that the text named and nobody could find in the figure | the meaning of the colors was not said | one color, one meaning, said in the first caption |
| an image whose headline said "어디까지 위임할지부터" and whose last line said "3번부터" | two different things to do first | title, answer and conclusion say the same thing |

What cost the most time:

- **The order was settled too late.** Problem, solution, application and open question became the form of every chapter only after three chapters were written. All three were rearranged. Settle it with the outline.
- **One remark, many places.** 계약 stood in the text, in the script of the video and in the words of a figure. Every remark is now searched for in the whole post, and `check_text.py --words` keeps the list.

What worked and stays:

- One running example (the weekly sales report) from the first table to the last.
- Names of companies only in the sources, with who ran and who paid for each survey or test.
- Sources numbered like a paper, with a list at the end. The author asked for it, and it made checking on the last day possible.
- The page was checked against a second Markdown renderer: the same 681 blocks of text. The converter of [blog-build](../blog-build/SKILL.md) is that one, rewritten for any post, and it gives the same page again.
