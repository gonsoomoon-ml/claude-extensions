#!/usr/bin/env python3
"""Draw the scenes of a film in Chrome, one picture a frame. Run timing.py first.

usage: python3 draw.py [scene ...] [--film folder]     clips/<scene>.mp4; without names, every clip that is out of date
       python3 draw.py s01 --at 1.2,4                  look/s01_01.20.png and look/s01_04.00.png
       python3 draw.py s01 --sheet 12                  look/s01_sheet.png, twelve moments with their second and the line that is being said
       python3 draw.py [scene ...] --check             what a viewer would stumble over, every 0.2 s; exit 1 when there is something:
                                                       an empty picture, words over the edge, on other words, partly under a shape,
                                                       smaller than 28 px, or hard to read on what they stand on; a label whose thing is not to be seen.
                                                       WARN: numbers that neither the script nor a line "... are an example" explains;
                                                       more than 2 s of speech while nothing new comes to the picture; a card that waits
                                                       for its words; a thing of the 3D picture under a card or a label for a second or more;
                                                       two tags that touch. NEXT: the scenes that changed since somebody drew their --sheet

A clip takes about two to three seconds for each second of film; three scenes are drawn at the same time.
Pictures in under/<scene>/ (a 3D scene rendered by the skill building-3d-scenes) lie under the drawing.
Needs: python3 with playwright and Pillow, Chrome or the Chromium of playwright, and ffmpeg.
"""
import argparse, base64, functools, glob, hashlib, http.server, io, json, os, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
RUNTIME = os.path.join(HERE, "runtime")
AT_ONCE = 3
CALM = 2.0      # seconds of speech without anything new; the longest in the film that this skill comes from was 1.9


def serve(folder):
    """the film folder at /, the runtime of the skill at /runtime/; only this computer can reach it"""
    class Handler(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):
            path = path.split("?")[0]
            if path.startswith("/runtime/"):
                return os.path.join(RUNTIME, os.path.basename(path))
            return super().translate_path(path)

        def send_head(self):
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":      # another website in some browser gets nothing
                self.send_error(403)
                return None
            return super().send_head()

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_message(self, *a):
            pass
    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=os.path.abspath(folder)))
    except PermissionError:
        sys.exit("a sandbox forbids the page on 127.0.0.1 that Chrome reads: run this command outside of the sandbox")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_port


class Scene:
    """one scene, open in a browser"""

    def __init__(self, play, port, name):
        failed = []
        for how in ({"channel": "chrome"}, {}):
            try:
                self.browser = play.chromium.launch(args=["--force-color-profile=srgb", "--hide-scrollbars"], **how)
                break
            except Exception as e:
                failed.append(str(e).splitlines()[0])
        else:
            closed = [f for f in failed if not re.search("doesn't exist|not found", f)]
            if closed:
                sys.exit(f"Chrome is installed but does not start here: {closed[0]}\nMost sandboxes stop it: run this command outside of the sandbox")
            sys.exit(f"no browser could be started: {failed[-1]}\nInstall Chrome, or run: python3 -m playwright install chromium")
        self.name, self.errors = name, []
        self.page = self.browser.new_page(viewport={"width": 1920, "height": 1080})
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.goto(f"http://127.0.0.1:{port}/runtime/film.html?scene={name}")
        try:
            self.seconds = self.page.evaluate("ready")["seconds"]
        except Exception as e:
            sys.exit(f"{name}: {re.sub(r'^.*?Error: ', '', str(e).splitlines()[0])}")
        self.camera = self.page.context.new_cdp_session(self.page)

    def png(self, t):
        self.page.evaluate("t => seek(t)", t)
        return base64.b64decode(self.camera.send("Page.captureScreenshot", {"format": "png", "optimizeForSpeed": True})["data"])

    def problems(self, folder, lines):
        """({what: [first second, last second]}, the same for what disturbs only when it stays, numbers that the script does not hold
        and the picture does not call an example, [(first second, last second, words)] of speech while nothing new comes)

        What is over within 0.3 s belongs to a movement, or to a number that runs up, and disturbs nobody. A label must not wait for its thing.
        Words may take their time to come to the side that is kept free for them, but not half of the scene."""
        seen, long, odd, example, t = {}, {}, {}, False, .6      # the first half second belongs to the opening
        before, calm = None, []
        while t < self.seconds - .4:
            self.page.evaluate("t => seek(t)", t)
            drawn, below = self.page.evaluate("looks()")      # the slow drift is no news
            now = drawn, below is not None and open(os.path.join(folder, "under", self.name, f"{below:05d}.jpg"), "rb").read()
            if now != before:
                before = now
                calm.append([t, t])
            calm[-1][1] = t
            for what in self.page.evaluate("check()"):
                seen.setdefault(what, [t, t])[1] = t
            for what in self.page.evaluate("remarks()"):
                long.setdefault(what, [t, t, 0])[1] = t
                long[what][2] += .2
            now = self.page.evaluate("unsaid()")
            for number in now["found"]:
                odd.setdefault(number, [t, t])[1] = t
            example = example or now["example"]
            t += .2
        stays = lambda found: {what: when for what, when in found.items() if when[1] - when[0] > (.1 if what.endswith("not there") else .3)}
        spoken = lambda a, b: sum(max(0, min(b, l["end"]) - max(a, l["start"])) for l in lines)
        limit = lambda what: self.seconds / 2 if "kept free" in what else .5 if " touches " in what else 1.1
        said = lambda a, b: " ".join(w for l in lines for w, start, end in l["words"] if start < b and end > a)
        return stays(seen), {what: when[:2] for what, when in long.items() if when[2] > limit(what)}, [] if example else list(stays(odd)), [(a, b, said(a, b)) for a, b in calm if spoken(a, b) > CALM]


def draw_clip(scene, path, fps):
    frames = round(scene.seconds * fps)
    part = path + ".part.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "png", "-i", "-",
                           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "12",
                           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", part], stdin=subprocess.PIPE)
    for n in range(frames):
        ff.stdin.write(scene.png(n / fps))
    ff.stdin.close()
    if ff.wait():
        sys.exit(f"{scene.name}: ffmpeg could not write the clip")
    os.replace(part, path)
    return frames


def sheet(scene, path, count, lines):
    from PIL import Image, ImageDraw
    w, h, bar, columns = 640, 360, 34, 3 if count > 4 else 2
    board = Image.new("RGB", (columns * w, (count + columns - 1) // columns * (h + bar)), "white")
    pen = ImageDraw.Draw(board)
    for i in range(count):
        t = scene.seconds * (i + .5) / count
        x, y = i % columns * w, i // columns * (h + bar)
        board.paste(Image.open(io.BytesIO(scene.png(t))).convert("RGB").resize((w, h), Image.LANCZOS), (x, y + bar))
        line = next((l["id"] for l in lines if l["start"] <= t <= l["end"]), "no voice")
        pen.text((x + 10, y + 10), f"{t:.2f} s   {line}", fill="black")
    board.save(path)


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


def below(folder, name, timeline):
    """(FAIL or WARN, what is wrong) with the pictures under this scene, or None. They come from scenes/<name>.py, which another skill renders"""
    source, info = os.path.join(folder, "scenes", name + ".py"), os.path.join(folder, "under", name, "frames.json")
    if not os.path.exists(info):
        return ("FAIL", f"scenes/{name}.py has no pictures in under/{name}/ yet: render it with scene3d.py (skill building-3d-scenes)") if os.path.exists(source) else None
    frames = json.load(open(info, encoding="utf-8"))
    if os.path.exists(source) and frames.get("made_from") != made_from(folder, name, timeline):
        return "FAIL", f"the pictures in under/{name}/ are older than scenes/{name}.py, the voice, the colors or a picture in it: render them again with scene3d.py"
    if frames.get("preview"):
        return "WARN", f"the pictures in under/{name}/ are a preview: render them in full with scene3d.py before the film is joined"


def fingerprint(folder, name, timeline):
    """changes when anything that the clip shows has changed"""
    read = lambda p: open(p, "rb").read() if os.path.isfile(p) else b""
    scene = read(os.path.join(folder, "scenes", name + ".js"))
    film = json.load(open(os.path.join(folder, "film.json"), encoding="utf-8"))
    parts = [json.dumps([timeline["fps"], timeline["scenes"][name]["seconds"], [(l["start"], l["words"]) for l in timeline["scenes"][name]["lines"]],
                         film.get("colors"), film.get("fonts")], ensure_ascii=False).encode(), scene]
    parts += [read(os.path.join(RUNTIME, f)) for f in ("film.js", "film.css", "film.html")]
    parts += [read(os.path.join(folder, "under", name, f)) for f in ("key.txt", "frames.json")] + pictures(folder, scene.decode("utf-8", "ignore"))
    if os.path.exists(os.path.join(folder, "scenes", name + ".py")):      # so that a 3D scene that nobody rendered again is not passed over
        parts.append(made_from(folder, name, timeline).encode())
    return hashlib.sha256(b"\0".join(parts)).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--film", default=".")
    ap.add_argument("--at")
    ap.add_argument("--sheet", type=int)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    try:
        timeline = json.load(open(os.path.join(a.film, "timeline.json"), encoding="utf-8"))
    except FileNotFoundError:
        sys.exit("there is no timeline.json yet; run timing.py first")
    unknown = [s for s in a.scenes if s not in timeline["order"]]
    if unknown:
        sys.exit(f"no such scene: {' '.join(unknown)}; there are {' '.join(timeline['order'])}")
    names = a.scenes or timeline["order"]
    clip = lambda s, end: os.path.join(a.film, "clips", s + end)
    age = lambda *path: os.path.getmtime(os.path.join(a.film, *path)) if os.path.exists(os.path.join(a.film, *path)) else 0

    if not (a.at or a.sheet or a.check):
        os.makedirs(os.path.join(a.film, "clips"), exist_ok=True)
        if not a.scenes:
            old = lambda s: not os.path.exists(clip(s, ".mp4")) or not os.path.exists(clip(s, ".key")) or open(clip(s, ".key")).read() != fingerprint(a.film, s, timeline)
            names = [s for s in names if old(s)]
            print("to draw:", " ".join(names) or "nothing, every clip is up to date", flush=True)
        if len(names) > 1:      # one process a scene
            def one(s):
                r = subprocess.run([sys.executable, os.path.abspath(__file__), s, "--film", a.film], capture_output=True, text=True)
                print((r.stdout + r.stderr).strip(), flush=True)
                return r.returncode
            with ThreadPoolExecutor(AT_ONCE) as pool:
                sys.exit(1 if any(pool.map(one, names)) else 0)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("playwright is not installed for this python3: python3 -m pip install playwright pillow")
    os.makedirs(os.path.join(a.film, "look"), exist_ok=True)
    port, wrong, unseen = serve(a.film), 0, []
    with sync_playwright() as play:
        for name in names:
            under = below(a.film, name, timeline)
            if under:
                print(f"{under[0]}  {name}  {under[1]}", flush=True)
                if under[0] == "FAIL":
                    wrong += 1
                    if not (a.at or a.sheet or a.check) or "no pictures" in under[1]:
                        continue
            scene, lines = Scene(play, port, name), timeline["scenes"][name]["lines"]
            if a.at:
                for t in map(float, a.at.split(",")):
                    path = os.path.join(a.film, "look", f"{name}_{t:05.2f}.png")
                    open(path, "wb").write(scene.png(t))
                    print(path)
            elif a.sheet:
                path = os.path.join(a.film, "look", name + "_sheet.png")
                sheet(scene, path, a.sheet, lines)
                print(path)
            elif a.check:
                found, long, odd, calm = scene.problems(a.film, lines)
                for what, (first, last) in sorted(found.items(), key=lambda f: f[1]):
                    print(f"FAIL  {name}  {first:.1f} to {last:.1f} s  {what}")
                for what, (first, last) in sorted(long.items(), key=lambda f: f[1]):
                    print(f"WARN  {name}  {first:.1f} to {last:.1f} s  {what}")
                if odd:
                    print(f"WARN  {name}  no line of the script says {', '.join(odd)}. Said in words? Then write {odd[0]} in \"text\" of that line and leave the words in \"spoken\"; the picture keeps the figure. Made up? Then say so on the picture: F.source('... are an example')")
                for first, last, words in calm:
                    print(f"WARN  {name}  {first:.1f} to {last:.1f} s  nothing new comes while the voice says: {words.rstrip('.')}. Bring, move or mark what one of these words names")
                if not found:
                    print(f"PASS  {name}")
                    if age("look", name + "_sheet.png") < max(age("scenes", name + ".js"), age("scenes", name + ".py")):
                        unseen.append(name)
                wrong += len(found)
            else:
                begun, key = time.time(), fingerprint(a.film, name, timeline)
                frames = draw_clip(scene, clip(name, ".mp4"), timeline["fps"])
                open(clip(name, ".key"), "w").write(key)
                print(f"{clip(name, '.mp4')}: {frames} frames in {time.time() - begun:.0f} s")
            if scene.errors:
                print(f"FAIL  {name}  error in the scene file: {scene.errors[0]}")
                wrong += 1
            scene.browser.close()
    if unseen:
        print(f"NEXT  {' '.join(unseen)}  a check measures, it does not see, and nobody has looked at this version yet: draw it with --sheet 12, open look/{unseen[0]}_sheet.png and say for each moment what a viewer sees")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
