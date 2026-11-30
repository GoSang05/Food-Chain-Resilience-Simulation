# 발표 자료 사용 안내

자세한 학습용 자료는 `study/상세설명.pptx` / `study/상세설명.pdf`입니다. 개념·선행연구부터 실제 코드와 수치 알고리즘, 결과와 원인까지 흰 배경 41장으로 설명합니다. 목차와 재생성 방법은 `study/README.md`에 있습니다.

**세 모형의 차이를 보려면 `세모형비교.pptx` / `세모형비교.pdf`를 보세요.** 먹이사슬과 두 먹이그물, 실제20회반복 결과와 집중도 탐색을 흰 배경5장으로 정리했습니다. 자료 생성은 `python scripts/build_three_webs_deck.py`이며, 원논문 정확 재현이 아닌 설명용 모형이라는 범위를 마지막 장과 노트에 적었습니다.

**간단히 이해하려면 `이해용.pptx` 또는 `이해용.pdf`를 먼저 보세요.** 흰 배경의 6장으로, 관계 그림과 그래프만 남겼습니다. 자세한 조건과 주의점은 화면 대신 PPT 노트에 넣었습니다.
이 버전은 `python scripts/build_simple_deck.py`로 다시 만들 수 있습니다.

먼저 **발표자료.pdf**를 열어 보세요. 발표할 때는 **발표자료.pptx**를 사용하고, 옆에서 **발표대본.pdf**를 읽으면 됩니다.
이름·학번이 필요하면 표지 빈 공간에 추가하세요. 본문은 약 9~10분 분량입니다.

- `발표자료.pptx`: 편집 가능한 16:9 슬라이드 17장. 본문 14장 + 참고문헌·부록 3장. 각 슬라이드의 발표자 노트에 대본을 넣었습니다.
- `발표자료.pdf`: 폰트나 PowerPoint 버전이 달라도 같은 화면을 볼 수 있는 발표용 PDF.
- `발표대본.pdf` / `.docx`: 슬라이드별 읽는 대본과 예상 질문 17개, 답변, 발표 직전 주의점. DOCX는 자유롭게 수정할 수 있습니다.
- `발표대본.md`: 같은 대본과 질문 답변의 텍스트 버전.
- `한장요약.md`: 발표 직전에 볼 숫자와 핵심 결론.
- `assets/`: 실제 저장된 실험 CSV에서 다시 그린 한글 그래프 6종(PNG/SVG).
- `data_manifest.json`: 사용한 원본 파일과 주요 수치, 권장 발표 시간.

## 발표 시간이 짧을 때

본문 3번(용어), 4번(문헌), 12번(검증)을 짧게 설명하면 약 7분으로 줄일 수 있습니다. 참고문헌과 두 부록은 질문이 나왔을 때만 보여 주세요.
실제 발표 속도는 사람마다 다르므로 대본을 한 번 소리 내어 읽으며 시간을 확인하면 됩니다.

## 꼭 구분할 내용

이것은 실제 생물 관찰 실험이 아닌 **합성 생물량 모형의 계산 실험**입니다.
4종·강한 소비자 자기제한·교육용 수치라는 범위에서만 해석합니다. 원문 사이트 접근 제한으로 네 원논문의 세부 조건 직접 대조는 미완료입니다.
기본 20/50/80% 감소의 결과와 별도 100% 제거 결과를 섞지 않습니다. 모델 시간 T를 일(day)로 읽지 않습니다.
과제의 AI 활용 규정과 출처 표기 기준이 있다면 그 기준에 맞춰 제출합니다.

## 자료 다시 만들기

저장소 루트에서 다음을 실행합니다. 그래프는 `examples/`의 CSV만 읽으며 새 시뮬레이션이나 결과 조정을 하지 않습니다.

```bash
python -m pip install -r requirements-presentation.txt
XDG_CACHE_HOME=/tmp/foodweb-cache MPLCONFIGDIR=/tmp/foodweb-mpl python scripts/build_presentation.py
soffice -env:UserInstallation=file:///tmp/foodweb-presentation-lo --headless --convert-to pdf --outdir presentation presentation/발표자료.pptx presentation/발표대본.docx
```

다시 생성하면 `presentation/`의 동일 이름 생성물을 교체합니다. 직접 수정한 발표 파일이 있다면 다른 이름으로 보관하세요.
한국어 글꼴은 Noto Sans CJK KR을 사용했습니다. PPT에서 글꼴이 다르게 보이면 PDF를 사용하거나 해당 글꼴을 설치하세요.

자료 수치의 원본과 시뮬레이션 가정은 저장소의 `examples/default/`, `examples/removal/`, `docs/model.md`, `docs/literature.md`에서 확인할 수 있습니다.
