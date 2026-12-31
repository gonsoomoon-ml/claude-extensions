"""The texts: short enough, for every AI tool, and true about the scripts."""
import ast
import io
import json
import os
import re
import sys
import tokenize

import pytest
from conftest import HERE, RUNTIME, SCRIPTS, SKILL

PLUGIN = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(PLUGIN))
read = lambda *p: open(os.path.join(*p), encoding="utf-8").read()
SKILL_MD = read(SKILL, "SKILL.md")
TEXTS = {n: read(SKILL, "references", n) for n in sorted(os.listdir(os.path.join(SKILL, "references")))}
ACTING = read(RUNTIME, "acting.py")


def test_frontmatter_is_standard_and_short():
    head = SKILL_MD.split("---")[1]
    fields = dict(l.split(": ", 1) for l in head.strip().splitlines())
    assert set(fields) == {"name", "description"}
    assert fields["name"] == os.path.basename(SKILL)
    assert len(fields["description"]) <= 900
    assert ": " not in fields["description"] and "<" not in fields["description"]


def scripts():
    """all files of Python in the skill"""
    return sorted(os.path.join(d, f) for d, _, files in os.walk(SKILL) for f in files if f.endswith(".py"))


@pytest.mark.parametrize("path", scripts(), ids=lambda p: os.path.relpath(p, SKILL))
def test_older_pythons_can_read_it(path):
    """film.py starts with the Python of the computer (macOS has 3.9), and Blender 5.0 brings 3.11. Before 3.12 a string inside an f-string could not have the quotation marks of the f-string, nor a backslash"""
    text = read(path)
    ast.parse(text, path, feature_version=(3, 9))
    if sys.version_info < (3, 12):                          # these find it themselves
        return
    outer = []
    for t in tokenize.generate_tokens(io.StringIO(text).readline):
        kind = tokenize.tok_name[t.type]
        mark = re.sub(r"^\w*", "", t.string)[:3]
        mark = mark if mark in ('"""', "\'\'\'") else mark[:1]
        if outer and kind in ("STRING", "FSTRING_START"):
            assert mark not in outer, f"{path}:{t.start[0]}: {t.string} inside an f-string with the same quotation marks"
            assert "\\" not in t.string, f"{path}:{t.start[0]}: a backslash inside an f-string"
        if kind == "FSTRING_START":
            outer.append(mark)
        if kind == "FSTRING_END":
            outer.pop()


def test_skill_is_lean():
    assert len(SKILL_MD.split("---", 2)[2].split()) <= 1200


@pytest.mark.parametrize("name", ["SKILL.md", *TEXTS])
def test_no_tool_of_one_product(name):
    text = SKILL_MD if name == "SKILL.md" else TEXTS[name]
    for word in ("Claude", "Gemini", "Codex", "Antigravity", "subagent", "Bash tool", "AskUserQuestion"):
        assert word not in text, f"{name} names {word}: the text is for every AI tool"


@pytest.mark.parametrize("name", ["SKILL.md", *TEXTS])
def test_named_files_exist(name):
    text = SKILL_MD if name == "SKILL.md" else TEXTS[name]
    for path in set(re.findall(r"`((?:references|scripts|examples)/[\w./-]+)`", text)):
        assert os.path.exists(os.path.join(SKILL, path)), f"{name} names {path}"


def verbs():
    body = ACTING.split("class Actor")[1].split("def dress")[0]
    return {v for v in re.findall(r"^    def ([a-z_]+)\(self", body, re.M) if not v.startswith("_")} - {"act", "pose", "keep", "speaking", "arm", "legs", "stand", "state", "with_hands"}


def test_every_verb_is_described_and_every_described_verb_exists():
    told = set(re.findall(r"`(?:mina\.)?([a-z_]+)\((?:at|v|\.\.\.|\"|t,|seconds|turn=)", TEXTS["acting.md"])) | {"claps", "does"}
    assert verbs() <= told | {"does"}, verbs() - told
    named = set(re.findall(r"`(\w+)`", SKILL_MD.split("| Moves |")[1].split("\n")[0]))
    assert named == verbs() - {"says", "does", "plays"}


def test_counts_in_the_manifest_are_true():
    manifest = json.loads(read(PLUGIN, ".claude-plugin", "plugin.json"))["description"]
    assert "sixteen gestures" in manifest and "five soft-toy animals" in manifest and "five places" in manifest
    assert len(verbs() - {"says", "does", "plays"}) == 16
    assert len(re.findall(r"^    (\w+)=dict\(skin", read(RUNTIME, "characters.py"), re.M)) == 5
    assert len(re.search(r"PLACES = dict\((.*)\)", read(RUNTIME, "places.py"))[1].split(",")) == 5


def test_marketplace_and_readme_know_the_plugin():
    entry = [p for p in json.loads(read(ROOT, ".claude-plugin", "marketplace.json"))["plugins"] if p["name"] == "talking-character-video"]
    assert len(entry) == 1 and entry[0]["source"] == "./plugins/talking-character-video" and "version" not in entry[0]
    root = read(ROOT, "README.md")
    assert "plugins/talking-character-video/README.md" in root and "/plugin install talking-character-video@gonsoomoon-extensions" in root


def test_readmes_point_to_each_other():
    assert "../demo-video/README.md" in read(PLUGIN, "README.md")
    assert "../talking-character-video/README.md" in read(ROOT, "plugins", "demo-video", "README.md")


def test_links_of_the_readme_lead_somewhere():
    for path in re.findall(r"\]\(([^)#]+)\)", read(PLUGIN, "README.md")):
        assert path.startswith("http") or os.path.exists(os.path.join(PLUGIN, path)), path


def test_example_voices_come_with_text_and_times():
    table = re.findall(r"^\| `([\w-]+)` \| [^|]+ \| ([^|]+) \|", TEXTS["voice.md"], re.M)
    assert len(table) >= 3
    for name, says in table:
        data = json.loads(read(SKILL, "examples", "voices", name + ".json"))
        assert data["text"] == says.strip()
        assert os.path.exists(os.path.join(SKILL, "examples", "voices", data["sound"]))


def test_no_private_things():
    for base, _, files in os.walk(PLUGIN):
        for f in files:
            if f.endswith((".py", ".md", ".json")) and "__pycache__" not in base and f != os.path.basename(__file__):
                text = read(base, f)
                assert "/Users/" not in text and "/private/" not in text, f
                assert not re.search(r"[\w.]+@gmail\.com", text), f


@pytest.mark.parametrize("name", ["SKILL.md", *TEXTS, "README.md"])
def test_options_in_the_texts_exist(name):
    text = SKILL_MD if name == "SKILL.md" else read(PLUGIN, "README.md") if name == "README.md" else TEXTS[name]
    known = {"--help"} | {o for f in ("film.py", "align.py") for o in re.findall(r'add_argument\("(--[a-z-]+)"', read(SCRIPTS, f))}
    told = {o for l in text.splitlines() if ".py" in l or "`--" in l or " --fast" in l for o in re.findall(r"(?<![\w-])(--[a-z][a-z-]*)", l)}
    assert told <= known, told - known


def test_scripts_run_on_plain_python():
    """film.py starts in any python3: what it imports itself comes with Python"""
    import ast
    import sys
    tree = ast.parse(read(SCRIPTS, "film.py"))
    names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert names <= set(sys.stdlib_module_names)
