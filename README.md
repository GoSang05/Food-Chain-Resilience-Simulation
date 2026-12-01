# 먹이그물의 복잡성과 생태계 탄력성 시뮬레이션

대학교 생물학실험 발표용 Python 연구 프로젝트. 먹이그물 연결 수, 먹이 선호, 교란 대상의 영향을 **무교란 대조군을 둔 생물량 ODE 실험**으로 비교한다.
모델의 가정과 문헌에서 확인하지 못한 내용을 숨기지 않는 교육용 합성 실험이며, 원논문 재현이나 실제 생태계 예측 도구는 아니다.

## 바로 사용할 발표 자료

**호주 원본 먹이그물로 비교한 최신 자료:** [26장 PPT](presentation/australia-foodweb/호주먹이그물_연결축소비교.pptx) · [PDF](presentation/australia-foodweb/호주먹이그물_연결축소비교.pdf) · [알고리즘·출처·실행](fire_abm/README_australia.md). 사용자 PDF의10분류군·14연결을 그대로 전사하고, 같은 분류군의7연결 부분망과 총80개 궤도를 비교했다. 새20회에서 원본은동물7분류군 생존20/20, 축소는19/20이며 엄격한 회복판정은양쪽미충족이다. 생리매개변수는합성모형가정으로실측치와구분한다.

**산불 전멸 문제를 수정한 v2:** [수정 결과 PPT](presentation/fire-revision-v2/산불_전멸수정_v2.pptx) · [PDF](presentation/fire-revision-v2/산불_전멸수정_v2.pdf) · [규칙·무산불 점검·새20회 검증](fire_abm/README_v2.md). 양쪽 모두 대조군 공존과 산불 후 동물4종 생존20/20을 확인했다. 기존 엄격한 회복 기준은 양쪽 모두 미충족이며, 먹이그물의 회복 우월성을 결론내리지 않았다.

**기존 산불 PDF를 바탕으로 새로 구현한 실험:** [수정 PPT](presentation/fire-revision/산불_먹이망비교_수정본.pptx) · [PDF](presentation/fire-revision/산불_먹이망비교_수정본.pdf) · [알고리즘·실행 설명](fire_abm/README.md). 같은 종 수와 규칙으로 80개 궤도를 실제 계산했다. 이번 설정은 대조군 공존에 실패하고 두 산불군 모두 동물이 소실되어, 회복성의 우열을 판정하지 않았다. 원본의 기대 결론에 맞추어 결과를 선택하지 않았다.

**첨부 PDF 구성을 참고해 보강한 36장 자료:** [PPTX](presentation/comparison/생태계회복_연구와시뮬레이션.pptx) · [PDF](presentation/comparison/생태계회복_연구와시뮬레이션.pdf) · [슬라이드별 자세한 설명](presentation/comparison/슬라이드설명.md). 기본 개념 → 실제 현장 연구 → 알고리즘·코드 구조 → 관측과 예측의 직접 비교 → 차이의 원인 순서다. 본문은 짧게 쓰고 근거와 계산 설명은 노트에 담았다.

**실제 개체 수와 알고리즘 시뮬레이션의 직접 비교:** [겹쳐 그린 그래프](examples/field-population-fit/figures/01_observed_vs_simulated.png) · [알고리즘과 검증 결과](docs/field_simulation_comparison.md) · [관측/예측 CSV](examples/field-population-fit/observed_vs_simulated.csv). 로지스틱·폭염·관측 홍합 경쟁을 포함한 후보 모형을2010~2020년 자료로 보정하고2021~2024년 개체 수와 비교했다. `python -m foodweb.field_population --output results/new-fit`로 재현한다. 경쟁 모형은 큰 감소·제한된 회복을 나타냈지만 연간 변동과 재감소를 재현하지 못했고, 단순 기준 대비 예측 우월성도 제한적이다.

실제 생태계의 사건 후 회복을 다룬 자료는 [현장 연구와 회복 지수](docs/empirical_recovery.md), [PPT](presentation/field-recovery/현장연구와회복지수.pptx), [PDF](presentation/field-recovery/현장연구와회복지수.pdf)에 있다. MARINe의 실제 해조류 개체 수·조사 면적 원자료를 포함하고, Orwin–Wardle형 지수의 현장 기준선 및 다종 거리 확장을 구분했다. 원자료 재분석은 `python scripts/analyze_field_recovery.py`로 실행한다.

코드·알고리즘·선행연구·결과·원인을 자세히 이해하려면 [학습용 상세 PPT](presentation/study/상세설명.pptx) 또는 [PDF](presentation/study/상세설명.pdf)를 본다. 흰 배경 41장으로 구성했고, 기존 60개 주 교란 궤도에서 새로 계산한 먹이 공급·병목·감쇠 진단을 포함한다.

**연결 수와 관계의 세기를 구분하는 새 실험:** [세 모형 결과](examples/three-webs/report.md) · [관련 선행연구와 재현 범위](docs/interaction_studies.md) · [비교 PPT](presentation/세모형비교.pptx) · [PDF](presentation/세모형비교.pdf).

먹이사슬(3링크), 균등한 먹이그물1(6링크), 기존 먹이에 집중한 먹이그물2(같은6링크)를 같은 생리율·교란 조건에서 비교한다.
`python -m foodweb.three_webs --config configs/three_webs.json --output results/new-three-webs`로 주 비교20회와 집중도 탐색을 모두 실행한다.
이 실험은 문헌 아이디어의 설명용 확장이며 원논문 특정 사례의 정확한 재현은 아니다. 별도 3종 잡식 모듈은 `python -m foodweb.omnivory_motif --output results/new-motif`로 실행한다.

간단한 그림 위주로 이해하려면 [이해용 PPT 6장](presentation/이해용.pptx) 또는 [PDF](presentation/이해용.pdf)를 먼저 본다.

[발표 PPT](presentation/발표자료.pptx) · [발표 PDF](presentation/발표자료.pdf) · [대본·예상 질문 PDF](presentation/발표대본.pdf) · [편집용 대본](presentation/발표대본.docx)

본문 14장과 참고문헌·부록 3장으로 약 9~10분 발표를 구성했다. PPT 발표자 노트에도 대본을 넣었다.
실제 저장된 CSV로 다시 그린 한글 그래프를 사용했으며, 기본 부분 감소와 완전 제거 보조 실험을 구분한다.
사용법과 재생성 명령은 [presentation/README.md](presentation/README.md)에 있다.

## 설치와 실행

Python 3.12/Linux에서 검증했다. 저장소 루트에서:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m foodweb --config configs/default.json --output results/my-run
python -m pytest -q
```

`python -m foodweb` 한 번으로 실험 A/B/C, CSV, PNG/SVG 7종 이상, 해석 보고서를 생성한다.
이미 파일이 있는 출력 폴더에는 덮어쓰지 않는다. 새 실행마다 다른 `--output` 경로를 사용한다.
직접 의존성은 requirements.txt, 전체 검증 버전은 requirements-lock.txt에 고정했다.
GUI·데이터베이스·API 키·GPU는 필요 없다. 최초 설치에는 PyPI 접근이 필요하다.
제한된 홈 디렉터리에서 캐시 오류가 나면 `XDG_CACHE_HOME=/tmp/foodweb-cache MPLCONFIGDIR=/tmp/foodweb-mpl`을 명령 앞에 붙인다.

현재 클라우드에서는 `/workspace/foodweb-venv/bin/python`으로 실행할 수 있다.
발표용 기본 결과는 [examples/default/report.md](examples/default/report.md), 그래프는 [examples/default/figures](examples/default/figures)에 보존했다.
생물량 전체 시간자료와 모든 모델은 실제 실행 폴더 `results/verified/`에 있으며 대용량 반복 산출물은 Git에서 제외한다.

## 무엇을 비교하는가

- **A:** 동일 종 수·종별 생리 매개변수에서 사슬/희소/중간/고밀도 구조. 각 구조에서 중간 소비자 생물량을 20%, 50%, 80% 감소.
- **B:** 동일 중간 밀도 인접행렬·생리율에서 균등 식단과 한 먹이에 90%를 두는 식단. 선호별 기준 상태를 따로 형성한다.
- **C:** 동일 중간 밀도·균등 식단의 기준 상태에서 생산자/중간 소비자/최상위 포식자 감소.

각 반복은 독립 매개변수 표본이다. A의 구조들과 B의 선호 조건은 같은 반복 안에서 짝지어진다.
기본 4종은 가능한 구조 수가 적다. 체질량과 최대 섭식률은 링크를 더해도 고정하며 식단 행 합을 1로 정규화한다.
소비자 자기제한을 포함한다는 가정이 결과에 중요하다. [수학적 모델](docs/model.md)을 먼저 읽고 발표에 사용한다.

## 설정 변경

`configs/default.json`의 종 수, 반복 수, 난수 시드, 강도, 관측 기간, 임계값 및 생리 매개변수를 수정하거나 별도 JSON을 만든다.
`extends`는 해당 JSON 파일을 기준으로 상대 경로를 해석하며, 상속은 최상위 키 단위다(중첩 model/connectance를 바꾸면 전체 객체를 제공).

```bash
python -m foodweb --config configs/smoke.json --output results/quick
python -m foodweb --config configs/removal.json --output results/complete-removal
python -m foodweb --config configs/niche.json --output results/niche
```

`smoke`: 2회 반복, 나머지는 동일. `removal`: 2회 반복의 **100% 영구 제거** 보조 실험. 부분 감소와 다른 실험이다.
`niche`: 8종 niche 변형. 공존·유효 영양단계 조건을 만족하지 못하는 표본이 생길 수 있으며 재추출하지 않는다.
모두 탈락하면 결과와 진단을 저장한 뒤 종료 코드가 0이 아니며 탄력성 결론을 내리지 않는다.
기본 cascade에서 S를 바꾸면 `S−1 ≤ round(C S²) ≤ S(S−1)/2`를 만족하도록 C도 변경해야 한다.

## 결과 읽기

| 파일 | 내용 |
|---|---|
| config.json / metadata.json | 완전히 해석된 설정, 코드 커밋·수정 상태, Python/패키지 버전 |
| baselines.csv | 모든 후보의 공존/정상성 판정, 탈락 이유, 네트워크·매개변수 시드, TL, 국소 고유값 |
| results.csv | A/B/C 실험별 지표. 동일 trial_id는 동일 적분의 재사용이며 독립 표본이 아님 |
| summary.csv | 조건별 평균과 95% t 신뢰구간, 유효 표본 수와 총 실험 수 |
| paired_B.csv | 같은 반복·강도에서 특화−균등 차이의 평균과 짝지은 95% 구간 |
| species_metrics.csv | 종별 교란 전·후/대조군 생물량, 최대 감소율, 멸종 시간 |
| interactions.csv | 선호 가중치, 기준 상태의 포식 flux, 전체 Jacobian 원소 |
| numerical_checks.csv | 대표 궤도의 적분 허용오차/스텝 민감도 검사 |
| trajectories/*.npz | 모든 후보 burn-in, 대조군, 고유 교란군의 time와 biomass 배열 |
| models/*.npz | 인접행렬 및 실제 사용한 모든 종별 생리 매개변수 |
| figures/*.{png,svg} | 300 dpi PNG와 벡터 SVG |
| report.md | 실행 결과와 해석상 주의점 |

전체 시간자료를 CSV로 읽어 발표에 활용할 수 있다:

```python
import numpy as np
import pandas as pd
z = np.load('results/verified/trajectories/chain-0-balanced-s1-d0.8.npz')
df = pd.DataFrame(z['biomass'], columns=[f'S{i}' for i in range(z['biomass'].shape[1])])
df.insert(0, 'time', z['time'])
df.to_csv('results/chain-time-series.csv', index=False)
```

회복 시간 NaN은 회복을 관측하지 못했다는 뜻이다. 임의로 0이나 관측 종료 시간으로 바꾸지 않는다.
95% 구간은 평균의 t 구간이며, 작은 표본·비율·미회복이 있는 경우 해석이 제한된다. 표준편차나 개별 관측 범위가 아니다.
회복 비율 그래프와 함께 해석한다. 그림 오차막대는 95% t 구간이다. 독립 표본이 없는 조건의 구간은 비워 둔다.

## 검증과 확인된 결과

수학적 테스트는 로지스틱 해석해, 대사 지수감쇠 해석해, 영양 전달 질량 수지, Holling 포화 상한,
멸종 사건 시점·흡수 경계, 음수 방지, 대조군 보정, 주기 궤도 대조, 미회복 검열, 고정 섭식 능력 등을 검사한다.
기본 설정은 40개 기준 상태, 168개 고유 교란 적분(216개 A/B/C 분석 행)을 실행했다.
모든 기본 교란이 회복했고 2차 멸종은 없었다. A의 평균 회복 시간은 이 실행에서 사슬 52.42T, 고밀도 12.17T였다.
완전 제거 보조 실험에서는 생산자 제거 후 나머지 3종이 멸종했으나, 중간 밀도 그물의 중간 소비자/최상위 제거에서는 추가 멸종이 없었다.
이 값들은 강한 자기제한·4종·선택된 관측 기간에서의 합성 결과다. “복잡하면 항상 안정하다”는 결론을 허용하지 않는다.
선호 특화의 효과는 교란 강도에 따라 방향이 달라졌으며, 연결 수보다 무조건 중요하다는 주장도 지지하지 않는다.

## 구조와 참고

```text
foodweb/networks.py     # chain/cascade/niche, 정규화, 영양단계
foodweb/model.py        # RHS, flux, allometry, event 기반 멸종 적분
foodweb/metrics.py      # 대조군 비교, 회복, 다양성, Jacobian
foodweb/experiments.py  # 시드, A/B/C, 수치 민감도, CSV
foodweb/plots.py        # 그래프와 실행 보고서
tests/                 # 수학·실험 설계 검증
configs/               # 기본·빠른·완전 제거·niche 설정
docs/                  # 방정식·단위·문헌·발표 해석
examples/              # 실제 실행 CSV/그래프/보고서 표본
```

논문 4편의 DOI, 목적·방법·가정·한계 및 원문 접근 범위는 [docs/literature.md](docs/literature.md)에 정리했다.
원문 사이트 접근이 차단되어 세부 조건을 완전히 검증하지 못했다. [docs/model.md](docs/model.md)의 가정과 원논문을 동일시하지 않는다.
설치·실험은 외부 문헌 사이트 없이 재현할 수 있다. 원문 접근 및 실제 실험 자료를 추가하면 문헌 대조와 매개변수 추정을 보완할 수 있다.
