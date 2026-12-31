"""Where things are, and which tests this computer can run."""
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(os.path.dirname(HERE), "skills", "making-characters-talk")
SCRIPTS = os.path.join(SKILL, "scripts")
RUNTIME = os.path.join(SCRIPTS, "runtime")
sys.path.insert(0, SCRIPTS)

import film  # noqa: E402

PROGRAM, IS_PYTHON = film.find() if not os.environ.get("BLENDER") or shutil.which(os.environ["BLENDER"]) else (None, False)
needs_blender = pytest.mark.skipif(not PROGRAM, reason="Blender is not installed")
needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")


def run(*given, folder=None, code=0):
    """film.py as a person would call it; returns what it says"""
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "film.py"), *map(str, given), *(["--film", str(folder)] if folder else [])], capture_output=True, text=True)
    assert p.returncode == code, p.stdout + p.stderr
    return p.stdout + p.stderr


def inside(code):
    """runs lines of Python where numpy and Blender are, and returns what they print"""
    start = [PROGRAM, "-c", code] if IS_PYTHON else [PROGRAM, "--background", "--factory-startup", "--quiet", "--python-exit-code", "1", "--python-expr", code]
    p = subprocess.run(start, capture_output=True, text=True)
    assert p.returncode == 0, p.stdout[-1500:] + p.stderr[-1500:]
    return p.stdout


# the scene language as a scene file has it, small and without a folder
START = f"""
import sys; sys.path.insert(0, {RUNTIME!r}); sys.path.append({os.path.join(SKILL, "examples", "people")!r})
import math, acting, numpy as np, bpy
from acting import *
from shapes import *
from stage import lamp, sky, sun
acting.F.scale, acting.F.folder = .1, "."
F = acting.F
"""


def last(code):
    return inside(START + code).strip().splitlines()[-1]


def picture(path, w, h, colors=((240, 200, 160), (120, 130, 180))):
    """a PNG that runs from one color above to another below, written without any package"""
    import struct
    import zlib
    a, b = colors
    rows = b"".join(b"\0" + bytes(round(p + (q - p) * y / (h - 1)) for p, q in zip(a, b)) * w for y in range(h))
    part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b""))


@pytest.fixture
def two(tmp_path):
    """a film folder with an image, two voices and the figures of the example"""
    for name, voice in (("mina", "bright-ko"), ("joon", "calm-ko")):
        shutil.copy(os.path.join(SKILL, "examples", "voices", voice + ".json"), tmp_path / f"{name}.json")
    shutil.copy(os.path.join(SKILL, "examples", "people", "figures.py"), tmp_path / "figures.py")
    picture(tmp_path / "image.png", 90, 160)
    return tmp_path


@pytest.fixture
def folder(tmp_path):
    """a film folder with the example: the scene, and the text and times of the voice (without the sound)"""
    shutil.copy(os.path.join(SKILL, "examples", "invitation", "scene.py"), tmp_path / "scene.py")
    shutil.copy(os.path.join(SKILL, "examples", "voices", "bright-ko.json"), tmp_path / "voice.json")
    return tmp_path
