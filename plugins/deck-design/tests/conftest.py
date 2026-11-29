"""Paths and a shared headless Chromium for the deck-web tests."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
WEB = PLUGIN / "skills" / "deck-web"
TEMPLATE = WEB / "templates" / "deck.html"
SCRIPTS = WEB / "scripts"

playwright_sync = pytest.importorskip("playwright.sync_api", reason="the deck-web tests drive a real Chromium")


@pytest.fixture(scope="session")
def browser():
    with playwright_sync.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def desktop(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 810})
    yield ctx.new_page()
    ctx.close()


@pytest.fixture
def phone(browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    yield ctx.new_page()
    ctx.close()


@pytest.fixture
def deck(tmp_path):
    """A copy of the template in a folder of its own; `edit(old, new)` changes its text and returns the file."""
    path = tmp_path / "web" / "index.html"
    path.parent.mkdir()
    shutil.copy(TEMPLATE, path)

    def edit(old: str, new: str, count: int = 1) -> Path:
        text = path.read_text(encoding="utf-8")
        assert old in text, f"fixture text not in the template: {old[:60]!r}"
        path.write_text(text.replace(old, new, count), encoding="utf-8")
        return path

    edit.path = path
    return edit


def run(script: str, *args, cwd=None) -> subprocess.CompletedProcess:
    cmd = ["bash" if script.endswith(".sh") else sys.executable, str(SCRIPTS / script), *map(str, args)]
    return subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
