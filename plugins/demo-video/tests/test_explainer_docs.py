"""making-explainer-videos: its text stays short, neutral and in step with its scripts."""
import json
import re
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "making-explainer-videos"
TEXTS = [p for p in SKILL.rglob("*.md")]
SCRIPTS = ("timing", "draw", "record", "voice", "align", "join", "check_film")


def frontmatter():
    head = re.match(r"---\n(.*?)\n---\n", (SKILL / "SKILL.md").read_text("utf-8"), re.S)[1]
    return dict(line.split(": ", 1) for line in head.splitlines())


def test_frontmatter_is_the_open_standard():
    """Only the fields of the Agent Skills standard, so that every tool that knows skills can load it."""
    f = frontmatter()
    assert set(f) <= {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    assert f["name"] == SKILL.name
    assert len(f["description"]) <= 1024 and ": " not in f["description"] and "<" not in f["description"]
    assert "Use when" in f["description"] and "Do not use" in f["description"] and "내 목소리로" in f["description"]


def test_text_is_short_and_names_no_tool_of_one_product():
    body = (SKILL / "SKILL.md").read_text("utf-8").split("\n---\n", 1)[1]
    assert len(body.split()) <= 1200
    for path in TEXTS:
        text = path.read_text("utf-8")
        for name in ("Claude", "Gemini", "Codex", "AskUserQuestion", "WebFetch", "SendUserFile", "subagent"):
            assert path.name == "lessons.md" or name not in text, f"{path.name} names {name}; the skill must read the same to every model"
        assert not re.search(r"/Users/|/home/|/private/tmp|@gmail", text), path.name


def test_every_script_is_named_and_says_how_to_run_it():
    body = (SKILL / "SKILL.md").read_text("utf-8")
    assert {p.stem for p in (SKILL / "scripts").glob("*.py")} == set(SCRIPTS)
    for name in SCRIPTS:
        assert f"python3 scripts/{name}.py" in body, name
        assert "usage: python3 " in (SKILL / "scripts" / f"{name}.py").read_text("utf-8").split('"""')[1], name


def test_links_lead_somewhere():
    for path in TEXTS:
        for target in re.findall(r"\]\(([^)#]+)", path.read_text("utf-8")):
            assert target.startswith("https://") or (path.parent / target).exists(), f"{path.name}: {target}"


def test_reference_describes_only_functions_that_exist():
    runtime = (SKILL / "scripts" / "runtime" / "film.js").read_text("utf-8")
    known = set(re.findall(r"^  (\w+)[:(]", runtime, re.M)) | {"scene", "cue"}
    used = set(re.findall(r"\bF\.(\w+)", (SKILL / "references" / "scenes.md").read_text("utf-8")))
    assert used <= known, used - known


def test_example_is_complete():
    film = SKILL / "examples" / "one-skill"
    scenes = [s["id"] for s in json.loads((film / "film.json").read_text("utf-8"))["scenes"]]
    lines = json.loads((film / "lines.json").read_text("utf-8"))
    assert {l["scene"] for l in lines} <= set(scenes)
    assert sorted(p.stem for p in (film / "scenes").glob("*.js")) == sorted(scenes)
    assert not list(film.rglob("*.wav")) + list(film.rglob("*.mp4")), "no recordings and no build output in the repository"
