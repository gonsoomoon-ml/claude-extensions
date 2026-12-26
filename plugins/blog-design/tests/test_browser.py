"""The page in a browser. Skipped when playwright is not installed."""
import functools, http.server, re, threading
import pytest
from conftest import change, page, run
import build_page

pytest.importorskip("playwright")


def test_good_page_passes_and_pictures_are_taken(folder):
    page(folder, "--site", "site")
    code, out = run("check_page.py", "site/index.html", "--shots", "shots", cwd=folder)
    assert code == 0, out
    assert sorted(p.name for p in (folder / "shots").iterdir()) == ["dark.png", "desk.png", "phone-1-top.png", "phone-2-figure.png", "phone-3-table.png", "phone-4-end.png"]


@pytest.mark.parametrize("old, new, name", [
    ("</main>", '<div style="width:1400px;height:9px"></div></main>', "no sideways scrolling"),
    ("</main>", '<p style="color:#bbb">옅은 글자</p></main>', "contrast"),
    ("</main>", '<p style="font-size:9px">작은 글자</p></main>', "size of text"),
    ("</main>", '<p><a href="#nowhere">없는 곳</a></p></main>', "links inside the page"),
    ('src="images/one.png"', 'src="images/two.png"', "pictures"),
])
def test_planted_fault_on_the_page_is_found(folder, old, new, name):
    page(folder, "--site", "site")
    path = folder / "site" / "index.html"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")
    code, out = run("check_page.py", path, cwd=folder)
    assert code == 1 and re.search(rf"^FAIL  {name}", out, re.M), out


def test_the_published_page_is_compared_file_by_file(folder):
    page(folder, "--site", "web/name/repository")

    class Quiet(http.server.SimpleHTTPRequestHandler):
        log_message = lambda self, *a: None
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(folder / "web")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_port}/name/repository"      # without the last slash, as people copy it
    page(folder, "--site", "site")
    try:
        code, out = run("check_page.py", address, "--same", "site", cwd=folder)
        assert code == 0 and "2 files at the address are the same as here" in out, out
        (folder / "site" / "index.html").write_text("other", encoding="utf-8")
        (folder / "site" / "images" / "new.png").write_bytes(b"new")
        code, out = run("check_page.py", address, "--same", "site", cwd=folder)
        assert code == 1 and "index.html is another one" in out and "images/new.png: HTTP Error 404" in out, out
    finally:
        server.shutdown()


def test_preview_picture_has_the_size_of_feeds(folder):
    change(folder, "icon: 4", "icon: 4\npreview: images/preview.png")
    code, out = run("make_preview.py", "post.md", cwd=folder)
    assert code == 0, out
    assert build_page.picture_size(str(folder / "images" / "preview.png")) == (1200, 630)
    assert not (folder / ".preview.html").exists()
