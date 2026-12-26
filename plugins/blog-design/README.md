# blog-design

바쁜 독자가 읽고 바로 해 볼 수 있는 블로그 글을 쓰고, 그 글을 웹 페이지로 만들어 게시하는 스킬 두 개입니다. 규칙은 모두 실제로 게시한 글을 검토하면서 나왔습니다.

![왼쪽부터 컴퓨터 화면, 휴대폰 화면, 휴대폰에서 카드로 바뀐 표, 어두운 화면](images/pages.png)

*이 스킬의 바탕이 된 글 [쏟아지는 AI 에이전트, 제품을 고르기 전에 정할 네 가지](https://gonsoomoon-ml.github.io/ai-agents-four-decisions/)를 이 스킬로 다시 만든 화면입니다. 왼쪽부터 컴퓨터, 휴대폰, 휴대폰의 표, 어두운 화면입니다.*

| 스킬 | 하는 일 |
|---|---|
| [blog-mindset](skills/blog-mindset/SKILL.md) | 글의 규칙입니다. 쓰기 전에 정할 다섯 문장, 순서, 단어, 근거, 그림과 표, 저자와 한 절씩 검토하는 방법, 게시하는 날 확인할 것 |
| [blog-build](skills/blog-build/SKILL.md) | 글 파일(Markdown)을 웹 페이지로 만듭니다. 출처 번호, 글 검사, 미리보기 그림, 페이지, 화면 검사, GitHub Pages 게시 안내 |

## 이렇게 부탁합니다

```
배포 시간을 절반으로 줄인 이야기를 블로그로 쓰고 싶어. 구성부터 잡아줘
이 글을 블로그 HTML로 만들어줘. 참고 문헌 번호도 매겨줘
게시한 글에서 틀린 숫자를 고쳐줘
```

## 작업 순서

1. **다섯 문장을 먼저 정합니다.** 독자, 문제, 답, 독자가 내일 할 일, 풀지 못한 것을 한 문장씩 쓰고 목차와 함께 저자에게 보여 줍니다.
2. **한 절을 쓰고 보여 준 뒤 다음 절로 갑니다.** 저자가 한 곳을 고치면 글 전체에서 같은 곳을 모두 찾아 고칩니다.
3. **출처에 번호를 매깁니다.** `number_refs.py`가 본문의 링크를 논문처럼 번호로 바꾸고 맨 뒤에 참고 문헌 목록을 만듭니다.
4. **글을 검사합니다.** `check_text.py`가 오래된 자료, 맞지 않는 번호, 없는 그림을 찾고, 앞선 검토에서 고쳤던 말이 남은 곳을 알려 줍니다.
5. **미리보기 그림과 페이지를 만듭니다.** `make_preview.py`와 `build_page.py`를 씁니다. 표는 휴대폰에서 카드로 바뀌고, 밝은 화면과 어두운 화면을 모두 갖춥니다.
6. **화면을 검사합니다.** `check_page.py`가 너비 11가지에서 넘친 글, 흐린 글자, 끊어진 링크를 찾고, 사람이 볼 그림을 저장합니다.
7. **저자의 허락을 받고 게시합니다.** 게시한 뒤에는 공개된 파일이 내 컴퓨터의 파일과 같은지 비교합니다.

예시 글은 [examples/one-skill](skills/blog-build/examples/one-skill)에 있습니다. 바로 만들어 볼 수 있습니다.

```bash
cd skills/blog-build
python3 scripts/build_page.py examples/one-skill/post.md --site /tmp/one-skill && open /tmp/one-skill/index.html
```

## 설치

스킬의 글은 하나이고, 도구마다 설치하는 방법만 다릅니다.

| 도구 | 설치 | 확인한 것 |
|---|---|---|
| Claude Code | `/plugin marketplace add gonsoomoon-ml/claude-extensions` 다음에 `/plugin install blog-design@gonsoomoon-extensions` | Claude 모델 두 개로 글과 페이지를 만들었습니다 |
| Google Antigravity | `agy plugin install https://github.com/gonsoomoon-ml/claude-extensions/tree/main/plugins/blog-design` | Gemini 모델 두 개로 글과 페이지를 만들었습니다 |
| OpenAI Codex | 이 저장소를 내려받아 `plugins/blog-design/skills/` 안의 폴더 두 개를 `~/.agents/skills/`에 복사 | [문서](https://learn.chatgpt.com/docs/build-skills)로만 확인했고 돌려 보지 않았습니다 |

## AI 모델마다 따로 만들지 않은 이유

스킬은 여러 회사의 도구가 함께 읽는 공개 규격([Agent Skills](https://agentskills.io/specification))의 폴더입니다. 그래서 글은 하나만 두고 모델마다 시험했습니다. 2026년 12월 25일에 같은 조사 메모를 주고, 짧은 글과 웹 페이지를 사람의 도움 없이 끝까지 만들게 한 결과입니다.

| 모델 | 도구 | 처음 문장으로 | 문장을 고친 뒤 |
|---|---|---|---|
| Claude Opus 5.6 | Claude Code | 2번 중 2번 | 1번 중 1번 |
| Claude Haiku 5.5 | Claude Code | 2번 중 1번 | 6번 중 6번 |
| Gemini 4 Neon | Antigravity CLI | 2번 중 2번 | 1번 중 1번 |
| Gemini 4 Hydrogen | Antigravity CLI | 2번 중 1번 | 6번 중 6번 |

*스크립트로 페이지를 만들었고, 끝난 뒤 따로 돌린 글 검사와 화면 검사에서 고칠 것이 없었던 횟수입니다.*

- **스크립트가 검사하는 것은 네 모델이 같아졌습니다.** 가벼운 두 모델(Haiku, Hydrogen)이 처음에 한 번씩 빠뜨린 것은 두 모델이 함께 읽는 문장을 고쳐 해결했습니다. 모델별 스킬은 만들지 않았습니다.
- **판단이 필요한 문장은 차이가 남았습니다.** 상위 두 모델(Opus, Neon)의 글 여섯 편에는 없던 실수가 가벼운 두 모델의 글에는 있었습니다. 한 제품에만 맞는 말을 세 제품 모두에 쓰거나, 조사 과정을 글에 남기는 실수입니다. 가벼운 모델로 쓴 글은 사람이 더 꼼꼼히 읽어야 합니다.
- 과제 한 가지를 하루 동안 시험한 결과이고, 글은 Claude 모델이 읽고 판단했습니다. 다른 업무나 새 모델에서는 다시 시험해야 합니다. 자세한 기록은 [lessons.md](skills/blog-mindset/lessons.md)에 있습니다.

## 필요한 환경

- Python 3.9 이상. 글 검사와 페이지 만들기는 이것만으로 됩니다.
- 미리보기 그림과 화면 검사에는 `playwright`와 Chrome(또는 `python3 -m playwright install chromium`)이 필요합니다. 없으면 스킬이 건너뛴 단계를 알려 줍니다.
- 게시에는 [GitHub CLI](https://cli.github.com)(`gh`)와 GitHub 계정이 필요합니다.

## 기원

2026-12-25, 기업 독자를 위한 글 [쏟아지는 AI 에이전트, 제품을 고르기 전에 정할 네 가지](https://gonsoomoon-ml.github.io/ai-agents-four-decisions/)(다섯 장, 표 12개, 그림 7개, 출처 119개)를 한 절씩 검토하며 쓰고 GitHub Pages에 게시한 뒤 정리했습니다. 무엇을 고쳤고 어떤 규칙이 되었는지는 [lessons.md](skills/blog-mindset/lessons.md)에 있습니다. 페이지를 만드는 스크립트는 그 글을 만든 스크립트를 어떤 글에나 쓸 수 있게 다시 쓴 것이고, 같은 글을 넣으면 같은 페이지가 나옵니다.
