---
name: "higgsfield-prompting"
description: "Higgsfield(Seedance 2.5, Genjutsu, Cinema Studio, Katana)나 Dreamina로 실사 영상에 VFX를 넣거나 AI 영상을 만들 프롬프트와 설정을 짤 때 사용."
---

# Higgsfield Prompting

사용자는 Higgsfield를 구독 중이고, Dreamina 크레딧도 있다. 이 스킬은 어떤 툴·모드를 고를지, 프롬프트를 어떻게 쓸지, 업로드가 막혔을 때 무엇을 확인할지를 정한다.

참고한 자료:
- 프롬프트 구조: OSideMedia/higgsfield-ai-prompt-skill (MIT)의 MCSLA 방식
- 실사 VFX 프롬프트 구조: Higgsfield Academy 「Add AI VFX to Real Footage」 코스
- 수정 루프: The Rundown AI의 Higgsfield VFX 편집 가이드
- 첫/끝 프레임 방식과 오류 대응표: Eian(@EianLu)의 Seedance 워크플로 글
- 카메라 블록아웃 레퍼런스와 금지어: sirioberati/ai-filmmaking-camera-control-seedance-2-5 (MIT, Seedance 2.5에 242건 보낸 기록. Tein API에서 테스트했고 Higgsfield에서는 테스트되지 않음)

툴 기능, 한도, 크레딧은 자주 바뀐다. 해상도, 길이, 가격처럼 구체적인 수치가 답을 좌우하면 웹에서 현재 값을 확인한 뒤 말한다.

처음부터 AI로 만드는 단편(스토리 → 콘티 → 첫/끝 프레임 → 생성)이면 `ai-short-film-director`를 먼저 쓰고, 이 스킬은 프롬프트와 생성 단계에 쓴다. 글자·그래픽 모션은 `motion-typography`가 맡는다.

## 1. 툴·모드 고르기

| 하고 싶은 것 | 고를 것 |
| --- | --- |
| 내 실사 영상의 움직임은 그대로 두고 환경·의상·요소를 바꾸기 | Seedance **video-to-video**(`@source` 레퍼런스, Academy 레슨의 Recreate 링크) 또는 Seedance 2.5 **video edit** |
| 내 실사 영상의 일부만 바꾸기 (물체 교체, 스타일 교체) | **Genjutsu** (Object Swap / Motion Transfer, 4–30s, 최대 1080p, 레퍼런스 이미지 최대 30장, 프리셋 30+) |
| 실사 영상에 물체 하나를 추가하는 정밀 편집 | Higgsfield 영상 편집 모델(가이드 기준 Gemini Omni Flash, 대안 Kling Omni Edit) |
| 사진 한 장으로 카메라 무빙 만들기 | Seedance 2.5 **image-to-video** 또는 **Cinema Studio** |
| 첫 프레임과 끝 프레임 사이를 영상으로 | Seedance **첫/끝 프레임(start/end frame)** 모드 |
| 레퍼런스 여러 장(인물·스타일·장소)을 섞기 | Seedance 2.5 **omni-reference** |
| 생성한 영상 뒤를 이어가기 | Seedance 2.5 **extend** |
| 정해진 카메라 움직임·렌즈·색 프리셋 | **Cinema Studio** (카메라 무빙 30+, 렌즈 룩 5종, 색 템플릿 50+, Tempo) |
| 카메라 경로와 컷 타이밍을 정확히 (드론 하강, 크레인, 오빗, 여러 컷의 컷 위치) | 회색 **필 블록아웃 영상**을 레퍼런스 비디오로 넣는 Seedance 2.5 레퍼런스 모드 (2장 "카메라 무빙을 영상으로 지정") |
| 처음부터 새 장면 | Seedance 2.5 **text-to-video** |

역할 분담: Higgsfield는 **찍지 못한 장면**(다른 앵글, 크리처, 요소 추가·교체)을 만든다. 컷, 글리치, LUT, 타이포처럼 이미 있는 영상을 다듬는 작업은 Claude(`video-edit-toolkit`, `motion-typography`)가 하고, 트래킹 기반 마무리와 최종 그레이딩은 DaVinci가 한다.

## 2. 프롬프트 공식

### 짧은 프롬프트: MCSLA

아래 순서로 한 문단(영어)을 쓴다. 한 요소당 한 문장 정도.
- **M**odel: 어느 모델·모드인지 (설명용, 프롬프트 본문에는 보통 안 넣음)
- **C**amera: 샷 크기, 렌즈, 움직임 ("static wide shot, 24mm, slow push-in")
- **S**ubject: 무엇이 보이는지, 크기와 위치 ("in the far background, above the rooftops")
- **L**ook: 조명, 색, 질감, 날씨 ("overcast, desaturated teal, heavy rain, volumetric fog")
- **A**ction: 무엇이 언제 움직이는지 ("walks slowly from left to right across the sky")

### 실사 영상 VFX: 모션 잠금 구조

Higgsfield Academy 레슨들의 공통 구조다. 원본의 움직임을 단단히 잠글수록 환경을 바꿀 자유가 커진다. 영어로 아래 순서대로 쓴다.

1. **Source**: `@source` 줄. 원본 클립이 무엇인지와 지킬 것(인물, 자세, 연기, 카메라, 컷).
2. **Style & constraints**: photoreal, 화면비, 길이, 전체 그레이드, 일반 디자인(NON-IP, 특정 작품 캐릭터 아님).
3. **Motion lock**: 원본의 동작, 타이밍, 핸드헬드 흔들림, 프레이밍을 프레임 단위로 그대로 유지.
4. **Subject changes**: 바꿀 것만 (의상 등). 얼굴, 머리, 체형은 유지.
5. **Environment / element**: 새로 넣거나 바꿀 환경·크리처·물체의 구체적 묘사 (형태, 질감, 색, 크기).
6. **Camera & scale**: 크기를 읽히게 하는 방법. 로우앵글, 망원 느낌, 나무·건물·사람을 크기 기준으로.
7. **Realism & motion**: 표면 디테일, 안개·나무에 일부 가려짐, 무게감 있는 느린 움직임.
8. **Lighting integration**: 원본과 같은 빛 방향, 노출, 그레이드, 대기 원근(멀수록 흐려짐), 접지 그림자, 젖은 바닥 반사, 필름 그레인을 하나로.
9. **Beat timing**: 새 요소의 움직임을 원본 연기에 맞춘다 ("at 2–3s, as he turns, the creature leans in").
10. **Constraints**: 인물 정체성과 카메라 불변, 화면 글자·워터마크 없음.
11. **Audio**: 화면 속 효과음만, 음악·대사 없음.

### 첫/끝 프레임 영상: 7단 프롬프트

첫/끝 프레임으로 생성할 때는 초 단위로 무슨 일이 일어나는지 모두 적는다.

1. **[Style]** 그림체 한 문장. 그림체, 색, 인물 디자인은 첫/끝 프레임과 완전히 같다고 명시.
2. **[Camera]** 전체 X초, 샷 크기, 카메라 위치, 움직임. 움직이지 않으면 "no push, no pull, no pan, no cuts".
3. **[Composition & color]** 인물과 물체가 화면 어디에 있는지, 벽과 빛의 색. 첫 프레임과 맞아야 한다.
4. **[Characters]** 인물마다 생김새, 옷, 고정 소품을 고정값으로.
5. **[Timeline]**
   - 0–0.2s: 화면 완전히 정지, 첫 프레임과 동일.
   - 구간마다: 누가 무엇을 하는지, 표정 변화, 손 위치와 닿으면 안 되는 것, 화면 어느 쪽으로.
   - 마지막 0.3s: 모두 완전히 멈추고 끝 프레임과 동일.
6. **[Sound]** 화면에서 원인이 보이는 소리만. 인물은 말하지 않는다.
7. **[Constraints]** 화면에는 처음부터 끝까지 첫 프레임의 이 인물들과 이 물체들만 있다. 얼굴과 체형은 변하지 않는다. 한 컷으로 끝까지. 글자, 자막, 워터마크 없음.

한 컷에는 주요 동작을 한두 개만 쓴다. 동작이 많으면 엉킨다.

### 카메라 무빙을 영상으로 지정: 필 블록아웃

원리: 레퍼런스 영상은 **카메라 경로**와 **몸의 움직임** 두 가지를 옮기고, 모델은 둘 다 베낀다. 그래서 사람 자리에 팔다리 없는 줄무늬 캡슐(필, 사람 키만큼, 시선 쪽에 흰 점)을 세운 회색 3D 영상을 넣는다. 필은 위치·크기·방향·타이밍만 주고, 사람과 장소는 프롬프트와 얼굴 사진이 만든다. 마네킹·실루엣 영상은 그 어색한 동작까지 베꼈고, 빈 세트는 사람 위치가 틀렸다.

- **쓸 때:** 카메라가 주인공인 컷(드론 하강, 크레인 다운, 오빗, 돌리 줌)이나 여러 컷의 컷 위치를 정확히 맞춰야 할 때. 30초 영상에서 컷 9개가 모두 같은 프레임에 떨어졌다. 연기 중심의 고정 클로즈업은 지금 방식(샷 리스트 프롬프트)을 쓴다. 레퍼런스에 카메라 움직임이 없으면 결과가 뻣뻣했다.
- **영상 구하기:** 저장소 `templates/<ID>/pill.mp4`에 137개 무빙이 렌더돼 있다(예: CAM08 Crane down, CAM42 Drone dive, CAM03 Push in, CAM07 Crane up). 새 무빙은 `engine/cinematic`에서 `tools/render-pill.sh <ID>`로 만든다(Node 22.12+, ffmpeg, Remotion).
- **Higgsfield에서 먼저 확인할 것:** Seedance 2.5에 레퍼런스 비디오를 넣을 수 있는지, 그 길이도 과금되는지(Tein은 레퍼런스 초 + 출력 초). 처음 한 번은 같은 컷을 "필 영상 + 프롬프트"와 "프롬프트만"으로 480p 짧게 뽑아 비교한다.
- **프롬프트에 꼭 넣을 문장 (영어 그대로):**
  - "@video1 is a coarse-blockout reference: a grey clay set in which the person is replaced by a tall striped capsule with a white dot on the side he faces. Use it for the camera: positions, movements, lens feel, framing, shot size and their timing, and for where the person stands, how large he is and which way he faces. The capsule carries no body or pose. Never show a capsule: the capsule becomes the person. Do not adopt its grey clay set or its stand-in shapes."
  - "The set in @video1 is only a layout of crude placeholders: rebuild every wall, window, piece of furniture and prop as a real, fully detailed object of the same size in the same place, with real materials, wear and dirt. No cone, sphere, plain box or untextured surface appears in the final video."
  - "The capsule's stripes are only a label: no clothing, skin, prop or surface takes those colours, and no striped capsule appears at any moment."
  - 사람마다 "The red-and-black striped capsule corresponds to (이름)"처럼 필 색을 이름에 매핑하고, 회색 소품도 하나씩 실제 물건으로 매핑한다.
- **샷 길이:** 컷 하나와 카메라 효과 하나는 각각 2초 이상.
- **손·발·소품:** 필에는 팔다리가 없으니 누가 어느 손에 무엇을 드는지 글로 쓴다. 필에 팔다리를 붙이지 않는다.

### 카메라 문장

무빙은 **시작 위치, 방향, 도착 위치**를 숫자로 쓴다. 예: "starts about 0.6 m below his eye line looking slightly up, and over six seconds rises smoothly to about 0.9 m above his eye line". "반 바퀴 돈다(orbits a half circle)"만 쓰면 카메라가 안 움직였다.

### 대사 블록

프롬프트 위쪽에 따로 둔다. 대사가 길거나 프롬프트 안에 흩어져 있으면 바꿔 말하거나 빠뜨린다.

```
DIALOGUE, exact words: the film contains exactly these lines and no other words. Each line is spoken verbatim, never paraphrased, shortened or added to.
Shot 5: he says exactly: "…용기 내서 왔어요."
Shot 6: she says exactly: "용기네."
Shots 1–4: nobody speaks.
```

- 같은 대사를 해당 샷 문단에서 한 번 더 쓴다.
- 말투 메모는 6단어 이하. 길면 다른 대사로 읽는다.
- 구두점은 그대로 연기된다. 말줄임표 "…"는 실제로 쉼이 된다.
- 말하는 인물은 "입이 화면에서 움직인다"를 쓴다.

## 3. 실사 영상 VFX 요령

**소스 고르기**
- 한 번에 이어지는 한 컷, 피사체가 분명하거나 배경이 단순한 것, 효과가 들어갈 빈 공간, 조명이 안정적이고 카메라 움직임이 단순한 것.
- 처음에는 짧게 잘라서 테스트한다. 길이만큼 크레딧이 든다.

**한 번에 하나**
- 비 + 안개 + 크리처를 한 번에 넣지 말고, 하나씩 단계별로 생성한다. VFX를 넣을 때 스타일 변경까지 같이 요청하지 않는다.
- 모호한 프롬프트("acid trip style" 같은)는 장면 전체를 다시 그려버린다. 물체, 개수, 위치, 움직임을 쓰고 "나머지는 그대로"를 붙인다.

**크기와 공포감 (거대한 존재·하늘의 요소)**
- 로우앵글, 사람은 작게, 나무·건물을 크기 기준으로 둔다.
- 안개와 나무에 일부만 보이게 하고, 전체가 선명하게 다 보이지 않게 한다. 가려질수록 실제처럼 보인다.
- 움직임은 느리고 무겁게. 빠르거나 둥둥 뜨거나 반복되는 움직임은 피한다.

**레퍼런스와 해상도**
- Genjutsu 레퍼런스 이미지는 원본 영상의 한 프레임을 원하는 모습으로 편집한 것이 가장 잘 맞는다. 다만 소품 하나만 바꿀 때는 소품 시트 한 장만으로도 충분했다(햇반 05: 보자기 광점 제거, 얼굴·입모양·컷 프레임 단위 유지, 720p 무료). 결과는 Edit Video → Upscale → FLUX.3 Upscale, Creativity Precise, 1080p로 올린다.
- 480p로 먼저 테스트하고 결과가 맞으면 높은 해상도로 다시 생성한다. Genjutsu 15초 기준 공식 가격 예시: 480p 40, 720p 104, 1080p 144 크레딧(바뀔 수 있음). Genjutsu Lite는 약 1/3 가격.
- omni-reference로 video-to-video를 할 때는 원본이 최소 4초 이상이어야 하고, 생성 길이를 원본 길이에 맞춘다(OSideMedia VFX-PIPELINE).

**검토와 수정 루프**
- 결과를 원본과 나란히 놓고 확인: 피사체가 그대로인지, 카메라 연속성, 효과의 위치와 깊이, 빛이 맞는지, 관계없는 것이 바뀌지 않았는지, 가장자리 깜빡임.
- 수정은 한 번에 문제 하나만 고친다 (예: "같은 콘셉트로, 물체를 더 멀리 배경에 녹아들게, 인물·카메라·프레이밍·타이밍·조명은 유지").
- 수정이 막히면 결과물을 다운로드해서 그걸 새 소스로 넣고 더 좁은 수정을 한다.
- 같은 콘셉트로 4번 돌려도 안 되면 멈추고 접근을 바꾼다(소스 컷, 프롬프트 구조, 다른 모드).
- 세로 리프레임은 VFX 편집이 끝난 뒤 별도 단계로 한다.
- 소스, 프롬프트, 결과, 검토 메모를 같이 저장해 둔다. 다음에 재사용할 패턴이 된다.

**마무리**
- 결과물은 SDR MP4로 나오므로(알파 채널 없음) 이후 색보정은 DaVinci에서 하고 그레인은 맨 마지막에 넣는다.

## 4. 모델 오류 대응표

| 모델이 자주 하는 실수 | 이렇게 쓴다 |
| --- | --- |
| 여러 명이 같은 동작을 동시에 | 순서를 쓴다: "아빠가 먼저… 1–2초 뒤 할머니가… 마지막에 아이가…". 첫 프레임에서도 같은 자세로 두지 않는다 |
| 바람이 할 일을 인물이 손으로 함 | 원인을 쓰고 "두 손은 처음부터 끝까지 가방에 닿지 않는다"를 덧붙인다 |
| 구름·달·식물에 눈과 입이 생김 | "카툰 구름" 대신 "솜 같은 질감과 그림자만 있는 회백색 적운"처럼 재질로 쓰고, 움직임만 적는다 |
| 인물이 반대 방향으로 감 | 화면 기준으로 쓴다: "화면 왼쪽으로 걸어가 왼쪽 가게 문을 지난다" |
| 두 가지로 읽히는 표현 ("창문 뒤 노인" → 차 안에 사람 생김) | 구체적으로 쓴다: "왼쪽 위 돌집 창문 안" + "운전석은 계속 비어 있다" |
| 물건 개수가 바뀜 | 개수를 직접 쓴다: "노란 봉투는 딱 하나" |
| "~하지 마"가 안 먹힘 | 긍정문으로 바꾼다: "화면에는 계속 첫 프레임의 이 사람들만 있다" |
| 소품을 멋대로 사용 (주전자에서 물이 나옴) | 동작이 있는 컷에서는 그 소품을 아예 빼버린다 |
| 물건이 갑자기 나타남 | 첫 프레임에 이미 있는 것만 쓴다 |
| 물건이 순간이동하거나 날아감 | 어떻게 움직이는지 쓴다: "뒤통수를 따라 뒤로 미끄러지고, 잡아서, 다시 쓴다" |
| 비·모자·타투가 중간에 사라짐 | 첫/끝 프레임 둘 다에 그린다 |
| 번개가 너무 사실적 | "구름 속에서 흰 빛이 한 번 번쩍"으로 쓰고, 앞부분은 잘라낸다 |
| 효과가 장면 위에 떠 보이거나 앞에 겹침 | 깊이를 쓴다: 어떤 물체 뒤에 있는지, 얼마나 먼지, 안개에 얼마나 가려지는지 |
| 요청하지 않은 색·조명·스타일이 더해짐 | "원본의 조명, 색, 그레이드는 그대로"를 넣고 스타일 단어를 뺀다 |
| 동작 타이밍이 적은 것과 다름 | 적은 시간은 대략일 뿐. Seedance는 텍스트의 초 단위를 지키지 않는다(대사 첫마디가 약 2초 일찍, 컷 하나가 늘어나 다음 컷이 잘림). 여유를 두고 후반에서 편집·속도 조절로 비트에 맞추고, 컷 위치가 꼭 맞아야 하면 필 블록아웃 영상을 넣는다. 대사 위치는 앞에 무음을 붙인 음성 녹음(@audio)이 맞췄다 |
| 인물이 동상처럼 굳음 | still, motionless, frozen, stands still, does not move를 쓰지 않는다. 숨, 무게 이동, 눈 깜빡임 같은 작은 움직임을 쓴다(햇반 06 마지막 컷이 뻣뻣했던 원인으로 추정) |
| 카메라가 지시한 무빙을 안 하거나 반대로 함 | 시작·방향·도착을 숫자로 쓴다. 그래도 안 되면 필 블록아웃 영상을 넣는다(햇반 01: 하강을 시켰는데 상승이 나와 역재생으로 씀) |
| 대사를 바꿔 말하거나 빠뜨림 | 2장의 대사 블록을 프롬프트 위쪽에 둔다 |
| 단어를 몸 동작으로 연기함 | tripod → 삼각대를 그림("locked-off"로 쓴다), "breath through his nose" → 킁킁거림, "knocks twice" → 노크함, "eyes wet" → 울음, "trembling"·"jaw hanging slack" → 과장 연기, "dragging"·"slow and labored" → 절뚝거림. 금지문에 장비 이름(no camera, no crane)을 넣으면 오히려 화면에 나온다 |
| 음악이 섞임 (단어 원인) | "music", "song", "humming"은 "There is no music of any kind." 금지 문장 안에서만 쓴다. 둥근 괄호 ( )는 Seedance 문법에서 음악용이라 쓰지 않는다 |
| 푸시인이 약하게 나옴 | 후반에서 코드로 조금 더 밀어준다 |
| 인물 입이 저절로 움직임 | "인물은 말하지 않는다"를 쓰고, 그래도 움직이면 코드로 고친다 |
| "음악 없음"이라고 써도 음악이 섞임 (Seedance 2.5) | 클립에 딸린 소리는 쓰지 않고 후반에서 따로 넣는다 |
| 마지막 몇 프레임이 끝 프레임으로 튐 (Seedance 2.5) | 후반에서 문제없는 프레임을 골라 거기서 정지시킨다 |
| 첫 프레임이 유독 선명함 (Seedance 2.5) | 그 한 장을 지운다 |
| 소품에 LED·촛불 같은 광점이 생김 | 소품이 빛난다는 단어(glow, light seeps, candle-colored)를 지우고 따뜻함은 김·재료 색으로, 빛은 실제 광원으로 쓴다. NEG에 candles, LEDs, glowing dots |
| 두 번째 인물이 첫 인물과 닮고 같은 옷을 입음 | 사람 레퍼런스가 한 장뿐이면 모두에게 적용된다. 모든 인물에 시트를 넣고 "@ImageN은 A에게만"을 쓰고, 체격·나이·머리·안경·옷 색을 정반대로 설계한다 |
| 빈 뚜껑·포장에 브랜드 로고를 추측해 그림 | 로고를 쓸 거면 공식 합성 소품 시트를 레퍼런스로, 아니면 "no red circle, no mark, no print"까지 쓴다 |
| 헬멧·조끼에 로고·글자가 계속 생김 | 그 소품을 빼버린다 |
| "화면 왼쪽 위는 비어 있다"가 검은 네모로 나옴 | 화면 영역 지시를 쓰지 않는다 |
| 장소 레퍼런스가 배경으로 그대로 박힘 | 모델은 눈에 보이는 디테일을 베낀다. 4칸 환경 시트는 배치까지 베껴 사람을 테이블 안에 세웠다. 장소는 글로만 쓰는 게 기본이고, 분위기 이미지는 한 장까지만 "mood reference only, not a layout, do not reproduce its architecture or composition"으로 넣는다. 도움이 되는지는 컷마다 달랐으니 같은 프롬프트로 이미지를 넣은 것과 뺀 것을 짝지어 비교한다. 레퍼런스 사진과 같은 시점의 카메라를 요청하면 사진을 그대로 쓰니, 다른 시점을 요청한다(햇반 05·06). 같은 장소 이미지를 여러 클립에 쓰지 않는다 |
| 화면이 정적이고 평범한 AI 영상 같음 | 샷마다 카메라 무빙(푸시인·아크 돌리·크레인·핸드헬드)을 주고, 시네마틱 단어 나열 대신 절제된 자연광 LOOK + no HDR/oversharpened. 그래도 정적이면 Cinema Studio의 카메라 프리셋을 쓴다 |
| 얼굴이 모자 챙·톱라이트 그늘에 묻힘 | 키라이트를 옆·뒤로 옮기고 바닥 반사로 채운다. 모자를 뺀다 |
| 뒤로 갈수록 어둡고 차가워짐 (Seedance 2.0 mini) | 클립마다 자기 첫 프레임 기준으로 색을 되돌린다 |

## 5. 생성할 때 크레딧 아끼기

- 720p(또는 더 낮게)로 생성하고 후반에서 1080p로 업스케일한다.
- 테스트 컷을 따로 만들지 말고 첫 본 컷을 바로 돌린다. 쓸 만하면 그대로 쓴다.
- 새로운 방식은 가장 어려운 컷 한두 개로 먼저 시험하고, 되면 나머지를 제출한다.
- 모델 등급을 고른다. 복잡하지 않은 컷은 싼 모델(예: Seedance 2.0 mini 계열)로 충분할 때가 많다. 2.5는 어려운 컷에 쓴다.
- 소리는 들어보고 쓴다. 2.0 mini의 효과음은 그대로 쓸 만할 때가 많고, 2.5는 음악이 섞이는 경우가 있다.
- 결과에 문제가 있으면 바로 다시 돌리지 않는다. 앞뒤 몇 프레임만 문제면 잘라내고, 코드로 고칠 수 있으면 고친다. 다시 돌릴 때는 프롬프트나 프레임을 먼저 고친다. 같은 조건으로 다시 돌리면 대개 같은 오류가 난다.
- 예전 테이크는 지우지 않는다. 마지막에 모든 테이크를 같이 놓고 고른다.

## 6. 검열·업로드가 막힐 때

**업로드 자체가 거부될 때**는 대부분 내용이 아니라 파일 문제다.
- 아이폰 MOV의 HDR, 오디오·메타데이터·타임코드 트랙, 길이, 해상도 때문일 수 있다.
- `video-edit-toolkit`으로 1080p H.264 SDR, 영상 트랙 하나짜리로 변환하고, 그래도 막히면 2–5초 구간으로 나눠서 어느 구간이 문제인지 찾는다.

**생성 단계에서 가이드라인 위반이 뜰 때**는 프롬프트나 레퍼런스 문제다.
- 실제 사람 얼굴이 레퍼런스에 있으면 막히기 쉽다(특히 Dreamina).
- 필터에 잘 걸리는 단어: giantess, blood, gore, corpse, 특정 실존 인물·브랜드·저작권 캐릭터 이름. 대신 "colossal faceless figure", "towering silhouette", "eerie, unsettling"처럼 묘사로 바꾼다.
- 기존 애니·게임 캐릭터를 레퍼런스로 넣지 않는다. 원하는 스타일은 묘사로 쓰고, 오리지널 디자인(NON-IP)을 쓰도록 제안한다.

## 7. Higgsfield MCP 연결

Claude에서 Higgsfield를 직접 부르려면 커넥터 URL `https://mcp.higgsfield.ai/mcp`를 추가한다. 생성할 때마다 사용자 계정의 크레딧이 쓰이므로, 비싼 생성(1080p 이상, 긴 길이, 여러 번 반복)은 실행 전에 사용자에게 확인한다. 연결이 안 돼 있으면 프롬프트와 설정값만 정리해서 주고, 사용자가 웹에서 실행한다.

## 8. 더 깊게 볼 자료

- **Higgsfield Academy 「Add AI VFX to Real Footage」** (11개 레슨): video-to-video 기본, 걸으면서 로케이션 교체, 운전 중 월드 교체, 머리에 불, 손을 뱀으로(하나만 바꾸기), 레퍼런스 이미지로 크리처 추가, 핸드헬드 윙워커, 무너지는 정글 사원, 빗속의 용각류, 크라켄 폭풍, 정리. 각 레슨 페이지에 Recreate 링크와 전체 프롬프트가 있으니, 비슷한 소스면 그 프롬프트를 출발점으로 쓴다.
- **OSideMedia/higgsfield-ai-prompt-skill** (MIT, 800+★): `higgsfield-seedance-2-5/VFX-PIPELINE.md`(에셋별 모델 선택, 회색 배경 레퍼런스 시트, 크리처 클로즈업 2장 시트, 크기 기준 프레임, 4회 중단 규칙, AI 티 나는 요소 목록)와 `HELL-GRIND.md`(장편 파이프라인). 필요하면 `git clone --depth 1`로 받아 해당 파일만 읽는다.
- **sirioberati/ai-filmmaking-camera-control-seedance-2-5** (MIT): 필 블록아웃 방식 전체. `docs/prompt-anatomy.md`(프롬프트 블록 순서, 고정 문장, 금지어 표, 대사 블록), `docs/seedance-notes.md`(한도, 4K, extend, 필터), `docs/failure-ladder.md`(마네킹·실루엣·빈 세트가 실패한 이유), `templates/INDEX.md`(137개 무빙과 pill.mp4). 저장소가 약 440MB라 `git clone --depth 1` 뒤 필요한 파일만 읽는다.
- 오픈소스 대안(FXjutsu, open-higgsfield-skills)은 24GB 이상 GPU와 ComfyUI가 필요해서 이 환경에서는 쓰지 않는다.

## 9. 답변 형식

프롬프트를 줄 때는 아래 형식을 따른다.
1. 툴·모드와 설정 (길이, 해상도, 화면비, 레퍼런스로 넣을 이미지 또는 첫/끝 프레임)
2. 프롬프트 (영어, 복사하기 쉽게 코드 블록)
3. 대체 버전 1개 (필터에 걸렸을 때 쓸 순화된 문구)
4. 다음 단계 한 줄 (예: "480p로 먼저 돌려보고 결과를 보여주세요")

Credits: 프롬프트 구조는 OSideMedia/higgsfield-ai-prompt-skill (MIT License), 실사 VFX 구조는 Higgsfield Academy 「Add AI VFX to Real Footage」, 수정 루프는 The Rundown AI 가이드, 7단 프롬프트와 오류 대응표는 Eian(@EianLu)의 Seedance 워크플로 글(X, 2026-11-05), 필 블록아웃 방식과 금지어·대사 블록·카메라 문장은 Sirio Berati의 ai-filmmaking-camera-control-seedance-2-5 (MIT License)를 참고했다.