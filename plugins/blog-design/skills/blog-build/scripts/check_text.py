#!/usr/bin/env python3
"""Check the words of a post before the page is built. No browser and no network needed.

usage: python3 check_text.py post.md [--since 2026] [--words words.txt]

  --since   sources older than this year fail
  --words   your own words to look at, one a line: a regular expression, a tab, the reason. When the author corrects a word,
            add it here and run again: the list shows every other place that needs the same correction

FAIL (exit 1): Markdown that the builder does not read (HTML tags, footnotes, task lists, _emphasis_, code inside a list, ...); a title
missing or twice; chapters, figures or tables not numbered 1, 2, 3; a mention of a figure or table that does not exist; a contents list
that misses a chapter; a picture that is missing or has no alt text; a link to a file of this computer; a citation whose number and
address disagree with the list, is out of order or unused; brackets left open; a placeholder left in; a path of this computer or a
mail address in the text.
WARN: words that were corrected in earlier posts, words that go out of date, a chapter that is named and not there, figures nobody
mentions, heavy pictures. Read each one.
What it cannot see: whether a sentence is true, whether a source says what the text says, whether a reader can follow.
"""
import argparse, os, re, sys
from build_page import ADDRESS, CAPTION, CHAPTER, CITE, ITEM, LABELS, LINK, NUMBERED, PICTURE, SPAN, anchor, only_text, plain, read_post

WORDS = {      # each one was corrected in the review of a published post (blog-mindset/lessons.md)
    "ko": [(r"영업팀|\(?[^\s(]*에 문의|문의(?:하|해|가 필요)", "how to buy or whom to ask is not for a blog"),
           (r"찾지 못|확인(?:하지|되지) (?:못|않)|초록(?:만을?|을|에 있는) ?(?:읽|근거|확인|바탕|것뿐)|이 글의 근거는|이 글은 [^.]{0,60}(?:만 (?:읽|다룹)|근거로 (?:합|했)|바탕으로 (?:합|했))|이 조사(?: 자료)?에(?:는|서)? 없",
            "a note from the research; write what the reader should check"),
           (r"계약", "only for a real contract, else 이용하다 or 도입하다"),
           (r"→|—|(?<=\S) · (?=\S)", "write the sentence instead of the sign")],
    "en": [(r"(?i)contact (?:the )?sales|sales team", "how to buy or whom to ask is not for a blog"),
           (r"(?i)(?:could|did) not (?:find|confirm|verify)|only read the abstract", "a note from the research; write what the reader should check"),
           (r"→|—", "write the sentence instead of the sign")],
}
AGES = {"ko": r"올해|내년|작년|지난해|지난달|이번 달|지난주|이번 주|오늘|어제|최근",
        "en": r"(?i)\b(?:this|last|next) (?:year|month|week)\b|\btoday\b|\byesterday\b|\brecently\b"}
OPEN = r"TODO|TBD|FIXME|XXX|\?\?|\[CITE\]|확인 필요|추후 작성|lorem ipsum"
PRIVATE = r"/Users/[^\s)`]+|/home/[^\s)`]+|[A-Z]:\\\\?Users\S*|file://\S+|[\w.+-]+@[\w-]+\.[\w.-]+"
HEAVY = 2_000_000
UNREAD = [(r"</?[a-zA-Z][^>\n]*>", "an HTML tag"), (r"\[\^[^\]]+\]", "a footnote"), (r"~~\S", "struck out text"), (r"^\s*[-*+] \[[ xX]\] ", "a task list"),
          (r"^\[[^\]]+\]:\s", "a link defined elsewhere"), (r"^#{5,} ", "a heading below ####"), (r"^#{2,}[^#\s]", "no space after the # of a heading"),
          (r"^(?:={3,})\s*$", "an underlined heading"),
          (r"^\s+(?:`{3,}|~{3,})", "a block of code inside a list; let it start at the left edge, the numbers of the list go on after it"),
          (r"\]\([^()\s]+\s+[\"'(]", "a title behind the address of a link"), (r"(?<![\w/])__?(?=[^\s_])[^_]*[^\s_]__?", "emphasis with _; write *so* or **so**"),
          (r"^\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)+$|^\s+\|[\s:|-]+$", "a table whose lines do not start with |")]


def alone(line):
    """the brackets of a line that have no partner. "1)" and "가)" before a point of a list need none"""
    waiting, out = [], []
    for m in re.finditer(r"[()\[\]]", line):
        if m[0] in "([":
            waiting.append(m[0])
        elif waiting and waiting[-1] + m[0] in ("()", "[]"):
            waiting.pop()
        elif m[0] == "]" or not re.search(r"(?:^|[\s,;:.])(?:\d{1,2}|[가나다라마바사아자차카타파하a-zA-Z])$", line[:m.start()]):
            out.append(m[0])
    return out + waiting


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("post")
    ap.add_argument("--since", type=int)
    ap.add_argument("--words")
    a = ap.parse_args()
    settings, lines, first = read_post(a.post)
    lang, folder = settings.get("lang", "ko"), os.path.dirname(os.path.abspath(a.post))
    label, rows = LABELS[lang], []

    def judge(name, bad, good, level="FAIL"):
        rows.append((level if bad else "PASS", name, "; ".join(str(b) for b in bad[:6]) + (f"; and {len(bad) - 6} more" if len(bad) > 6 else "") if bad else good))

    # (line number, line) without blocks of code and notes; the list of sources reaches to the next chapter
    text = list(enumerate(only_text(lines, first), first))
    heads = [k for k, (_, l) in enumerate(text) if l.startswith("## ")]
    refs_at = next((k for k in heads if text[k][1].strip() == "## " + label["refs"]), len(text))
    refs_end = next((k for k in heads if k > refs_at), len(text))
    body, refs = text[:refs_at] + text[refs_end:], text[refs_at:refs_end]
    no_code = lambda l: SPAN.sub("", l)
    bare = lambda l: no_code(re.sub(r"\]\(" + ADDRESS + r"\)", "]", l))

    # 0 what the builder cannot read would show up as signs in the page
    unread = [f"line {n}: {what}" for n, l in text for pattern, what in UNREAD
              if re.search(pattern, re.sub(r"https?://[^\s)]+", "https://x", re.sub(r"<br ?/?>|<https?://[^>]+>", "", no_code(l))))]
    unread += [f"line {n}: a line of dashes right below words makes a heading of them; leave an empty line between" for (_, above), (n, l) in zip(text, text[1:])
               if re.match(r"-{3,}\s*$", l) and above.strip() and not re.match(r"\s*(?:[|#>]|[-*+] |\d+[.)] |!\[)", above)]
    judge("Markdown", unread, "the builder reads all of it")

    # 1 the opening
    titles = [n for n, l in body if l.startswith("# ")]
    judge("title", [] if len(titles) == 1 else [f"{len(titles)} titles (lines {titles})"], "one title")
    opening = [l for _, l in body[:next((k for k, (_, l) in enumerate(body) if l.startswith("## ")), len(body))]]
    whole = sum(bool(re.fullmatch(r"\*\*[^*]+\*\*", l.strip())) for l in opening)      # the first one is the subtitle
    judge("answer at the top", [] if whole > 1 or any(re.match(r"\*\*.+?\*\*\s*\S", l) for l in opening) else
          ["no opening paragraph that starts with the answer in bold"], "the opening starts with the answer in bold", "WARN")

    # 2 chapters and contents
    chapters = [(n, l[3:].strip()) for n, l in text if l.startswith("## ")]
    numbers = [int(m[1]) for _, c in chapters for m in [re.match(r"(\d+)\. ", c)] if m]
    judge("chapters", [] if numbers == list(range(1, len(numbers) + 1)) else [f"numbers {numbers}"], f"{len(chapters)} chapters, {len(numbers)} numbered in order")
    k = next((k for k, (_, l) in enumerate(body) if l.strip() == "## " + label["contents"]), None)
    if k is not None:
        listed = []
        for _, l in body[k + 1:]:
            if ITEM.match(l):
                listed += [m[2] for m in LINK.finditer(l)]
            elif l.strip():
                break
        want = ["#" + anchor(c) for _, c in chapters if c != label["contents"]]
        if listed:
            judge("contents", [f"missing {w}" for w in want if w not in listed] + [f"no chapter for {x}" for x in listed if x not in want], "every chapter is in the contents list")

    # 3 captions, mentions
    caps, dup = {}, []
    for n, l in text:
        m = CAPTION.fullmatch(l.strip())
        if m:
            caps.setdefault(m[2], []).append(int(m[3]))
    judge("captions", [f"{kind}: {v}" for kind, v in caps.items() if v != list(range(1, len(v) + 1))],
          ", ".join(f"{kind} 1 to {len(v)}" for kind, v in caps.items()) or "no figures or tables")
    lost, gone, seen = [], [], set()
    for n, l in text:
        own = CAPTION.fullmatch(l.strip())
        s = bare(l)
        for m in NUMBERED.finditer(s):
            if own and m.start() <= 1:
                continue
            seen.add((m[1], int(m[2])))
            if int(m[2]) not in caps.get(m[1], []):
                lost.append(f"line {n}: {m[0]}")
        gone += [f"line {n}: {m[0]}" for m in CHAPTER[lang].finditer(s) if numbers and int(m[1]) not in numbers]
    judge("mentions", lost, "every mentioned figure and table exists")
    if gone:
        judge("no such chapter", gone, "", "WARN")
        rows[-1] = rows[-1][:2] + (rows[-1][2] + ("  (in order when it counts sheets)" if lang == "ko" else ""),)
    judge("mentioned in the text", [f"{kind} {n}" for kind, v in caps.items() for n in v if (kind, n) not in seen], "every figure and table is mentioned", "WARN")

    # 4 pictures
    bad, heavy, count = [], [], 0
    for (_, above), (n, l) in zip([(0, "")] + text, text):
        m = PICTURE.fullmatch(l.strip())
        if not m or l[:1].isspace() and above.strip():
            if re.search(r"!\[[^\]]*\]\(", no_code(l)):
                bad.append(f"line {n}: " + ("a picture below words starts at the left edge, inside a list too" if m else "the name of a picture has no space and no single bracket"
                                            if re.fullmatch(r"!\[[^\]]*\]\([^\]]*\)", l.strip()) else "a picture needs a line of its own"))
            continue
        count += 1
        if not m[1].strip():
            bad.append(f"line {n}: no alt text")
        if not m[2].startswith("http"):
            path = os.path.join(folder, m[2])
            if not os.path.isfile(path):
                bad.append(f"line {n}: {m[2]} is not there")
            elif os.path.getsize(path) > HEAVY:
                heavy.append(f"{m[2]} {os.path.getsize(path) / 1e6:.1f} MB")
    judge("pictures", bad, f"{count} pictures, all there, all with alt text")
    if heavy:
        judge("weight of pictures", heavy, "", "WARN")

    # 5 references
    entries = {}
    for n, l in refs:
        m = re.match(r"(\d+)\. .*?\[(?:[^\[\]]|\[[^\[\]]*\])*\]\((https?://" + ADDRESS + r")\)(.*)$", l)
        if m:
            entries[int(m[1])] = (m[2], m[3])
    cited, wrong, open_links = [], [], []
    for n, l in body:
        for m in LINK.finditer(no_code(l)):
            c = CITE.fullmatch(m[1])
            if not c:
                if m[2].startswith("http") and not l.startswith("|"):
                    open_links.append(f"line {n}: {plain(m[1])}")
                continue
            if int(c[2]) not in cited:
                cited.append(int(c[2]))
            if entries.get(int(c[2]), ("",))[0] != m[2]:
                wrong.append(f"line {n}: [{c[2]}] is another address in the list")
    if entries or cited:
        wrong += [] if sorted(entries) == list(range(1, len(entries) + 1)) else ["the list is not numbered 1, 2, 3"]
        wrong += [] if cited == sorted(cited) else ["numbers are not in order of first use"]
        wrong += [f"[{n}] is never cited" for n in entries if n not in cited]
        wrong += ["an address stands twice in the list"] if len({e[0] for e in entries.values()}) != len(entries) else []
        judge("references", wrong, f"{len(entries)} sources, numbers and addresses agree")
        judge("links without a number", open_links, "every source in the text has its number", "WARN")
    if a.since:
        years = {n: [int(y) for y in re.findall(r"\b(20\d\d)", e[1])] for n, e in entries.items()}
        judge(f"sources since {a.since}", [f"[{n}] {max(y)}" for n, y in years.items() if y and max(y) < a.since],
              f"none older; {sum(not y for y in years.values())} without a date (open these on the day of publishing)")

    # 6 the rest
    judge("links", [f"line {n}: {m[2]} is not on the web, so nobody can open it" for n, l in text for m in LINK.finditer(no_code(l)) if not re.match(r"https?://|mailto:|#", m[2])],
          "every link leads to the web or to a place in this post")
    judge("brackets", [f"line {n}: {' '.join(alone(no_code(l)))}" for n, l in text if alone(no_code(l))], "all closed")
    find = lambda pattern, where: [f"line {n}: {m[0]}" for n, l in where for m in re.finditer(pattern, bare(l))]
    judge("left open", find(OPEN, text), "no placeholder left")
    judge("private", [f"line {n}: {m[0]}" for n, l in text for m in re.finditer(PRIVATE, re.sub(r"https?://[^\s)]+", "", l))], "no path of this computer, no mail address")
    words = list(WORDS[lang])
    if a.words:
        for w in open(a.words, encoding="utf-8"):
            if w.strip() and not w.startswith("#"):
                pattern, _, why = w.rstrip("\n").partition("\t")
                words.append((pattern, why or "on your list"))
    for pattern, why in words:
        hits = find(pattern, body)
        if hits:
            judge("word to look at", [f"{h}" for h in hits], "", "WARN")
            rows[-1] = rows[-1][:2] + (rows[-1][2] + f"  ({why})",)
    judge("goes out of date", find(AGES[lang], body), "no word such as " + ("올해" if lang == "ko" else "this year"), "WARN")

    # length of what is read, by chapter: without tables, captions, addresses and marks
    now, size = "opening", {}
    for _, l in body:
        if l.startswith("## "):
            now = l[3:].strip()
        elif l.strip() and not l.startswith(("|", "#", "![")) and not CAPTION.fullmatch(l.strip()):
            size[now] = size.get(now, 0) + len(re.sub(r"\s|[*>`]|\[\d+\]", "", plain(l)))
    wide = max(len(r[1]) for r in rows)
    for level, name, detail in rows:
        print(f"{level:4}  {name:<{wide}}  {detail}")
    print("length (characters without spaces):", ", ".join(f"{k} {v:,}" for k, v in size.items() if k != label["contents"]), f"= {sum(size.values()):,}")
    fails = sum(r[0] == "FAIL" for r in rows)
    print("FAIL" if fails else "PASS", f"{fails} to fix, {sum(r[0] == 'WARN' for r in rows)} to look at")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
