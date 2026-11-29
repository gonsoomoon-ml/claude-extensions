# infographic-design plugin

LinkedIn·피드 포스팅에 첨부할 **인포그래픽 이미지 1장**을 만드는 플러그인입니다. 글자를 가려도 모양만으로 뜻이 남고, 리포스트되어 본문이 잘려도 메시지가 살아남는 이미지를 목표로 합니다.

| 스킬 | 종류 | 역할 |
|---|---|---|
| **[infographic-mindset](skills/infographic-mindset/SKILL.md)** | 판단 기준 | 이미지가 필요한 경우, 3가지 테스트(폰 크기에서 한 번 더), 문장 읽기 점검, 색 역할과 타입 스케일, 대체 텍스트, 설계 도식 4종, 이미지와 본문의 분업. *무엇이* 좋은 인포그래픽인가 |
| **[infographic-build](skills/infographic-build/SKILL.md)** | 빌드 도구 | 토큰 CSS, 템플릿 4종, 렌더(띠별 확대·읽는 순서 출력·폰 크기 미리보기)·린트(글자 대비·상자 안 글자 맞춤·대체 텍스트 포함) 스크립트, 결함표. *어떻게* PNG를 만드는가 |

둘은 따로 써도 되고 같이 써도 됩니다. `deck-design` 플러그인과 같은 구조(mindset / build)입니다.

## 언제 어느 것을

| 상황 | 스킬 |
|---|---|
| 포스팅은 있는데 이미지를 붙일지, 무엇을 그릴지 정하는 단계 | **infographic-mindset** (이미지가 필요한가 → 도식 고르기 → ASCII 목업) |
| 목업이 승인됐고 PNG를 만들어야 함 | **infographic-build** (템플릿 복사 → 렌더 → 린트 → 직접 보기 → 결함표) |
| 이미 만든 이미지가 "글자가 너무 많다 / 작은 글자가 안 보인다"는 피드백을 받음 | **infographic-build** `scripts/lint.py` 로 수치 확인 후 **mindset** 의 예산·타입 스케일로 수정 |
| 참고 이미지의 색을 그대로 쓰고 싶음 | **infographic-build** `scripts/sample_colors.py` 로 팔레트 추출 → `tokens.css` 교체 |

## 설계 도식 4종

실제로 게시된 이미지에서 뽑은 레이아웃입니다. 메시지가 무엇으로 이루어졌는지로 고릅니다.

| 도식 | 메시지의 재료 | 캔버스 | 예시 |
|---|---|---|---|
| **A · 개념도·구조도 2단** | 비기술·기술 독자가 같이 알아봐야 하는 아키텍처. 변형: 두 흐름이 모양으로 갈리는 짧은 주장(주장을 헤드라인으로) | 1200×800 가로 | ![A](skills/infographic-build/examples/out/scheme-a.png) |
| **B · 질문 + 측정 카드 + 막대** | 직접 잰 숫자 | 1080×1350 세로 | ![B](skills/infographic-build/examples/out/scheme-b.png) |
| **C · 긴장 헤드라인 + 구조 비교 + 실루엣 대응** | 두 접근을 비교하는 주장과 실제 사례 | 1080×1350 세로 | ![C](skills/infographic-build/examples/out/scheme-c.png) |
| **D · 정의 패널 + 대입** | 한쪽의 새 규칙에 다른 쪽의 틀을 대입하는 글, 독자가 양쪽을 모두 모를 때 | 1080×1350 세로 | ![D](skills/infographic-build/examples/out/scheme-d.png) |

자세한 띠 구성과 규칙: [skills/infographic-mindset/reference/schemes.md](skills/infographic-mindset/reference/schemes.md)

## 작업 순서

1. **이미지가 필요한지 판단** — 본문이 잘려도 남아야 할 한 문장이 있는가, 모양으로 보여줄 구조·숫자가 있는가.
2. **도식 선택과 ASCII 목업** — 띠 단위로 문구까지 적어 승인받습니다. 승인 전에는 HTML을 쓰지 않습니다.
3. **템플릿 복사 → HTML 작성** — 색과 크기는 `tokens.css` 만 씁니다. SVG 도형은 `base.css` 의 `s-*` 클래스를 씁니다.
4. **렌더 → 린트 → 직접 보기** — `render.py` 가 PNG 와 보고서(글자 수, 최소 크기, 색, 넘침, 글자마다 뒤에 깔린 색과의 대비, 도형 안 글자의 여백)를 만들고 `lint.py` 가 판정합니다. 대비(contrast, 글자색과 배경색의 밝기 차이)는 웹 접근성 표준 WCAG 기준(보통 글자 4.5:1, 큰 글자 3:1)이고, 도형 안 글자가 가장자리를 넘으면 FAIL 입니다. 통과해도 PNG 를 열어 봅니다. `--phone` 은 폰 피드 폭(390px)으로 줄인 그림을 같이 만듭니다. 이 크기에서도 메시지 한 줄과 도형이 읽혀야 합니다. `--bands` 로 띠마다 확대 PNG 를 같이 만들면 줄 끝에서 갈린 단어처럼 작은 결함이 보입니다. 화살촉이 떨어지거나 상자가 겹치는 결함은 숫자로 안 잡힙니다.
5. **문장 읽기 점검** — `--outline` 이 글을 읽는 순서대로 뽑아 줍니다. 두 출처를 모르는 사람의 눈으로 읽으며 이름을 쓰기 전에 정의했는지, 제목과 판정에 주어가 있는지 등 mindset 의 규칙을 확인합니다. 첫 실제 포스팅에서는 린트가 통과한 뒤에도 수정 대부분이 이 단계에서 나왔습니다.
6. **결함표 대조 → 재렌더** — [reference/defects.md](skills/infographic-build/reference/defects.md) 의 18가지를 확인합니다.
7. **대체 텍스트(alt text)** — 화면 낭독기가 그림 대신 읽는 글입니다. 메시지와 도형이 보여 주는 구조를 한두 문장, 120자 이내로 `alt.txt` 에 써서 PNG 옆에 둡니다. LinkedIn 에서는 이미지를 첨부한 뒤 "Alt text" 에 붙여 넣습니다.

본문은 이미지와 같은 순서(질문, 답, 근거)로 쓰고, 질문·답·결론 세 문장만 이미지와 똑같이 둡니다. 나머지는 이미지가 *무엇*을, 본문이 *왜와 어떻게*와 링크를 맡습니다.

```bash
cd skills/infographic-build
cp templates/scheme-c-structure-compare.html /path/to/post/my-image.html   # tokens.css, base.css 도 같이 복사
python3 scripts/render.py /path/to/post/my-image.html /path/to/post/my-image.png --bands --outline --phone   # 1080x1350, 2배, 띠별 PNG, 읽는 순서 출력, 폰 크기 미리보기
python3 scripts/lint.py /path/to/post/my-image.report.json --source /path/to/post/my-image.html --budget 650 --alt /path/to/post/alt.txt   # 예산: 도식 A 400 · B 450 · C 650 · D 950
```

가로형(도식 A)은 `--width 1200 --height 800` 으로 렌더합니다.

## 필요한 환경

- Python 3 + `playwright` (Chromium 포함: `python3 -m playwright install chromium`). 스크립트는 `python3` 로 실행합니다. `python3 -I` 는 사용자 site-packages 를 못 봐서 playwright 를 찾지 못합니다.
- 한글 폰트 `Noto Sans CJK KR` (Linux: `fonts-noto-cjk`). 없으면 토큰의 `--font` 를 바꿉니다.
- Pillow 는 필요 없습니다. 색 추출도 Chromium 캔버스로 합니다.

## 설치

```
/plugin install infographic-design --marketplace gonsoomoon-ml/claude-extensions
```

(Claude Code 2.1.275 이전 버전은 `/plugin marketplace add gonsoomoon-ml/claude-extensions` 후 `/plugin install infographic-design@gonsoomoon-extensions`.)

## 기원

2026-10-24, "싱글 vs 멀티 에이전트" LinkedIn 포스팅의 첨부 이미지를 만들면서 정리했습니다. 글자 카드 위주의 1차안이 "일반적인 인포그래픽 기준에 맞는가"라는 질문에 흐림 테스트를 통과하지 못해 구조 그림으로 바꿨고, 작은 글자가 연회색이라 안 보인다는 피드백으로 색 규칙이 생겼습니다. 그 과정에서 실제로 겪은 결함이 [defects.md](skills/infographic-build/reference/defects.md) 에, 스킬 없이 만든 기준선과 스킬을 적용한 결과의 비교가 [lessons.md](skills/infographic-mindset/lessons.md) 에 있습니다.

2026-11-06, Deep Insight 2편 포스팅(Anthropic 의 컨텍스트 엔지니어링 새 규칙에 4계층을 대입한 글)을 이 플러그인으로 만들면서 0.2.0 이 나왔습니다. 독자가 양쪽 틀을 모두 몰라 도식 C 에서 시작한 이미지가 정의 패널 중심의 도식 D 로 바뀌었고, 린트를 통과한 뒤의 수정 대부분이 문장 문제여서 읽기 점검 규칙이 생겼습니다. 기록은 [lessons.md](skills/infographic-mindset/lessons.md) 에 있습니다.

2026-11-29, 세 번째 포스팅을 만든 뒤 인포그래픽 모범 사례를 조사해 플러그인과 대조하면서 0.3.0 이 나왔습니다. 접근성과 폰 화면 확인이 빠져 있었습니다. 글자 대비 검사를 넣자 템플릿 4종 모두에서 작은 강조색 글자가 기준에 못 미쳤고(3.15~3.85:1), 그래서 강조색 글자는 큰 글자에만 쓰는 규칙이 생겼습니다. 도형 안 글자 맞춤 검사, 대체 텍스트, 폰 크기 미리보기, 도식 A 의 주장 헤드라인 변형도 이때 들어왔습니다. 기록은 [lessons.md](skills/infographic-mindset/lessons.md) 에 있습니다.
