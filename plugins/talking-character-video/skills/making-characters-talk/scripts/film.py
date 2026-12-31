#!/usr/bin/env python3
"""Make a short film from one image and the voices that you give it: what the image shows is built in 3D, and its characters speak.

usage: python3 film.py image PICTURE                            the image of the film: image.png, and out/image-grid.jpg with the numbers of its places
       python3 film.py image --part .2 .6 .3 .7                 out/image-part.jpg: this part enlarged (left, right, bottom, top)
       python3 film.py image --at .51,.44 .70,.35               the colors of the image at these places (from the left, from below)
       python3 film.py voice RECORDING --text "what is said"    voice.json and voice.wav from any sound or video file, also from a phone.
                                                                One recording for each person: --name mina makes mina.json and mina.wav
       python3 film.py voice EXAMPLE.m4a                        the same from examples/voices/: text and times lie beside it
       python3 film.py check                                    what is wrong with scene.py, without drawing: FAIL (exit 1) and WARN
       python3 film.py beside [SECOND]                          out/beside.jpg: image and film next to each other, and where their colors differ most.
                                                                --part as above: the same part of both; --grid: lines over both; --letters: with the letters of the film
       python3 film.py look 1.2 4.5                             pictures at these seconds, half size: out/look_01.20.jpg, out/look_04.50.jpg
       python3 film.py sheet                                    out/sheet.jpg: twelve moments on one picture (--n 24 for more)
       python3 film.py draft                                    out/draft.mp4 with sound, every third picture in half size; tells how long the final film takes
       python3 film.py final                                    film.mp4 and cover.jpg. Cut off, it goes on where it stopped; after a change it draws only what changed
       python3 film.py choices                                  out/choices.jpg: all ready-made characters and places with numbers, to let somebody choose
       python3 film.py --blender                                which Blender is used, and how to get one

--film FOLDER (else here) holds scene.py, image.png and the voices. --name NAME: another name for voice.json or film.mp4.
--fast, with every command that draws: about three times faster, with flatter light and coarser fur. It needs a graphics chip.
Needs ffmpeg and Blender 5 (blender.org), or a Python with the package bpy. Long commands run best in the background.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, "runtime", "run.py")
HELP = """Blender was not found. One of these is enough:
  - install Blender 5 from https://www.blender.org/download/ (free); it is found in the usual places, or name it: BLENDER=/path/to/blender
  - without a screen: a Python 3.13 with the package bpy (about 700 MB), and BLENDER=/path/to/that/python
      uv venv --python 3.13 blender-python
      uv pip install --python blender-python bpy==5.3.1 --extra-index-url https://download.blender.org/pypi/"""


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


def inside(*given):
    """runs the part that needs Blender; ends here when it ends with a mistake"""
    program, python = find()
    if not program:
        sys.exit(HELP)
    given = [g if isinstance(g, str) else json.dumps(g) for g in given]
    start = [program, RUN] if python else [program, "--background", "--factory-startup", "--quiet", "--python-exit-code", "1", "--python", RUN, "--"]
    p = subprocess.run(start + given, stderr=subprocess.PIPE, text=True)
    if p.returncode:
        if p.returncode < 0 or p.returncode > 1:
            slower = " and leave out --fast" if any('"fast": true' in g for g in given) else ""
            print(f"FAIL  Blender was stopped by the system. This happens where a program may not use the graphics chip, for example in a sandbox: run this\n"
                  f"      command outside of it, or add --processor (much slower){slower}. Last words: {p.stderr.strip()[-300:]}")
        sys.exit(1)


def facts(scene):
    program, python = find()
    if not program:
        sys.exit(HELP)
    start = [program, RUN] if python else [program, "--background", "--factory-startup", "--quiet", "--python-exit-code", "1", "--python", RUN, "--"]
    p = subprocess.run(start + ["facts", scene, json.dumps(dict(scale=.1))], capture_output=True, text=True)
    lines = [l for l in p.stdout.splitlines() if l.startswith("{")]
    if p.returncode or not lines:
        sys.exit(p.stdout.strip() or p.stderr.strip()[-600:])
    return json.loads(lines[-1])


def ffmpeg(*given, **kw):
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg was not found: macOS `brew install ffmpeg`, Linux `sudo apt install ffmpeg`, Windows `winget install ffmpeg`")
    p = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, given)], capture_output=True, text=True, **kw)
    if p.returncode:
        sys.exit(f"FAIL  ffmpeg: {p.stderr.strip()[-600:]}")


def join(pictures, rate, sound, out, small=False):
    ffmpeg("-framerate", rate, "-i", os.path.join(pictures, "%05d.png"), "-i", sound, "-map", "0:v", "-map", "1:a",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium" if small else "slow", "-crf", 21 if small else 15,
           "-r", 30, "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "192k",
           "-metadata", "comment=Picture made with AI", "-movflags", "+faststart", "-shortest", out)


def same(a, b):
    """whether both names mean one file, also where MINA.wav and mina.wav are the same"""
    return os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b)


def times_of(sound):
    """text and times that lie beside a recording, as with the example voices; None when there are none, or when they belong to another recording"""
    try:
        data = json.load(open(os.path.splitext(sound)[0] + ".json", encoding="utf-8"))
        return data if data["sound"] == os.path.basename(sound) and data["units"] else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def main(given=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="?", choices=("image", "voice", "check", "beside", "look", "sheet", "draft", "final", "choices"))
    ap.add_argument("more", nargs="*")
    ap.add_argument("--film", default=".")
    ap.add_argument("--text")
    ap.add_argument("--name")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--part", type=float, nargs=4, metavar=("LEFT", "RIGHT", "BOTTOM", "TOP"), help="image, beside: only this part, enlarged; numbers from 0 to 1")
    ap.add_argument("--at", nargs="+", metavar="X,Y", help="image: the colors at these places")
    ap.add_argument("--grid", action="store_true", help="beside: with lines")
    ap.add_argument("--letters", action="store_true", help="beside: with the letters of the film")
    ap.add_argument("--full", action="store_true", help="look: pictures in full size")
    ap.add_argument("--fast", action="store_true", help="draw about three times faster, with flatter light and coarser fur")
    ap.add_argument("--processor", action="store_true", help="draw without the graphics chip, slowly")
    ap.add_argument("--blender", action="store_true")
    a = ap.parse_args(given)
    if a.blender or not a.what:
        program, python = find()
        print(f"{program} ({'a Python with bpy' if python else 'Blender'})" if program else HELP)
        return 0 if program else 1
    folder = os.path.abspath(a.film)
    out, scene = os.path.join(folder, "out"), os.path.join(folder, "scene.py")
    if a.what not in ("image", "voice", "choices") and not os.path.isdir(folder):
        sys.exit(f"{folder}: there is no such folder")
    os.makedirs(out, exist_ok=True)

    if a.part and not (0 <= a.part[0] < a.part[1] <= 1 and 0 <= a.part[2] < a.part[3] <= 1):
        sys.exit("--part LEFT RIGHT BOTTOM TOP: numbers from 0 to 1, left before right, bottom before top")
    if a.what == "image":
        picture = os.path.join(folder, "image.png")
        if a.more:
            if len(a.more) != 1 or not os.path.exists(a.more[0]):
                sys.exit(f"{' '.join(a.more)}: there is no such file")
            if not same(a.more[0], picture):
                new = os.path.join(out, ".image.png")
                ffmpeg("-i", a.more[0], "-frames:v", 1, "-update", 1, "-pix_fmt", "rgb24", new)
                have = os.path.exists(picture) and open(picture, "rb").read()
                if have and have not in (open(new, "rb").read(), open(a.more[0], "rb").read()):
                    os.remove(new)
                    sys.exit(f"FAIL  {picture} is there already and is another picture. Move it away or take another folder, so that it is not lost")
                os.replace(new, picture)
        if not os.path.exists(picture):
            sys.exit("usage: film.py image PICTURE")
        try:
            at = [[float(x) for x in p.split(",")] for p in a.at or ()]
            assert all(len(p) == 2 for p in at)
        except (ValueError, AssertionError):
            sys.exit("usage: film.py image --at .51,.44 .70,.35   (from the left, from below; 0 to 1)")
        inside("image", picture, dict(out=out, part=a.part, at=at))
        return 0
    if a.what == "voice":
        if len(a.more) == 1 and not os.path.exists(a.more[0]):
            sys.exit(f"{a.more[0]}: there is no such file")
        data = times_of(a.more[0]) if a.more and not a.text else None
        if len(a.more) != 1 or not (a.text or data):
            sys.exit('usage: film.py voice RECORDING --text "word for word what is said"')
        to = os.path.join(folder, re.sub(r"\.json$", "", a.name or "voice"))
        if same(a.more[0], to + ".wav") or os.path.exists(to + ".wav") and not os.path.exists(to + ".json"):       # a sound that this script did not make
            sys.exit(f"FAIL  {to}.wav would be overwritten, and it may be the only recording. Give the voice another name: --name {'speaker' if a.name is None else os.path.basename(to) + '-voice'}")
        if times_of(a.more[0]) and same(os.path.splitext(a.more[0])[0] + ".json", to + ".json"):
            sys.exit(f"FAIL  {to}.json is the example itself: give the voice another name with --name, or the folder of the film with --film")
        if not a.text:                              # an example voice: its times are known
            data["sound"] = os.path.basename(to) + ".wav"
            ffmpeg("-i", a.more[0], "-ac", 1, "-ar", 48000, "-c:a", "pcm_s24le", to + ".wav")
            json.dump(data, open(to + ".json", "w", encoding="utf-8"), ensure_ascii=False)
            inside("words", to + ".json")
            return 0
        text = open(a.text, encoding="utf-8").read() if len(a.text) < 200 and os.path.isfile(a.text) else a.text
        with tempfile.TemporaryDirectory() as d:
            raw = os.path.join(d, "raw.wav")
            ffmpeg("-i", a.more[0], "-vn", "-ac", 1, "-ar", 48000, "-af", "highpass=f=60", "-c:a", "pcm_s24le", raw)
            inside("voice", raw, to + ".json", text)
        return 0
    if a.what == "choices":
        inside("choices", "-", dict(out=out, w=360, h=560, processor=a.processor, fast=a.fast))
        return 0
    if not os.path.exists(scene):
        sys.exit(f"{scene} is not there. Scenes to begin with: {os.path.join(os.path.dirname(HERE), 'examples', 'people')} (figures of your own), {os.path.join(os.path.dirname(HERE), 'examples', 'invitation')} (a ready-made one)")
    base = dict(processor=a.processor, fast=a.fast)
    if a.what == "check":
        inside("check", scene, dict(scale=.1, **base))
    elif a.what == "look":
        try:
            at = [float(x) for m in a.more for x in m.split(",") if x]
        except ValueError:
            at = []
        if not at:
            sys.exit("usage: film.py look 1.2 4.5   (seconds of the film)")
        inside("look", scene, dict(at=at, out=out, scale=1. if a.full else .5, samples=32, **base))
    elif a.what == "beside":
        try:
            at = float(a.more[0]) if a.more else 0.
        except ValueError:
            sys.exit("usage: film.py beside 1.2   (a second of the film)")
        inside("beside", scene, dict(at=at, out=out, scale=1., samples=48, part=a.part, grid=a.grid, letters=a.letters, **base))
    elif a.what == "sheet":
        f = facts(scene)
        wide = f["w"] > f["h"]
        inside("sheet", scene, dict(n=a.n, columns=4 if wide else 6, out=out, scale=.25, samples=24, **base))
    else:
        f = facts(scene)
        sound, music = os.path.join(out, "sound.wav"), None
        if f["music"] and f["music"] != "box":
            given = os.path.join(folder, f["music"])
            if not os.path.exists(given):
                sys.exit(f"FAIL  music: {given} is not there")
            music = os.path.join(out, ".music.wav")
            ffmpeg("-i", given, "-vn", "-ac", 2, "-ar", 48000, "-c:a", "pcm_s16le", music)
        inside("sound", scene, dict(scale=.1, out=sound, music=music))
        draft = a.what == "draft"
        pictures = os.path.join(out, ("draft" if draft else "final") + ("-fast" if a.fast else ""))
        inside("draw", scene, dict(scale=.5 if draft else 1., samples=16 if draft else 32, every=3 if draft else 1, out=pictures, trial=draft, **base))
        film = os.path.join(out, "draft.mp4") if draft else os.path.join(folder, re.sub(r"\.mp4$", "", a.name or "film") + ".mp4")
        join(pictures, 10 if draft else 30, sound, film, small=draft)
        print(film)
        if not draft:
            n = len(glob.glob(os.path.join(pictures, "[0-9]*.png")))
            k = min(n - 1, round((f["cover"] if f["cover"] is not None else f["seconds"] - .35) * 30))
            cover = os.path.splitext(film)[0] + "-cover.jpg" if a.name else os.path.join(folder, "cover.jpg")
            ffmpeg("-i", os.path.join(pictures, f"{k:05d}.png"), "-q:v", 2, cover)
            print(cover)
            raw = os.path.join(out, ".small.raw")
            w, h = (108, 192) if f["h"] > f["w"] else (192, 108) if f["w"] > f["h"] else (144, 144)
            ffmpeg("-i", film, "-vf", f"scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", raw)
            try:
                inside("measure", raw, dict(w=w, h=h, seconds=f["seconds"]))
            finally:
                os.remove(raw)
    return 0


if __name__ == "__main__":
    sys.exit(main())
