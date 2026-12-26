---
name: blog-mindset
description: Rules for writing a blog post or article that a busy reader can act on. One problem, the answer at the top, one running example, each term explained once in plain words, sources from this year, claims no wider than their evidence, figures and tables that carry a message, and a section-by-section review with the author. Use when planning, drafting, reviewing or revising a blog post, technical article or newsletter in Korean or English, before any page is built. Do not use for slides, API documentation, release notes or a social media caption. Korean triggers - 블로그 써줘, 블로그 초안, 글 구성 잡아줘, 글 검토해줘, 기술 블로그, 아티클, 글 다듬어줘.
---

# Blog Mindset

A reader opens a post because something at work goes wrong, and stays while the text moves toward what they can do about it. Write the post as a problem being solved, not as a report of what you found.

The rules below each come from a correction in a real review ([lessons.md](lessons.md)). The text goes into one file, `post.md`. When it is approved, or when you were told to go on without asking, open [blog-build](../blog-build/SKILL.md): its scripts number the sources, check the words and build the page. Do not write HTML yourself.

## 1. Settle five sentences before writing

| | Write one sentence for each |
|---|---|
| Reader | who they are and what they already know |
| Problem | what goes wrong for them, with one number or case that proves it |
| Answer | what the post tells them, in words they would repeat to a colleague |
| Tomorrow | what they do differently after reading |
| Open | what the post does not solve |

Show them to the author with a list of sections, one message sentence per section. Write nothing else until the author agrees: an outline is cheap to change, three finished chapters are not.

## 2. Order

- **The answer comes first**, in bold, before the contents list.
- **Every chapter runs the same way**: the problem with its evidence, what the thing is, how it works, how it applies to the example, what stays open. What stays open is the problem of the next chapter.
- **One example runs through the whole post** (for instance, the weekly sales report). The reader then compares the solutions, not the examples.
- **An overview table starts each row from a concrete problem at work** and adds something the text above it does not say.
- **Settle the title last.** Title, answer and conclusion say the same thing. Read the three side by side.

## 3. Words

- **Explain a term once**, in one plain sentence, where it first appears. Then keep using that term and no synonym.
- **Say who uses what for what.** ✗ "고객의 에이전트" ✓ "고객 대신 주문하는 에이전트".
- **Choose verbs that can be read only one way**: 허용하다, 접근하다, 이용하다, 중지하다. Not 들이다, 빌리다, 남기다.
- **Check the picture a word brings.** 계약 makes the reader think of signing papers; for using a service write 이용하다 or 도입하다.
- **An analogy must match part by part.** Write the parts in two columns. If one part has no partner or a wrong one, change the analogy.
- **It is a post, not a research log or a price list.** Leave out what you could not find and whom to ask for a price. If the gap matters, tell the reader what to check: "도입 전에 확인합니다".
- **Write sentences, not signs.** No arrow, dash or middle dot in place of a verb. Korean posts keep 합니다체 throughout.

## 4. Evidence

- **Every fact from outside carries its address in the sentence it supports**: `([publisher](address))`. The name of a document alone is not a source.
- **Use sources from this year** and leave older ones out, also when they are in the notes. For a survey or test, look at when it was carried out, not at the date of the article. Product documentation without a date counts if you opened it today.
- **A fact about a product comes from its documentation**, never from its marketing page or from another blog.
- **Say who ran a test and who paid for it.** A company testing its own product is worth quoting, with that said.
- **One test is one case, and a source about one product says nothing about the others.** ✗ "그래서 옛 프로그램에만 씁니다" ✓ what was measured, then the other uses.
- **Keep three things apart**: what the author did, what others report, what the post suggests. A suggestion without a source is written as a suggestion.
- **Treat companies evenly**: alphabetical order in every sentence, list and table, also when the notes have another order, and the same criteria for all. In a sentence say the kind of company ("국내 한 통신사"); the name stands in the source.
- **A preview is not a reason to wait.** Say what can be tried now and with which data.
- **Never fill a gap from memory.** No source, no number.
- **Last pass, before the page is built**: go to every sentence that says all, both, each (모두, 둘 다, 각) or tells the reader where to put or click something. Do its sources name every product it speaks of? If not, name only the ones they cover and let the reader check the rest.

## 5. Figures and tables

- A figure earns its place when its shape says what a sentence cannot. One message per figure.
- One color, one meaning, through the whole post. Say the meaning in the first caption.
- Alt text says what the picture shows and what follows from it.
- The text mentions every figure and table by its number.
- In the text, name a column by its heading, not by "the left one": on a phone each row becomes a card.

## 6. With the author

- **Write one section, show it, wait.** Then the next.
- **A remark on one place is a rule for the whole post.** Search for the same thing everywhere, captions, alt texts, words inside pictures and scripts included. Show before and after for each.
- "Think it over" asks for a proposal. Change no file until the author says yes.
- Read the file again before each change. The author's own edits stay, and approved paragraphs keep their form.
- Found a mistake in your own earlier text? Say so first.

## 7. The day of publishing

1. Open every source again: product stages (preview or released), prices, laws in progress.
2. Look for words that go out of date: 올해, 최근, this year, recently.
3. Compare every number in the text with its table, its figure and its source.
4. Put author, date and, if the author wants it, a line that says these are personal opinions at the top.
5. Read it from the first line as someone who knows none of the sources. After each paragraph ask what the reader does with it. Cut the paragraph if the answer is nothing.

## Red flags

| You are about to write | Do this instead |
|---|---|
| an opening about how fast the field moves | the reader's problem, with its evidence |
| a term that the next paragraph explains | explain it here |
| "best", "only", "always" after one test | say what was tested, by whom |
| a chapter that ends with a summary of itself | what stays open |
| "문의가 필요합니다", "확인하지 못했습니다", "초록만 읽었습니다" | what the reader should check |
| a table that repeats the paragraph above | delete one of the two |
