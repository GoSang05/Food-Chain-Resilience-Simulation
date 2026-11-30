# 실제 현장 개체 수 자료

논문: Gerraty FD, Ammann K, Douglas MA, George M, Lohse DP, Miner CM, Raimondi PT (2026). **Marine heatwave and keystone predator loss drive broad-scale decline and hinder recovery of a rocky intertidal kelp.** Ecological Applications.

- 저자 공개 저장소: https://github.com/fgerraty/Postelsia_Collapse
- 확인한 커밋: `cfada318dc35fb5996a5301265b432d169b50e3b`
- 데이터·코드 보관 DOI: https://doi.org/10.5281/zenodo.18274746 (저널 논문 DOI와 구분)
- 원본 파일: `data/processed/postelsia_plots.csv`
- 자료 설명: `data/README.md`
- 집계 방법 확인: `scripts/02_Postelsia.R`

`total`은 MARINe 고정 조사구에서 센 Postelsia palmaeformis의 실제 개체 수이며 `plot_area_m2`는 조사 면적이다. 이 파일은 모형에서 생성한 자료가 아니다. 저자가 보전 목적으로 익명화한 현장 번호만 유지한다.
원본 CSV와 자료 사전을 그대로 보존했으며 저장소의 MIT LICENSE도 함께 두었다. 원데이터 인용은 저자와 MARINe의 기여를 함께 표시한다.

`mussel_percent_cover.csv`도 같은 저자 커밋의 `data/processed/mussel_percent_cover.csv`를 보존했다. 이는 현장 전체 MARINe CBS 격자 조사에서 얻은 홍합 피복률이며38㎡ 해조류 개체 수 조사구와는 별개의 측정이다. 시뮬레이션에서는 장소 수준 경쟁 압력의 외생 대용 변수로 사용하며2020년 이후 값은 계수 추정·주 예측에서 제외한다.

저자와 같은 방식으로 현장·연도·계절별 개체 수 합/면적 합을 계산하고, 현장1~12는 여름,13~17은 봄 관측을 사용한다.
우리의 추가 지수 분석은 2010~2013년 평균을 기준,2016년을 교란 기간 말의 기준점,2021년을5년 후 시점으로 정했다. 기준 관측이2개 미만이거나 시점이 없으면 제외 사유를 기록하고 보간하지 않는다.
이 추가 지수는 원논문이 보고한 수치가 아니다. 논문의 pre/post 구분(2015년 기준)과도 같지 않다. 자연 변동과 지속된 질병 등 다른 요인을 제거한 인과 추정이 아니다.
