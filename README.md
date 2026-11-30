# ai-video-pipeline

AI 영상을 기획부터 납품까지 만드는 개인 제작 파이프라인입니다. Claude 스킬, 후반 작업 코드, Blender 프리비즈, 그리고 직접 테스트한 기록을 모았습니다.

*A personal AI video production pipeline: Claude skills, post-production code, Blender previs, and the experiments behind each rule.*

## 파이프라인

```mermaid
flowchart LR
  A[요강·브리프 분석] --> B[기획·콘티]
  B --> C[캐릭터·장소 시트<br/>Nano Banana Pro / Midjourney]
  B --> D[3D 블록아웃<br/>Blender + Claude MCP]
  C --> E[영상 생성<br/>Seedance 2.5 · Higgsfield]
  D --> E
  E --> F[후반<br/>DaVinci Resolve · Python/ffmpeg]
  F --> G[음악<br/>Suno v6]
  G --> H[납품·제출 서류]
```

- **기획과 프롬프트:** Claude 스킬이 요강 분석, 콘티, 클립별 프롬프트, 제출 서류까지 같은 규칙으로 진행합니다 (`skills/`).
- **카메라 통제:** 정확한 카메라 무빙이나 공간 연속성이 필요한 샷은 Blender 회색 블록아웃을 레퍼런스 영상으로 씁니다 (`previs/`).
- **후반:** 컷 편집과 최종 색보정은 DaVinci Resolve에서 하고, 반복 작업(룩 LUT, 샷별 보정, VHS 룩, 생성 오류 수정)은 코드로 만듭니다 (`post/`).
- **기록:** 새 기법은 테스트한 뒤에만 스킬에 넣고, 무엇을 보고 무엇을 바꿨는지 `CHANGELOG.md`와 `experiments/`에 남깁니다.

## 구성

| 폴더 | 내용 |
| --- | --- |
| `skills/ai-video-contest` | 공모전 작업 흐름: 요강 분석 → 기획 → 캐릭터 시트 → Seedance 프롬프트 → 후반 → 제출 서류 |
| `skills/higgsfield-prompting` | Higgsfield·Seedance 2.5 툴·모드 선택, 프롬프트 공식, 블록아웃 레퍼런스 문장, 모델 오류 대응표 |
| `skills/ai-short-film-director` | 아이디어부터 완성본까지 단편을 총감독 방식으로 진행하는 흐름 |
| `skills/motion-typography` | 코드로 만드는 키네틱 타이포, 자막 애니메이션, 실사 위 그래픽·VFX |
| `skills/video-edit-toolkit` | 실사 영상 컷편집, 비트컷, LUT, 다빈치용 러프컷 타임라인 |
| `post/grade_lut.py` | 룩 LUT 하나 + 샷별 보정. 흰 자막, 순수 검정, 로고 영역은 그대로 통과 |
| `post/vhs_look.py` | 1990년대 VHS 캠코더 룩과 테이프 손상 전환 |
| `post/grade_match.py` | 장소 스틸 색을 캐릭터 레퍼런스에 맞춤 (Lab 색 전이) |
| `post/desparkle.py` | 영상 모델이 물체에 만든 LED 같은 반짝임 제거 |
| `post/paste_back.py` | 이미지 모델로 고친 크롭을 원본 프레임에 바뀐 부분만 붙이기 |
| `previs/corridor_blockout.py` | 복도 회색 블록아웃 (줄무늬 캡슐 인물, 35mm 5초 푸시인) |
| `docs/shot-glossary.html` | 샷 크기·앵글·무빙·조명·구도 용어 사전 (영어 프롬프트 문구 포함) |
| `experiments/` | A/B 테스트 기록 |

## 신뢰도 태그

스킬과 기록의 규칙마다 아래 태그로 얼마나 확인됐는지 표시합니다.

| 태그 | 뜻 |
| --- | --- |
| **[검증됨]** | 실제 작업에서 결과로 확인함 |
| **[사용 중]** | 작업에 쓰고 있지만 비교 테스트는 하지 않음 |
| **[테스트 예정]** | 해볼 가치가 있어 실험을 계획함 |
| **[미검증]** | 출처만 있고 직접 확인하지 않음. 스킬에는 넣지 않음 |

## 도구

Seedance 2.5 (Higgsfield, Dreamina) · Nano Banana Pro · Midjourney · Suno v6 · DaVinci Resolve · Blender + mcp-for-blender · Higgsfield for Blender · Claude (Claude Code, MCP) · Python (numpy, OpenCV, Pillow) · ffmpeg

## 사용법

- 스킬: `skills/<이름>/SKILL.md`를 Claude의 스킬로 추가하면 해당 작업에서 자동으로 불러옵니다.
- 후반 스크립트: Python 3.10+, `pip install numpy opencv-python pillow`, ffmpeg 필요. 각 파일 맨 위에 사용법이 있습니다.
- 블록아웃: Blender 4.2 이상에서 `previs/corridor_blockout.py`를 실행한 뒤 Render Animation.

## 작업

대표작 링크는 공개 후 추가합니다.

## 출처

참고한 저장소와 글, 라이선스는 [CREDITS.md](CREDITS.md)에 정리했습니다.
