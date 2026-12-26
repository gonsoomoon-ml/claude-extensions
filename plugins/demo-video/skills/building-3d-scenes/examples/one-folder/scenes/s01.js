/* The words over the 3D scene s01.py. The labels are pinned to things and go along with them; the two parts of the folder are written where the view leaves room. */
SCENE(F => {
  const a = w => F.cue('s01-1', w), b = w => F.cue('s01-2', w);
  F.head('스킬은 폴더 하나입니다');
  const part = (y, name, what, at) => F.leave(F.enter(F.add(F.text(1020, y, name, 56, { bold: true }) + F.text(1020, y + 60, what, 40, { cls: 't-soft' })), at, 'left'), b('이') - .2);
  part(430, 'SKILL.md', '업무 절차를 적은 글', a('업무') - .05);
  part(630, 'scripts', '합계를 계산하는 코드', a('계산') - .05);
  F.pin('skill', '매출 보고서 스킬', a('하나'), { dy: -90 });
  F.enter(F.add(F.tag(100, 190, '공개된 표준', 40), { fixed: true }), b('공개된') - .05, 'pop', .4);
  ['Antigravity', 'ChatGPT', 'Claude Code'].forEach((tool, i) => F.pin('tool ' + i, tool, b('세') + .2 + i * .25, { dx: 270, dy: -20 }));
  F.source('출처: 세 제품의 공식 문서, Agent Skills 규격 (2026년 12월 25일 확인)', b('공개된'));
});
