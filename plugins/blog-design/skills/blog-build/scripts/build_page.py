#!/usr/bin/env python3
"""Turn one Markdown post into one web page. Python 3.9 or later, nothing to install.

usage: python3 build_page.py post.md [--out post.html] [--site folder]

  --out    the page to write (default: the name of the post with .html, beside the post)
  --site   also write the files for the web into this folder: index.html, images/, fonts/, .nojekyll.
           Nothing in the folder is deleted. That folder is what gets published (references/publish.md).

The post may start with settings, one `key: value` a line between two --- lines. All are optional:
  url           address of the published page; feeds need it to show the preview picture
  author, date  who wrote it, and the day of publishing (2026-12-25)
  description   one sentence for search results and feeds (default: the first bold sentence of the opening)
  lang          ko (default) or en: labels such as 목차 / Contents, 그림 / Figure, 표 / Table
  preview       the picture for feeds, 1200 x 630 (make_preview.py draws it)
  icon          one character for the browser tab
  accent        one color, "#3b3a98"; lighter and darker steps that stay readable are worked out from it
  heading_font  a .woff2 file for the headings; a license file beside it is copied with it

What the builder understands is in references/markdown.md. A post that it cannot read stops with the line number.
The page shows only what the post says. The look is in templates/blog.css.
"""
import argparse, html, os, re, shutil, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CSS = os.path.join(HERE, "..", "templates", "blog.css")
KEYS = {"url", "author", "date", "description", "lang", "preview", "icon", "accent", "heading_font"}
LABELS = {
    "ko": dict(contents="목차", refs="참고 문헌", figure="그림", table="표", top="목차로 돌아가기",
               tap="그림을 누르면 크게 볼 수 있습니다."),
    "en": dict(contents="Contents", refs="References", figure="Figure", table="Table", top="Back to contents",
               tap="Tap the picture to see it large."),
}
ADDRESS = r"(?:[^()\s]|\([^()\s]*\))+"                # it may hold brackets of its own: .../wiki/Mercury_(planet)
WORDS = r"\[((?:[^\[\]]|\[[^\[\]]*\])*)\]"
LINK = re.compile(r"(?<!!)" + WORDS + r"\((" + ADDRESS + r")\)")
CITE = re.compile(r"(.*?) ?\[(\d+)\]")
CAPTION = re.compile(r"\*((그림|표|Figure|Table) (\d+)\.) (.*)\*")
PICTURE = re.compile("!" + WORDS + r"\((" + ADDRESS + r")\)")
ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)]) +(\S.*)$")
RULE = re.compile(r"^(-{3,}|\*{3,})$")
# a block of code from its first to its last fence
BLOCK = re.compile(r"^(?P<fence>(?P<sign>[`~])(?P=sign){2,})(?!(?P=sign))[^`\n]*\n(?P<code>(?:[^\n]*\n)*?)(?P=fence)(?P=sign)*[ \t]*$", re.M)
SPAN = re.compile(r"(?<!`)(?P<tick>`+)(?!`)(?P<inner>[^\n]+?)(?<!`)(?P=tick)(?!`)")      # code in a sentence
# a block of code, code in a sentence, a note to oneself: the one that starts first holds what stands in it
ASIDE = re.compile(BLOCK.pattern + "|" + SPAN.pattern + r"|(?P<note><!--[\s\S]*?-->)", re.M)
# "표 3" is table 3, but "지표 3개" is not. "3장" is chapter 3, but "사진 3장" and "총 3장" count sheets
NUMBERED = re.compile(r"(?<![가-힣])(그림|표|Figure|Table) (\d+)(?!\d| ?(?:장|점|개|가지|종))")
SHEETS = "사진 그림 표 종이 용지 카드 이미지 슬라이드 장표 문서 서류 화면 스크린샷 캡처 포스터 쿠폰 티켓 명함 A4 총 모두 각 약".split()
CHAPTER = {"ko": re.compile(r"(?<![\d~.,])" + "".join(f"(?<!{w} )(?<!{w}[은는이가을를도만] )" for w in SHEETS) + r"(\d+)장(?!\w*\d|짜리|씩| ?(?:분량|이내|이하|이상|정도|안팎))"),
           "en": re.compile(r"\b[Cc]hapter (\d+)\b")}

esc = lambda s: html.escape(s, quote=True)


def stop(line, message):
    sys.exit(f"line {line}: {message}" if line else message)


def anchor(heading):
    """the same rule as GitHub, so that links in the Markdown work in both places"""
    return re.sub(r"[^\w\- ]", "", plain(heading).lower()).replace(" ", "-")


def plain(s):
    return re.sub(r"[*`]", "", LINK.sub(r"\1", s))


def read_post(path):
    """(settings, lines, number of the first line of the text)"""
    text = open(path, encoding="utf-8-sig").read().replace("\r\n", "\n")
    settings, first = {}, 1
    if text.startswith("---\n"):
        head, end, body = text[4:].partition("\n---\n")
        if not end:
            stop(1, "the settings at the top have no closing --- line")
        for n, line in enumerate(head.split("\n"), 2):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            key, colon, value = line.partition(":")
            if not colon or key.strip() not in KEYS:
                stop(n, f"unknown setting {key.strip()!r}; there are {', '.join(sorted(KEYS))}")
            settings[key.strip()] = value.strip().strip("\"'")
        first, text = head.count("\n") + 4, body
    if settings.get("lang", "ko") not in LABELS:
        stop(0, f"lang: {settings['lang']!r} is not known; there are {', '.join(LABELS)}")
    return settings, text.split("\n"), first


def set_aside(lines, first, put):
    """the lines with put(match) in the place of every block of code, every piece of code in a sentence and every note.
    A block or a note that is never closed would swallow the rest of the post, so it stops with its line"""
    text = "\n".join(lines)
    rest = ASIDE.sub(lambda m: re.sub(r"[^\n]", "\0", m[0]), text)
    for sign, what in ((r"^(?:`{3,}|~{3,})[^`\n]*$", "this block of code"), ("<!--", "the note that starts here with <!--")):
        m = re.search(sign, rest, re.M)
        if m:
            stop(first + rest.count("\n", 0, m.start()), what + " is never closed")
    return ASIDE.sub(put, text).split("\n")


def without_notes(lines, first):
    """what the page is made from; the lines keep their numbers"""
    return set_aside(lines, first, lambda m: "\n" * m[0].count("\n") if m["note"] else m[0])


def only_text(lines, first):
    """what is checked: no notes and no blocks of code; the lines keep their numbers"""
    return set_aside(lines, first, lambda m: m[0] if m["tick"] else "\n" * m[0].count("\n"))


# ---------- colors ----------
def rgb(color):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", color)
    if not m:
        stop(0, f"accent: {color!r} is not a color like #3b3a98")
    return tuple(int(m[1][k:k + 2], 16) for k in (0, 2, 4))


def mix(a, b, share):
    """a with this share of b in it"""
    return tuple(round(x + (y - x) * share) for x, y in zip(a, b))


def contrast(a, b):
    """WCAG contrast ratio of two colors"""
    def light(c):
        v = [x / 255 for x in c]
        v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    x, y = sorted((light(a), light(b)), reverse=True)
    return (x + .05) / (y + .05)


def readable(color, ground, ratio=4.5):
    """the color, moved toward black or white until text in it reads on the ground"""
    goal = (0, 0, 0) if contrast(ground, (0, 0, 0)) > contrast(ground, (255, 255, 255)) else (255, 255, 255)
    for step in range(21):
        c = mix(color, goal, step / 20)
        if contrast(c, ground) >= ratio:
            return c
    return goal


def accent_tokens(color):
    a, white, night = rgb(color), (255, 255, 255), rgb("#15161b")
    hexa = lambda c: "#%02x%02x%02x" % c
    day = dict(accent=readable(a, white), pin=readable(a, white), mark=mix(a, white, .42), tint=mix(a, white, .9))
    dark = dict(accent=readable(a, night, 8), pin=readable(mix(a, white, .1), white), mark=mix(a, white, .25), tint=mix(night, a, .35))
    write = lambda t: "".join(f"--{k}:{hexa(v)};" for k, v in t.items())
    return f"\n:root{{{write(day)}}}\n@media (prefers-color-scheme:dark){{:root{{{write(dark)}}}}}"


# ---------- pictures ----------
def picture_size(path):
    """(width, height) from the file itself, or None"""
    b = open(path, "rb").read()
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:3] == b"GIF":
        return struct.unpack("<HH", b[6:10])
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            kind, size = b[i + 1], struct.unpack(">H", b[i + 2:i + 4])[0]
            if 0xC0 <= kind <= 0xCF and kind not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            i += 2 + size
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        if b[12:16] == b"VP8X":
            return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
        if b[12:16] == b"VP8 ":
            w, h = struct.unpack("<HH", b[26:30])
            return w & 0x3FFF, h & 0x3FFF
        if b[12:16] == b"VP8L":
            v = int.from_bytes(b[21:25], "little")
            return (v & 0x3FFF) + 1, ((v >> 14) & 0x3FFF) + 1
    m = re.search(rb'viewBox="[\d.+-]+[ ,]+[\d.+-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', b[:4000])
    return (round(float(m[1])), round(float(m[2]))) if m else None


# ---------- the page ----------
class Page:
    """One pass over the lines of a post. `place` says where a picture lies for the page that is being written."""

    def __init__(self, lines, first, folder, lang, place):
        self.lines, self.first, self.folder, self.place = without_notes(lines, first), first, folder, place
        self.lang, self.label = lang, LABELS[lang]
        self.out, self.title, self.subtitle, self.answer = [], "", "", ""
        self.chapter, self.pictures, self.ids = "", 0, {}
        self.scan(only_text(lines, first))
        self.run()

    # where every chapter, figure and table is, so that a mention in another chapter can link to it
    def scan(self, lines):
        self.numbered, self.home, self.chapters, now = {}, {}, [], ""
        for line in lines:
            if line.startswith("## "):
                now = line[3:].strip()
                if now != self.label["contents"]:
                    self.chapters.append(now)
                m = re.match(r"(\d+)\. ", now)
                if m:
                    self.numbered[m[1]] = anchor(now)
            m = CAPTION.fullmatch(line.strip())
            if m:
                self.home[m[2] + m[3]] = now

    def inline(self, s, mentions=True):
        """bold, italic, code, links, and links from a mention (3장, 그림 2, Table 4) to its place"""
        kept = []

        def keep(x):
            kept.append(x)
            return f"\0{len(kept) - 1}\0"

        def link(m):
            url, cite = esc(html.unescape(m[2])), CITE.fullmatch(m[1])
            if not re.match(r"https?://|mailto:|[^:]*$", url):      # javascript: and the like
                stop(self.at, f"the link to {m[2]} opens no page; an address on the web starts with https://")
            if cite:      # the name opens the source itself, the number opens the list at the end
                return keep(f'<a class="cite" href="{url}">{self.inline(cite[1], False)}</a>&nbsp;'
                            f'<a class="cite" href="#ref-{cite[2]}">[{cite[2]}]</a>')
            return keep(f'<a href="{url}">{self.inline(m[1], False)}</a>')

        def to_chapter(m):
            place = self.numbered.get(m[1])
            return keep(f'<a href="#{place}">{m[0]}</a>') if place and place != anchor(self.chapter) else m[0]

        def to_figure(m):
            home = self.home.get(m[1] + m[2], self.chapter)
            return keep(f'<a href="#{m[1]}-{m[2]}">{m[1]}&nbsp;{m[2]}</a>') if home != self.chapter else m[0]

        s = SPAN.sub(lambda m: keep(f"<code>{esc(m['inner'].strip())}</code>"), s)
        s = re.sub(r"\\([\\`*_{}\[\]()#+\-.!|<>~])", lambda m: keep(esc(m[1])), s)
        s = LINK.sub(link, s)
        s = re.sub(r"<br ?/?>", lambda m: keep("<br>"), s)
        s = re.sub(r"<(https?://[^\s>]+)>", lambda m: keep(f'<a href="{esc(m[1])}">{esc(m[1])}</a>'), s)
        s = html.escape(s, quote=False)
        if mentions:
            s = NUMBERED.sub(to_figure, CHAPTER[self.lang].sub(to_chapter, s))
        # a number stays on one line with what it counts: 표 4, 12월 9일, 네 가지
        s = re.sub(r"(?<![가-힣])(그림|표|Figure|Table) (?=\d)|(\d월) (?=\d+일)|(?<![가-힣])([한두세네]) (?=(?:가지|번|개|명|곳|장|쪽|달|해|시간|단계))",
                   lambda m: (m[1] or m[2] or m[3]) + "&nbsp;", s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"\*(?!\s)([^*]+?)(?<!\s)\*", r"<em>\1</em>", s)
        while "\0" in s:
            s = re.sub("\0(\\d+)\0", lambda m: kept[int(m[1])], s)
        return s

    def give_id(self, wanted):
        """ids are unique: a second heading with the same words gets -1, as on GitHub"""
        n = self.ids.get(wanted, 0)
        self.ids[wanted] = n + 1
        return f"{wanted}-{n}" if n else wanted

    def caption(self, i):
        """(id, html, next line) of the caption that follows line i, or (None, '', i)"""
        j = i
        while j < len(self.lines) and not self.lines[j].strip():
            j += 1
        m = CAPTION.fullmatch(self.lines[j].strip()) if j < len(self.lines) else None
        if not m:
            return None, "", i
        return f"{m[2]}-{m[3]}", f"<figcaption><b>{m[1]}</b> {self.inline(m[4])}</figcaption>", j + 1

    def picture(self, i):
        alt, src = PICTURE.fullmatch(self.lines[i].strip()).groups()
        name, text, j = self.caption(i + 1)
        size = ""
        if not re.match(r"https?:", src):
            path = os.path.join(self.folder, src)
            if not os.path.isfile(path):
                stop(self.first + i, f"picture {src} is not there")
            wh = picture_size(path)
            size = f' width="{wh[0]}" height="{wh[1]}"' if wh else ""
        self.pictures += 1
        if self.pictures == 1 and text:
            text = text.replace("</figcaption>", f'<span class="tap"> {self.label["tap"]}</span></figcaption>')
        where = esc(self.place(src))
        self.out.append(f'<figure class="fig"{f" id={chr(34)}{name}{chr(34)}" if name else ""}><a href="{where}">'
                        f'<img src="{where}"{size} loading="lazy" decoding="async" alt="{esc(alt)}"></a>\n{text}</figure>')
        return j

    def table(self, i):
        j = i
        while j < len(self.lines) and self.lines[j].startswith("|"):
            j += 1
        cells = lambda r: re.split(r"(?<!\\)\|", re.sub(r"^\||(?<!\\)\|$", "", r.strip()))
        rows = [[c.strip().replace("\\|", "|") for c in cells(r)] for r in self.lines[i:j]]
        if len(rows) < 3 or not all(re.fullmatch(r":?-+:?", c) for c in rows[1]):
            stop(self.first + i, "a table needs a head, a line of dashes and at least one row")
        head, body = rows[0], rows[2:]
        for k, r in enumerate(rows):
            if len(r) != len(head):
                stop(self.first + i + k, f"{len(r)} cells in this row of the table, {len(head)} in its head")
        name, text, after = self.caption(j)
        columns = range(len(head))
        short = [max(len(plain(r[k])) for r in [head] + body) < 10 for k in columns]
        right = [rows[1][k].endswith(":") and not rows[1][k].startswith(":") for k in columns]
        kind = lambda k: f' class="{" ".join(w for w, on in (("s", short[k]), ("r", right[k])) if on)}"' if short[k] or right[k] else ""
        t = '<table role="table"><thead role="rowgroup"><tr role="row">'
        t += "".join(f'<th{kind(k)} role="columnheader" scope="col">{self.inline(x)}</th>' for k, x in enumerate(head))
        t += '</tr></thead>\n<tbody role="rowgroup">\n'
        for r in body:
            t += f'<tr role="row"><th{kind(0)} role="rowheader" scope="row">{self.inline(r[0])}</th>'
            t += "".join(f'<td{kind(k)} role="cell" data-l="{esc(plain(head[k]))}">{self.inline(r[k])}</td>' for k in columns[1:])
            t += "</tr>\n"
        names = all(len(plain(r[0])) <= 12 for r in body)
        look = " ".join(["tbl"] + ["wide"] * (len(head) > 3) + ["names"] * names)
        self.out.append(f'<figure class="{look}"{f" id={chr(34)}{name}{chr(34)}" if name else ""}>'
                        f'<div class="scroll">{t}</tbody></table></div>\n{text}</figure>')
        return after if name else j

    def listing(self, i):
        """a list, with lists inside it by indentation"""
        rows, j = [], i      # (indent, mark, text)
        while j < len(self.lines):
            line, m = self.lines[j], ITEM.match(self.lines[j])
            if m:
                if rows and len(m[1]) <= rows[0][0] and m[2][0].isdigit() != rows[0][1][0].isdigit():
                    break      # a list of the other kind starts
                rows.append([len(m[1]), m[2], m[3].strip()])
            elif line.strip() and rows and line.startswith("  "):
                rows[-1][2] += " " + line.strip()      # the item goes on
            elif not line.strip():
                k = j
                while k < len(self.lines) and not self.lines[k].strip():
                    k += 1
                n = ITEM.match(self.lines[k]) if k < len(self.lines) else None
                if not n or n[2][0].isdigit() != rows[0][1][0].isdigit():
                    break
            else:
                break
            j += 1

        refs = self.chapter == self.label["refs"]

        def tree(k, depth):
            ordered, items, start = rows[k][1][0].isdigit(), [], rows[k][1][:-1]
            while k < len(rows) and rows[k][0] >= depth:
                if rows[k][0] > depth:
                    inner, k = tree(k, rows[k][0])
                    items[-1] += "\n" + inner
                    continue
                items.append(self.inline(rows[k][2], not refs))
                k += 1
            top = depth == rows[0][0]
            if ordered and refs and top:
                body = "".join(f'<li id="ref-{n}">{x}</li>\n' for n, x in enumerate(items, int(start)))
                return f'<ol class="refs">\n{body}</ol>', k
            body = "".join(f"<li>{x}</li>\n" for x in items)
            if not ordered:
                return f"<ul>\n{body}</ul>", k
            big = ' class="big" role="list"' if top and not self.chapter else ""
            begin = f' start="{int(start)}"' if int(start) != 1 else ""
            return f"<ol{big}{begin}>\n{body}</ol>", k

        self.out.append(tree(0, rows[0][0])[0])
        return j

    def contents(self, i):
        """the list that the author wrote under the heading, or else one made from the chapters"""
        j = i + 1
        while j < len(self.lines) and not self.lines[j].strip():
            j += 1
        items = []
        while j < len(self.lines) and ITEM.match(self.lines[j]):
            items.append(self.inline(ITEM.match(self.lines[j])[3], False))
            j += 1
        if not items:
            items = [f'<a href="#{anchor(c)}">{self.inline(c, False)}</a>' for c in self.chapters]
        name = self.label["contents"]
        self.ids[anchor(name)] = 1
        self.out.append(f'<nav aria-labelledby="{anchor(name)}"><h2 id="{anchor(name)}">{name}</h2>\n<ul>'
                        + "".join(f"<li>{x}</li>\n" for x in items) + "</ul></nav>")
        self.has_contents = True
        return j

    def heading(self, line):
        if self.chapter and getattr(self, "has_contents", False):
            self.out.append(f'<p class="up"><a href="#{anchor(self.label["contents"])}">{self.label["top"]}</a></p>')
        self.chapter = line[3:].strip()
        name, m = self.give_id(anchor(self.chapter)), re.match(r"(\d+)\. (.*)", self.chapter)
        self.out.append(f'<h2 class="num" id="{name}"><span class="pin">{m[1]}<i>.</i></span> <span>{self.inline(m[2], False)}</span></h2>'
                        if m else f'<h2 id="{name}">{self.inline(self.chapter, False)}</h2>')

    def paragraph(self, text):
        whole, by = re.fullmatch(r"\*\*([^*]+)\*\*", text), re.fullmatch(r"\*([^*]+)\*", text)
        if not self.chapter and by:                                    # who, when, whose opinion
            kind, text = "by", by[1]
        elif not self.chapter and whole and not self.subtitle:
            kind, text = "sub", whole[1]
            self.subtitle = plain(text)
        elif not self.chapter and text.startswith("**"):               # the one-line answer
            kind = "answer"
            self.answer = self.answer or plain(re.match(r"\*\*(.+?)\*\*", text)[1])
        elif whole:                                                    # the message of a chapter
            kind, text = "lead", whole[1]
        else:
            kind = "" if self.chapter else "intro"
        self.out.append(f"<p{f' class={chr(34)}{kind}{chr(34)}' if kind else ''}>{self.inline(text, kind not in ('by', 'sub'))}</p>")

    def run(self):
        L, i = self.lines, 0
        while i < len(L):
            line, self.at = L[i].rstrip(), self.first + i
            code = BLOCK.match("\n".join(L[i:])) if line.startswith(("```", "~~~")) else None
            if not line.strip():
                i += 1
            elif code:
                self.out.append(f'<pre tabindex="0"><code>{esc(code["code"][:-1])}</code></pre>')
                i += code[0].count("\n") + 1
            elif line.startswith("# "):
                if self.title:
                    stop(self.first + i, "a second title (# ...); chapters start with ##")
                self.title = plain(line[2:].strip())
                parts = re.split(r"(?<=,) ", self.inline(line[2:].strip(), False))
                self.out.append("<h1>" + " ".join(f"<span>{p}</span>" for p in parts) + "</h1>")
                i += 1
            elif line == f"## {self.label['contents']}":
                i = self.contents(i)
            elif line.startswith("## "):
                self.heading(line)
                i += 1
            elif re.match(r"#{3,4} ", line):
                level, text = line.split(" ", 1)
                m = re.match(r"\d+", self.chapter)                     # the same heading may come back in every chapter
                name = self.give_id((f"{m[0]}-" if m else "") + anchor(text))
                self.out.append(f'<h{len(level)} id="{name}">{self.inline(text.strip(), False)}</h{len(level)}>')
                i += 1
            elif PICTURE.fullmatch(line.strip()):
                i = self.picture(i)
            elif line.lstrip().startswith("!["):
                stop(self.at, "a picture is ![words](file) on a line of its own, and the name of its file has no space and no single bracket")
            elif line.startswith("|"):
                i = self.table(i)
            elif RULE.match(line):
                self.out.append("<hr>")
                i += 1
            elif ITEM.match(line):
                i = self.listing(i)
            elif line.startswith(">"):
                j = i
                while j < len(L) and L[j].startswith(">"):
                    j += 1
                parts = "\n".join(r[1:].strip() for r in L[i:j]).split("\n\n")
                self.out.append("<blockquote>" + "".join(f"<p>{self.inline(' '.join(p.split(chr(10))))}</p>" for p in parts if p.strip()) + "</blockquote>")
                i = j
            else:
                j = i + 1
                while j < len(L) and L[j].strip() and not re.match(r"#{1,4} |\||>|!\[|```|~~~", L[j]) and not ITEM.match(L[j]) \
                        and not RULE.match(L[j].strip()):
                    j += 1
                self.paragraph(" ".join(x.strip() for x in L[i:j]))
                i = j
        if not self.title:
            stop(0, "the post has no title: a line that starts with one # and a space")


def head(page, settings, preview, font):
    """everything between <head> and </head>"""
    s, title = settings, esc(page.title)
    about = esc(s.get("description") or page.answer or page.subtitle or page.title)
    rows = ['<meta charset="utf-8">', '<meta name="viewport" content="width=device-width,initial-scale=1">', f"<title>{title}</title>",
            f'<meta name="description" content="{about}">', '<meta property="og:type" content="article">',
            f'<meta property="og:locale" content="{dict(ko="ko_KR", en="en_US")[page.lang]}">',
            f'<meta property="og:title" content="{title}">', f'<meta property="og:description" content="{about}">']
    if s.get("author"):
        rows.append(f'<meta name="author" content="{esc(s["author"])}">')
    if s.get("date"):
        rows.append(f'<meta property="article:published_time" content="{esc(s["date"])}">')
    if s.get("url"):
        url = esc(s["url"].rstrip("/") + "/")
        rows += [f'<link rel="canonical" href="{url}">', f'<meta property="og:url" content="{url}">']
        if preview:
            rows += [f'<meta property="og:image" content="{url}{esc(preview[0])}">', f'<meta property="og:image:width" content="{preview[1][0]}">',
                     f'<meta property="og:image:height" content="{preview[1][1]}">', f'<meta property="og:image:alt" content="{title}">',
                     '<meta name="twitter:card" content="summary_large_image">']
    pin = "#%02x%02x%02x" % readable(rgb(s.get("accent", "#3b3a98")), (255, 255, 255))
    icon = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><circle cx='16' cy='16' r='16' fill='{pin}'/><text x='16' y='22.500' "
            f"font-family='sans-serif' font-size='18' font-weight='700' text-anchor='middle' fill='#fff'>{esc(s.get('icon', page.title)[:1])}</text></svg>")
    icon = icon.replace("%", "%25").replace("#", "%23").replace("<", "%3C").replace(">", "%3E").replace('"', "%22")
    rows.append(f'<link rel="icon" href="data:image/svg+xml,{icon}">')
    css = open(CSS, encoding="utf-8").read().strip()
    if s.get("accent"):
        css += accent_tokens(s["accent"])
    if font:
        css = f'@font-face{{font-family:Heading;src:url("{font}") format("woff2");font-weight:700;font-display:swap}}\n' + css + "\n:root{--head:Heading,var(--body)}"
    return "\n".join(rows) + f"\n<style>\n{css}\n</style>"


def write_page(post, out, site=False):
    """builds the page for its place: beside the post, or (site) in a folder of its own with images/ and fonts/"""
    settings, lines, first = read_post(post)
    folder, copies = os.path.dirname(os.path.abspath(post)), {}

    def place(src, into="images"):
        if not site or re.match(r"https?:", src):
            return src if site or re.match(r"https?:", src) else os.path.relpath(os.path.join(folder, src), os.path.dirname(os.path.abspath(out)))
        name = f"{into}/{os.path.basename(src)}"
        if copies.setdefault(name, src) != src:
            stop(0, f"two files called {os.path.basename(src)}: {copies[name]} and {src}; give one another name")
        return name

    page = Page(lines, first, folder, settings.get("lang", "ko"), place)
    preview = None
    if settings.get("preview"):
        path = os.path.join(folder, settings["preview"])
        if not os.path.isfile(path):
            stop(0, f"preview: {settings['preview']} is not there (python3 make_preview.py {os.path.basename(post)} draws it)")
        preview = (place(settings["preview"]), picture_size(path))
        if not preview[1]:
            stop(0, f"preview: {settings['preview']} is no PNG, JPEG, GIF, WebP or SVG picture")
    if settings.get("heading_font") and not os.path.isfile(os.path.join(folder, settings["heading_font"])):
        stop(0, f"heading_font: {settings['heading_font']} is not there")
    font = place(settings["heading_font"], "fonts") if settings.get("heading_font") else None
    text = (f'<!DOCTYPE html>\n<html lang="{page.lang}">\n<head>\n{head(page, settings, preview, font)}\n</head>\n<body>\n<main>\n'
            + "\n".join(page.out) + "\n</main>\n</body>\n</html>\n")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    for name, src in copies.items():
        target = os.path.join(os.path.dirname(os.path.abspath(out)), name)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copyfile(os.path.join(folder, src), target)
        if name.startswith("fonts/"):
            beside = os.path.dirname(os.path.join(folder, src))
            for f in os.listdir(beside):
                if re.search(r"licen[sc]e|OFL", f, re.I):
                    shutil.copyfile(os.path.join(beside, f), os.path.join(os.path.dirname(target), f))
    open(out, "w", encoding="utf-8").write(text)
    if site:
        open(os.path.join(os.path.dirname(os.path.abspath(out)), ".nojekyll"), "w").close()
    count = lambda mark: text.count(mark)
    print(f'{out}: {len(text.encode()):,} bytes, {len(page.chapters)} chapters, {count("<figure class=" + chr(34) + "fig")} figures, '
          f'{count("<table")} tables, {count("<li id=" + chr(34) + "ref-")} references')
    return settings


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("post")
    ap.add_argument("--out")
    ap.add_argument("--site")
    a = ap.parse_args()
    if a.site and os.path.realpath(a.site) == os.path.realpath(os.path.dirname(os.path.abspath(a.post))):
        stop(0, "--site needs a folder of its own: everything in it is published, and this one holds the post and your notes")
    settings = write_page(a.post, a.out or os.path.splitext(a.post)[0] + ".html")
    if a.site:
        write_page(a.post, os.path.join(a.site, "index.html"), site=True)
        for key, why in (("url", "feeds show no preview picture"), ("preview", "feeds show no picture"), ("author", "no author"), ("date", "no date")):
            if not settings.get(key):
                print(f"note: the post sets no `{key}:`, so {why}")


if __name__ == "__main__":
    main()
