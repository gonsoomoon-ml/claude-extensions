"""An invitation to a party: a bear says when and what, holds out the card, and is happy about everybody who comes."""
from acting import *

film(place="party", music="box")
v = voice("voice.json", at=1.1)

bear = animal("bear", clothes="red", wears=("bow_tie", "navy"))
bear.waves(at=.2)
bear.says(v)
bear.holds("card", start=v.word("우리 팀"))
bear.gives(at=v.word("초대합니다") - .3)
bear.hops(at=v.word("꼭"), times=2)

letters("이번 주 금요일 저녁")
letters("우리 팀 송년회")
letters("꼭 와 주세요!")
confetti(at=v.word("꼭"))

camera("whole")
camera("half", at=v.word("우리 팀") - .3)
camera("whole", at=v.end("초대합니다"))
