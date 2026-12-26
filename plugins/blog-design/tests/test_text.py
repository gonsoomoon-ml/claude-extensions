"""The scripts of blog-build that need no browser: what they build, and that every check finds the fault it is there for."""
import re, struct
import pytest
from conftest import change, page, run
import build_page

# ---------- number_refs ----------
def test_sources_are_numbered_by_first_use_and_listed(folder):
    text = (folder / "post.md").read_text(encoding="utf-8")
    assert "[가나다 [1]](https://example.org/a)" in text and "[라마바 [2]](https://example.org/b)" in text
    assert text.count("[가나다 [1]]") == 2
    assert text.rstrip().endswith("## 참고 문헌\n\n1. 가나다, [첫 자료](https://example.org/a), 공식 문서, 2026-03-01.\n2. 라마바, [둘째 [자료]](https://example.org/b), 설문 조사.")


def test_numbering_again_changes_nothing_and_keeps_the_authors_words(folder):
    change(folder, "## 참고 문헌\n\n", "## 참고 문헌\n\n확인한 날은 2026년 12월 25일입니다.\n\n")
    before = (folder / "post.md").read_text(encoding="utf-8")
    assert run("number_refs.py", "post.md", "refs.tsv", cwd=folder)[0] == 0
    assert (folder / "post.md").read_text(encoding="utf-8") == before


def test_moved_paragraph_gets_new_numbers(folder):
    change(folder, "독자의 문제입니다.", "독자의 문제입니다([라마바 [2]](https://example.org/b)).")
    assert run("number_refs.py", "post.md", "refs.tsv", cwd=folder)[0] == 0
    text = (folder / "post.md").read_text(encoding="utf-8")
    assert "문제입니다([라마바 [1]](https://example.org/b))" in text and "[가나다 [2]](https://example.org/a)" in text


def test_unknown_address_stops_before_writing(folder):
    change(folder, "독자의 문제입니다.", "독자의 문제입니다([새 자료](https://example.org/new)).")
    before = (folder / "post.md").read_text(encoding="utf-8")
    code, out = run("number_refs.py", "post.md", "refs.tsv", cwd=folder)
    assert code == 1 and "https://example.org/new" in out and "nothing written" in out
    assert (folder / "post.md").read_text(encoding="utf-8") == before


def test_link_in_a_table_stays_plain(folder):
    change(folder, "| 첫 문제 | 12 |", "| [첫 문제](https://example.org/table) | 12 |")
    assert run("number_refs.py", "post.md", "refs.tsv", cwd=folder)[0] == 0
    assert "| [첫 문제](https://example.org/table) |" in (folder / "post.md").read_text(encoding="utf-8")


def test_source_that_stands_only_in_a_table_is_named_and_can_get_a_number(folder):
    change(folder, "| 첫 문제 | 12 |", "| 첫 문제([새 출처](https://example.org/table)) | 12 |")
    with open(folder / "refs.tsv", "a", encoding="utf-8") as f:
        f.write("https://example.org/table\t새 출처\t표의 자료\t문서\t2026-12-01\n")
    code, out = run("number_refs.py", "post.md", "refs.tsv", cwd=folder)
    assert code == 0 and "stand inside a table" in out
    change(folder, "[새 출처](https://example.org/table)", "[새 출처 [0]](https://example.org/table)")
    code, out = run("number_refs.py", "post.md", "refs.tsv", cwd=folder)
    text = (folder / "post.md").read_text(encoding="utf-8")
    assert code == 0 and "stand inside a table" not in out
    assert re.search(r"\[새 출처 \[[1-9]\d*\]\]\(https://example.org/table\)\) \|", text) and "표의 자료" in text


def test_lists_of_the_author_below_the_sources_stay(folder):
    """a list of steps in an appendix was once taken for old entries and deleted, without a copy and without a word"""
    text = (folder / "post.md").read_text(encoding="utf-8")
    start = text.index("## 참고 문헌")
    steps = "## 부록\n\n1. 내려받기\n2. 설치하기\n3. 실행하기([라마바](https://example.org/b))\n"
    for own in ("", "1. 확인한 날은 12월 25일입니다.\n2. 순서는 인용한 순서입니다.\n\n"):
        (folder / "post.md").write_text(text[:start] + "## 참고 문헌\n\n" + own + steps, encoding="utf-8")
        for _ in range(2):      # the second run finds the list that the first one wrote
            assert run("number_refs.py", "post.md", "refs.tsv", cwd=folder)[0] == 0
            now = (folder / "post.md").read_text(encoding="utf-8")
            assert now.endswith("\n\n" + steps.replace("[라마바]", "[라마바 [2]]")) and own.strip() in now and now.count("](https://example.org/a), 공식 문서") == 1, now
        assert "PASS 0 to fix" in run("check_text.py", "post.md", cwd=folder)[1]


def test_numbering_leaves_code_and_notes_alone_and_names_what_leaves_the_list(folder):
    code = "```md\n## 참고 문헌\n\n1. [가나다](https://example.org/a)\n```"
    note = "<!-- 나중에 볼 것: [다른 자료](https://example.org/later)\n## 메모 -->"
    change(folder, "독자의 문제입니다.", f"독자의 문제입니다. `[이름](https://example.org/a)`처럼 씁니다.\n\n{code}\n\n{note}\n\n")
    change(folder, "자료가 있습니다([라마바 [2]](https://example.org/b)). ", "")
    code_, out = run("number_refs.py", "post.md", "refs.tsv", cwd=folder)
    text = (folder / "post.md").read_text(encoding="utf-8")
    assert code_ == 0 and code in text and note in text and "`[이름](https://example.org/a)`처럼" in text
    assert "no longer in the list" in out and "2. 라마바, [둘째 [자료]](https://example.org/b), 설문 조사." in out and "example.org/b" not in text


# ---------- build_page ----------
def test_notes_to_oneself_never_reach_the_page_and_take_nothing_with_them(folder):
    change(folder, "독자의 문제입니다.", "<!-- 머리말 --> 독자의 문제입니다. <!-- 공개 전에 빼기 --> `<!-- 코드 -->`는 남습니다.")
    change(folder, "  - 안쪽", "  - 안쪽 <!-- 목록의 메모 -->\n  <!-- 줄이 다른 메모 -->")
    change(folder, "| 첫 문제 | 12 |", "| 첫 문제 <!-- 표의 메모 --> | 12 |")
    change(folder, "## 2. 둘째 장", "<!--\n## 숨긴 장\n\n```\n표 9\n-->\n\n## 2. 둘째 장")
    h = page(folder)
    assert "<p class=\"intro\">독자의 문제입니다." in h and "<code>&lt;!-- 코드 --&gt;</code>는 남습니다" in h
    assert "메모" not in h and "머리말" not in h and "공개 전에" not in h and "숨긴 장" not in h and "<li>둘</li>" in h
    assert "PASS 0 to fix, 0 to look at" in run("check_text.py", "post.md", cwd=folder)[1]


def test_lists_of_two_kinds_in_a_row_keep_their_numbers(folder):
    change(folder, "- 하나\n", "1. 첫 단계\n- 준비\n- 확인\n2. 다음 단계\n\n- 하나\n")
    h = page(folder)
    assert "<ol>\n<li>첫 단계</li>\n</ol>\n<ul>\n<li>준비</li>\n<li>확인</li>\n</ul>\n<ol start=\"2\">\n<li>다음 단계</li>\n</ol>" in h


def test_words_that_only_look_like_a_mention_are_no_links(folder):
    change(folder, "그림 1을 다시 봅니다.", "그림 1을 다시 봅니다. 지표 1개와 대표 1명, A4 1장, 슬라이드 1장, 사진은 1장, 총 1장입니다. 1장짜리입니다.")
    h = page(folder)
    second = h.split('id="2-둘째-장"')[1]
    assert second.count("<a href=\"#그림-1\">") == 1 and "#표-1" not in second and "#1-첫-장" not in second and "지표 1개와 대표 1명" in second
    assert "PASS 0 to fix, 0 to look at" in run("check_text.py", "post.md", cwd=folder)[1]


def test_addresses_with_brackets_and_code_in_any_language(folder):
    change(folder, "독자의 문제입니다.", "독자의 문제입니다([하네스](https://example.org/wiki/하네스_(소프트웨어))).")
    change(folder, "```python", "```c# title=\"a.cs\"")
    h = page(folder)
    assert '(<a href="https://example.org/wiki/하네스_(소프트웨어)">하네스</a>)' in h and "<pre tabindex=\"0\"><code>print(" in h


def test_page_has_every_part(folder):
    h = page(folder)
    for part in ('<h1><span>긴 제목이 있고,</span> <span>쉼표에서 나뉩니다</span></h1>', '<p class="sub">부제입니다</p>', '<p class="by">',
                 '<p class="answer"><strong>답은 한 문장입니다.</strong>', '<ol class="big" role="list">', '<p class="lead">', '<blockquote>',
                 '<h2 class="num" id="1-첫-장"><span class="pin">1<i>.</i></span> <span>첫 장</span></h2>', 'width="64" height="36"',
                 '<figure class="tbl names" id="표-1">', '<figure class="fig" id="그림-1">', '<li id="ref-2">', 'data-l="값"', '<link rel="canonical" href="https://example.org/post/">',
                 '<meta name="description" content="답은 한 문장입니다.">'):
        assert part in h, part
    assert "**" not in re.sub(r"<pre.*?</pre>", "", h, flags=re.S)


def test_contents_are_made_from_the_chapters(folder):
    nav = re.search(r"<nav.*?</nav>", page(folder), re.S)[0]
    assert re.findall(r'href="(#[^"]+)"', nav) == ["#1-첫-장", "#2-둘째-장", "#참고-문헌"]


def test_mentions_link_only_to_another_chapter(folder):
    h = page(folder)
    first, second = h.split('id="2-둘째-장"')
    assert '<a href="#2-둘째-장">2장</a>에서' in first and '<a href="#그림-1">그림&nbsp;1</a>을 다시' in second
    assert '<a href="#그림-1">' not in first and "사진 2장을" in first


def test_code_stays_as_written(folder):
    h = page(folder)
    assert "<code>print(&quot;**그대로** 3장&quot;)</code>" in h and "<code>a | b</code>" in h


def test_list_inside_a_list_and_number_column(folder):
    h = page(folder)
    assert "<li>하나\n<ul>\n<li>안쪽</li>\n</ul></li>" in h and '<td class="s r" role="cell" data-l="값">12</td>' in h


def test_ids_are_unique_and_links_inside_lead_somewhere(folder):
    h = page(folder)
    ids = re.findall(r' id="([^"]+)"', h)
    assert len(ids) == len(set(ids)) and "2-같은-이름" in ids and "2-같은-이름-1" in ids
    assert not [x for x in re.findall(r'href="#([^"]+)"', h) if x not in ids]


def test_site_folder_brings_its_pictures_and_font(folder):
    (folder / "fonts").mkdir()
    (folder / "fonts" / "Head.woff2").write_bytes(b"font")
    (folder / "fonts" / "LICENSE-OFL.txt").write_text("license")
    change(folder, "icon: 4", "icon: 4\nheading_font: fonts/Head.woff2\npreview: images/one.png")
    page(folder, "--site", "site")
    files = sorted(p.relative_to(folder / "site").as_posix() for p in (folder / "site").rglob("*") if p.is_file())
    assert files == [".nojekyll", "fonts/Head.woff2", "fonts/LICENSE-OFL.txt", "images/one.png", "index.html"]
    h = (folder / "site" / "index.html").read_text(encoding="utf-8")
    assert 'src="images/one.png"' in h and 'url("fonts/Head.woff2")' in h and 'property="og:image" content="https://example.org/post/images/one.png"' in h


def test_english_labels(folder):
    (folder / "post.md").write_text("---\nlang: en\n---\n# A title\n\n**The answer.** More words.\n\n## Contents\n\n## 1. First\n\nSee Table 1 in chapter 2.\n\n"
                                    "## 2. Second\n\n| A | B |\n|---|---|\n| x | y |\n\n*Table 1. Words.*\n", encoding="utf-8")
    h = page(folder)
    assert '<html lang="en">' in h and '<a href="#Table-1">Table&nbsp;1</a> in <a href="#2-second">chapter 2</a>' in h and "Back to contents" in h


@pytest.mark.parametrize("old, new, words", [
    ("![그림이 보여 주는 것](images/one.png)", "![그림](images/none.png)", "images/none.png is not there"),
    ("| 첫 문제 | 12 | 2장 |", "| 첫 문제 | 12 |", "2 cells in this row of the table, 3 in its head"),
    ("icon: 4", "colour: red", "unknown setting 'colour'"),
    ("## 1. 첫 장", "# 둘째 제목", "a second title"),
    ("상자입니다.", "상자입니다. <!-- 닫지 않은 메모", "the note that starts here with <!-- is never closed"),
    ("images/one.png)", "images/one 1.png)", "the name of its file has no space"),
    ("상자입니다.", "[누르세요](javascript:alert%28document.title%29) 상자입니다.", "opens no page"),
    ("icon: 4", "heading_font: fonts/none.woff2", "heading_font: fonts/none.woff2 is not there"),
])
def test_a_post_that_cannot_be_read_stops_with_its_line(folder, old, new, words):
    change(folder, old, new)
    line = next(n for n, l in enumerate((folder / "post.md").read_text(encoding="utf-8").split("\n"), 1) if new.split("\n")[0] in l)
    code, out = run("build_page.py", "post.md", cwd=folder)
    assert code == 1 and words in out and (f"line {line}: " in out or "heading_font" in words), out
    if "never closed" in words:
        assert f"line {line}: " in run("check_text.py", "post.md", cwd=folder)[1]


def test_a_block_of_code_that_is_never_closed_stops_with_its_first_line(folder):
    change(folder, '3장")\n```', '3장")')
    line = (folder / "post.md").read_text(encoding="utf-8").split("\n").index("```python") + 1
    for script in ("build_page.py", "check_text.py"):
        code, out = run(script, "post.md", cwd=folder)
        assert code == 1 and f"line {line}: this block of code is never closed" in out, out


def test_the_folder_of_the_post_is_not_published(folder):
    code, out = run("build_page.py", "post.md", "--site", ".", cwd=folder)
    assert code == 1 and "a folder of its own" in out and not (folder / "index.html").exists()


@pytest.mark.parametrize("accent", ["#3b3a98", "#ffd400", "#e03131", "#0b7285", "#ffffff", "#000000"])
def test_any_accent_stays_readable(accent):
    tokens = build_page.accent_tokens(accent)
    day, night = tokens.split("@media")
    color = lambda part, name: build_page.rgb(re.search(f"--{name}:(#[0-9a-f]{{6}})", part)[1])
    white, dark = (255, 255, 255), build_page.rgb("#15161b")
    assert build_page.contrast(color(day, "accent"), white) >= 4.5 and build_page.contrast(color(day, "pin"), white) >= 4.5
    assert build_page.contrast(color(night, "accent"), dark) >= 4.5 and build_page.contrast(color(night, "pin"), white) >= 4.5


def test_sizes_of_other_picture_kinds(tmp_path):
    svg, gif, jpg = tmp_path / "a.svg", tmp_path / "a.gif", tmp_path / "a.jpg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 60"></svg>')
    gif.write_bytes(b"GIF89a" + struct.pack("<HH", 30, 20) + b"\0" * 10)
    jpg.write_bytes(b"\xff\xd8\xff\xe0" + struct.pack(">H", 4) + b"\0\0" + b"\xff\xc0" + struct.pack(">HBHHB", 11, 8, 50, 80, 3) + b"\0" * 20)
    assert [build_page.picture_size(str(p)) for p in (svg, gif, jpg)] == [(120, 60), (30, 20), (80, 50)]


# ---------- check_text ----------
def test_good_post_passes(folder):
    code, out = run("check_text.py", "post.md", "--since", "2026", cwd=folder)
    assert code == 0 and "PASS 0 to fix, 0 to look at" in out, out


@pytest.mark.parametrize("old, new, name", [
    ("근거가 있는 문장입니다", "근거가 있는 문장입니다<br/>표 9를 봅니다", "mentions"),
    ("*표 1. 표의 설명입니다.*", "*표 2. 표의 설명입니다.*", "captions"),
    ("![그림이 보여 주는 것]", "![]", "pictures"),
    ("## 2. 둘째 장", "## 3. 둘째 장", "chapters"),
    ("[라마바 [2]](https://example.org/b)", "[라마바 [1]](https://example.org/b)", "references"),
    ("[라마바 [2]](https://example.org/b)", "라마바", "references"),
    ("2026-03-01", "2025-08-01", "sources since 2026"),
    ("상자입니다.", "TODO 상자입니다.", "left open"),
    ("상자입니다.", "/Users/someone/post.md 상자입니다.", "private"),
    ("상자입니다.", "someone@example.org 상자입니다.", "private"),
    ("상자입니다.", "상자입니다(닫지 않음.", "brackets"),
    ("상자입니다.", "<b>상자</b>입니다.", "Markdown"),
    ("상자입니다.", "상자입니다[^1].", "Markdown"),
    ("상자입니다.", "[글](https://example.org/a \"설명\")", "Markdown"),
    ("상자입니다.", "__굵은__ 상자입니다.", "Markdown"),
    ("상자입니다.", "_기울인_ 상자입니다.", "Markdown"),
    ("- 둘", "- 둘\n\n1. 설치합니다.\n   ```bash\n   npm install\n   ```", "Markdown"),
    ("- 둘", "- 둘\n\n이름 | 값\n---|---\n하나 | 1", "Markdown"),
    ("- 둘", "- 둘\n\n제목처럼 쓴 줄\n---", "Markdown"),
    ("- 둘", "- 둘\n\n###제목", "Markdown"),
    ("- 둘", "- 둘\n  ![그림](images/one.png)", "pictures"),
    ("images/one.png)", "images/one 1.png)", "pictures"),
    ("상자입니다.", "[표](files/table.csv)를 봅니다.", "links"),
])
def test_planted_fault_is_found(folder, old, new, name):
    change(folder, old, new)
    code, out = run("check_text.py", "post.md", "--since", "2026", cwd=folder)
    assert code == 1 and re.search(rf"^FAIL  {name}\b", out, re.M), out


@pytest.mark.parametrize("sentence", ["가격은 영업팀에 문의합니다.", "문서에서는 찾지 못했습니다.", "이 글은 논문의 초록만 읽었습니다.", "이 글은 공식 문서와 논문 초록만을 바탕으로 합니다.", "그런 근거는 이 조사 자료에 없습니다.", "계약하면 쓸 수 있습니다.", "자료 → 보고서", "올해 나온 제품입니다.", "7장에서 봅니다."])
def test_word_to_look_at_is_a_warning(folder, sentence):
    change(folder, "상자입니다.", sentence)
    code, out = run("check_text.py", "post.md", cwd=folder)
    assert code == 0 and "WARN" in out


@pytest.mark.parametrize("sentence", ["지표 3개를 봅니다.", "보고서 A4 5장을 씁니다.", "발표 9번입니다.", "[글](https://example.org/home/user_name/_next_/a)을 봅니다.", "1) 첫째, 2) 둘째입니다.",
                                      "`_이름_`과 `<b>`는 코드입니다.", "이름: ____ (빈칸)", "값은 user_id와 order_id입니다."])
def test_ordinary_words_are_no_fault(folder, sentence):
    change(folder, "- 둘", f"- 둘\n\n{sentence}")
    code, out = run("check_text.py", "post.md", cwd=folder)
    assert code == 0 and "PASS 0 to fix" in out and "no such chapter" not in out, out


def test_own_words_show_every_place(folder):
    (folder / "words.txt").write_text("자료\t자료 대신 출처\n", encoding="utf-8")
    out = run("check_text.py", "post.md", "--words", "words.txt", cwd=folder)[1]
    row = next(l for l in out.split("\n") if "자료 대신 출처" in l)
    assert row.count("line ") == 2


# ---------- check_links ----------
def test_an_address_is_sent_as_a_browser_sends_it():
    import check_links
    assert check_links.as_sent("https://example.org/wiki/하네스_(소프트웨어)?q=가&n=1#머리") == \
        "https://example.org/wiki/%ED%95%98%EB%84%A4%EC%8A%A4_(%EC%86%8C%ED%94%84%ED%8A%B8%EC%9B%A8%EC%96%B4)?q=%EA%B0%80&n=1"
    assert check_links.as_sent("https://example.org/a%20b/") == "https://example.org/a%20b/"
    assert check_links.as_sent("https://한글.kr/").startswith("https://xn--")


# ---------- check_page ----------
def test_a_comparison_with_nothing_is_no_pass(folder):
    """from inside of site/ the folder site/site was compared: nothing, and that passed"""
    pytest.importorskip("playwright")
    page(folder, "--site", "site")
    code, out = run("check_page.py", "https://example.org/post/", "--same", "site", cwd=folder / "site")
    assert code == 1 and "holds no index.html" in out and "folder of the post" in out
    code, out = run("check_page.py", "site/index.html", "--same", "site", cwd=folder)
    assert code == 1 and "an address on the web" in out
