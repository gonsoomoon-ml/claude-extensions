"""The documents: one skill has to work in every tool that reads the open Agent Skills format (https://agentskills.io/specification)."""
import json, re
from pathlib import Path
import pytest

PLUGIN = Path(__file__).resolve().parent.parent
REPO = PLUGIN.parent.parent
SKILLS = sorted((PLUGIN / "skills").glob("*/SKILL.md"))
STANDARD = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
# things that only one product understands: its tool names, its variables, its way to run a command while loading
ONE_PRODUCT = r"\$\{?CLAUDE_|!`|\$ARGUMENTS|\bAskUserQuestion\b|\bTodoWrite\b|\bWebFetch\b|\bthe (?:Bash|Read|Write|Edit|Task|Agent) tool\b|\brun_command\b|\bwrite_to_file\b"


def parts(path):
    head, body = re.fullmatch(r"---\n(.*?)\n---\n(.*)", path.read_text(encoding="utf-8"), re.S).groups()
    return dict(l.split(": ", 1) for l in head.split("\n")), body


@pytest.mark.parametrize("path", SKILLS, ids=lambda p: p.parent.name)
def test_frontmatter_is_standard(path):
    head, _ = parts(path)
    assert set(head) <= STANDARD
    assert head["name"] == path.parent.name and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", head["name"]) and len(head["name"]) <= 64
    assert len(head["description"]) <= 1024 and "Use when" in head["description"] and "Do not use" in head["description"]
    assert ": " not in head["description"], "a colon and a space inside an unquoted YAML value ends it in strict readers"
    assert not re.search(r"[<>]", head["description"])


@pytest.mark.parametrize("path", SKILLS, ids=lambda p: p.parent.name)
def test_body_is_short_and_for_any_product(path):
    _, body = parts(path)
    assert len(body.encode()) < 24_000 and body.count("\n") < 500 and len(body.split()) <= 1200
    assert not re.search(ONE_PRODUCT, body)


@pytest.mark.parametrize("path", sorted(PLUGIN.rglob("*.md")), ids=lambda p: p.relative_to(PLUGIN).as_posix())
def test_links_to_files_lead_somewhere(path):
    text = re.sub(r"```.*?```|`[^`\n]*`", "", path.read_text(encoding="utf-8"), flags=re.S)
    if path.name in ("post.md",):
        return
    for target in re.findall(r"\]\(([^)#\s]+)", text):
        assert target.startswith("http") or (path.parent / target).exists(), target


def test_every_script_is_in_the_skill_and_answers_help():
    build = (PLUGIN / "skills/blog-build/SKILL.md").read_text(encoding="utf-8")
    for script in (PLUGIN / "skills/blog-build/scripts").glob("*.py"):
        assert f"python3 scripts/{script.name}" in build, script.name
        assert "usage: python3" in script.read_text(encoding="utf-8").split('"""')[1]


def test_nothing_private_in_the_plugin():
    for path in PLUGIN.rglob("*"):
        if path.suffix in (".md", ".py", ".json", ".css", ".tsv", ".txt", ".html") and "tests" not in path.parts:
            text = path.read_text(encoding="utf-8")
            assert not re.search(r"/Users/|/home/\w|/private/tmp", text.replace(r"/Users/[^\s)`]+|/home/[^\s)`]+", "")), path
            assert not re.search(r"[\w.+-]+@(?!users\.noreply\.github\.com|gonsoomoon-extensions)[\w-]+\.[\w.]+", text.replace(r"[\w.+-]+@[\w-]+\.[\w.-]+", "")), path


def test_plugin_is_listed():
    plugin = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    entry = next(p for p in json.loads((REPO / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))["plugins"] if p["name"] == "blog-design")
    assert plugin["name"] == "blog-design" and entry["source"] == "./plugins/blog-design" and "version" not in entry
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    assert "plugins/blog-design/README.md" in readme and "/plugin install blog-design@gonsoomoon-extensions" in readme
    for skill in SKILLS:
        for text in (plugin["description"], entry["description"], readme, (PLUGIN / "README.md").read_text(encoding="utf-8")):
            assert skill.parent.name in text
