# 실제 현장 연구와 회복 지수

`현장연구와회복지수.pptx` 또는 `.pdf`를 연다. 흰 배경9장에 실제 현장 사례와 관측 그래프, 지수 공식, 시뮬레이션 적용을 담았다.

현장 그래프의 점은 MARINe가 실제로 센 Postelsia 개체 수/면적이다. 원본은 `data/field_postelsia/`에 있다. 지수는 별도 방법론 논문의 endpoint 공식을 기반으로 기준과 다종 거리를 확장했다. 이 값이 현장 사례 논문 저자가 보고한 지수라고 표시하지 않는다.

슬라이드 노트와 `docs/empirical_recovery.md`에 출처·계산 조건·제약을 자세히 적었다. 현장에 대한 지수는 과거 평균을 기준으로 한 우리의 재분석이며 무교란 대조 실험의 인과 효과가 아니다.

저장소 루트에서 재생성:

```bash
python scripts/analyze_field_recovery.py
XDG_CACHE_HOME=/tmp/foodweb-cache MPLCONFIGDIR=/tmp/foodweb-mpl python scripts/build_field_recovery_deck.py
soffice -env:UserInstallation=file:///tmp/foodweb-field-lo --headless --convert-to pdf --outdir presentation/field-recovery presentation/field-recovery/현장연구와회복지수.pptx
```

의존성은 `requirements-presentation.txt`를 사용한다. 빠진 기존 시뮬레이션 궤도는 저장된 설정·난수로 다시 계산한다. 생성 명령은 동일 이름의 분석 결과와 발표 파일을 교체하므로 직접 수정한 파일은 별도로 보관한다.
