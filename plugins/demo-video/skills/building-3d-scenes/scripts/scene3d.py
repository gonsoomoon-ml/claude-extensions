#!/usr/bin/env python3
"""Render the 3D scenes of a film, or one 3D picture, with Blender.

usage: python3 scene3d.py s02 --check                    what is wrong with the scene, without rendering: things that float, sink, go through
                                                         each other or jump, an empty picture (FAIL, exit 1); hidden or cut off (WARN)
       python3 scene3d.py s02 --at 1.2,4                 look/s02_3d_01.20.jpg and look/s02_3d_04.00.jpg, quick, half size
       python3 scene3d.py s02 --sheet 12                 look/s02_3d_sheet.jpg, twelve moments with the word that is being said
       python3 scene3d.py s02 --preview                  under/s02/, every third picture at half size (smaller on the processor), to try the words on it
       python3 scene3d.py s02                            under/s02/, every picture in full size; cut off, it goes on where it stopped
       python3 scene3d.py [--check | --preview | ...]    without a name: every 3D scene of the film (rendered only when out of date)
       python3 scene3d.py gate.py --still gate.png [--size 1600x1000] [--at 3] [--clear] [--quick]
                                                         one picture and gate.json with its points, and what --check finds in it; --clear: transparent background
       python3 scene3d.py --blender                      which Blender is used, and how to get one

A scene of a film is scenes/s02.py in the film folder (--film, else here) and takes its times from timeline.json. A single picture is any
file.py; without --at it shows the end, when everything has arrived. --engine cycles renders on a computer without a graphics chip, slowly.
Needs Blender 5 (blender.org), or a python3 with the package bpy.
"""
import argparse, glob, hashlib, json, os, re, shutil, subprocess, sys, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
RUNTIME = os.path.join(HERE, "runtime")
TELL = 15      # seconds between two lines that say how far the pictures are
HELP = """Blender was not found. One of these is enough:
  - install Blender 5 from https://www.blender.org/download/ (free); it is found in the usual places, or name it: BLENDER=/path/to/blender
  - without a screen: a Python 3.13 with the package bpy (about 700 MB), and BLENDER=/path/to/that/python
      uv venv --python 3.13 blender-python
      uv pip install --python blender-python bpy==5.3.1 --extra-index-url https://download.blender.org/pypi/"""

CRASH = """FAIL  Blender was stopped by the system when it began to render. This happens where a program may not use the graphics chip, for example in
      a sandbox. Run this command outside of it, or add --engine cycles: it uses the processor, about 20 seconds for a full-size picture"""


def options(given=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scene", nargs="?")
    ap.add_argument("--film")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--at")
    ap.add_argument("--sheet", type=int)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--still")
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--clear", action="store_true")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--engine", choices=("eevee", "cycles"))
    ap.add_argument("--blender", action="store_true")
    a = ap.parse_args(given)
    a.film = a.film or (os.path.dirname(a.scene or "") if (a.scene or "").endswith(".py") else "") or "."      # a film.json beside a single picture counts from everywhere
    return a


# ---------- finding Blender ----------

def has_bpy(python):
    return subprocess.run([python, "-c", "import importlib.util as u, sys; sys.exit(u.find_spec('bpy') is None)"], capture_output=True).returncode == 0


def find():
    """(program, whether it is a Python)"""
    named = os.environ.get("BLENDER")
    if named:
        if not shutil.which(named):
            sys.exit(f"BLENDER={named}: there is no such program")
        return named, "python" in os.path.basename(named).lower()
    if has_bpy(sys.executable):
        return sys.executable, True
    places = ["/Applications/Blender.app/Contents/MacOS/Blender", os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender"),
              *sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender *\blender.exe"), reverse=True), "/snap/bin/blender"]
    found = shutil.which("blender") or next((p for p in places if os.path.exists(p)), None)
    return (found, False) if found else (None, False)


def outside():
    """the part that runs in any python3: it hands the work to Blender"""
    a = options()
    program, python = find()
    if a.blender:
        print(f"{program} ({'Python with bpy' if python else 'the Blender app'})" if program else HELP)
        sys.exit(0 if program else 1)
    if not program:
        sys.exit(HELP)
    inner = {**os.environ, "SCENE3D_INSIDE": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONWARNINGS": "ignore"}

    def blender(*given):
        given = [os.path.abspath(__file__), "--", *given]
        command = [program, "-B", *given] if python else [program, "--background", "--factory-startup", "--quiet", "--python-exit-code", "1", "--python", *given]
        return subprocess.run(command, env=inner, stderr=None if python else subprocess.DEVNULL).returncode
    crashed, slow, worst = lambda code: code < 0 or code > 255, [], 0
    for name in [a.scene] if a.scene else every_scene(a):
        given = [*([] if a.scene else [name]), *sys.argv[1:]]
        code = blender(*given, *slow)
        if crashed(code) and not (a.check or a.engine or slow):      # no graphics chip, or a sandbox that keeps programs away from it
            if a.at or a.sheet or a.preview or a.still:
                print("the graphics chip cannot be used here: going on with the processor, which takes longer", flush=True)
                slow = ["--engine", "cycles"]
                code = blender(*given, *slow)
            else:
                print(CRASH, flush=True)
        worst = max(worst, 1 if crashed(code) else code)
    sys.exit(worst)


def every_scene(a):
    """the 3D scenes of the film; when they are to be rendered, only those whose pictures are out of date"""
    try:
        timeline, _ = [json.load(open(os.path.join(a.film, f), encoding="utf-8")) for f in ("timeline.json", "film.json")]
    except FileNotFoundError as e:
        sys.exit(f"{e.filename} is missing. Name a file.py, or run this in the folder of a film after its timing.py; --help tells more")
    scene_file = lambda n: os.path.join(a.film, "scenes", n + ".py")
    names = [n for n in timeline["order"] if os.path.exists(scene_file(n))]
    if not names:
        sys.exit("this film has no 3D scene: there is no scenes/<scene>.py")
    if a.check or a.at or a.sheet:
        return names

    def ready(n):
        info, mark = [os.path.join(a.film, "under", n, f) for f in ("frames.json", "key.txt")]
        return os.path.exists(info) and os.path.exists(mark) and open(mark).read() in keys(made_from(a.film, n, timeline), a).values()
    names = [n for n in names if not ready(n)]
    print("to render:", " ".join(names) or "nothing, the pictures of every 3D scene are up to date", flush=True)
    return names


def pictures(folder, code):
    """the bytes of every picture that a scene file names: "images/app.png", f"images/{name}.png" """
    names = {"*".join(glob.escape(part) for part in re.split(r"\$?\{[^{}]*\}", n.lstrip("/"))) for n in re.findall(r"""["'`]([^"'`\n]+\.(?:png|jpe?g|gif|svg|webp))["'`]""", code)}
    return [open(p, "rb").read() for n in sorted(names) for p in sorted(glob.glob(os.path.join(glob.escape(folder), n)))]


def made_from(folder, name, timeline):
    """changes when anything that the pictures of a 3D scene show has changed: its file, the times of its words, the colors and fonts
    of the film, a picture on a screen. The same lines stand in draw.py and in scene3d.py; a test compares them"""
    code, film, s = open(os.path.join(folder, "scenes", name + ".py"), encoding="utf-8").read(), json.load(open(os.path.join(folder, "film.json"), encoding="utf-8")), timeline["scenes"][name]
    parts = [code, json.dumps([timeline["fps"], s["seconds"], [(l["start"], l["words"]) for l in s["lines"]], film.get("colors"), film.get("fonts")], ensure_ascii=False)]
    return hashlib.sha256(b"\0".join([p.encode() for p in parts] + pictures(folder, code))).hexdigest()


def places_file(path):
    """did this script write it?"""
    try:
        return {"size", "points"} <= set(json.load(open(path, encoding="utf-8")))
    except (ValueError, TypeError):
        return False


def keys(source, a):
    """engine -> a text that changes when anything that the pictures show has changed"""
    runtime = b"".join(open(os.path.join(RUNTIME, f), "rb").read() for f in ("objects.py", "stage.py"))
    return {e: hashlib.sha256(repr((source, a.preview, e)).encode() + runtime).hexdigest() for e in ([a.engine] if a.engine else ["eevee", "cycles"])}


# ---------- inside Blender ----------

def stop(message):
    say(message)
    done(1)


def done(code):
    SAY.flush()
    os._exit(code)      # Blender would otherwise end with 0


def say(*words):
    print(*words, file=SAY, flush=True)


def read_json(path, what):
    try:
        return json.load(open(path, encoding="utf-8"))
    except FileNotFoundError:
        stop(f"{path} is missing: {what}")


def run_scene(path, stage):
    """builds the scene; a mistake in its file is told with its line, and with the way in which the function wants to be called"""
    import inspect
    space = {"__name__": "scene", "__file__": path}
    try:
        exec(compile(open(path, encoding="utf-8").read(), path, "exec"), space)
        if not stage.THINGS:
            raise stage.Mistake("the file builds no thing")
        stage.bake()
        stage.Picture(0)
        stage.Picture(stage.seconds())
    except Exception as e:
        calls = traceback.extract_tb(e.__traceback__)
        mine = max((i for i, f in enumerate(calls) if f.filename == path), default=None)
        line = e.lineno if isinstance(e, SyntaxError) else calls[mine].lineno if mine is not None else None
        text = str(e) if isinstance(e, stage.Mistake) else f"{type(e).__name__}: {e.msg if isinstance(e, SyntaxError) else e}"
        name = calls[mine + 1].name if mine is not None and mine + 1 < len(calls) else str(e).split("(")[0].split(".")[-1]
        if isinstance(e, (TypeError, ValueError)) and callable(space.get(name)):      # the function that the file called
            f = inspect.unwrap(space[name])
            wanted = str(inspect.signature(f)).replace("**place", "facing='front', on=None, scale=1.0, air=False")
            text = f"{name}() cannot be called in this way ({e})\n  it is called like this: {name}{wanted}\n  {(inspect.getdoc(f) or '').splitlines()[0] if inspect.getdoc(f) else ''}".rstrip()
        elif isinstance(e, NameError):
            text += "\n  the things and motions that exist are listed in references/objects.md and references/motion.md"
        stop(f"FAIL  {os.path.basename(path)}{f', line {line}' if line else ''}: {text}")


def render(bpy, path):
    r = bpy.context.scene.render
    r.filepath = path
    bpy.ops.render.render(write_still=True)


def label(bpy, stage, picture, words, o=None):
    """a line of text at the lower left of a tile, in front of everything; returns it, for the next tile"""
    from mathutils import Vector
    if not o:
        data = bpy.data.curves.new("label", "FONT")
        data.font = stage.objects._font()
        m = bpy.data.materials.new("label")
        s = stage._surface(m)
        s.inputs["Base Color"].default_value = (0, 0, 0, 1)
        s.inputs["Specular IOR Level"].default_value = 0
        data.materials.append(m)
        o = bpy.data.objects.new("label", data)
        bpy.context.scene.collection.objects.link(o)
        o.parent = bpy.context.scene.camera
        o.visible_shadow = False
    near = picture.far * .1
    w = near * picture.half * 2
    o.data.body, o.data.size = words, w * .036
    sx, sy = picture.shift
    o.location = Vector((-w * (.485 - sx), -w * (.265 - sy), -near))
    return o


def unwritten(folder, name):
    """these are only the pictures: tells when nothing is written on them yet"""
    if not os.path.exists(os.path.join(folder, "scenes", name + ".js")):
        say(f"NEXT  {name}  write scenes/{name}.js, the words, labels and numbers on this scene; without it the film has no {name}. Then run draw.py of making-explainer-videos with --sheet 12 and with --check")


def said(lines, t):
    for l in lines:
        if l["start"] <= t <= l["end"]:
            return f"{l['id']}  " + next((w for w, a, b in l["words"] if t <= b), "")
    return "no voice"


def tiles(bpy, files, path, columns):
    """one picture from many of the same size"""
    import numpy as np
    rows = []
    for f in files:
        i = bpy.data.images.load(f)
        w, h = i.size
        v = np.empty(w * h * i.channels, np.float32)
        i.pixels.foreach_get(v)
        rows.append(np.pad(v.reshape(h, w, i.channels)[:, :, :3], ((0, 6), (0, 6), (0, 0)), constant_values=.45))
        bpy.data.images.remove(i)
    while len(rows) % columns:
        rows.append(np.ones_like(rows[0]))
    board = np.concatenate([np.concatenate(rows[i:i + columns], 1) for i in range(0, len(rows), columns)][::-1], 0)
    h, w = board.shape[:2]
    i = bpy.data.images.new("sheet", w, h)
    i.pixels.foreach_set(np.concatenate([board, np.ones((h, w, 1), np.float32)], 2).ravel())
    i.filepath_raw, i.file_format = path, "JPEG"
    i.save()


def inside():
    a = options(sys.argv[sys.argv.index("--") + 1:])
    sys.path.insert(0, RUNTIME)
    sys.dont_write_bytecode = True      # Blender does not read the setting from the environment
    import bpy
    import stage
    if bpy.app.version < (5, 0, 0):
        stop(f"this is Blender {bpy.app.version_string}; version 5 or newer is needed")
    single = a.scene.endswith(".py")
    film_file = os.path.join(a.film, "film.json")
    film = read_json(film_file, "a scene needs its film; a single picture is named with its ending, such as gate.py") if not single or os.path.exists(film_file) else {}
    if single:
        path, name, scene, timeline = a.scene, os.path.splitext(os.path.basename(a.scene))[0], {}, None
        beside, last = os.path.split(os.path.dirname(os.path.abspath(path)))
        if last == "scenes" and os.path.exists(os.path.join(beside, "film.json")):
            stop(f"{path} is a scene of a film: name it without the folder and without .py, {name}, in the folder of the film or with --film")
        if not (a.still or a.at or a.check or a.sheet):
            stop(f"{path} is a single picture: say --still {name}.png, --at, --sheet or --check. A scene of a film is named without .py")
        if not os.path.exists(path):
            stop(f"{path} is missing")
    else:
        name, path = a.scene, os.path.join(a.film, "scenes", a.scene + ".py")
        timeline = read_json(os.path.join(a.film, "timeline.json"), "run timing.py of the film first")
        if name not in timeline["scenes"]:
            stop(f"no such scene: {name}; there are {' '.join(timeline['order'])}")
        if not os.path.exists(path):
            stop(f"{path} is missing")
        scene = {"id": name, **timeline["scenes"][name]}
    if a.still:
        if not a.still.lower().endswith((".png", ".jpg", ".jpeg")):
            stop(f"--still {a.still}: a picture ends with .png or .jpg")
        side = os.path.splitext(a.still)[0] + ".json"      # film.png would write the places of its things over film.json
        if os.path.exists(side) and not places_file(side):
            stop(f"nothing drawn: the places of the things in {a.still} go into {side}, and that is a file of your own. Give the picture another name")
    begun = time.time()
    try:
        stage.fresh(a.film if not single else os.path.dirname(path) or ".", film.get("colors"), film.get("fonts"), scene)
    except stage.Mistake as e:
        stop(f"FAIL  {film_file}: {e}")
    run_scene(os.path.abspath(path), stage)
    end = stage.seconds() if timeline else max([10.0] + [v[0] + v[2] for v in stage._views] + [at + 1 for _, at in stage._last.values()])
    image = bpy.context.scene.render.image_settings

    def faults():
        found = stage.problems(end if timeline or stage._does or len(stage._views) > 1 else 0)
        for kind, first, last, what in found:
            say(f"{kind}  {name}  " + (f"{first:.1f} to {last:.1f} s  " if end and last > first else "") + what)
        return sum(kind == "FAIL" for kind, *_ in found)

    if a.check:
        wrong = faults()
        if not wrong:
            say(f"PASS  {name}  {len([t for t in stage.THINGS.values() if not t.inside])} things, {end:.1f} s, looked at in {time.time() - begun:.0f} s")
        if timeline:
            unwritten(a.film, name)
        done(1 if wrong else 0)

    if a.still:
        w, h = map(int, a.size.lower().split("x"))
        stage.set_up(w, h, a.engine or ("eevee" if a.quick and not a.clear else "cycles"), a.quick, a.clear)
        p = stage.Picture(float(a.at) if a.at else 1e5)
        eyes = stage.Eyes()
        eyes.look(p)
        png = a.still.lower().endswith(".png")
        image.file_format, image.color_mode, image.quality = "PNG" if png else "JPEG", "RGBA" if png and a.clear else "RGB", 92
        if png:
            image.color_depth, image.compression = "8", 90
        render(bpy, os.path.abspath(a.still))
        points = {}
        for n, (of, place) in p.points().items():
            x, y = p.on_picture(place)[0]
            state, by = eyes.state(of, place)
            points[n] = {"x": round(float(x), 1), "y": round(float(y), 1), "seen": ["yes", "outside the picture", f"hidden behind {by}", "not there"][state]}
        json.dump({"size": [w, h], "points": points}, open(side, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        say(f"{a.still}: {w} x {h} in {time.time() - begun:.0f} s; the places of its things for labels: {side}")
        if single:
            say(f"{a.still} is drawn, but what is marked FAIL is wrong in it: correct {path} and draw it again" if faults() else
                f"NEXT  open {a.still} and say what a reader sees in it: a check measures, it does not see")
        done(0)

    look = os.path.join(a.film if timeline else os.path.dirname(path) or ".", "look")
    if a.at or a.sheet:
        os.makedirs(look, exist_ok=True)
        w, h = (640, 360) if a.sheet else (960, 540)
        stage.set_up(w, h, a.engine or "eevee", True)
        image.file_format, image.quality, image.color_mode = "JPEG", 92, "RGB"
        if a.at:
            for t in map(float, a.at.split(",")):
                stage.Picture(t).show()
                file = os.path.join(look, f"{name}_3d_{t:05.2f}.jpg")
                render(bpy, os.path.abspath(file))
                say(file)
            done(0)
        parts, line = [], None
        if not (timeline or stage._does or len(stage._views) > 1):
            a.sheet = 1      # nothing moves
        for i in range(a.sheet):
            t = end * (i + .5) / a.sheet
            p = stage.Picture(t)
            p.show()
            line = label(bpy, stage, p, f"{t:.2f} s   {said(scene['lines'], t) if timeline else ''}", line)
            parts.append(os.path.abspath(os.path.join(look, f".{name}_{i:02d}.jpg")))
            render(bpy, parts[-1])
        sheet = os.path.join(look, f"{name}_3d_sheet.jpg")
        tiles(bpy, parts, os.path.abspath(sheet), 3 if a.sheet > 4 else min(2, a.sheet))
        for f in parts:
            os.remove(f)
        say(sheet)
        done(0)

    # every picture of the scene
    fps, folder = timeline["fps"], os.path.join(a.film, "under", name)
    step, source, mark = 3 if a.preview else 1, made_from(a.film, name, timeline), os.path.join(folder, "key.txt")
    known, there = keys(source, a), open(mark).read() if os.path.exists(mark) else ""
    engine = next((e for e, k in known.items() if k == there), next(iter(known)))      # pictures that are there already say with which engine to go on
    key = known[engine]
    stage.set_up(*((1920, 1080) if not a.preview else (960, 540) if engine == "eevee" else (640, 360)), engine, a.preview)      # the processor takes its time
    image.file_format, image.quality, image.color_mode = "JPEG", 92 if a.preview else 95, "RGB"
    if there != key:
        old = [os.path.join(folder, f) for f in (os.listdir(folder) if os.path.isdir(folder) else ()) if re.fullmatch(r"\d{5}\.jpg|frames\.json", f)]
        if old and not os.path.exists(mark):
            stop(f"nothing drawn: {folder} holds pictures that this script did not make (there is no key.txt beside them), and new ones would take their place. Move them away, or give the scene another name")
        for f in old:      # pictures of an older version
            os.remove(f)
        os.makedirs(folder, exist_ok=True)
        open(mark, "w").write(key)
    times = [n * step / fps for n in range(-(-round(scene["seconds"] * fps) // step))]
    eyes, at, seen, names, last, drawn, told = stage.Eyes(), [], [], None, None, 0, time.time()
    things, boxes = [n for n, t in stage.THINGS.items() if not (t.inside or t.flat or t.loose)], []
    started = time.time()
    for n, t in enumerate(times):
        p = stage.Picture(t)
        same = p.key()
        file = os.path.join(folder, f"{n:05d}.jpg")
        if last and last[0] == same:
            at.append(at[-1]), seen.append(seen[-1]), boxes.append(boxes[-1])
            if not os.path.exists(file):
                shutil.copyfile(last[1], os.path.join(folder, "part.jpg"))      # cut off here, no half picture is taken for a whole one
                os.replace(os.path.join(folder, "part.jpg"), file)
            continue
        eyes.look(p)
        points = p.points()
        names = names or list(points)
        px = p.on_picture([points[k][1] for k in names])
        scale = 1920 / stage.FRAME["w"]
        at.append([round(float(v) * scale, 1) for v in px.ravel()])
        seen.append("".join(str(eyes.state(*points[k])[0]) for k in names))
        boxes.append([])
        for thing in things:
            px = p.on_picture(p.corners(thing)) * scale if p.there(thing) else None
            boxes[-1] += [0, 0, 0, 0] if px is None else [round(float(v)) for v in (*px.min(0), *px.max(0))]
        if not os.path.exists(file):
            render(bpy, os.path.abspath(os.path.join(folder, "part.jpg")))
            os.replace(os.path.join(folder, "part.jpg"), file)
            drawn += 1
        last = (same, file)
        if time.time() - told > TELL:
            told = time.time()
            say(f"{name}: {n + 1} of {len(times)}, about {(told - started) / (n + 1) * (len(times) - n - 1):.0f} s left")
    json.dump({"fps": fps, "step": step, "count": len(times), "preview": a.preview, "made_from": source, "points": names, "at": at, "seen": seen, "things": things, "boxes": boxes,
               "free": [[at, shows["free"]] for at, shows, _ in stage._views]},
              open(os.path.join(folder, "frames.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    say(f"{folder}: {len(times)} pictures, {drawn} rendered now, {time.time() - begun:.0f} s" + ("; a preview, render it in full before the film is joined" if a.preview else ""))
    unwritten(a.film, name)
    done(0)


if __name__ == "__main__":
    if os.environ.get("SCENE3D_INSIDE"):
        SAY = os.fdopen(os.dup(1), "w", encoding="utf-8")
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)      # Blender writes a line for every picture
        try:
            inside()
        except Exception:
            say(traceback.format_exc())
            done(1)
    else:
        outside()
