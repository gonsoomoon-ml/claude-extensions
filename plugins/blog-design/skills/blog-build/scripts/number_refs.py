#!/usr/bin/env python3
"""Number the sources of a post like a paper: links in the text get [1], [2], ... in order of first use, and the list
at the end (## 참고 문헌 or ## References) is written from a table of sources. Safe to run again after every edit.

usage: python3 number_refs.py post.md refs.tsv

refs.tsv has one source a line, five columns with a tab between them (the date may be empty for a page that changes all the time):
  address    publisher    title    kind (documentation, survey, press article, ...)    date
In the text write an ordinary link, ([OpenAI](https://...)); it becomes ([OpenAI [12]](https://...)).
A link inside a table stays as it is, unless it already has a number: write [name [0]](address) to give it one.
Only lines with a number and a link below the heading of the list are taken for entries. Everything else there and after it stays.
An address without a line in refs.tsv stops the run before anything is written.
"""
import re, sys
from build_page import ADDRESS, CITE, LABELS, LINK, read_post, set_aside

ENTRY = re.compile(r"\d+\. .*\]\((https?://" + ADDRESS + r")\)")      # as this script writes it


def main():
    if len(sys.argv) != 3 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    post, table = sys.argv[1:3]
    settings, lines, first = read_post(post)
    raw = open(post, encoding="utf-8-sig").read().replace("\r\n", "\n")
    top = raw[:len(raw) - len("\n".join(lines))]
    heading = "## " + LABELS[settings.get("lang", "ko")]["refs"]
    known = {}
    for n, row in enumerate(open(table, encoding="utf-8-sig"), 1):
        if not row.strip() or row.startswith("#"):
            continue
        cells = [c.strip() for c in row.rstrip("\n").split("\t")] + [""]
        if len(cells) < 5:
            sys.exit(f"{table} line {n}: five columns with a tab between them are needed: address, publisher, title, kind, date")
        known[cells[0]] = cells[1:5]

    kept = []      # code and notes to oneself are put away until the end: a link or a heading in them is none

    def put(m):
        kept.append(m[0])
        return f"\0{len(kept) - 1}\0"

    lines = set_aside(lines, first, put)
    chapters = [i for i, l in enumerate(lines) if l.startswith("## ")]
    at = next((i for i in chapters if lines[i].strip() == heading), len(lines))
    end = next((i for i in chapters if i > at), len(lines))      # the list reaches to the next chapter
    own = lines[at + 1:end]
    k = next((i for i, l in enumerate(own) if ENTRY.match(l)), len(own))
    lead, after = own[:k], own[k:]
    k = next((i for i, l in enumerate(after) if l.strip() and not ENTRY.match(l)), len(after))
    before, after = [ENTRY.match(l) for l in after[:k] if l.strip()], after[k:]

    order, missing = [], []

    def number(m, in_table):
        name, url, cite = m[1], m[2], CITE.fullmatch(m[1])
        if not url.startswith("http") or (in_table and not cite):
            return m[0]
        if url not in order:
            order.append(url)
        if url not in known and url not in missing:
            missing.append(url)
        return f"[{cite[1] if cite else name} [{order.index(url) + 1}]]({url})"

    done, later = [[LINK.sub(lambda m: number(m, l.startswith("|")), l) for l in part] for part in (lines[:at], lines[end:])]
    if missing:
        sys.exit(f"nothing written: {len(missing)} address(es) have no line in {table}. Add for each: publisher, title, kind, date\n" + "\n".join(missing))
    if not order:
        sys.exit("nothing written: the text has no link to a source")

    entries = []
    for n, url in enumerate(order, 1):
        who, title, kind, date = known[url]
        entries.append(f"{n}. {who}, [{title}]({url}), {kind}" + (f", {date}" if date else "") + ".")
    text = "\n".join(done).rstrip("\n") + f"\n\n{heading}\n\n"
    words, more = "\n".join(lead).strip("\n"), "\n".join(after).strip("\n")
    text += (words + "\n\n" if words else "") + "\n".join(entries) + "\n" + (f"\n{more}\n" if more else "")
    if later:
        text += "\n" + "\n".join(later)
    back = lambda s: re.sub("\0(\\d+)\0", lambda m: kept[int(m[1])], s)
    open(post, "w", encoding="utf-8").write(top + back(text))
    print(f"{post}: {len(order)} sources numbered")
    out = [back(m.string) for m in before if m[1] not in order]
    if out:
        print("no longer in the list, because the text does not cite them:", *out, sep="\n  ")
    unused = [u for u in known if u not in order]
    if unused:
        print(f"{len(unused)} source(s) in {table} are not cited in the text:", *unused, sep="\n  ")
        if any(l.startswith("|") and any(u in l for u in unused) for l in done):
            print("some of them stand inside a table, where links stay plain: write [name [0]](address) there and run again")


if __name__ == "__main__":
    main()
