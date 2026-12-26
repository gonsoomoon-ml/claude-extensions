/* A card without a voice: short, and something still moves. */
SCENE(F => {
  F.enter(F.add(F.rect(100, 356, 96, 14, 'accent', 7)), .05, 'pop', .4);
  F.enter(F.add(F.text(100, 500, '스킬을 AI 모델마다', 104, { bold: true })), .1, 'up', .45);
  F.enter(F.add(F.text(100, 632, '따로 만들어야 할까?', 104, { bold: true })), .22, 'up', .45);
});
