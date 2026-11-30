# 참고 논문, 확인 범위와 이번 모형의 차이

이 프로젝트는 다음 네 논문의 연구 질문을 연결한 **교육용 축약 모형**이다. 원논문 전체 재현물이 아니다.
이 실행에서 doi.org 및 nature.com 원문 요청은 네트워크 프록시의 403으로 차단되었다. 아래 원논문별 정리는 알려진 방법론 수준이며, 원문 세부 조건·표·보충자료를 직접 검증했다고 주장하지 않는다.
특히 기본값은 원논문에서 추출한 수치가 아니다. 발표에서 논문별 구체 수치·표본 수·통계적 결론을 인용하려면 원문을 추가 확인해야 한다.

| 논문 | 연구 목적과 방법론 | 주요 가정/한계 | 이번 프로젝트가 사용하는 것과 생략한 것 |
|---|---|---|---|
| Brose et al. (2006), *Allometric scaling enhances stability in complex food webs*, Ecology Letters, [DOI](https://doi.org/10.1111/j.1461-0248.2006.00978.x) | 체질량에 따른 생리율 스케일링과 포식자–먹이 크기 관계가 복잡한 먹이그물의 동적 지속성에 미치는 영향을 생물에너지 모델로 연구 | 합성 네트워크, 체질량/기능반응 등의 가정에 의존. 모든 먹이그물에서 링크 증가가 회복을 보장한다는 논문이 아님 | 체질량에 따른 소비자율 변화와 생물량 수지 개념 사용. 원논문의 기능반응·체질량 표본 설계·수치상수·지속성 실험은 재현하지 않음. 소비자 dB² 항은 이번 구현의 추가 가정 |
| Dunne, Williams & Martinez (2002), *Network structure and biodiversity loss in food webs: robustness increases with connectance*, Ecology Letters, [DOI](https://doi.org/10.1046/j.1461-0248.2002.00354.x) | 경험적 먹이그물에서 무작위/연결도 기반의 일차 종 제거와 뒤따르는 구조적 2차 멸종을 조사 | 먹이를 모두 잃었는지에 따른 위상적 종속성. 생물량 ODE와 회복 시간을 측정하는 방법과 다름 | 연결 밀도와 2차 멸종 개념을 참고. 본 프로그램은 동역학적 감소/완전 제거 후 임계 생물량을 판정하며 순차 제거 robustness 곡선을 재현하지 않음. 따라서 결과를 이 논문의 직접 검증이라고 부르지 않음 |
| Jacquet et al. (2016), *No complexity–stability relationship in empirical ecosystems*, Nature Communications, [DOI](https://doi.org/10.1038/ncomms12573) | 정량적 경험 먹이그물의 상호작용 구조를 이용해 복잡성과 국소 안정성의 관계를 검토; community matrix/Jacobian과 실현 상호작용 구조가 핵심 | 국소 선형 안정성은 큰 충격 뒤 회복, 멸종 저항성과 동일하지 않음. 행렬 구성·평형 가정의 영향을 받음 | 링크 수만으로 설명하지 않고 w·Q·Jacobian을 구분. 평형 후보에서만 고유값 보고. 경험 자료 수집·행렬 추정·null model 분석은 재현하지 않음 |
| Williams & Martinez (2000), *Simple rules yield complex food webs*, Nature, [DOI](https://doi.org/10.1038/35004572) | 하나의 niche 축과 연속 먹이 범위를 가진 생성 규칙으로 먹이그물 구조를 설명 | 단일 축의 연속 식단 가정. 그 자체로 생물량 동역학/회복력 모델은 아님 | niche 축·Beta 범위·중심 추출 규칙을 선택 옵션으로 구현. 자가포식을 제거하며 입력 C를 정확히 맞추는 추가 추출은 하지 않음. 기본 실험은 별도의 chain-backbone cascade 변형 |

실제로 열람한 보조 자료:

- [ATNr CRAN mirror 설명](https://github.com/cran/ATNr/blob/master/DESCRIPTION)
- [ATNr vignette](https://github.com/cran/ATNr/blob/master/vignettes/ATNr.Rmd)
- [ATNr niche 생성 코드](https://github.com/cran/ATNr/blob/master/R/fw_generative_models.R)

ATNr 문서는 allometric trophic model과 niche 생성의 공개 구현을 대조하는 데 사용했다(열람일 2026-11-30, 확인 커밋 `5d8065d2ae7c618a88da460c407546de637ae217`).
이 프로젝트의 코드는 독립적으로 작성했다. ATNr는 Allesina 등의 수정 niche 규칙, 연결성 검사/재추출을 사용하므로 이 구현과 같지 않다.
ATNr 문서도 네 원논문 전체를 대신하지 않는다.

원문 접근이 가능해지면 확인할 사항: Brose의 정확한 기능반응과 크기비 실험 설계, Dunne의 제거 순서/기저종 처리 및 robustness 정의, Jacquet의 행렬 추정과 null model, Williams–Martinez의 원래 자가포식 처리.
이 미확인 항목을 코드가 정확히 재현했다고 발표하지 않는다. 실제 생태계를 예측하려면 현장 생물량·대사율·섭식률 자료를 이용한 추정과 독립 검증이 필요하다.
