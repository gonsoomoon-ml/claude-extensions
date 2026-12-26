/* One folder; its two parts come when their work is named, their names a moment later; then three tools read the same folder. */
SCENE(F => {
  const a = (w, e) => F.cue('s02-1', w, e), b = (w, e) => F.cue('s02-2', w, e);
  F.head('스킬은 폴더 하나입니다');
  const folder = F.add('<path class="box-yellow" d="M680 330H860L900 380H1240Q1260 380 1260 400V800Q1260 820 1240 820H680Q660 820 660 800V350Q660 330 680 330Z"/>'
    + F.text(960, 890, '매출 보고서 스킬', 42, { bold: true, anchor: 'middle' }));
  F.enter(folder, a('폴더') - .1, 'pop', .5);
  const part = (y, name, what, at, named) => [
    F.enter(F.add(F.rect(710, y, 500, 150) + F.text(745, y + 118, what, 34, { cls: 't-soft' })), at, 'left'),
    F.enter(F.add(F.text(745, y + 66, name, 42, { bold: true })), named, 'fade')];
  const parts = [...part(430, 'SKILL.md', '업무 절차를 적은 글', a('업무') - .05, a('글과')), ...part(620, 'scripts', '합계를 계산하는 코드', a('계산') - .05, a('스크립트가'))];
  for (const el of [folder, ...parts]) F.move(el, b('이') - .1, .9, { x: -520 });      // makes room for the readers
  F.enter(F.add(F.tag(440, 246, '공개된 표준', 36, { anchor: 'middle' })), b('공개된') - .05, 'pop', .4);
  ['Antigravity', 'ChatGPT', 'Claude Code'].forEach((tool, i) => {
    const y = 330 + i * 180, at = b('세') + i * .28;
    F.enter(F.add(F.arrow(775, 495 + i * 80, 1190, y + 65, 'line-accent', 'accent')), at, 'draw', .5);
    F.enter(F.add(F.rect(1210, y, 560, 130) + F.text(1250, y + 80, tool, 44, { bold: true })), at + .15, 'left');
  });
  F.source('출처: 세 제품의 공식 문서, Agent Skills 규격 (2026년 12월 25일 확인)', b('공개된'));
});
