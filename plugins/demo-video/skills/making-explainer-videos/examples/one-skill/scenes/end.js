/* The last picture stays: no fade at the end, so that a player does not stop on an empty page. */
SCENE(F => {
  F.close = 0;
  F.enter(F.add(F.text(100, 400, '스킬은 하나,', 104, { bold: true })), .1, 'up', .45);
  F.enter(F.add(F.text(100, 530, '시험은 모델마다', 104, { bold: true })), .25, 'up', .45);
  F.enter(F.add(F.text(1820, 930, '감사합니다', 72, { bold: true, anchor: 'end' })), 1.2, 'up', .5);
  F.enter(F.add(F.text(1820, 1000, '링크는 영상 설명에 있습니다', 34, { cls: 't-soft', anchor: 'end' })), 1.5, 'fade', .5);
});
