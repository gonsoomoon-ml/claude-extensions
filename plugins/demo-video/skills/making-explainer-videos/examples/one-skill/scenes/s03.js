/* The same skill, a result of its own from every model; only the missing explanation is added. */
SCENE(F => {
  const cue = (w, e) => F.cue('s03-1', w, e);
  F.head('모델마다 시험하고, 부족한 설명만 고칩니다');
  F.enter(F.add(F.rect(100, 230, 1720, 120, 'box-yellow') + F.text(960, 306, '같은 스킬', 46, { bold: true, anchor: 'middle' })), .15, 'down');
  F.source('막대와 결과는 설명을 위한 예입니다', .8);
  const good = x => F.add(F.path(`M${x + 205} 705L${x + 250} 750L${x + 340} 650`, 'line-accent'));
  ['모델 가', '모델 나', '모델 다'].forEach((name, i) => {
    const x = 100 + i * 590, full = 440, result = [.85, 1, .4][i] * full, last = i === 2;
    F.enter(F.add(F.arrow(x + 270, 362, x + 270, 446, 'line')), .5 + i * .15, 'draw', .35);
    F.enter(F.add(F.rect(x, 460, 540, 340) + F.text(x + 50, 540, name, 44, { bold: true })), .6 + i * .15, 'up');
    const bar = F.enter(F.add(F.rect(x + 50, 574, full, 26, 'grey', 13) + F.rect(x + 50, 574, 26, 26, last ? 'red' : 'accent', 13)), .8 + i * .15, 'fade');
    const fill = bar.lastChild, grow = (at, from, to) => F.tween(at, .7, p => { if (p > 0) fill.setAttribute('width', F.mix(from, to, p)) });
    grow(cue('결과입니다') - .1, 26, result);
    if (!last) return F.enter(good(x), cue('시험하고') + i * .2, 'draw', .45);
    const missing = F.add(F.text(x + 270, 725, '설명 부족', 50, { bold: true, cls: 't-red', anchor: 'middle' }));
    F.leave(F.enter(missing, cue('부족한') - .1, 'pop', .35), cue('고칩니다') - .1, 'fade', .2);
    F.enter(F.add(F.tag(x + 270, 850, '설명 한 문장 추가', 36, { anchor: 'middle' })), cue('설명만'), 'up', .4);
    grow(cue('고칩니다') - .1, result, .95 * full);
    F.tween(cue('고칩니다') - .1, .4, p => fill.setAttribute('class', p > .5 ? 'accent' : 'red'));
    F.enter(good(x), cue('고칩니다') + .15, 'draw', .45);
  });
});
