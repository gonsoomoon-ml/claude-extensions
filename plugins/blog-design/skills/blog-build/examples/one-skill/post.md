---
author: blog-design 예시 글
date: 2026-12-25
preview: images/preview.png
icon: 1
---

# 스킬을 AI 모델마다 따로 만들어야 할까, 하나로 쓰고 모델마다 시험합니다

**팀마다 다른 AI 도구를 쓰는 회사에서 업무 절차를 한 벌로 관리하는 방법**

*blog-design 예시 글, 2026년 12월 25일*

한 회사에서도 팀마다 쓰는 AI 도구가 다릅니다. 한 팀은 Claude Code를, 한 팀은 Google Antigravity를, 한 팀은 Codex를 씁니다. 주간 매출 보고서를 만드는 절차를 도구마다 따로 적어 두면, 보고서 형식이 바뀔 때마다 세 곳을 고쳐야 합니다.

**스킬은 하나만 만들고, 시험은 쓰는 모델마다 합니다.** 스킬(skill)은 AI에게 맡길 업무 절차를 적어 둔 폴더입니다. 세 도구의 문서가 모두 스킬을 공개 표준으로 설명하므로 폴더 하나를 함께 쓸 수 있습니다. 다만 같은 스킬이라도 모델에 따라 지키는 정도가 다릅니다.

## 목차

## 1. 스킬 폴더는 하나로 충분합니다

**도구마다 달라지는 것은 폴더를 두는 위치와 설치 방법입니다.**

### 문제

절차를 도구마다 복사해 두고 따로 고치면, 어느 것이 맞는 절차인지 알기 어려워집니다.

### 무엇인가

스킬 폴더에는 `SKILL.md` 파일이 하나 있습니다. 맨 위에 이름과 설명을 적고 그 아래에 절차를 씁니다. 필요하면 `scripts/` 폴더에 프로그램을 넣습니다([Agent Skills 규격 [1]](https://agentskills.io/specification)). 합계처럼 매번 같아야 하는 계산은 글로 설명하기보다 프로그램에 맡기는 편이 낫습니다.

### 어떻게 동작하나

도구는 정해진 위치에서 스킬의 이름과 설명을 먼저 읽고, 업무에 맞는 스킬이면 나머지를 엽니다. 표 1은 도구마다 다른 점과 보고서 스킬에서 이를 다루는 방법입니다.

| 부딪히는 문제 | 도구마다 다른 점 | 보고서 스킬에 적용하면 |
|---|---|---|
| 스킬을 어디에 둘지 모른다 | 작업 폴더에서 Claude Code는 `.claude/skills/`를 읽고([Anthropic 문서 [2]](https://code.claude.com/docs/en/skills)), Antigravity([Google 문서 [3]](https://antigravity.google/docs/skills))와 Codex([OpenAI 문서 [4]](https://learn.chatgpt.com/docs/build-skills))는 `.agents/skills/`를 읽는다 | 원본은 한곳에 두고 두 위치로 복사한다 |
| 한 도구에만 있는 기능이 있다 | Claude Code는 하위 에이전트 실행 같은 기능을 표준에 더했다([Anthropic 문서 [2]](https://code.claude.com/docs/en/skills)) | 합계 확인과 초안 작성은 이런 기능 없이도 되게 쓴다 |
| 설치용 묶음이 다른 도구에서 그대로 열리지 않는다 | Claude Code용 묶음은 Google의 명령줄 도구가 설치하면서 형식을 바꾼다(직접 확인) | 묶음이 아니라 스킬 폴더를 원본으로 삼는다 |

*표 1. 달라지는 것은 위치, 더한 기능, 묶는 방식입니다. 업무 절차는 그대로 둡니다.*

### 남은 과제

도구가 스킬을 찾았다고 해서 모델이 그 절차를 잘 지킨다는 뜻은 아닙니다.

## 2. 시험은 쓰는 모델마다 합니다

**같은 스킬도 모델에 따라 지키는 정도가 다릅니다.**

### 문제

2026년 6월에 나온 한 논문은 작업 87개를 모델과 실행 환경의 조합 18가지로 시험했습니다. 스킬을 주자 평균 통과율이 33.9%에서 50.5%로 올랐지만, 오른 폭은 조합에 따라 4.1%포인트에서 25.7%포인트까지 달랐습니다([SkillsBench [5]](https://arxiv.org/abs/2602.12670)).

### 직접 시험한 결과

이 글을 만든 스킬 두 개를 모델 네 개에 똑같이 주고, 같은 조사 메모로 짧은 글과 웹 페이지를 만들게 했습니다. 상위 모델은 Claude Opus 5.6과 Gemini 4 Neon이고, 가벼운 모델은 Claude Haiku 5.5와 Gemini 4 Hydrogen입니다. 결과는 표 2와 같습니다.

| 모델 | 처음 시험 | 스킬의 문장을 고친 뒤 |
|---|---|---|
| 상위 모델 두 개 | 4번 중 4번 통과 | 2번 중 2번 통과 |
| 가벼운 모델 두 개 | 4번 중 2번 통과 | 12번 중 12번 통과 |

*표 2. 스크립트로 페이지를 만들었고 글 검사와 화면 검사에서 고칠 것이 없었던 횟수입니다. 2026년 12월 25일에 과제 한 가지로 시험했습니다([시험 기록 [6]](https://github.com/gonsoomoon-ml/claude-extensions/blob/main/plugins/blog-design/skills/blog-mindset/lessons.md)).*

가벼운 모델은 스크립트를 쓰지 않고 페이지를 직접 만들거나, 검사가 찾은 문제를 남겨 둔 채 끝낸 적이 있었습니다. 그래서 모델별로 스킬을 나누는 대신 함께 쓰는 문장을 더 분명하게 고쳤습니다. 이를테면 "HTML을 직접 쓰지 않는다"와 "고칠 것이 남지 않을 때까지 글을 바꾼다"를 넣었습니다.

스크립트가 검사하지 못하는 문장에서는 차이가 남았습니다. 상위 모델은 근거가 한 제품에만 있으면 그 제품만 말했지만, 가벼운 모델은 세 제품이 모두 그렇다고 쓰거나 조사 과정을 글에 남기기도 했습니다. 가벼운 모델로 쓴 글은 사람이 더 꼼꼼히 읽어야 합니다. 과제가 한 가지이고 횟수도 적으므로, 다른 업무에서는 다시 시험합니다.

### 우리 업무에 적용하면

주간 매출 보고서라면 정답을 아는 자료를 두 개 준비합니다. 하나는 합계가 맞고, 하나는 합계를 일부러 틀리게 합니다. 쓰는 모델마다 두 자료를 넣어 보고, 틀린 합계를 그냥 지나치는 모델이 있으면 합계를 확인하는 문장을 더 분명하게 고칩니다. 그리고 모든 모델로 다시 시험합니다.

Anthropic의 작성 안내도 쓰려는 모델 모두로 시험하라고 권하고, 작은 모델에는 설명이 더 필요할 수 있다고 합니다([Anthropic 작성 안내 [7]](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)).

### 남은 과제

시험을 통과해도 모든 보고서가 맞는다는 보장은 없습니다. 보고서를 보내기 전에 숫자는 사람이 확인하고, 새 모델이 나오면 같은 자료로 다시 시험합니다.

## 마치며

스킬을 AI 모델마다 따로 만들 필요는 없습니다. 하나로 쓰고, 쓰는 모델마다 시험합니다. 내일은 여러 팀이 되풀이하는 업무 하나를 골라 `SKILL.md`로 쓰고, 정답을 아는 자료 두 개를 각 팀의 도구에 넣어 보세요.

## 참고 문헌

1. Agent Skills, [Specification](https://agentskills.io/specification), 규격 문서.
2. Anthropic, [Extend Claude with skills](https://code.claude.com/docs/en/skills), 제품 문서.
3. Google, [Agent skills](https://antigravity.google/docs/skills), 제품 문서.
4. OpenAI, [Build skills](https://learn.chatgpt.com/docs/build-skills), 제품 문서.
5. arXiv, [SkillsBench: Benchmarking How Well Agent Skills Work Across Diverse Tasks, 4판](https://arxiv.org/abs/2602.12670), 논문, 2026-06-14.
6. claude-extensions, [Lessons: where the rules come from](https://github.com/gonsoomoon-ml/claude-extensions/blob/main/plugins/blog-design/skills/blog-mindset/lessons.md), 시험 기록, 2026-12-25.
7. Anthropic, [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices), 제품 문서.
