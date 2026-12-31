# demo-video

웹 UI와 터미널의 시연 영상을 대본, 녹화, 자막, 내레이션(음성), 하이라이트 릴 순서로 만드는 스킬입니다. 링크드인 게시용 시연 영상을 만들면서 정리한 절차와 스크립트를 한 플러그인으로 묶었습니다. AWS 전용은 아니며 GUI 없는 리눅스 서버에서 Playwright와 ffmpeg만으로 돕니다. 터미널 CLI(Claude Code 등)도 브라우저 터미널(ttyd)을 거쳐 같은 카메라로 찍습니다. 자막이 가리키는 곳에 빨간 강조 상자(highlight box)를 그리고, 음성을 합성해 내레이션 릴(narrated reel)을 만들고, 만든 릴을 검사하는 도구도 있습니다.

[![이 플러그인으로 만든 내레이션 시연 영상](https://img.youtube.com/vi/cp0YKgAmrxM/maxresdefault.jpg)](https://youtu.be/cp0YKgAmrxM)

이 플러그인으로 만든 시연 영상입니다(15분 16초, 한국어 내레이션, YouTube). 웹 화면과 Claude Code 터미널 장면, 확대, 자막, 강조 상자, 내레이션이 모두 들어 있습니다.

## 스킬 세 개

| 만들 것 | 스킬 | 화면 | 목소리 |
|---|---|---|---|
| 제품이나 기능을 보여 주는 시연 영상 | [recording-demo-videos](skills/recording-demo-videos/SKILL.md) | 웹 화면이나 터미널을 녹화합니다 | 없거나, Amazon Polly로 합성한 음성 |
| 생각, 블로그 글, 보고서를 풀어 주는 설명 영상 | [making-explainer-videos](skills/making-explainer-videos/SKILL.md) | 말에 맞춰 움직이는 그림을 그립니다 | 만드는 사람이 직접 녹음한 목소리 |
| 설명 영상에 들어가는 3D 장면, 또는 글에 넣는 3D 그림 한 장 | [building-3d-scenes](skills/building-3d-scenes/SKILL.md) | Blender로 입체 그림을 만듭니다 | 없음 (설명 영상 스킬이 맡습니다) |

바로 아래의 [준비](#준비)부터 [요구 사항](#요구-사항)까지는 시연 영상의 설명입니다. 나머지 둘은 [설명 영상](#설명-영상)과 [3D 장면](#3d-장면)에 따로 적었습니다.

## 준비

### 찍을 대상

브라우저로 열 수 있는 웹 페이지면 무엇이든 찍습니다. 아래 예시의 `http://localhost:3000`은 React나 Next.js 개발 서버가 흔히 쓰는 주소일 뿐입니다.

- 직접 개발 중인 웹 앱: `http://localhost:3000`, `http://localhost:8080` 같은 개발 서버
- 배포된 사이트: `https://myapp.example.com` 같은 공개 주소
- 사내 대시보드나 관리 화면: 로그인이 필요하면 스토리보드에 로그인 단계를 넣습니다
- 터미널 CLI(Claude Code 등): ttyd로 브라우저에 띄워 찍습니다([터미널 장면](#터미널-장면-ttyd))
- 직접 찍은 화면 녹화(.mov): 녹화 없이 자막만 넣습니다

`localhost`는 Claude Code가 도는 컴퓨터를 가리킵니다. Claude Code를 원격 리눅스 서버에서 쓰면 앱도 그 서버에서 띄우거나 배포된 주소를 씁니다. 서버에서는 노트북의 `localhost`를 열 수 없습니다.

### 필요한 것

녹화, 편집, 카드, 검사 스크립트는 모두 플러그인에 들어 있습니다. 플러그인 밖에서 갖출 것은 다음과 같고, 설치 명령은 [요구 사항](#요구-사항)에 있습니다.

| 항목 | 언제 | 내용 |
|---|---|---|
| 찍을 앱 | 항상 | 위의 주소에서 돌고 있어야 합니다 |
| 리눅스 | 항상 | GUI 없는 리눅스 서버에서 돕니다 |
| `node`, `python3`, `ffmpeg` | 항상 | 녹화는 node, 편집과 카드는 python3와 ffmpeg로 합니다 |
| 한글 글꼴(`fonts-nanum`), Pillow | 항상 | 자막과 카드를 그립니다 |
| Playwright와 Chromium | 녹화할 때 | 플러그인에 들어 있지 않습니다. 설치한 폴더를 `--playwright-root`로 알려 줍니다 |
| AWS CLI와 `polly:SynthesizeSpeech` 권한 | 내레이션을 넣을 때 | 음성 합성에만 씁니다. mp3가 이미 있으면 필요 없습니다 |
| ttyd | 터미널을 찍을 때 | 셸을 브라우저에 띄웁니다 |

영상마다 새로 쓰는 파일(스토리보드 `storyboard.mjs`, 자막 대본 `scripts/<장면>.json`, 카드 문구 `cards.json`, 릴 매니페스트 `reel.json`, 내레이션 `lines.json`)은 Claude Code가 스킬의 절차를 따라 씁니다.

## 빠른 시작

설치한 뒤 Claude Code에 이렇게 말하면 스킬이 대본부터 릴까지 순서대로 진행합니다.

```
http://localhost:3000 의 데모 영상 만들어줘. 기능 세 가지를 2분 안에 보여 줘
```

스크립트를 직접 돌릴 때는 녹화 한 번, 클립 한 번, 릴 한 번이면 영상 하나가 나옵니다. `S`는 스킬 폴더(`plugins/demo-video/skills/recording-demo-videos`)입니다.

```bash
cp $S/scripts/storyboard.example.mjs storyboard.mjs     # 선택자를 앱에 맞게 고칩니다
node $S/scripts/record_demo.mjs --url http://localhost:3000 --storyboard ./storyboard.mjs \
  --name demo --out raw --playwright-root <dir>          # raw/demo.webm + raw/demo.camlog.json
python3 $S/scripts/edit_demo.py clip raw/demo.webm --script scripts/demo.json   # clips/demo.mp4
python3 $S/scripts/edit_demo.py reel reel.json --out reel.mp4
```

자막 대본(`scripts/demo.json`)은 카메라 로그의 샷(`shot:<키>`)이나 누르기(`rec.tap(…, { key: 'play' })`는 `tap:play`)에 자막을 겁니다. 릴 매니페스트(`reel.json`)는 클립을 순서대로 적습니다.

```json
{"title": "할 일을 한 번에 정리합니다", "subtitle": "할 일 앱", "beats": [
  {"at": "shot:hero", "offset": 4, "text": "첫 화면에서 오늘 할 일을 봅니다", "dur": 3},
  {"at": "tap:play", "text": "버튼 하나로 정리를 시작합니다"}
]}
```

```json
{"fade": 0.4, "segments": [{"file": "clips/demo.mp4"}]}
```

간지 카드, 대기 구간 빨리 감기, 강조 상자, 내레이션은 아래 표의 단계를 하나씩 더하면 됩니다.

## 무엇을 만드나

| 단계 | 도구 | 산출물 |
|---|---|---|
| 대본 | `references/script.md` 순서로 직접 작성 | 인트로 카드(전달하는 메시지, 간지 카드가 있으면 3초 제목만), 챕터와 간지 카드, 챕터별 자막(그 화면의 간결한 요약, 합니다체 45자 이내), 정리 카드(take home messages) |
| 녹화 | `node scripts/record_demo.mjs --url … --storyboard storyboard.mjs` | `raw/<stem>.webm` + `raw/<stem>.camlog.json` + `raw/<stem>.frametext.txt`(샷마다 프레임에 보인 글). 기본 1920x1080, 한 화면에 다 들어오는 UI는 `--layout 1280x720`으로 1.5배 확대 녹화. 누르는 곳(`rec.tap`)에는 움직이는 포인터와 누름 표시가 찍히고, 실제 마우스로 누릅니다. `--no-pointer`는 예전처럼 포인터 없이 찍습니다 |
| 작성용 표 | `python3 scripts/check_demo.py brief raw/<stem>.webm --out brief/<stem>/` | `brief.json`과 스틸. 샷마다(자막 스크립트를 `--script`로 주면 자막마다) 프레임의 글, 길이, 내레이션 글자 수 기준, 화면이 아직 움직이는지를 한 줄로 담습니다. 자막과 내레이션은 이 표를 보고 씁니다 |
| 클립 | `python3 scripts/edit_demo.py clip raw/<stem>.webm --script scripts/<stem>.json` | `clips/<stem>.mp4` 1080p30, 타이틀 카드와 자막(흰 굵은 글씨 + 파란 상자 한 가지), 기본 1.25배속, 대기 구간은 `speed: 4`. 스크립트에 `"captions": "large"`를 쓰면 폰에서 읽히는 큰 자막(44px, 두 줄까지). 글이나 포인터를 가리는 자막은 자를 때 한 줄씩 알려 줍니다 |
| 카드 | `python3 scripts/make_cards.py cards.json --out clips` | 인트로, 간지, 정리 카드 mp4와 PNG 미리보기 |
| 릴 | `python3 scripts/edit_demo.py reel reel.json --out reel.mp4` | 인트로 카드, 챕터, 정리 카드 순서의 한 영상. 이어 붙인 뒤 한 번 더 재인코딩한 단일 스트림(High 4.1, 3 Mbit/s 상한) 파일 하나 |
| 음성 | `python3 scripts/edit_demo.py voice lines.json --out voice/` | 줄마다 mp3 하나(Amazon Polly)와 `voice.json`. 바뀌지 않은 줄은 다시 합성하지 않습니다 |
| 내레이션 릴 | 같은 `reel` 명령, 매니페스트 구간에 `voice`, `voice_at`, `group`, 그림 구간(`image`, `seconds`) | 목소리가 끝날 때까지 구간의 마지막 장면을 붙들어 두고, -16 LUFS로 맞춘 음성 트랙 하나(true peak 상한 때문에 한 번의 이득으로 못 미치면 1.5 LU 안까지)와 `reel.voice.json`(잰 시각) |
| 검사 | `python3 scripts/check_demo.py` 의 `audit`, `boxes`, `sheet` | 소리와 계획 비교(`audit`), 상자 아래 화면 측정(`boxes`), 목소리마다 한 줄씩 담고 소리까지 넣은 `review.html` 한 파일(`sheet`). 음성이 자막을 거의 그대로 읽는 줄은 `reads_caption`으로 표시합니다 |
| 자막 검사 | `python3 scripts/check_demo.py captions scripts/<stem>.json --raw raw/<stem>.webm --out captions/<stem>.json` | 자막마다 그 상자 밑에 글이 얼마나 있는지, 화면이 바뀌는지, 포인터나 누른 요소가 있는지를 지금 자리와 반대쪽 자리에서 잽니다. 자막을 옮기지는 않습니다. 클립을 자를 때도 재서 `<클립>.flags.json`에 남기고(상자 포함), 릴이 경고 수에 셉니다 |
| 장면별 검토 | `python3 scripts/check_demo.py review reel.mp4 --plan reel.voice.json --out review/ --lines lines.json [--marks marks.json]` | 장면마다 스틸(터미널 장면은 세 장), 아래 노란 띠(장면 번호, 이름, 시각), 위치 글자 배지, 메모 표(`notes.md`). 글을 복사해 붙일 수 없는 사람과 한 장면씩 보고 끝에 한꺼번에 고칠 때 씁니다([references/review.md](skills/recording-demo-videos/references/review.md)) |
| 단계 그림 | 릴의 `"steps"` 조각 | 시퀀스 그림처럼 한 단계씩 쌓이는 그림 여러 장과 문장 여러 개를 짝지어, 단계마다 그 문장이 끝날 때까지 두고 다음 그림으로 0.25초 동안 녹아들게 넘깁니다 |
| 음성 자막 파일 | `python3 scripts/edit_demo.py subtitles reel.voice.json --lines lines.json --out reel.srt` | 내레이션을 문장마다 한 칸으로 담은 `.srt`. 릴을 다시 만들지 않고 릴의 계획 파일에서 냅니다 |

카메라는 브라우저 안에서 `body`에 CSS `transform`을 걸어 움직입니다. 녹화된 영상을 나중에 잘라 확대하면 흐려지지만, 페이지 안에서 확대하면 글자가 그 크기로 다시 그려져 2배까지 선명합니다. `--layout 1280x720`도 같은 이유로 `html { zoom }`을 씁니다.

직접 찍은 화면 녹화(.mov)도 같은 `clip`/`reel` 명령으로 자막을 넣습니다. 이때 자막의 `at`은 원본의 초 단위 시각입니다.

## 자막, 음성, 자막 파일의 역할

세 가지 글은 맡은 일이 다르고, 같은 말을 할 필요가 없습니다.

| 글 | 누가 받나 | 맡는 일 |
|---|---|---|
| 자막(화면에 박힌 글) | 모두. 소리를 켠 사람도 끈 사람도 | 그 화면의 간결한 요약 |
| 음성 | 소리를 켠 사람 | 같은 화면을 더 길게 풀어 말합니다. 자막을 읽어 주지 않습니다 |
| 음성 자막 파일(`.srt`) | 못 듣는 사람, 다른 언어로 보는 사람 | 음성을 글로 옮긴 것. 보는 사람이 켭니다 |

- 자막의 자리는 아래가 기본이고 스크립트의 `"pos": "top"`으로 올립니다. 도구는 무엇을 가리는지 알려 줄 뿐 자막을 옮기지 않습니다. 자리를 골라 주는 규칙을 만들어 완성된 영상의 자막 60개에 견줘 봤는데, 사람이 정한 자리와 너무 자주 어긋나 넣지 않았습니다.
- 큰 자막(`"captions": "large"`)은 상자가 커져 화면을 더 덮습니다. 영상 한 벌은 같은 모습으로 자릅니다.

## 강조 상자, 붙든 자막, 내레이션

- 자막 하나에 `"box"`를 주면 그 자막이 보이는 동안 빨간 테두리(8 px, 바깥에 어두운 선 2 px)가 화면 위에 그려집니다. 좌표 `[x, y, w, h]`나 녹화기가 카메라 로그에 적은 사각형(`"shot:<키>"`, `"mark:<키>"`)을 씁니다. 화면은 건드리지 않습니다.
- 녹화기는 `focus`와 `region` 샷의 사각형을 카메라 로그에 적고, `rec.mark(키, 선택자, 라벨)`(터미널은 `markRows`)로 카메라를 움직이지 않고 자리만 적습니다.
- `"hold": true`는 마지막 자막을 클립 끝까지 붙들고, `"box_dur"`는 상자만 먼저 끝냅니다. 카메라가 움직이는 동안(샷의 시각부터 카메라가 멈출 때까지, 기본 1.4초) 상자가 보이면 자막이 무엇에 걸려 있든 클립 단계가 ffmpeg 전에 멈추고, 카메라가 멈추는 시각을 알려 줍니다. 상자가 움직임 중에 시작하면 상자를 그 뒤에 띄우는 `"box_delay"` 값을 알려 주고, 자막이 카메라가 멈추기 전에 끝나 그 값이 들어갈 자리가 없으면 자막을 더 뒤에 걸거나 길게 하라고 알려 줍니다. 움직임이 상자가 보이는 도중에 시작하면 자막(`"box_dur"`가 있으면 그것)을 짧게 하거나 상자를 옮기라고 알려 주고, 자막이 끝나기 전에 시간이 남으면 `"box_delay"` 값도 알려 줍니다.
- 내레이션은 줄마다 합성하고, 릴이 그 길이를 재서 화면이 목소리를 앞지르지 않게 마지막 장면을 붙듭니다. 카드는 페이드가 영상에 구워져 있어 붙들면 검게 변하므로, 목소리가 있는 카드는 그림 구간으로 넣습니다.
- 검사는 소리가 어디 있고 얼마나 큰지만 압니다. 발음이 좋은지는 듣지 못하니 `review.html`을 사람이 듣습니다.

절차, 필드, 기본값, 한계는 [references/voice-and-highlight.md](skills/recording-demo-videos/references/voice-and-highlight.md)에 있습니다.

## 터미널 장면 (ttyd)

CLI 를 찍을 때는 셸을 ttyd 로 브라우저에 띄우고 같은 녹화기를 씁니다. 반드시 루프백에만 묶습니다(`-i lo`). 데비안 패키지는 7681 에 시스템 로그인 프롬프트 서비스를 함께 켜니 끕니다.

```bash
sudo apt install ttyd && sudo systemctl disable --now ttyd
ttyd -i lo -p 7681 -W bash                       # 또는 docker exec -it <container> bash
node scripts/record_demo.mjs --url http://127.0.0.1:7681 --storyboard ./storyboard.mjs --name cli
```

스토리보드에서 `scripts/term.mjs` 를 가져다 씁니다(`scripts/terminal.example.mjs` 참고). `openTerminal(page, url, { fontSize: 28, cols: 100 })` 이 xterm 을 DOM 렌더러로 바꾸고(확대해도 선명), 한글 고정폭 글꼴을 지정하고, 글리프 폭을 재서 열 수를 맞추며, TUI 대화 상자가 아래쪽에 그려져도 확대 안에 들어오도록 열 수를 줄입니다. 한글은 `paste()` 로 넣고(키 입력은 한글을 떨굼), `waitFor()`/`waitPrompt()` 로 화면 글을 기다리고, `zoomRows()` 로 두 문구 사이의 줄들을 확대합니다. 1.8.0: xterm 5(ttyd 1.7.x)에서도 열리고, `lineHeight`와 `padLeft`로 줄 사이와 왼쪽에 여백을 둡니다. `rowBoxes()`는 한 줄에 상자 하나를 옆 줄에 닿지 않게 재 주고, `sideNotes()`는 줄 옆에 번호나 건수를 씁니다. 위쪽 자막이 터미널의 명령 줄을 가리면 스크립트에 `"top_y": 24`를 씁니다.

## 요구 사항

```bash
sudo apt install ffmpeg fonts-nanum        # 한국어 자막 글꼴
pip install pillow                         # 카드 렌더링, check_demo.py
mkdir pw && cd pw && npm i playwright && npx playwright install chromium   # 앱 저장소에 playwright가 없을 때
```

`--playwright-root <dir>`는 `node_modules/playwright`가 있는 아무 디렉터리면 됩니다.

음성 합성(`edit_demo.py voice`)에만 AWS CLI와 `polly:SynthesizeSpeech` 권한이 필요합니다. 플러그인에서 AWS를 부르는 곳은 여기뿐이고, 합성한 mp3나 직접 녹음한 파일이 이미 있으면 AWS 없이 릴을 만들 수 있습니다. 음성, 엔진, 언어, 리전은 옵션입니다(`--voice`, `--engine`, `--language`, `--region`).

## 설명 영상

대본을 먼저 정하고, 목소리의 길이를 재고, 단어가 들리는 시각에 맞춰 그림을 움직입니다. 그림을 먼저 그려 목소리에 맞춰 늘리면 말하는 동안 화면이 멈춥니다.

그림은 평면(2D)으로 그립니다. 입체 그림이 더 잘 맞는 장면은 [3D 장면](#3d-장면) 스킬이 만들고, 그 위에 이 스킬이 글과 이름표를 얹습니다. 한 영상에 두 가지를 섞어도 됩니다.

```
이 블로그 글을 3분짜리 설명 영상으로 만들어줘. 목소리는 내가 녹음할게
```

| 단계 | 도구 | 하는 일 |
|---|---|---|
| 길이 | `timing.py` | 줄마다 길이를 재고 단어의 시각을 적습니다. 녹음 전에는 글자 수로 어림하므로 녹음하지 않고도 그림을 먼저 그릴 수 있습니다 |
| 그림 | `draw.py` | 장면을 Chrome에서 한 장씩 그립니다. `--sheet`는 여러 순간을 한 장에 모으고, `--check`는 겹치거나 가려진 글, 화면 밖으로 나간 글, 작은 글, 대본에 없는 숫자, 말하는 동안 2초 넘게 새것이 나오지 않는 곳을 찾습니다. 통과하더라도 아직 눈으로 보지 않은 장면이 있으면 알려 줍니다 |
| 녹음 | `record.py` | 대본을 한 줄씩 보여 주는 녹음 화면을 엽니다. 녹음은 그 컴퓨터의 폴더에만 저장합니다 |
| 다듬기 | `voice.py`, `align.py` | 잡음과 앞뒤의 빈 소리를 줄이고, 단어마다 시각을 잽니다. 단어의 시각을 재는 `align.py`는 Apple 칩 Mac에서만 돌고, 다른 컴퓨터에서는 건너뜁니다 |
| 합치기 | `join.py` | 영상(MP4)과 자막 파일(SRT)을 만듭니다. 음악은 말이 없는 장면에만 넣습니다 |
| 검사 | `check_film.py` | 말하는 동안 화면이 멈춘 곳, 빈 마지막 화면, 긴 침묵, 제자리에 없는 목소리를 찾습니다 |

목소리 없이 바로 돌려 볼 수 있는 33초짜리 [예시](skills/making-explainer-videos/examples/one-skill)가 있습니다. `S2`는 이 스킬의 폴더입니다.

```bash
cp -r $S2/examples/one-skill my-film && cd my-film
python3 $S2/scripts/timing.py && python3 $S2/scripts/draw.py && python3 $S2/scripts/join.py --silent
```

같은 메모로 30초 안팎의 영상을 만드는 과제를 Claude, Gemini, GPT 모델 두 개씩으로 시험했고, 여섯 모델 모두 이 스킬 하나로 영상을 끝까지 만들었습니다. 그 과정에서 찾은 흠과 고친 규칙은 [lessons.md](skills/making-explainer-videos/lessons.md)에 있습니다. 다른 AI 도구에 설치하는 방법은 [저장소 첫 화면](../../README.md#다른-ai-도구에서-쓰기)에 있습니다.

Python 3.9 이상, `ffmpeg`, Chrome이 필요하고, 파이썬 꾸러미는 `python3 -m pip install playwright pillow`로 설치합니다. macOS, 리눅스, 윈도우 가운데 직접 돌려 본 것은 macOS입니다. 소리가 자연스러운지는 도구가 듣지 못하므로 사람이 끝까지 한 번 봅니다.

## 3D 장면

![닫힌 차단기 앞에 선 방문자의 차와, 안쪽에서 허가서를 두고 기다리는 직원, 회사 건물을 그린 3D 그림](skills/building-3d-scenes/examples/gate.jpg)

장소, 길, 부품이 있는 물건처럼 눈에 보이는 이야기를 입체 그림으로 만듭니다. 위 그림은 짧은 [예시 파일](skills/building-3d-scenes/examples/gate.py) 하나로 만들었습니다. 그림은 무료 3D 프로그램 [Blender](https://www.blender.org/download/)가 그립니다. Blender의 사용법을 몰라도 되고, 창을 열 일도 없습니다.

```
방문자가 정문에서 허가를 받고 들어오는 과정을 3D 영상으로 만들어줘
이 블로그 글의 첫 그림을 3D로 만들어줘
```

| 하는 일 | 명령 | 결과 |
|---|---|---|
| Blender 찾기 | `scene3d.py --blender` | 컴퓨터에 있는 Blender를 찾습니다. 없으면 설치하는 방법을 보여 줍니다 |
| 흠 찾기 | `scene3d.py s01 --check` | 공중에 뜬 것, 땅에 묻힌 것, 서로 뚫고 지나가는 것, 갑자기 자리를 옮기는 것, 다른 것에 가려진 것, 상자뿐이라 알아볼 수 없는 것, 머리만 보이는 짧은 화살표를 그리기 전에 알려 줍니다 |
| 훑어보기 | `scene3d.py s01 --sheet 12` | 장면의 여러 순간을 그림 한 장에 모읍니다 |
| 미리 보기 | `scene3d.py s01 --preview` | 작은 그림으로 빨리 만듭니다. 이 위에서 글과 이름표의 자리를 잡습니다 |
| 완성 | `scene3d.py` | 바뀐 3D 장면을 모두 제 크기로 그립니다 |
| 그림 한 장 | `scene3d.py gate.py --still gate.png` | 그림과, 이름표를 붙일 자리를 적은 파일을 만들고, 그림에서 찾은 흠도 알려 줍니다 |

사람, 로봇, 건물, 차, 정문, 책상, 선반, 노트북, 휴대폰, 달력, 목록 판, 서류처럼 자주 쓰는 물건은 미리 들어 있습니다. 없는 물건은 상자, 원통, 공 같은 기본 모양을 모아 만듭니다. 움직임은 설명 영상의 단어에 겁니다. 이름표는 움직이는 물건을 따라가고, 물건이 가려지면 검사가 알려 줍니다.

제 크기(1920x1080) 그림 한 장에 약 0.4초, 12.7초짜리 예시 장면에 104초가 걸렸습니다(2026-12-26, MacBook Air M5). 같은 그림이 이어지는 구간은 한 번만 그립니다. 그래픽 칩을 쓸 수 없는 컴퓨터에서는 한 장에 20초 안팎이 걸립니다.

3D 그림 한 장과 20초 안팎의 3D 영상을 만드는 과제를 Claude, Gemini, GPT 모델 두 개씩으로 시험했고, 여섯 모델 모두 이 스킬 하나로 끝까지 만들었습니다. 상위 모델은 물건을 직접 만들어 채우고, 가벼운 모델은 미리 만들어 둔 물건을 주로 씁니다. 모델별 결과와 고친 점은 [lessons.md](skills/building-3d-scenes/lessons.md)에 있습니다. OpenAI Codex에는 그림을 만드는 스킬이 따로 들어 있어서 시험 중 한 번은 그 스킬을 골랐습니다. 요청에 `$building-3d-scenes`라고 적으니 이 스킬을 썼습니다.

설명 영상 스킬과 나눈 이유는 Blender가 큰 프로그램이고, 평면 그림만 쓰는 영상에는 필요 없기 때문입니다. 직접 돌려 본 것은 macOS이고, 리눅스와 윈도우에서는 아직 돌려 보지 않았습니다.

이미지 한 장을 3D로 만들고 그 안의 캐릭터가 녹음한 목소리로 말하는 8~30초 인사, 초대, 감사 영상은 [talking-character-video](../talking-character-video/README.md) 플러그인이 만듭니다.

## 설치

```
/plugin marketplace add gonsoomoon-ml/claude-extensions
/plugin install demo-video@gonsoomoon-extensions
```

스킬만 쓸 때:

```bash
ln -s "$PWD/claude-extensions/plugins/demo-video/skills/recording-demo-videos" ~/.claude/skills/recording-demo-videos
```

## 문서

- [SKILL.md](skills/recording-demo-videos/SKILL.md): 9단계 파이프라인, 터미널 장면, 빠른 참조, 흔한 실수
- [references/script.md](skills/recording-demo-videos/references/script.md): 인트로 카드, 챕터와 간지, 자막 문장 규칙, 정리 카드, `cards.json` 형식
- [references/reel-manifest.md](skills/recording-demo-videos/references/reel-manifest.md): 릴 매니페스트 형식, 구간별 `fade_in`/`fade_out`, 단일 스트림 재인코딩, 내레이션 릴의 필드
- [references/review.md](skills/recording-demo-videos/references/review.md): 사용자와 장면별 검토(스틸과 배지, 메모, 에이전트가 직접 볼 것), 단계 그림과 터미널 줄 상자
- [references/voice-and-highlight.md](skills/recording-demo-videos/references/voice-and-highlight.md): 강조 상자와 붙든 자막, 녹화에서 쓰기(프레임의 글, `brief`의 줄과 글자 수 기준), `voice`, 내레이션 릴의 일정 규칙, `check_demo.py`의 `audit`, `boxes`, `sheet`, 검사가 못 보는 것
- [references/pointer.md](skills/recording-demo-videos/references/pointer.md): 포인터와 누르기(`rec.tap`, `rec.hover`, `--no-pointer`), 일반 웹사이트에서의 카메라(긴 페이지, 페이지 안 이동 링크, 다른 페이지로 가는 링크, 새 탭, 대화 상자), 예전 스토리보드를 다시 찍을 때 달라지는 것
- `scripts/storyboard.example.mjs`: 웹 UI 스토리보드 예시(고정 대기와 이벤트 감지 루프)
- `scripts/terminal.example.mjs` + `scripts/term.mjs`: 터미널 스토리보드 예시와 도우미
- 설명 영상: [SKILL.md](skills/making-explainer-videos/SKILL.md)(10단계와 규칙), [references/scenes.md](skills/making-explainer-videos/references/scenes.md)(장면 쓰는 법), [references/voice.md](skills/making-explainer-videos/references/voice.md)(녹음 안내), [lessons.md](skills/making-explainer-videos/lessons.md)(규칙이 나온 작업)
- 3D 장면: [SKILL.md](skills/building-3d-scenes/SKILL.md)(8단계와 규칙), [references/objects.md](skills/building-3d-scenes/references/objects.md)(물건과 색), [references/motion.md](skills/building-3d-scenes/references/motion.md)(움직임과 카메라), [lessons.md](skills/building-3d-scenes/lessons.md)(규칙이 나온 작업)

## 테스트

```bash
cd plugins/demo-video && python3 -m pytest tests -q
PLAYWRIGHT_ROOT=<node_modules/playwright가 있는 디렉터리> python3 -m pytest tests -q   # --layout 녹화 스모크 테스트 포함
```

ffmpeg가 있어야 합니다. 앵커 계산, 기본 배속, 구간별 페이드, 해상도 검사, 임시 파일 정리, 상자와 붙든 자막, 음성 합성(가짜 `aws`를 PATH 앞에 두고 AWS는 부르지 않음), 내레이션 릴과 검사, 프레임의 글과 작성용 표(`brief`), 포인터와 누르기(`PLAYWRIGHT_ROOT`가 있을 때), 문서 규칙을 확인합니다. 설명 영상의 테스트는 `tests/test_explainer_*.py`이고, 그림과 녹음 화면은 파이썬용 `playwright`가 있을 때 실제 브라우저로 확인합니다. 3D 장면의 테스트는 `tests/test_3d_*.py`이고, 장면을 만들고 검사하는 `test_3d_scenes.py`는 Blender가 있을 때만 돕니다.

## 출처

hi-space 의 [hi-aws-skills](https://github.com/hi-space/hi-aws-skills) `plugins/demo-video-recorder` 1.2.0(커밋 `c8ad5bb`, MIT)을 가져와 이름만 `demo-video` 로 바꾼 것입니다. 원 저작권 표시는 `LICENSE` 에 그대로 두었습니다. 버전마다 고친 내용과 그 기능이 나온 작업은 [CHANGELOG.md](CHANGELOG.md)에 있습니다.

- 1.2.0 (2026-11-09): 원본 그대로 가져왔습니다.
- 1.3.0 (2026-11-09): 자막 한 가지 모양, 단일 스트림 릴, 한글 글꼴 폴백, 터미널 장면(`term.mjs`)을 넣었습니다.
- 1.4.0 (2026-11-24): 강조 상자, 붙든 자막, 내레이션 릴, 검사(`check_demo.py`)를 넣었습니다.
- 1.5.0 (2026-11-28): 녹화가 프레임의 글을 남기고, 그 글과 스틸로 자막과 내레이션을 쓰는 표(`brief`)를 넣었습니다.
- 1.6.0 (2026-11-28): 누르는 것이 보이게 포인터와 누름 표시를 넣고, 실제 마우스로 누르게 했습니다.
- 1.7.0 (2026-11-28): 자막, 음성, 자막 파일의 역할을 정하고, 자막이 가리는 것을 재는 검사와 큰 자막, 음성의 자막 파일을 넣었습니다.
- 1.8.0 (2026-12-01): 터미널 시연 영상(2분 53초)을 장면별로 검토하며 나온 것: 장면별 검토(`review`), 단계 그림(`"steps"`), 자를 때 남는 표시 파일과 릴 경고, 위쪽 자막 높이(`"top_y"`), 터미널 줄 상자와 옆 글, xterm 5 지원.
- 1.9.0 (2026-12-26): 블로그 글을 설명 영상(7분 18초, 47줄)으로 만들며 나온 것: 직접 녹음한 목소리와 말에 맞춰 움직이는 그림으로 영상을 만드는 스킬 `making-explainer-videos`, 그 영상의 3D 장면을 만든 방법을 정리한 스킬 `building-3d-scenes`. 둘 다 원본 플러그인에는 없는 새 스킬입니다.
