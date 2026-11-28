#!/usr/bin/env python3
"""What a caption is drawn with and what it would lie on (1.7.0). Needs Pillow; edit_demo.py imports this module only
for a clip that needs it (the large look) or can use it (the cover warnings), check_demo.py always.

Nothing here moves a caption. A rule that chose between the two positions from these measures was tried against sixty
captions of a finished video placed by eye and was wrong too often to ship (it reads how much text a band holds, and
the band that matters may hold little): the script's own "pos": "top" moves a caption.

  text_width, wrap      the width of a caption's text in the clip's own bold font, and its lines for the large look
  caption_rect          the caption's box (with its border) on the frame, at either position
  cover, change         what lies under that box on a frame of the raw take: text (sharp steps of luminance along the
                        rows) and what changed there since just before the caption
  measure, flags        both positions of every caption of a clip, with what the script and the camlog point at there
                        (a highlight box, a pressed element, the pointer)
"""
from __future__ import annotations

import io
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageFont

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import edit_demo  # noqa: E402  the look's constants and the clip step's own layout: one rule in one place

from edit_demo import FPS, H, W  # noqa: E402

# The two baselines come from the sixty captions of a finished video, each looked at on its take's frames (2026-11-28):
# at 1.0 the lower band is flagged for every caption seen to lie on a line of text or more (33 of 60) and for four
# seen clear on the middle frame, three of which changed while the caption showed.
COVER_LINE = 1.0     # per cent of a caption's box with text under it from which the caption "covers"
CHANGE_LINE = 5.0    # per cent of the box that changed from which the caption sits on what is "changing"
STEP = 40            # luminance levels (0-255) between two pixels that count as a step: letters and lines, not shading
BEFORE = 0.5         # raw seconds before a caption's first moment that the change is measured from
STEP_BACK = (0.0, 0.04, 0.08, 0.12, 0.2)   # s to step back when a moment has no frame: a take's last frame starts before its end
POSITIONS = ("bottom", "top")

_FONTS: dict[int, ImageFont.FreeTypeFont] = {}


def _font(size: int):
    if size not in _FONTS:
        try:
            _FONTS[size] = ImageFont.truetype(edit_demo.FONT_BOLD, size)
        except OSError as error:
            raise SystemExit(f"cannot measure caption text: the bold font {edit_demo.FONT_BOLD!r} cannot be read ({error}); "
                             f"set DEMO_FONT_BOLD to a font file")
    return _FONTS[size]


def text_width(text: str, size: int) -> float:
    """Width in px of one line of text in the caption's font at `size`."""
    return float(_font(size).getlength(text))


def wrap(text: str, size: int | None = None, max_width: float | None = None) -> list[str]:
    """The lines of a large caption: one when the text is at most `max_width` px wide, else two, split at the space
    that makes the longer line shortest. A caption that still has a line over `max_width` stops the clip, with about
    how many characters two lines hold at this text's own letter widths."""
    size = edit_demo.LARGE_SIZE if size is None else size
    max_width = edit_demo.CAPTION_MAX_WIDTH if max_width is None else max_width
    whole = text_width(text, size)
    if whole <= max_width:
        return [text]
    words, best = text.split(" "), None
    for i in range(1, len(words)):
        pair = [" ".join(words[:i]), " ".join(words[i:])]
        longer = max(text_width(line, size) for line in pair)
        if best is None or longer < best[0]:
            best = (longer, pair)
    if best and best[0] <= max_width:
        return best[1]
    fits = int(2 * max_width / (whole / len(text)))
    raise SystemExit(f"caption {text!r} does not fit two lines of the large look ({len(text)} characters; a line holds "
                     f"{max_width:g} px of text): shorten it to about {fits} characters")


def frame_at(video: Path, t: float, vf: str | None = None) -> Image.Image:
    """One frame of a video at `t` s, through ffmpeg, optionally filtered."""
    done = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", str(video), "-frames:v", "1",
                           *(["-vf", vf] if vf else []), "-f", "image2pipe", "-c:v", "ppm", "-"], capture_output=True)
    if done.returncode != 0 or not done.stdout:
        said = done.stderr.decode(errors="replace").strip().splitlines()
        raise SystemExit(f"cannot read a frame of {video} at {t:.2f} s: {said[-1] if said else 'no picture'}")
    return Image.open(io.BytesIO(done.stdout)).convert("RGB")


def take_frame(raw: Path, t: float) -> Image.Image:
    """The raw take's frame at `t` s, scaled to the clip's frame as the clip step scales it (lanczos, then 4:2:0)."""
    return frame_at(raw, t, f"scale={W}:{H}:flags=lanczos,format=yuv420p")


def caption_rect(lines: list[str], pos: str, look: str = "normal") -> tuple[int, int, int, int]:
    """(x, y, w, h) of a caption's box with its border, on the frame, clipped to it."""
    size, border, _ = edit_demo.caption_metrics(look)
    y0, y1 = edit_demo.caption_band(pos, len(lines), look)
    x0 = max(0, edit_demo.BEAT_X - border)
    x1 = min(W, math.ceil(edit_demo.BEAT_X + max(text_width(line, size) for line in lines) + border))
    return x0, max(0, y0), x1 - x0, min(H, y1) - max(0, y0)


def _over(image: Image.Image, levels: int) -> int:
    """How many pixels of a luminance image are above `levels`."""
    return sum(image.histogram()[levels + 1:])


def cover(image: Image.Image, rect) -> float:
    """Per cent of the horizontally neighbouring pixel pairs in `rect` whose luminance differs by more than STEP:
    letters and fine lines give many, a flat panel or a soft gradient none."""
    x, y, w, h = rect
    if w < 2 or h < 1:
        return 0.0
    grey = image.convert("L").crop((x, y, x + w, y + h))
    steps = ImageChops.difference(grey.crop((0, 0, w - 1, h)), grey.crop((1, 0, w, h)))
    return 100.0 * _over(steps, STEP) / ((w - 1) * h)


def change(before: Image.Image, after: Image.Image, rect) -> float:
    """Per cent of the pixels in `rect` whose luminance differs by more than STEP between two frames."""
    x, y, w, h = rect
    if w < 1 or h < 1:
        return 0.0
    box = (x, y, x + w, y + h)
    return 100.0 * _over(ImageChops.difference(before.convert("L").crop(box), after.convert("L").crop(box)), STEP) / (w * h)


def _presses(log: list[dict]) -> list[dict]:
    """The camlog's presses and hovers that took the pointer somewhere (an "outside" one did not)."""
    return [e for e in log if e.get("kind") in ("tap", "hover") and not e.get("outside") and e.get("point")]


def pointer_place(log: list[dict], t: float) -> tuple[float, float] | None:
    """Where the drawn pointer is at `t` s of the take: the point of the last press or hover at or before `t`."""
    seen = [e for e in _presses(log) if float(e["t"]) <= t]
    return tuple(seen[-1]["point"]) if seen else None


def _crosses(a, b) -> bool:
    return a[0] < b[0] + b[2] and a[0] + a[2] > b[0] and a[1] < b[1] + b[3] and a[1] + a[3] > b[1]


def _moments(lo: float, hi: float, moves: list[tuple[float, float]], speed: float) -> tuple[list[float], float | None]:
    """The three raw seconds a caption shown from `lo` to `hi` is measured at, and the second its change is measured
    from (None: nothing to compare with). A caption that starts while the camera moves is measured from the move's
    end, when that lies inside it: until then the whole frame changes, which says nothing about what is under it."""
    first, came_to_rest = lo, False
    over = next(((a, b) for a, b in moves if a <= lo < b), None)
    if over and over[1] < hi:
        first, came_to_rest = over[1], True
    last = max(first, hi - speed / FPS)          # one frame of the clip before the caption goes
    if came_to_rest:
        ref = first                               # nothing earlier shows this view
    else:
        ref = max(0.0, lo - BEFORE)
        earlier = next(((a, b) for a, b in moves if a <= ref < b), None)
        if earlier:
            ref = min(earlier[1], lo)
    return [first, (first + last) / 2, last], ref


def _same_view(ref: float, t: float, moves: list[tuple[float, float]]) -> float:
    """The second to compare the frame at `t` with: `ref`, or the end of the last camera move between them."""
    ends = [b for a, b in moves if ref < b <= t and a >= ref]
    return max(ends) if ends else ref


def measure(raw: Path, layout: list[dict], log: list[dict], *, start: float, speed: float, look: str = "normal",
            beats: list[dict] | None = None, take_end: float | None = None, frame=None) -> list[dict]:
    """What lies under every caption of a clip, at both positions. `layout` is edit_demo.beat_layout's; one row per
    item that has a caption: {"beat" (its number in the script), "text", "pos" (as the script asks: "bottom", "top" or
    "auto"), "clip" and "raw" (the seconds it shows), "bands": {"bottom": B, "top": B}} with B = {"rect", "cover",
    "change" (None when the camera moves the whole time), "evidence"}. Evidence is what the script or the camlog
    points at there: "box" (a highlight box of the beat crosses the band), "pressed" (an element pressed while the
    caption shows lies under the box) and "pointer" (the drawn pointer is under it). `frame` (t -> image) reads the
    raw take by default."""
    frame = frame or (lambda t: take_frame(raw, t))
    cache: dict[float, Image.Image] = {}

    def at(t: float) -> Image.Image:
        key = round(t, 3)
        if key not in cache:
            for n, back in enumerate(STEP_BACK):
                try:
                    cache[key] = frame(max(0.0, key - back))
                    break
                except SystemExit:
                    if n == len(STEP_BACK) - 1:
                        raise
        return cache[key]

    moves = [(a, b) for _, a, b in edit_demo.camera_moves(log)]
    moving = lambda t: any(a <= t < b for a, b in moves)   # noqa: E731
    rows = []
    for k, item in enumerate(layout, 1):
        if not item["caption"]:
            continue
        number = next((n for n, b in enumerate(beats, 1) if b is item["beat"]), k) if beats else k
        try:
            rows.append(_measure_one(item, number, at, moves, moving, log, start=start, speed=speed, look=look, take_end=take_end))
        except SystemExit as error:   # one caption that cannot be read does not cost the others
            print(f"captions: caption {number} not measured: {error}", file=sys.stderr)
    return rows


def _measure_one(item: dict, number: int, at, moves, moving, log: list[dict], *, start: float, speed: float, look: str,
                 take_end: float | None) -> dict:
    """One row of measure()."""
    t0, t1 = item["caption"]
    lo, hi = start + t0 * speed, start + t1 * speed
    if take_end:
        hi = min(hi, take_end)
    samples, ref = _moments(lo, hi, moves, speed)
    still = [t for t in samples if not moving(t)]
    presses = [e for e in _presses(log) if lo <= float(e["t"]) <= hi]
    places = [p for p in [pointer_place(log, lo)] + [tuple(e["point"]) for e in presses] if p]
    bands = {}
    for pos in POSITIONS:
        rect = caption_rect(item["lines"], pos, look)
        y0, y1 = rect[1], rect[1] + rect[3]
        evidence = [name for name, on in (
            ("box", any(r[1] < y1 and r[1] + r[3] > y0 for r in item["boxes"])),
            ("pressed", any(e.get("kind") == "tap" and e.get("rect") and _crosses(e["rect"], rect) for e in presses)),
            ("pointer", any(rect[0] <= x <= rect[0] + rect[2] and y0 <= y <= y1 for x, y in places))) if on]
        # a frame is compared with one of its own view only: across a camera move the whole frame differs
        pairs = [(_same_view(ref, t, moves), t) for t in still]
        changed = None if moving(ref) else max((change(at(a), at(t), rect) for a, t in pairs), default=None)
        bands[pos] = {"rect": list(rect), "cover": round(max(cover(at(t), rect) for t in samples), 2),
                      "change": None if changed is None else round(changed, 2), "evidence": evidence}
    return {"beat": number, "text": item["beat"].get("text", ""), "pos": item["pos"],
            "clip": [round(t0, 3), round(t1, 3)], "raw": [round(lo, 3), round(hi, 3)], "bands": bands}


def other(pos: str) -> str:
    return "top" if pos == "bottom" else "bottom"


def _busy(band: dict) -> tuple[bool, bool]:
    """(covers, changing) of one band."""
    return band["cover"] >= COVER_LINE, band["change"] is not None and band["change"] >= CHANGE_LINE


def flags(row: dict, pos: str) -> list[str]:
    """The flags of a caption drawn at `pos`: covers (text under it), changing (it sits on what changes while it
    shows), pointer, pressed, and both (it is flagged covers or changing, and the other position would be too)."""
    here, there = row["bands"][pos], row["bands"][other(pos)]
    covers, changing = _busy(here)
    return [name for name, on in (("covers", covers), ("changing", changing), ("pointer", "pointer" in here["evidence"]),
                                  ("pressed", "pressed" in here["evidence"]), ("both", (covers or changing) and any(_busy(there)))) if on]
