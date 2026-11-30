# CHANGELOG

무엇을 보고 → 무엇을 테스트해서 → 채택했는지 또는 보류했는지 기록합니다. 최신 항목이 위에 옵니다.

## 2026-11-30
- **추가:** Blender와 Claude를 MCP로 연결(mcp-for-blender), Higgsfield for Blender 플러그인과 Bridge 연결.
  - 계기: Blender 회색 블록아웃을 Seedance 레퍼런스 영상으로 쓰는 실사용 후기와 공식 발표(clay render 참조).
  - `previs/corridor_blockout.py`: Claude가 MCP로 만든 복도 블록아웃을 스크립트 하나로 정리.
  - **[테스트 예정]** 같은 프롬프트로 레퍼런스 있음/없음 비교 → `experiments/2026-12_blockout-ab.md`
- **추가:** `docs/shot-glossary.html` 샷 이름 사전. Cinematique 목록과 우리 규칙을 합침.
  - 프롬프트 문구는 우리 규칙으로 다시 썼음. 문구별 Seedance 검증은 아직 안 함 **[사용 중]**

## 2026-11-26
- **채택:** 카메라 블록아웃 레퍼런스 방식(줄무늬 캡슐 인물, 세트 재구성 문장, 카메라 문장, 대사 블록)을 `higgsfield-prompting`에 반영.
  - 출처: sirioberati/ai-filmmaking-camera-control-seedance-2-5 (MIT). 원저자는 다른 API에서 242건 테스트.
  - Higgsfield에서는 아직 비교하지 않음 **[테스트 예정]**
- **보류:** 장비 이름 대신 효과를 묘사하고 색을 색상 카드처럼 지정하라는 SNS 글.
  - 근거가 확인되지 않아 스킬에 넣지 않음 **[미검증]**. 다음 작품에서 A/B 테스트 후 결정.

## 2026-11 (공모전 출품작 제작 중 확인한 것)
- **[검증됨]** Seedance 2.5는 텍스트에 적은 초 단위 타이밍을 정확히 지키지 않는다. 여유 있게 뽑고 편집에서 맞춘다.
- **[검증됨]** still, motionless 같은 단어는 인물을 동상처럼 굳게 만든다. 고정 카메라는 locked-off로 쓴다.
- **[검증됨]** 장소 사진을 레퍼런스로 넣고 같은 시점을 요구하면 사진이 그대로 복사된다. 시점을 바꿔 요구한다.
- **[검증됨]** 높은 건물 장면은 먼 설정 샷에서만 높이를 보여주고, 가까운 샷은 벽과 난간이 있는 안전한 자리로 쓴다. 그렇지 않으면 아찔한 장면이 나온다.
- **[검증됨]** 레퍼런스 이미지에 "STYLE REFERENCE ONLY"를 써도 인물·의상이 강하게 복사된다. 시작 프레임 모드와 조합해 해결.
- **[검증됨]** `post/grade_lut.py`
  - ffmpeg에서 yuv↔rgb 변환 때 색 행렬을 bt709로 명시하지 않으면 로고 색이 주황으로 바뀌었다. in/out 행렬을 명시해 해결.
  - 4K 세그먼트를 동시에 4개 렌더하면 메모리가 부족했다. 한 번에 하나씩.
- **[검증됨]** `post/desparkle.py`, `post/paste_back.py`: 생성 영상의 반짝임 오류를 재생성 없이 코드와 이미지 편집으로 수정.

## 2026-11-05
- **채택:** Eian(@EianLu)의 Claude + Seedance 워크플로를 `ai-short-film-director`로 정리. 첫/끝 프레임 7단 프롬프트와 모델 오류 대응표 **[사용 중]**
