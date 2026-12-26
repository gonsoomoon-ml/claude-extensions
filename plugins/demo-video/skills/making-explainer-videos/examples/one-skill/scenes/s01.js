/* Three teams, three tools; one procedure that would have to be written three times. */
SCENE(F => {
  const cue = (word, edge) => F.cue('s01-1', word, edge);
  F.head('같은 업무 절차를 세 번 써야 할까요?');
  ['Antigravity', 'ChatGPT', 'Claude Code'].forEach((tool, i) => {      // companies and products in one neutral order
    const x = 100 + i * 590;
    F.enter(F.add(F.rect(x, 230, 540, 190) + F.text(x + 40, 310, `${i + 1}팀`, 44, { bold: true })), cue('팀마다') + i * .15, 'up');
    F.enter(F.add(F.text(x + 40, 376, tool, 40, { cls: 't-soft' })), cue('도구가') + i * .15, 'right', .4);
  });
  // the procedure is there once, in the middle; when the voice says "for every tool", two copies leave it
  const paper = () => F.add(F.rect(780, 500, 360, 420) + F.text(960, 584, '업무 절차', 44, { bold: true, anchor: 'middle' })
    + [0, 1, 2, 3].map(k => F.path(`M830 ${650 + k * 56}H${k === 3 ? 1000 : 1090}`, 'line-grey')).join(''));
  const copies = [paper(), paper()], first = paper(), away = cue('도구마다') - .1;
  F.enter(first, cue('같은'), 'down');
  copies.forEach((c, i) => { F.enter(c, away, 'fade', .1); F.move(c, away, .8, { x: i ? 590 : -590 }) });
  [370, 960, 1550].forEach((x, i) => F.enter(F.add(F.tag(x, 846, '새로 쓰기', 36, { anchor: 'middle', cls: 'red' })), cue('새로') + i * .15, 'pop', .35));
});
