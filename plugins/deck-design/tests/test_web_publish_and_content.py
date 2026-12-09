"""0.8.0: the public copy a deploy uploads (notes optional, source untouched) and the words file content.py keeps."""
from conftest import SCRIPTS, run


# ---- public-copy.py: what the deploy uploads ---------------------------------------------------------

def test_public_copy_keeps_notes_by_default_and_says_they_are_public(tmp_path, deck):
    r = run("public-copy.py", deck.path.parent, tmp_path / "pub")
    out = (tmp_path / "pub" / "index.html").read_text(encoding="utf-8")
    assert r.returncode == 0 and out.count('class="notes-src"') == 7
    assert "notes: 7 slides carry speaker notes and they stay in the public page" in r.stdout
    assert "--without-notes" in r.stdout


def test_without_notes_removes_every_note_and_keeps_the_footnotes(tmp_path, deck):
    before = deck.path.read_text(encoding="utf-8")
    r = run("public-copy.py", deck.path.parent, tmp_path / "pub", "--without-notes")
    out = (tmp_path / "pub" / "index.html").read_text(encoding="utf-8")
    assert r.returncode == 0 and '<template class="notes-src">' not in out and "발표자 노트는 장마다" not in out
    assert out.count('class="refs-src"') == 1                                # footnotes are part of the slide, not of the talk
    assert "notes: removed from 7 slides" in r.stdout
    assert deck.path.read_text(encoding="utf-8") == before                   # the source folder is never written


def test_og_image_becomes_absolute_in_the_copy_only(tmp_path, deck):
    run("public-copy.py", deck.path.parent, tmp_path / "pub", "--og-image", "https://d111.cloudfront.net/cover.png")
    out = (tmp_path / "pub" / "index.html").read_text(encoding="utf-8")
    assert '<meta property="og:image" content="https://d111.cloudfront.net/cover.png">' in out
    assert '<meta property="og:image" content="cover.png">' in deck.path.read_text(encoding="utf-8")


def test_deploy_script_uploads_the_copy_and_never_edits_the_source():
    import subprocess
    text = (SCRIPTS / "deploy-s3-cloudfront.sh").read_text(encoding="utf-8")
    assert subprocess.run(["bash", "-n", str(SCRIPTS / "deploy-s3-cloudfront.sh")]).returncode == 0
    assert "sed -i" not in text and "public-copy.py" in text and "--without-notes" in text
    r = run("deploy-s3-cloudfront.sh", "name", "web", "--no-such-option")
    assert r.returncode == 2 and "unknown option" in r.stderr                # refused before any AWS call


# ---- content.py: the words of the deck as a file -------------------------------------------------------

def test_extract_writes_the_words_of_every_slide_with_clicks_and_notes(tmp_path, deck):
    r = run("content.py", "extract", deck.path, "-o", tmp_path / "content.md")
    md = (tmp_path / "content.md").read_text(encoding="utf-8")
    assert r.returncode == 0
    assert [l for l in md.splitlines() if l.startswith("## ")] == ["## 1. 표지", "## 2. 답: 두 기둥", "## 3. 해법", "## 4. 흐름 도식", "## 5. 표: 대상마다 한 행",
                                                                   "## 6. 도입 순서: 세 단계", "## 7. 부록 · 용어 한 장"]
    assert "- 답: 기둥 1 의 답 한 토막, 기둥 2 의 답 한 토막" in md                 # inline tags are dropped, the words stay
    assert "- 기둥 1 이름 `클릭 1`" in md                                       # what a click reveals says which click
    assert "> 노트: 카드 둘은 같은 모양" in md and "> 각주: 1. 출처 제목" in md
    assert "<span" not in md and "<br" not in md
    assert "- 중립 상자 | Product name | 하는 일 한 줄" in md                    # a row of grid cells reads as one line, cell by cell
    assert "- 개념 이름 | 제품 이름 | 하는 일" in md                              # on the last slide too: every slide is laid out before it is read
    assert "- 질문의 첫 줄은 기둥 1 의 색으로 쓰고, / 둘째·셋째 줄은 기둥 2 의 색으로 / 세 줄 안에 질문을 끝냅니다?" in md   # a line break is " / "


def test_check_passes_on_its_own_extract_and_names_the_slide_and_both_wordings_after_a_change(tmp_path, deck):
    run("content.py", "extract", deck.path, "-o", tmp_path / "content.md")
    ok = run("content.py", "check", deck.path, tmp_path / "content.md")
    assert ok.returncode == 0 and "7 slides match" in ok.stdout
    deck("<h2>도입 순서: 세 단계</h2>", "<h2>도입 순서: 네 단계</h2>")
    bad = run("content.py", "check", deck.path, tmp_path / "content.md")
    assert bad.returncode == 1
    assert "slide 6" in bad.stdout and "content.md : - 도입 순서: 세 단계" in bad.stdout and "index.html : - 도입 순서: 네 단계" in bad.stdout


def test_check_reports_a_slide_that_was_added_or_removed(tmp_path, deck):
    run("content.py", "extract", deck.path, "-o", tmp_path / "content.md")
    md = (tmp_path / "content.md").read_text(encoding="utf-8")
    (tmp_path / "content.md").write_text(md.split("## 7.")[0], encoding="utf-8")
    bad = run("content.py", "check", deck.path, tmp_path / "content.md")
    assert bad.returncode == 1 and "slide 7" in bad.stdout and "not in content.md" in bad.stdout
