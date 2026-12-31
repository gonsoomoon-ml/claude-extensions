"""Two people speak, each with a recording of their own: figures.py beside this file holds who they are.

Copy the folder, then make the two voices in it: film.py voice bright-ko.m4a --name mina, film.py voice calm-ko.m4a --name joon (from examples/voices).
"""
from acting import *
from figures import Dog, Person
from shapes import *
from stage import lamp, sky, sun

w = film(place="empty", size="upright", music="box")
first = voice("mina.json", at=1.2)
then = voice("joon.json", at=first.stop + .5)

# who is there
mina = figure(Person("mina", 1.60, hair_color="#2f211c", top="#c9604f", legs="#5b4a52", hair=dict(ears="covered", nape=-1.05, fringe="straight", volume=.07), head=dict(jaw=.94), face=dict(slant=6, mouth_size=.48)), at=(-.36, 0), facing=10)
joon = figure(Person("joon", 1.74, tone="#efc19c", hair_color="#4a3226", top="#3f6f8f", hair=dict(fringe="right", volume=.11, sides=.14, hairline=.64), head=dict(jaw=1.08), face=dict(eye_size=(.045, .026), brow_size=(1.15, 1.1))), at=(.36, .10), facing=-10)
dog = figure(Dog(), at=(-.02, -.62), facing=24, smile=.6)

letters("우리 팀 송년회", at=0, until=then.start - .3, where=(.08, .92, .80, .93), accent=("송년회", "#d8453a"))      # complete on the first picture
letters("이번 주 금요일 저녁", until=then.start - .3, where=(.14, .86, .71, .79))                                    # every letter when it is said
letters("새해 복 많이 받으세요", where=(.08, .92, .71, .93), accent=("복", "#d8453a"))

# the room: a floor of boards, a wall of glass, a plant; outside the town in the evening, and snow
sheet("floor", lambda u, v: (12 * u - 6, 14 * v - 11, 0), paved("boards", ["#b98a5c", "#c4966a", "#ad7d50"], gap=.05, between="#7f5b3a", rows=(1.6, .15), bump=.2, rough=.45), n=(2, 2))
frame = plain("frame", "#f3efe8")
for i in range(-3, 4):
    rounded_box(f"bar{i}", (1.35 * i + .1, 3., 2.2), (.07, .10, 4.4), .01, frame)
for z in (.05, 2.75):
    rounded_box(f"rail{z}", (0, 3., z), (12, .12, .10), .01, frame)
sheet("glass", lambda u, v: (12 * u - 6, 3.02, 4.4 * v), pane("glass", mirror=0), n=(2, 2))
lathe("pot", [(0, .13), (.02, .16), (.30, .19), (.31, .17)], "#e8e2d6", at=(1.25, 1.6, 0))
for i in range(9):
    a = TAU * i / 9
    band(f"leaf{i}", [(1.25, 1.6, .28), (1.25 + .10 * math.cos(a), 1.6 + .10 * math.sin(a), .70), (1.25 + .34 * math.cos(a), 1.6 + .34 * math.sin(a), .95 + .12 * (i % 3))], [.02, .13, .10, .01], .004, cloth(f"leaf{i % 2}", ("#4f8a5c", "#3f7550")[i % 2]))
w.backdrop([(0, "#f7c99a"), (.25, "#eeb0a0"), (.6, "#8d8fc4"), (1, "#4d5f9e")], low=-10, high=52)
g = np.random.default_rng(4)
wall, lit = plain("house", "#5d6790"), plain("window", "#ffd98f", glow=1.6)
for i in range(16):
    x, y, wide, high = -21 + 2.8 * i, g.uniform(26, 44), g.uniform(2.2, 3.2), g.uniform(4, 11)
    rounded_box(f"house{i}", (x, y, high / 2 - 6), (wide, 2, high), .03, wall)
    for _ in range(9):
        rounded_box(f"window{i}{_}", (x + g.integers(-2, 3) * wide * .17, y - 1.02, high - 6.7 - .75 * g.integers(0, 6)), (.28, .05, .36), .01, lit)
w.haze("#f0b9a2", 8, 60, .65)
flake = plain("flake", "#ffffff", glow=.4)
falls([ball(f"flake{i}", (0, 0, 0), r, flake, seg=8, rings=6) for i, r in enumerate(g.uniform(.012, .028, 160))], across=(-5, 5), deep=(3.4, 9), top=5.5)

# the light: the evening from behind, a warm lamp in front on the left, a small one that draws a bright edge
sky("#d9d3ea", .75)
sun((-.5, -1., -.55), 1.6, "#ffb98a", 4)
lamp((-2.2, -4.2, 3.0), (0, 0, 1.0), 1.6, 210, "#fff0dc")
lamp((2.4, 1.8, 2.8), (.2, 0, 1.3), .8, 90, "#ffd2a6")

# who does what
mina.says(first)
mina.waves(first.start)
joon.looks(first.start + .4, first.stop - first.start - .8, to=mina)
joon.says(then)
joon.bows(then.start - .1)
mina.looks(then.start, 2.2, to=joon)
dog.hops(then.stop - .5, times=2, high=.08)
mina.claps(then.stop + .2)
joon.smiles(then.stop + .2, 1.8)

camera("whole")
camera("half", at=first.word("꼭") - .4)
camera("whole", at=then.end("받으세요"))
