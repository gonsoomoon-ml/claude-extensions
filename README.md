# claude-extensions

Claude Code 플러그인 마켓플레이스(`gonsoomoon-extensions`)입니다. 슬라이드 덱, 포스팅용 인포그래픽, 블로그 글, 데모 영상과 설명 영상, 3D 장면, 말하는 3D 캐릭터 영상, 클라우드 구성도를 만드는 플러그인과 응답 형식을 정하는 플러그인이 들어 있습니다.

## 플러그인

| 플러그인 | 만드는 것 | 구성 |
|------|------|------|
| [deck-design](plugins/deck-design/README.md) | 발표용 슬라이드 덱. 디자인 규칙, .pptx 빌드, 링크로 여는 웹 덱, critic agent 검토 | 스킬 4개: deck-mindset · deck-build · deck-web · deck-agent-team |
| [infographic-design](plugins/infographic-design/README.md) | LinkedIn·피드 포스팅에 붙이는 인포그래픽 PNG 1장 | 스킬 2개: infographic-mindset · infographic-build |
| [blog-design](plugins/blog-design/README.md) | 블로그 글. 구성과 문장 규칙, Markdown 을 웹 페이지로, 검사, GitHub Pages 게시 | 스킬 2개: blog-mindset · blog-build |
| [demo-video](plugins/demo-video/README.md) | 웹 UI와 터미널 CLI 데모 영상, 자막, 하이라이트 릴. 직접 녹음한 목소리와 그림으로 만드는 설명 영상. 영상이나 글에 넣는 3D 장면 | 스킬 3개: recording-demo-videos · making-explainer-videos · building-3d-scenes |
| [talking-character-video](plugins/talking-character-video/README.md) | 이미지 한 장과 사람별 녹음으로 만드는 8~30초 3D 영상. 이미지 속 캐릭터가 새해 인사, 초대, 감사를 말함 | 스킬 1개: making-characters-talk |
| [cloud-diagram](plugins/cloud-diagram/README.md) | 문서·슬라이드에 넣는 클라우드 구성도 SVG/PNG. 지금은 AWS(공식 아이콘, Amazon Ember) | 스킬 1개: aws-diagram · 명령 3개: import-drawio · import-mermaid · export-diagram |
| [concise-response](plugins/concise-response/README.md) | 모든 세션에서 요약 먼저, 한국어로 응답 | SessionStart hook |

기능, 필요한 환경, 버전별 변경은 각 플러그인 README 에 있습니다. Google Antigravity 나 OpenAI Codex 를 쓴다면 [다른 AI 도구에서 쓰기](#다른-ai-도구에서-쓰기)를 보세요.

### 설치

```
/plugin marketplace add gonsoomoon-ml/claude-extensions
/plugin install deck-design@gonsoomoon-extensions
/plugin install infographic-design@gonsoomoon-extensions
/plugin install blog-design@gonsoomoon-extensions
/plugin install demo-video@gonsoomoon-extensions
/plugin install talking-character-video@gonsoomoon-extensions
/plugin install cloud-diagram@gonsoomoon-extensions
/plugin install concise-response@gonsoomoon-extensions
/reload-plugins
```

### 다른 AI 도구에서 쓰기

스킬은 공개 규격 [Agent Skills](https://agentskills.io/specification) 를 따르는 폴더라서 AI 모델마다 따로 만들지 않았습니다. 도구마다 설치하는 방법만 다릅니다.

| 도구 | 설치 |
|------|------|
| Google Antigravity | `agy plugin install https://github.com/gonsoomoon-ml/claude-extensions/tree/main/plugins/blog-design` (마지막 이름을 원하는 플러그인으로 바꿉니다) |
| OpenAI Codex | 이 저장소를 내려받아 `plugins/<이름>/skills/` 안의 폴더를 `~/.agents/skills/` 에 복사합니다([Codex 문서](https://learn.chatgpt.com/docs/build-skills)). 요청에 `$building-3d-scenes` 처럼 `$` 와 스킬 이름을 적으면 그 스킬을 씁니다 |

`blog-design` 은 Claude 와 Gemini 모델로 시험했습니다([결과](plugins/blog-design/README.md#ai-모델마다-따로-만들지-않은-이유)). `demo-video` 의 설명 영상 스킬과 3D 스킬은 Claude, Gemini, GPT 모델로 시험했고, GPT 모델은 Codex 에서 돌렸습니다(결과: [설명 영상](plugins/demo-video/skills/making-explainer-videos/lessons.md), [3D 장면](plugins/demo-video/skills/building-3d-scenes/lessons.md)). 나머지 스킬은 다른 도구로 시험하지 않았습니다. `concise-response` 는 Claude Code 의 hook 이라 다른 도구에서는 쓸 수 없습니다.

## 단독 스킬

| 스킬 | 설명 |
|------|------|
| [aws-blog-table](skills/aws-blog-table/SKILL.md) | AWS 블로그용 스타일링된 HTML 테이블 생성 |

플러그인에 들어 있지 않으므로, 이 저장소를 클론한 뒤 저장소 루트에서 `~/.claude/skills/` 로 복사해서 씁니다.

```bash
mkdir -p ~/.claude/skills && cp -r skills/aws-blog-table ~/.claude/skills/
```

## 함께 쓰는 외부 플러그인 (hi-aws-skills)

[hi-space/hi-aws-skills](https://github.com/hi-space/hi-aws-skills) 의 AWS 작업용 플러그인입니다. 이 레포에는 포함되어 있지 않으며, 원본 마켓플레이스에서 설치합니다.

| 플러그인 | 설명 | 기반 |
|------|------|------|
| [aws-drawio-diagram](https://github.com/hi-space/hi-aws-skills/tree/main/plugins/aws-drawio-diagram) | 편집 가능한 `.drawio` 아키텍처 다이어그램 생성 — SVG 는 세부 수정이 불편해 draw.io 에서 계속 고칠 수 있는 형태로 그림. 스타일·선 연결을 다듬고, 스텐실 카탈로그(1,000개+)와 검증 스크립트 포함 | [vidanov/aws-architecture-diagram-skill](https://github.com/vidanov/aws-architecture-diagram-skill) |
| [aws-ppt-master](https://github.com/hi-space/hi-aws-skills/tree/main/plugins/aws-ppt-master) | 문서·주제에서 네이티브 편집 가능한 PPTX 생성. 이미지 생성은 Amazon Bedrock, AWS 아이콘 304개 내장. 브라우저 미리보기에서 요소를 직접 수정하거나, 주석을 달아 그 부분만 AI 로 수정 | [hugohe3/ppt-master](https://github.com/hugohe3/ppt-master) |

```
/plugin marketplace add hi-space/hi-aws-skills
/plugin install aws-drawio-diagram@hi-aws-skills
/plugin install aws-ppt-master@hi-aws-skills
/reload-plugins
```

- `demo-video-recorder` 는 `demo-video` 로, `aws-diagram-design` 은 `cloud-diagram` 으로 이 레포에 포크해 들여왔습니다(위 플러그인 목록).
- **다이어그램은 어느 쪽?** 문서·슬라이드에 넣을 완성된 그림이면 `cloud-diagram`, draw.io 에서 계속 편집할 파일이면 `aws-drawio-diagram`.
- `aws-ppt-master` 는 설치 후 `pip install -r requirements.txt` 와 Bedrock 의 Stability AI 모델 접근 활성화가 필요합니다 → [설정](https://github.com/hi-space/hi-aws-skills/tree/main/plugins/aws-ppt-master#bedrock-설정)
- 작성자 hi-space · MIT. 원 저작자 고지는 각 플러그인 디렉터리의 `LICENSE` / `THIRD_PARTY_LICENSES.md` / `UPSTREAM.md` 를 따릅니다.

## 라이선스

MIT
