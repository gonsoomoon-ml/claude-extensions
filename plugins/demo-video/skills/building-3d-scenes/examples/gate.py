"""A single picture: a visitor stops at our gate, and somebody of ours decides. Render it with --still; gate.json then says where things are, for labels."""
from stage import *

plate("yard", (1.4, -3.4), (11.6, 5.2), h=.1)
road("road", [(-60, 0), (5, 0)], width=3)
building("company", (7.2, 2.6))
gate("gate", (0, 0), facing="right", width=3)
car("visitor", (-4.6, 0), facing="right")
person("guard", (1.9, -2.5), "accent")
paper("permit", (3.1, -2.7), "yellow")
tree("tree", (3.3, 4))

camera(0, view(["visitor", "gate", "company", "permit"], side=-22, height=30))
