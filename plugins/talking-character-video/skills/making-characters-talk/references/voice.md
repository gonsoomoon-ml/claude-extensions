# Voice

## One recording for each person

Every character that speaks gets the voice of one person, in a file of its own:

```
python3 scripts/film.py voice mina.m4a --name mina --text "Thank you for this year."
python3 scripts/film.py voice joon.m4a --name joon --text "See you on Friday!"
```

This makes `mina.wav`, `mina.json` and `joon.wav`, `joon.json`. In the scene: `voice("mina.json", at=1)`. Any sound or video file will do. One file with several people: ask for the single recordings, or cut it into one file for each before this step, else the wrong mouth moves.

Agree on a cast before anybody records: who speaks as which character, in which order, which words. Each speaks alone, not over the others. All at the same distance from the phone and in the same kind of room, then the voices fit together. A child is guided sentence by sentence; keep the take in which it laughs.

## Recording with a phone (give this to each person)

1. A small room with curtains, a bed or clothes in it. Windows shut, fan and refrigerator far away.
2. The phone 15 cm from the mouth, a little to the side, so that no breath hits it. The voice recorder of the phone is enough; no effects.
3. Wait one second, speak, wait one second. Speak a little slower than usual and smile: it is audible.
4. After each sentence a short breath. The character uses it for a gesture, and the letters for their entrance.
5. Three times in a row, in one file or three. Choose the one that sounds like talking to a friend.

Say in the text what is really said, also an "um". Numbers as they are spoken: "two thousand twenty-seven", "여섯 시", "이천이십칠년". The letters in the picture may still show 2027.

`film.py voice` cuts silence off, evens the loudness so that the finished film has about -14 LUFS, as video sites expect, and warns about noise, overdrive and a text that does not fit. Each recording gets the same loudness, so nobody is louder than the others. It changes nothing else, and the recording itself stays as it is: where that one is already called `mina.wav`, the voice needs another name, `--name mina-voice`.

## Example voices

In `examples/voices/`, each with its text and times. They were made up by an AI model from a description, belong to no real person and may be used and passed on; say that the voice is made with AI. For trying out a scene before the real recordings are there they are right, too.

| File | Voice | Says |
|---|---|---|
| `bright-ko` | bright young woman, Korean | 이번 주 금요일 저녁, 우리 팀 송년회에 초대합니다. 꼭 와 주세요! |
| `calm-ko` | calm man, Korean | 새해 복 많이 받으세요. 올해도 건강하고 행복하세요! |
| `robot-ko` | small robot, Korean | 팀원 여러분, 올 한 해 정말 고마웠습니다. 새해에도 잘 부탁드립니다! |
| `bright-en` | bright young woman, English | Thank you for a wonderful year. I hope to see you all again soon! |

To use one: `python3 scripts/film.py voice examples/voices/robot-ko.m4a --film FOLDER`; it needs no `--text`. They say only these words. For other words the person records them, or a speech program that they already use reads them (the built-in voices of an operating system are often for private use only; look at their license before a film goes public).

## Sentences for an occasion

Offer two or three, with the person's own words in the brackets. 8 seconds hold about 30 Korean syllables or 20 English words, 15 seconds twice as much.

| Occasion | Korean | English |
|---|---|---|
| Thanks | [팀원 여러분], 올 한 해 정말 고마웠습니다. [함께한 프로젝트], 오래 기억하겠습니다. | Thank you, [team]. [The project] would not exist without you. |
| Invitation | [금요일 저녁 여섯 시], [송년회]에 초대합니다. 꼭 와 주세요! | You are invited to [our party] on [Friday at six]. Please come! |
| New Year | 새해 복 많이 받으세요. [가족 모두] 건강하고 행복하세요. | Happy New Year! Health and joy to [all of your family]. |
| Birthday | [이름] 님, 생일 축하합니다! 오늘은 [제일 좋아하는 일]만 하세요. | Happy birthday, [name]! Today, do only [what you love]. |
| Congratulation | [합격], 정말 축하합니다! [그동안의 노력]을 우리가 다 보았어요. | Congratulations on [the new job]! We saw how hard you worked for it. |
| Farewell | [이름] 님, 그동안 고마웠습니다. [새로운 곳]에서도 늘 응원할게요. | Goodbye, [name], and thank you. We cheer for you at [the new place]. |

A good sentence for this kind of film names one real thing that only these people know. Ask for it once; it is worth more than any gesture.

## Times

The times in `voice.json` are estimated from pauses, loudness and letters. Against a speech model on eleven clean voices the beginnings of the syllables were off by 0.075 seconds on average, about two pictures, and in most films nobody sees that. With the voice of a man who makes short pauses between the words it was 0.2 on average and more than half a second for some words: there letters and mouth are visibly early or late. So look at the table of `film.py voice`, and measure where you can.

- A word is clearly off in the table: the text does not match, or there is a noise in the recording. Repair that first.
- On a Mac with an Apple chip `python3 scripts/align.py voice.json` measures the times with a speech model (`--read-back` also writes down what it hears). It downloads 1.2 GB once, so ask first. With an unusual voice, a child or an effect, the model fails; the script notices it and keeps the estimate.
- One single time can be corrected by hand in `voice.json`: `units` holds `[letters, start, end, number of the word]`.

## Music

`film(music="box")` adds a quiet music box that is calculated here, so nobody else holds rights in it. `film(music="song.mp3")` takes a file of the person; ask whether they may use it for this film. Either lies far below the voice and comes up where nobody speaks.
