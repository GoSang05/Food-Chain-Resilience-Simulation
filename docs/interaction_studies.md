# 연결 수만으로 안정성을 설명할 수 없는가?

실제 생태계에서 사건 이후 개체 수·군집 회복을 추적한 현장 연구와 원자료 재분석은 [empirical_recovery.md](empirical_recovery.md)에 따로 정리했다. 이 문서의 McCann·Neutel 등은 모형·상호작용·안정성 개념을 설명하는 배경 자료다.

## 이번 요청에 맞는 선행연구

| 논문 | 다룬 사례·방법 | 이번 실험과 연결되는 내용 | 같은 의미로 쓰면 안 되는 것 |
|---|---|---|---|
| McCann, Hastings & Huxel (1998). **Weak trophic interactions and the balance of nature.** Nature 395, 794–798. DOI [10.1038/27427](https://doi.org/10.1038/27427) | 먹이그물 동역학에서 상호작용 강도를 바꾸고 소비자–자원 진동·공존을 분석하는 연구. 3종 사슬에 잡식 경로를 더하는 모듈이 관련 사례 | 약하거나 중간 강도의 상호작용과 강한 경로의 배분이 동역학을 바꿀 수 있다는 출발점 | 진동 억제·지속성과 우리가 정한 유한 교란 후 회복 시간을 동일시하지 않음. 모든 약한 연결이 언제나 안정화한다는 명제도 아님 |
| Neutel, Heesterbeek & de Ruiter (2002). **Stability in real food webs: weak links in long loops.** Science 296, 1120–1123. DOI [10.1126/science.1068326](https://doi.org/10.1126/science.1068326) | 실제 먹이그물의 상호작용과 피드백 고리 구조를 이용한 안정성 분석 | 링크 수뿐 아니라 강도가 어느 경로·고리에 배치됐는지가 중요하다는 근거 | 경험 먹이그물의 행렬 안정성 결과를 이 4종 ODE의 회복 시간 실험으로 재현했다고 부르지 않음 |
| McCann & Hastings (1997). **Re-evaluating the omnivory–stability relationship in food webs.** Proceedings of the Royal Society B 264, 1249–1254. DOI [10.1098/rspb.1997.0172](https://doi.org/10.1098/rspb.1997.0172) | 잡식의 존재 여부와 세기에 따른 모듈 동역학 | 같은 잡식 구조에서도 배분을 바꾸면 다른 동역학을 가질 수 있다는 관련 연구 | 잡식 연결 하나를 더하면 반드시 유한 교란 회복이 빨라진다고 해석하지 않음 |
| Jacquet et al. (2016). **No complexity–stability relationship in empirical ecosystems.** Nature Communications. DOI [10.1038/ncomms12573](https://doi.org/10.1038/ncomms12573) | 경험적 정량 먹이그물과 실현 상호작용을 이용한 국소 안정성 분석 | 복잡성 하나로 설명하기 어렵다는 배경 | 국소 안정성과 저항성·회복·멸종 강건성은 서로 다른 지표 |

## 실제로 확인한 범위

2026-11-30 기준 Nature·Science·Royal Society·DOI·PMC 원문/메타데이터 사이트의 접근이 환경의 도메인 제한으로 차단되었다. 위 표는 관련 문헌의 개념과 확인 가능한 2차 자료에 근거한 방법론 수준의 정리다. **원문 본문·보충자료를 모두 읽고 정확히 재현했다고 주장하지 않는다.**

접근 가능한 다음 공개 자료를 읽고 검토했다.

1. [Computational_Ecology_Analysis](https://github.com/alan30408/Computational_Ecology_Analysis), 커밋 `7c5014c1468d51aac30d9aae7519bcc2714dec7e`의 README와 `Differential_Equation_Model.ipynb`.
   - McCann et al. (1998)의 제목·저자·연도와 3종 R–C–P 잡식 모듈을 설명하는 **2차 교육용 구현**이다. 저자 공식 코드나 동료심사 검증 자료로 취급하지 않는다.
   - K=1, x_C=0.4, x_P=0.08, y_C=2.009, y_P=5, R_0=0.16129, C_0=0.5라는 숫자를 확인했다. 이 숫자가 원논문의 해당 조건과 정확히 일치하는지는 원문 대조가 필요하다.
   - 이 자료의 먹이 손실과 포식자 이득에 쓰인 분모가 서로 다른 부분을 발견했다. 그대로 복사하지 않았다. 위상도만 보고 카오스·안정성을 확정하는 해석도 채택하지 않았다.
2. [stability-top-omnivores](https://github.com/mtbaumgartner/stability-top-omnivores), 커밋 `48ebbc39cf22e0ed7a1b5877bc564d74e12ce8b1`.
   - Baumgartner & Faria (2022), *The sensitivity of complex dynamic food webs to the loss of top omnivores*의 공개 분석 저장소다. 잡식·생물에너지 ODE·제거 실험의 구현을 참고 확인했다.
   - 검토한 코드에 정의되지 않은 변수와 모델식 불일치가 있어 본 실험의 검증된 기반으로 가져오지 않았다. 이 논문의 결과를 재현했다고 하지 않는다.
3. [Origin-omnivory-and-stability](https://github.com/Monsauce/Origin-omnivory-and-stability), 커밋 `f4b828f399e6c9612fd17ae9da5cd0c567157292`.
   - 잡식과 실험 먹이그물의 안정성에 관한 실제 데이터 공개 사례임을 확인했다. 공개 자료 DOI는 10.5281/zenodo.593495이며 저널 논문 DOI와 구분한다. 이번 결과에 해당 데이터가 사용된 것은 아니다.

원문 접근용으로 `doi.org`, `www.nature.com`, `www.science.org`, `royalsocietypublishing.org`, `pmc.ncbi.nlm.nih.gov`, `api.crossref.org`를 환경 설정 **초안**에 추가했다. 초안 저장만으로 현재 네트워크가 변경되거나 원문 검증이 완료되지는 않는다.

## 구현 1: 요청한 세 모형의 설명용 비교

실행: `python -m foodweb.three_webs --config configs/three_webs.json --output results/new-three-webs`

기존의 4종 Holling II 생물량 모형을 유지한다. 생산자와 생리율·자기제한은 동일하며 먹이 선택 가중치만 바꾼다.

| 조건 | 연결 수 | 가중치 |
|---|---:|---|
| 먹이사슬 | 3 | 바로 아래 종만 먹음 |
| 먹이그물 1 | 6 | 각 소비자의 연결된 먹이에 균등 배분 |
| 먹이그물 2 | 6 | 사슬에서 먹던 먹이에 약 99~99.25%, 나머지는 합계 0.75~1% |

`W(λ)=(1−λ) W_uniform + λ W_chain`이다. 그물 1은 λ=0, 그물 2는 λ=0.985이다. 그물 2의 모든 추가 연결은 여전히 양수다.
같은 포식자의 총 가중치는 항상 1이고 최대 섭식률 q도 같다. 따라서 연결 증가를 총 섭식 능력 증가와 혼동하지 않는다.
주 비교는 중간 소비자 S1의 80% 감소이며, 20%·50%도 전부 계산한다. 같은 난수 표본 번호의 생리율은 세 조건이 정확히 공유한다.
20회 독립 매개변수 표본과 전체 집중도 범위의 별도 5회 반복을 사용한다. 공존 실패 표본을 원하는 방향의 표본으로 대체하지 않는다.

이 실험은 “같은 연결 수라도 거의 쓰지 않는 대체 먹이와 충분히 사용하는 대체 먹이는 다르다”를 설명한다. **McCann이나 Neutel의 특정 그림·관측 먹이그물·원래 매개변수를 그대로 재현한 실험은 아니다.**
포식 가중치는 실현 상호작용 강도와 같지 않으므로 실제 포식 flux와 기준 평형의 Jacobian 원소도 공개한다.
큰 효과를 보기 위해 극단적인 집중도를 설명용으로 선택했으며, 이 비율을 현장 측정값이나 사전등록 조건으로 가장하지 않는다. 예비 탐색 뒤의 선택이라는 점과 선택하지 않은 전체 λ 결과를 함께 공개한다.
평형 생물량도 달라지므로 가중치의 직접 효과와 평형 변화에 따른 효과를 완전히 분리하지 못한다. 종 수 4와 강한 자기제한 d=1의 범위에서만 해석한다.

## 구현 2: 문헌과 관련된 3종 잡식 모듈

실행: `python -m foodweb.omnivory_motif --output results/new-omnivory-motif`

R→C→P 사슬에 R→P 경로를 추가한다. P의 C에 대한 가중치가 ω, R에 대한 가중치가 1−ω다. ω=1이면 2링크 사슬이고 ω<1이면 3링크 잡식 모듈이다.
2차 자료의 수치로 탐색하되 먹이 손실과 포식자 이득은 하나의 일관된 Q로 계산한다. 전달 효율 1, 소비자 자기제한 0의 축약 모듈이므로 구현 1과 수치를 합치지 않는다.
ω=1, 0.99, 0.95, 0.9, 0.85, 0.8, 0.7, 0.6, 0.5를 모두 저장한다. 강한 잡식 조건 일부는 중간 소비자가 교란 전에 멸종한다. 이를 “조용해서 안정적”이라고 부르거나 정상 공존 조건의 회복 시간과 합치지 않는다.
진동·변동계수와 최저 생물량을 보고하며 카오스, 리아푸노프 지수, 논문의 분기점 재현을 주장하지 않는다.

## 아직 남은 원문 검증

McCann 논문의 정확한 Q 분모·에너지 단위·기능반응·그림별 상수와 원래의 안정성 지표, Neutel 논문의 경험 행렬·고리 분석을 원문과 대조해야 한다.
현재 전달할 수 있는 것은 관련 연구의 확인 범위를 표시한 문헌 정리, 잡식 모듈의 독립 탐색 구현, 요청한 세 모형의 통제된 설명용 실험이다. **원논문 사례의 정확한 재현은 원문 접근 전에는 완료라고 표시할 수 없다.**
