# Lessons

Where the rules come from. Each lesson names the film in which the problem showed up.

## 2026-12-31, a New Year greeting of 15 seconds

A family of animals in winter clothes speaks one recorded greeting in a snowy village, upright, 450 pictures. A test film of 10 seconds came first.

- **Every tenth picture first.** 45 pictures in full size were drawn and looked at before the other 405. A thin spike on one letter made it look like another one; drawing was stopped early and cost minutes, not more than an hour. Now `film.py sheet`, `look --full` and `draft` come before `final`.
- **Readers who got only the pictures found what the maker had missed**, in two rounds: a kite string that seemed to grow out of a head, letters that crossed a face, eyes that vanished while blinking.
- **A snowflake stuck to a letter of the last picture**, which stands longest. Small flying things now vanish in front of faces and letters. Look at the last picture in full size.
- **After a late repair only the last four seconds were drawn again.** Now `final` finds out by itself which pictures changed.
- **A mouth exactly on the sound looks late.** It is 0.045 seconds ahead.
- **The grain of the renderer is the same in every picture.** Where it changes, the smoothed picture flickers.

## 2026-12-31, a bear invites to a party (`examples/invitation`)

- **Hands left the card when the bear jumped, and the card floated.** Held things now keep both hands; only a wave or a pointing hand may let go.
- **Brown bear, orange room.** The fur melted into the wall. The room is now pale green; the rule about contrast stands in the skill.
- **Bits of paper on the floor seemed to stick to the legs.** None lies behind a leg any more.
- **The close view cut the card off.** `half` now shows what the hands hold.
- **The rim around letters grew long spikes** where strokes meet at a sharp angle, as in ㅅ. It is now made of shifted copies; a test measures nine such letters.

## 2026-12-31, a robot thanks its team (8 seconds, made by a Claude that knew only this skill)

One run with Claude Opus 5.6 on a MacBook Air M5: 38 minutes, 30 of them for the 240 pictures of the final film; a scene of 24 lines, corrected five times before the final.

- **White arms were lost in the snow**, and there was no option for them. They now carry a tint of the body color; `arms=` changes it.
- **The scarf looked like plastic.** The knitted pattern had no coordinates on tubes and bands, so scarf, hem and hat brim had always been smooth. Nobody saw it in small pictures; the last picture in full size showed it. A test now looks for knitted things without a pattern.
- **Bent arms had corners in the close view**, and so had the plate on the chest. They have more points now.
- **A name at the bottom lay on the feet, and the check said "fine".** The figure stands higher now, and the check warns.
- **A view was left before the camera had reached it.** The check now names such views.
- **A bow in `half` shows the top of the head.** It belongs into `whole`.
- **Hearts became thin when they lasted longer.** Their number now grows with the time.
- **Letters that stand on the first picture** needed a trick. `at=0` does it now.

The same request, recording and model with demo-video 1.9.0 (`making-explainer-videos` and `building-3d-scenes`), also one run:

- **That film was finished sooner, in 17 minutes against 38.** Its renderer needs about half a second for a picture, this one more than seven. Without the drawing it was the other way around: about 10 minutes of work against 5, 277,000 tokens against 128,000, a scene of 274 lines against 24.
- **It had to build what this skill brings along**: a robot with arms and a mouth, the upright format, letters that follow the voice. (It also had to replace a missing package of this computer, which is not the fault of its skill.)
- **Drawing took 30 of the 38 minutes, so `--fast` was added.** It uses the other renderer of Blender, EEVEE. The final film of the same scene then took 8 minutes instead of 30, 1.8 seconds for a picture instead of 7.4.
- **It told a small story**: the robot takes the heart from its chest and holds it out, and the sun rises. The film of this skill only waved, bowed and sent hearts. So a `heart` can be held now, and the skill asks for something that happens.

## 2026-12-31, the New Year greeting once more, now with this skill (15 seconds)

The same voice and sentences as the first film, two sheep made from the bear with curls and horns, in the snow. A scene of 44 lines, against 831 lines of code for the film made by hand (both without blank lines and comments).

- **The film made by hand is richer**: a village at sunrise, four figures in traditional clothes, a kite, birds, all sentences still there at the end. This skill has five places and one kind of clothes. It gives voice, mouth, acting and letters; a place or a dress of its own is modelling work.
- **The exact renderer needs 7.8 seconds for a picture with two furry figures**, about 58 minutes for the film; `--fast` 2.6 seconds, 20 minutes for everything.
- **Fur had grey dots in the fast renderer.** They were shadows of single hairs. Hairs cast none there now, and glow a little, because no light goes from hair to hair.

## 2026-12-31, the robot film beside the first New Year film

Whoever had ordered both laid them side by side: the robot film is much poorer. So the skill was turned around on the same day.

- **What the good film had, it had from its start image**: four figures and their clothes, a kite, birds, a village, the sunrise. Hardly anything in it was invented later. The robot film began with a list of ready-made parts, and looked like one. Now a film starts from an image, and the ready-made parts are the way for somebody in a hurry.
- **An image alone does not help.** The second New Year film was made by somebody who had seen the image of the first, and still became two sheep in the snow: the skill asked only for five to seven traits of a figure and for the nearest ready-made one. Place, things and composition were lost. Now everything in the image goes into a list, and the still is measured with it.
- **Nothing moves before the still is accepted.** Of the hours for the first film most went into pictures, not into forms.
- **Three start images that were proposed for the robot film were all turned down.** They showed a robot in a tidy room; nobody could tell from them what the occasion was. The person's own image had the occasion, the place and things from the front to far away. The template for the prompt now asks for these.

## 2026-12-31, people for `examples/people`

- **With round dark beads for eyes people look like dolls that stare.** They have lids, white and an iris now; the beads are left to the animals.
- **The first hair looked like a helmet**, its fringe like the visor of a cap. It now grows out of a whorl in locks.
- **A ball stood out of the shoulder, the seat of the trousers out of the pullover.** The shoulder belongs half a sleeve inside of the outline; what comes out from under a hem has to be narrower than the hem.
- **Arms that suit a teddy bear look like those of a cowboy on a person.** How they hang now depends on how many heads high a figure is.
- **Faces were dark or orange with the evening behind them.** They need a lamp of their own.
- **A pane of glass showed the lamp as a white disc.** It has `mirror=0` there.
- **A dog without arms stopped the check.** Gestures that need hands now say so in one line, all others work without them.
- **Making eight heads took 24 seconds.** The kit now looks for the surface of a form coarsely first: 0.7 seconds for a head with hair.

## 2026-12-31, sixteen made-up voices

- **Times estimated from pauses, loudness and letters were off by 0.075 seconds on average** against a forced aligner (Qwen3-ForcedAligner-0.6B) on eleven voices; single words were off by up to 0.45 seconds.
- **The aligner failed on five of sixteen voices**, all of the small robot voices among them: it gave many syllables no length. So the estimate is the default, and a measurement is only taken over when it is believable.
- **A noise before the first word moved every time after it.** Clicks are now left out before the times are estimated.

## 2026-12-31, a family greets from a drawing (15 seconds)

The first film that this skill made from a person's own image: a drawing with a mother, a father, a child and a red sheep in a street of old houses in the snow, with kites, birds, ornaments in the corners and letters. One recording, so one of them speaks; the others smile and move. A Claude that knew only this skill made the first still in 1 hour and 55 minutes. Half an hour of corrections followed, faces, hair, hands, letters, before the person saw it and said yes. Motion and drafts took three quarters of an hour more, the final drawing 37 minutes. In the end scene, world and figures had about 3,000 lines. What had to be corrected by hand is now in the kit:

- **The ears were turned the wrong way**, their hollow to the back, here and in `examples/people`. Nobody had looked at a head from the side. They are of clay now, hollow, with a lobe.
- **The eyes mirrored the bright sky** as white spots, so everybody stared: `gloss`.
- **Man, woman and child had the same round jaw**: `corners`. The hair began where the kit wanted it, not where the image has it: `line` and `parting`.
- **The crossed collar stood off, and the wrong side lay on top.** `make_collar` follows the chest closely; a test measures which side is nearer to the viewer.
- **Hands that hold each other lay inside each other**, or apart when somebody hopped. Now the palms meet, the bigger hand in front, and stay together.
- **A child that hops with stiff legs looks like a toy on a string.** Legs have knees now. The soft toys keep stiff ones: with knees their fur stayed behind and their feet were bald. That was seen only when the new pictures of all characters lay beside the old ones. After a change in the kit, compare `film.py choices` with `examples/choices.jpg`.
- **A sky guessed from three colors was the biggest difference to the image.** `image_sky()` takes it from the image itself, without what stands in front of it.
- **Stones, tiles and windows as single things took minutes to build.** `Heap` makes one thing of thousands.
- **All roofs were gone after a change in the code of the camera.** They had asked where they are seen before the camera stood in its place. `image_camera()` puts it there at once, and a test asks right after it.
- **The estimated times of the syllables were off by 0.18 seconds on average**: the recording runs from one sentence into the next without a pause. `align.py` repaired it. Measure, whenever letters or gestures sit on single words.
- **Letters in a near view were as soft as the background.** Nobody had looked at a `face` view with letters in full size. They are sharp now.
- **The father trembled while he spoke.** His body became longer with every syllable, five pixels up and down, several times a second. The maker did not see it, nor did a reviewer with all 150 pictures of the draft: no single picture shows it. It was found by measuring how far the head moves from picture to picture, when the final film was already drawn, and most of it had to be drawn again. The body follows the words now, and `check` warns of a head that trembles.

Somebody who saw only the pictures of the draft found 14 faults that the maker had not seen: half a sheep at the edge of the near view, a laugh with open mouth that lasted for seconds, a branch before a face, stiff knees. They became the rules "From the still to the film".

Weaker than the image are still: the snow on the roofs, the far village, and the eyes of the father, which are less gentle. Lines of ink and paper are gone, as always.

## 2026-12-31, the skill as a stranger finds it

Before the first release it was tried with what a stranger has: the Python of macOS, the Blender app, Blender 5.0 and 5.2, a recording with an ordinary name. All films until then had been made with a newer Python and Blender 5.3 alone.

- **`film.py` did not start.** Python before 3.12 cannot read an f-string that has its own quotation marks inside, and macOS brings 3.9. A test now reads every script as the older ones do.
- **A recording called `mina.wav` was overwritten** by the voice called `mina`. The script now refuses and proposes another name. The same for another picture under the name `image.png`.
- **A new recording got the times of the old one**, when it had the same name and `--text` was left out: the mouth would have moved to other words. Times are now taken over only if they name this very file.
- **Blender 5.0 could not open the sound**: its Python does not know WAV files of 24 bit. They are read by hand now.
- **The first picture took minutes, without a word.** A new Blender prepares the graphics chip once. After 25 seconds the script says so.
