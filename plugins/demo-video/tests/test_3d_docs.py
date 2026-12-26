"""building-3d-scenes: its texts stay short, neutral and in step with its scripts. Needs no Blender."""
import ast
import json
import re
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "skills"
SKILL, FILMS = SKILLS / "building-3d-scenes", SKILLS / "making-explainer-videos"
RUNTIME = SKILL / "scripts" / "runtime"
TEXTS = [p for p in SKILL.rglob("*.md")]
OBJECTS, MOTION = [(SKILL / "references" / f).read_text("utf-8") for f in ("objects.md", "motion.md")]


def body():
    return (SKILL / "SKILL.md").read_text("utf-8").split("\n---\n", 1)[1]


def functions(name):
    """the public functions of a runtime file with the names of their arguments; read as text, because only Blender can import it"""
    tree = ast.parse((RUNTIME / name).read_text("utf-8"))
    return {f.name: [a.arg for a in f.args.args] for f in tree.body if isinstance(f, ast.FunctionDef) and not f.name.startswith("_")}


def calls(text):
    """the functions that the code in a text calls, with the keywords that it gives them"""
    code = " ".join(re.findall(r"```python\n(.*?)```", text, re.S) + re.findall(r"`([^`\n]+)`", re.sub(r"```.*?```", "", text, flags=re.S)))
    return {(name, key) for name, given in re.findall(r"(?<![\w.])([a-z_]\w*)\(((?:[^()]|\([^()]*\))*)\)", code) for key in [None, *re.findall(r"(?<!\w)(\w+)=", re.sub(r"\([^()]*\)|\"[^\"]*\"", "", given))]}


def test_frontmatter_is_the_open_standard():
    head = re.match(r"---\n(.*?)\n---\n", (SKILL / "SKILL.md").read_text("utf-8"), re.S)[1]
    f = dict(line.split(": ", 1) for line in head.splitlines())
    assert set(f) <= {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    assert f["name"] == SKILL.name
    assert len(f["description"]) <= 1024 and ": " not in f["description"] and "<" not in f["description"]
    assert "Use when" in f["description"] and "Do not use" in f["description"] and "3D 장면" in f["description"]


def test_text_is_short_and_names_no_tool_of_one_product():
    assert len(body().split()) <= 1200
    for path in TEXTS:
        text = path.read_text("utf-8")
        for name in ("Claude", "Gemini", "Codex", "AskUserQuestion", "WebFetch", "SendUserFile", "subagent"):
            assert path.name == "lessons.md" or name not in text, f"{path.name} names {name}; the skill must read the same to every model"
        assert not re.search(r"/Users/|/home/|/private/tmp|@gmail", text), path.name


def test_links_lead_somewhere():
    for path in TEXTS:
        for target in re.findall(r"\]\(([^)#]+)", path.read_text("utf-8")):
            assert target.startswith("https://") or (path.parent / target).exists(), f"{path.name}: {target}"


def test_every_thing_and_every_motion_is_in_the_lists_and_nothing_else():
    helpers = {"need", "degrees", "linear", "shade", "paint", "ground_at", "top_of", "rounded", "bent", "bake", "fresh"}
    built, moved = functions("objects.py"), functions("stage.py")
    named = {name for name, _ in calls(OBJECTS)}
    assert set(built) - helpers <= named | {"thing"}, set(built) - helpers - named
    inner = {"clamp", "ease", "out", "mix", "share", "set_up", "problems", "fresh"}
    assert set(moved) - inner <= {name for name, _ in calls(MOTION)}, set(moved) - inner - {name for name, _ in calls(MOTION)}
    place = {"facing", "on", "scale", "air"}
    for text in (OBJECTS, MOTION, body()):
        for name, key in calls(text) - {("fn", None)}:
            assert name in built or name in moved, f"{name}() does not exist"
            assert key is None or key in (built.get(name) or moved.get(name)) or (name in built and key in place), f"{name}() has no {key}="


def test_words_over_the_picture_use_functions_of_the_drawn_layer():
    film = (FILMS / "scripts" / "runtime" / "film.js").read_text("utf-8")
    known = set(re.findall(r"^  (\w+)[:(]", film, re.M))
    for path in TEXTS:
        used = set(re.findall(r"\bF\.(\w+)", path.read_text("utf-8")))
        assert used <= known, used - known


def test_commands_in_the_text_exist():
    source = (SKILL / "scripts" / "scene3d.py").read_text("utf-8")
    known = set(re.findall(r'add_argument\("(--[\w-]+)"', source))
    for path in TEXTS:
        for command in re.findall(r"scene3d\.py[^`\n]*", path.read_text("utf-8")):
            assert set(re.findall(r"(--[\w-]+)", command)) <= known, command
    assert set(re.findall(r"(--[\w-]+)", source.split('"""')[1])) >= known - {"--film"}, "every option is explained in the help"


def test_colors_are_those_of_the_drawn_layer():
    colors = ast.literal_eval(re.search(r"COLORS = (\{.*?\})", (RUNTIME / "objects.py").read_text("utf-8"), re.S)[1])
    css = dict(re.findall(r"--([\w-]+): (#\w{6})", (FILMS / "scripts" / "runtime" / "film.css").read_text("utf-8")))
    for name, color in colors.items():
        assert css[{"white": "card"}.get(name, name)] == color, name
    for name in re.findall(r"`([\w-]+)`", OBJECTS.split("## Colors")[1].split("or any")[0]):
        assert name in colors, name


def test_both_skills_agree_when_pictures_are_out_of_date():
    """scene3d.py writes into frames.json what the pictures were made from; draw.py works it out again."""
    in_3d, in_draw = [(p / "scripts" / f).read_text("utf-8") for p, f in ((SKILL, "scene3d.py"), (FILMS, "draw.py"))]
    for name in ("pictures", "made_from"):
        ours, theirs = [re.search(rf"^def {name}\(.*?(?=\n\n\n)", text, re.M | re.S)[0] for text in (in_3d, in_draw)]
        assert ours == theirs, f"{name}() has to be the same in both"


def test_scripts_run_on_python_3_9():
    for path in SKILL.rglob("*.py"):
        ast.parse(path.read_text("utf-8"), feature_version=(3, 9))


def test_examples_are_complete():
    film = SKILL / "examples" / "one-folder"
    scenes = {s["id"] for s in json.loads((film / "film.json").read_text("utf-8"))["scenes"]}
    assert {p.name for p in (film / "scenes").iterdir()} == {f"{s}.{end}" for s in scenes for end in ("py", "js")}
    assert {l["scene"] for l in json.loads((film / "lines.json").read_text("utf-8"))} == scenes
    built = {p.name for p in (SKILL / "examples").rglob("*") if p.suffix in (".jpg", ".png", ".mp4", ".wav")}
    assert built == {"gate.jpg"}, "one picture for the README and the SKILL.md, no other build output in the repository"
    assert (SKILL / "examples" / "gate.jpg").stat().st_size < 150_000
