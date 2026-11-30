"""Overlay simulated counts on observations, preserving validation failures."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from .field_population import LABELS


def render(out: Path) -> None:
    font=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if font.exists():
        font_manager.fontManager.addfont(str(font));plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
    plt.rcParams.update({'font.size':14,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False})
    figdir=out/'figures';figdir.mkdir(exist_ok=True)
    def save(fig,name):
        fig.tight_layout(rect=(0,.045,1,1))
        for ext in ['png','svg','pdf']:fig.savefig(figdir/f'{name}.{ext}',dpi=240,bbox_inches='tight',facecolor='white')
        plt.close(fig)
    p=pd.read_csv(out/'observed_vs_simulated.csv');curves=pd.read_csv(out/'continuous_simulations.csv')
    metrics=pd.read_csv(out/'metrics.csv');meta=json.loads((out/'fit.json').read_text());cfg=meta['config']
    cutoff=cfg['train_last_year']+1;colors={'logistic':'#999999','heatwave':'#AF6341','heatwave_competition':'#326A9B'}
    fig,ax=plt.subplots(figsize=(11.5,5.9))
    ax.axvspan(cfg['heatwave_start'],cfg['heatwave_end'],color='0.92',label='폭염 입력 기간')
    ax.axvline(cutoff,color='0.4',ls=':',lw=1.4)
    for model,color in colors.items():
        f=curves[curves.model==model]
        ax.plot(f.time.where(f.time<cutoff),f.predicted_count,color=color,lw=2,label=LABELS[model])
        # Include the preceding grid point to join fit and forecast without a gap.
        after=f.time>=cutoff;first=max(0,int(np.flatnonzero(after)[0])-1)
        ax.plot(f.time.iloc[first:],f.predicted_count.iloc[first:],color=color,lw=2,ls='--')
    train=p.split!='validation';test=~train
    ax.plot(p.loc[train,'time'],p.loc[train,'count'],'o',color='black',ms=5,label='실제 관측(추정에 사용)')
    ax.plot(p.loc[test,'time'],p.loc[test,'count'],'o',mec='black',mfc='white',ms=7,label='실제 관측(추정에 미사용)')
    ax.set(xlabel='실제 조사 시점 (년)',ylabel='38㎡ 조사구 개체 수 (개체)',ylim=(0,None),xlim=(2010,2024.8),title='시뮬레이션 곡선과 실제 관측의 직접 비교')
    ax.legend(frameon=False,fontsize=10,loc='upper right')
    fig.text(.09,.012,'실선: 2010~2020 자료로 계수 추정   |   점선: 2021~2024 예측. 관측값으로 중간 상태를 덮어쓰지 않음.',fontsize=10)
    save(fig,'01_observed_vs_simulated')
    fig,ax=plt.subplots(figsize=(10,5.4));v=p[p.split=='validation']
    ax.plot(v.year,v['count'],'ko-',lw=2,label='실제 관측')
    for model in ['heatwave','heatwave_competition']:
        ax.plot(v.year,v[model],'o--',color=colors[model],lw=2,label=LABELS[model])
    ax.plot(v.year,v.last_observation_benchmark,':',color='0.5',lw=2,label='2020년 관측값 유지(단순 기준)')
    ax.set(xlabel='검증 연도',ylabel='개체 수 (개체)',xticks=v.year,ylim=(0,None),title='계수 추정에 쓰지 않은 4개 연도의 비교')
    ax.legend(frameon=False,fontsize=11)
    fig.text(.09,.012,'이미 알려진 과거 자료를 나눈 사후 시간분할 점검이며, 전향적 독립 검증은 아님.',fontsize=10)
    save(fig,'02_validation')
    forcing=pd.read_csv(out/'mussel_forcing_audit.csv');fig,ax=plt.subplots(figsize=(10,4.5))
    f=forcing[forcing.year>=2010];used=f[f.used_in_primary_fit_or_forecast]
    ax.step(np.r_[used.time,2024.8],np.r_[used.fraction.iloc[:],used.fraction.iloc[-1]]*100,where='post',color='#326A9B',label='모형에 입력한 피복률')
    ax.plot(used.time,used.fraction*100,'o',color='#326A9B',label='2020년까지 관측')
    unused=f[~f.used_in_primary_fit_or_forecast];ax.plot(unused.time,unused.fraction*100,'x',color='0.5',ms=8,label='입력에서 제외한 미래 관측')
    ax.axvline(cutoff,color='0.5',ls=':');ax.set(xlim=(2010,2024.8),ylim=(0,100),xlabel='연도',ylabel='홍합 피복률 (%)',title='경쟁 압력의 외생 입력과 미래 정보 차단')
    ax.legend(frameon=False,fontsize=11)
    fig.text(.09,.012,'동일 현장의 별도 CBS 격자 조사. 연도+0.5로 두고 다음 관측까지 유지. 예측에서는 2020년 값 유지.',fontsize=10)
    save(fig,'03_forcing')
    validation=metrics[metrics.phase=='validation'].set_index('model')
    primary=validation.loc['heatwave_competition'];simple=validation.loc['last_observation_benchmark']
    better=bool(primary.rmse_counts<simple.rmse_counts)
    report=['# 알고리즘으로 시뮬레이션한 개체 수와 실제 관측 비교','',
        '현장12,38㎡의 Postelsia 실제 개체 수와 새 개체군 모형을 같은 시간·단위로 비교했다. 기존 가상4종 생물량 그래프를 개체 수로 이름만 바꾼 것이 아니다.','',
        '## 알고리즘','',
        '`dN/dt = r N(1−N/K0) − μ H(t) N − c max(M(t)−Mref,0) N`','',
        '- N: 조사구 개체 수(개체). K0:2010~2013년 관측 평균 개체 수.',
        '- r:밀도 의존 성장률(1/년). μ:폭염기의 추가 사망률(1/년).',
        '- H:2014년 시작~2017년 시작 이전에1,나머지0인 근사 폭염 입력. 실제 일별 온도 강도가 아니다.',
        '- M:관측 홍합 피복률(0~1),Mref:2010~2013년 홍합 관측 평균. c:기준을 넘는 피복률의 추가 압력 계수.',
        '- 홍합 피복률은 동일 현장의 별도 MARINe CBS 격자 조사다.38㎡ 해조류 조사구와 동일한 공간에서 직접 측정한 경쟁 강도는 아니며 장소 수준의 대용 입력이다.',
        '- 과거 먹이망에서 포식자 감소 뒤 홍합이 확장됐다는 현장 연구를 참고한 경쟁 경로다. c를 단독 종간 인과 계수로 확정한 것은 아니다.',
        '- 입력이 일정한 구간에서는 dN/dt=aN−bN²의 해석해로 전진한다. 관측점을 보간해 선을 그린 것이 아니다.',
        '- 매개변수 추정:로그(1+개체 수) 오차제곱을 SciPy bounded least_squares로 최소화한다. 같은20개 시작점을 사용하고 훈련 오차가 최소인 해를 선택했다. 모든 시작점 결과도 저장했다.','',
        '## 무엇을 비교했는가','',
        '| 후보 모형 | 추정 계수 | 의미 |','|---|---|---|',
        '| 로지스틱만 | r | 외부 교란·추가 경쟁 없음 |',
        '| 폭염 추가 | r,μ | 직접 폭염 사망 반영 |',
        '| 폭염+홍합 경쟁 | r,μ,c | 실제 홍합 피복률에 연결된 추가 압력 |','',
        '주 모형은 결과를 보기 전에 설정한 폭염+홍합 경쟁 모형이며, 검증 결과가 불리해도 다른 이름으로 바꾸지 않는다. 세 후보의 결과를 모두 보고했다.','',
        '## 훈련과 검증','',
        f"초기값은2010년 첫 관측 {meta['initial_count']:.0f}개체이며 계산 결과가 맞춘 점으로 세지 않는다.2011~2020년10개 관측으로 계수를 추정하고2021~2024년4개 관측은 추정에서 제외했다.",
        '홍합 피복률도2020년까지만 입력하고 이후는 마지막 값으로 유지했다.2023년 실제 홍합 관측은 입력하지 않는다. 향후 새로운 폭염은 없다고 가정했다.',
        '예측 중 상태를 실제 관측값으로 리셋하지 않는다.2010년에서 끝까지 연속 전진한다.',
        '이미 여러 차례 본 시계열에 사후적으로 정한 시간분할이므로 사전등록·전향적 독립 검증으로 부르지 않는다.','',
        '## 결과','',
        '| 모형 | 훈련 RMSE(개체) | 검증 RMSE(개체) | 검증 MAE(개체) |','|---|---:|---:|---:|']
    for model,label in list(LABELS.items())+[('last_observation_benchmark','2020년값 유지')]:
        v=validation.loc[model];train=metrics[(metrics.phase=='training')&(metrics.model==model)]
        tr=f"{train.iloc[0].rmse_counts:.1f}" if len(train) else '—'
        report.append(f'| {label} | {tr} | {v.rmse_counts:.1f} | {v.mae_counts:.1f} |')
    report+=['',f"주 모형은 검증 RMSE 기준으로 단순한 마지막 관측값 유지 기준보다 {'작았다' if better else '작지 않았다'}. 이 비교를 통과하지 못했다면 예측력이 검증됐다고 결론내릴 수 없다.",'',
        f"단순 기준 대비 RMSE 변화는 {(primary.rmse_counts/simple.rmse_counts-1)*100:.1f}%다. 로그 공간 RMSLE는 주 모형 {primary.rmsle:.4f},단순 기준 {simple.rmsle:.4f}이며 이 지표에서는 {'개선됐다' if primary.rmsle<simple.rmsle else '개선되지 않았다'}. 검증점도4개뿐이라 확실한 우월성이나 외부 일반화를 입증하지 않는다.",'',
        '2022년과2024년의 급감 등 연간 진동을 부드러운 결정론 모형이 모두 설명할 수는 없다. 유생 유입·연도별 환경·추가 교란·관측 변동은 포함하지 않았다.','',
        '## 회복 지수도 같은 시점에서 비교','',
        'recovery_indices.csv에관측과각모형의2016→2021회복지수를나란히저장했다.기준은같은교란전개체수이고,각곡선의2016·2021값을사용한다.모형의초기피해깊이도관측과달라질수있다.','',
        '## 해석 범위','',
        '이것은 개체 수 관측으로 계수를 보정하고 검증 구간에 외삽한 후보 개체군 모형이다. 단순 곡선 겹침이나 훈련 적합도가 논문의 인과 경로 전체 또는 원래 가상4종 먹이망을 검증하지는 않는다.',
        '한 현장·10개 훈련 변화점·4개 검증점으로 계수를 확정할 수 없다. 홍합은 외생 관측 입력이며 홍합·포식자의 자체 동역학은 풀지 않았다. 상관된 스트레스의 영향을 분리하는 인과 실험도 아니다.',
        '주 모형의 경쟁계수c는 지정한 상한20에 도달했다. 단순 로지스틱의r도 상한3에 도달했다. 이를 정확히 식별된 생물학적 계수로 해석하지 않는다. 기본 경계는 그대로 공개하고,별도 훈련 경계 민감도 분석을 남긴다.',
        '계수의 경계 도달 여부와 최적화 민감도는 fit.json과optimizer_starts.csv에 있다. 신뢰구간·예측구간을 계산했다고 주장하지 않는다.','',
        '원자료 및 라이선스: data/field_postelsia/. 재현 명령: python -m foodweb.field_population --output results/new-fit.']
    (out/'report.md').write_text('\n'.join(report)+'\n')
