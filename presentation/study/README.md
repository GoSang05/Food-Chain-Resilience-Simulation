# 혼자 읽는 상세 설명

`상세설명.pptx` 또는 `상세설명.pdf`를 열면 됩니다. 발표용 분량으로 줄이지 않고, 한 장에 한 주제를 설명하는 흰 배경 41장으로 만들었습니다.

- 1~9장: 생물량, 회복과 안정성, 연결·선호·실제 영향의 구분, McCann·Neutel 선행연구.
- 10~24장: 코드 구조, 행렬, 방정식, 실제 코드, DOP853 수치적분, 멸종 처리, 기준 상태·대조군·회복 판정, 반복과 신뢰구간.
- 25~27장: 세 모형의 실제 결과와 회복을 늦춘 종.
- 28~36장: 실제 먹이 공급, 교란 직후 손실, Holling II 포화, 동일 생물량 계산, 평형·자기제한·국소 감쇠, 집중도와 교란 강도.
- 37장: 별도 3종 잡식 모듈. 주 4종 실험과 섞지 않습니다.
- 38~41장: 원인 정리, 검증과 한계, 실행 방법, 참고문헌.

각 슬라이드의 발표자 노트에 추가 설명을 넣었습니다. `슬라이드별설명.md`는 슬라이드 본문과 노트를 함께 읽는 텍스트 버전입니다.

추가한 원인 분석은 기존 실험의 매개변수나 결과를 바꾸지 않았습니다. 60개 주 교란 실행을 다시 읽어 전체 회복 시간이 기존 CSV와 일치하는지 확인하고, 포식 flux·종별 회복·평형과 Jacobian을 계산했습니다.
모든 생물량을 같게 둔 비교는 순간 섭식량 계산입니다. 공통 평형에서 새 회복 실험을 한 것이나 회복 시간 차이를 완전히 인과 분해한 것이 아닙니다.

원문 사이트 접근 제한으로 선행연구의 세부 조건과 수치를 직접 대조하는 작업은 미완료입니다. 원논문 그림을 사용하거나 이번 수치를 논문의 수치라고 표시하지 않았습니다.

자료를 다시 만들려면 저장소 루트에서:

```bash
python -m pip install -r requirements-presentation.txt
python scripts/analyze_recovery_mechanism.py
XDG_CACHE_HOME=/tmp/foodweb-cache MPLCONFIGDIR=/tmp/foodweb-mpl python scripts/build_study_deck.py
soffice -env:UserInstallation=file:///tmp/foodweb-study-lo --headless --convert-to pdf --outdir presentation/study presentation/study/상세설명.pptx
```

기존 원궤도가 없으면 진단 스크립트는 저장된 설정·난수로 같은 60개 주 교란을 다시 계산합니다. 진단 CSV는 `examples/recovery-explanation/`에 저장합니다. 재생성 시 이 폴더와 이 이름의 슬라이드가 교체되므로 직접 수정한 버전은 별도로 보관하세요.
