"""One folder; its two parts go into it when the voice names them; then three laptops read the same folder. The words over it are in s01.js."""
from stage import *

a, b = (lambda word: cue("s01-1", word)), (lambda word: cue("s01-2", word))

plate("place", (-2.6, -1.9), (2.6, 1.7))
folder("skill", (0, .1), scale=1.7)
paper("text", (-1.5, -1.2), scale=.8)
with thing("script", (1.5, -1.2), color="accent"):
    box("body", (0, 0), (.9, .6, .7), "accent", .08)
    for i, w in enumerate((.5, .34, .42)):
        box(f"line {i}", ((w - .5) / 2, -.3, .48 - i * .16), (w, .04, .06), "white", .01)
for i, y in enumerate((4.6, 0, -4.2)):
    laptop(f"tool {i}", (7.6, y), scale=2.2, facing=-12)
    arrow(f"way {i}", [(1.9, .6 - i * .6), (4, .6 - i * .6), (4, y), (5.9, y)])

# the voice names the folder, then its two parts, and each goes into it
enter("skill", a("폴더") - .2, "fall")
allow("skill", "text", "script")
for name, comes, goes in (("text", "업무", "적은"), ("script", "계산을", "스크립트가")):
    enter(name, a(comes) - .1)
    move(name, a(goes), on="skill", seconds=.8, arc=1.2)
    leave(name, a(goes) + .7, "sink", .4)
hop("skill", a("있습니다") + .2)

# three tools, and a way from the one folder to each of them
for i in range(3):
    enter(f"tool {i}", b("세") + i * .25 - .1)
    draw(f"way {i}", b("같은") + i * .2 - .1, .8)
    hop(f"tool {i}", b("읽습니다") + i * .12)

camera(0, view("place", side=-20, height=26, free="right"))
camera(b("이") - .2, view(["place", "tool 0", "tool 1", "tool 2"], side=-14, height=38, room=1.1), 1.8)
