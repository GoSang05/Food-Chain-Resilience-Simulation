"""Charts and an evidence-based report for the three fixed scenarios."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import networkx as nx
from .three_webs import LABELS


def render(out: Path, cfg: dict) -> None:
    font=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if font.exists():
        font_manager.fontManager.addfont(str(font));plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
    plt.rcParams.update({'font.size':13,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False})
    figdir=out/'figures';figdir.mkdir(exist_ok=True)
    def save(fig,name):
        fig.tight_layout(pad=1.2)
        for ext in ['png','svg']:fig.savefig(figdir/f'{name}.{ext}',dpi=240,bbox_inches='tight',facecolor='white')
        plt.close(fig)
    result=pd.read_csv(out/'results.csv');summary=pd.read_csv(out/'summary.csv')
    baseline=pd.read_csv(out/'baselines.csv');paired=pd.read_csv(out/'paired_differences.csv')
    cases=list(cfg['cases']);colors=['#666666','#326A9B','#AF6341']
    primary=result[(result.phase=='main')&(result.disturbance==cfg['primary_disturbance'])]
    fig,axes=plt.subplots(1,3,figsize=(13,4.5))
    for ax,case in zip(axes,cases):
        m=np.load(out/'models'/f'main-0-{case}.npz');w=m['weights'];g=nx.from_numpy_array(w.T,create_using=nx.DiGraph)
        pos={0:(0,0),1:(0,1),2:(1,0),3:(1,1)}
        nx.draw_networkx_nodes(g,pos,ax=ax,node_color='white',edgecolors='black',node_size=1050)
        nx.draw_networkx_labels(g,pos,ax=ax,labels={0:'R',1:'C1',2:'C2',3:'P'},font_size=15)
        nx.draw_networkx_edges(g,pos,ax=ax,width=[.6+4*w[j,i] for i,j in g.edges],node_size=1050,arrowsize=20)
        for i,j in g.edges:
            nx.draw_networkx_edge_labels(g,pos,ax=ax,edge_labels={(i,j):f'{100*w[j,i]:.4g}%'},font_size=10,rotate=False,
                                        label_pos=.25 if (i,j)==(0,3) else (.75 if (i,j)==(1,2) else .5))
        ax.set_title(f'{LABELS[case]}\nL={int((w>0).sum())}, C={(w>0).mean():.4f}')
        ax.set_axis_off()
    fig.supxlabel('화살표: 먹이 → 소비자   |   선 위 숫자: 소비자의 먹이 선택 가중치',fontsize=12)
    save(fig,'01_networks')

    fig,ax=plt.subplots(figsize=(8.5,4.6))
    for i,(case,color) in enumerate(zip(cases,colors)):
        s=summary[(summary.phase=='main')&(summary.case==case)&(summary.disturbance==cfg['primary_disturbance'])&(summary.metric=='recovery_time')]
        if s.empty:continue
        s=s.iloc[0]
        if np.isfinite(s['mean']):
            ax.bar(i,s['mean'],color=color,width=.55)
            if np.isfinite(s.ci_lower):ax.errorbar(i,s['mean'],yerr=[[s['mean']-s.ci_lower],[s.ci_upper-s['mean']]],color='black',capsize=5)
            ax.text(i,(s.ci_upper if np.isfinite(s.ci_upper) else s['mean'])+3,f"{s['mean']:.1f}",ha='center')
        else:ax.text(i,0,'회복 관측 없음',ha='center')
    ax.set(xticks=range(3),xticklabels=[LABELS[c] for c in cases],ylabel='회복 시간 (모델 시간 T)')
    ax.set_ylim(0,None)
    save(fig,'02_recovery')

    fig,ax=plt.subplots(figsize=(9,4.8))
    for case,color in zip(cases,colors):
        curves=[]
        for rep in primary[primary.case==case].replicate.unique():
            tr=np.load(out/'traces'/f'main-{rep}-{case}-d{cfg["primary_disturbance"]:g}.npz')
            x=tr['time'];y=tr['max_relative_distance'];curves.append(y)
            ax.plot(x,y,color=color,alpha=.12,lw=.8)
        if curves:ax.plot(x,np.mean(curves,axis=0),color=color,lw=2.5,label=LABELS[case])
    ax.axhline(cfg['recovery_tolerance'],linestyle='--',color='black',lw=1,label='회복 범위 경계')
    visible_end=min(cfg['horizon'],max(220,float(primary.recovery_time.max())+40))
    ax.set(xlim=(0,visible_end),ylim=(0,None),xlabel='교란 후 시간 (T)',ylabel='대조군과의 최대 종별 상대 차이')
    ax.legend(frameon=False)
    save(fig,'03_return')

    sweep=result[result.phase=='sweep'];base=baseline[(baseline.phase=='sweep')&baseline.accepted]
    fig,axes=plt.subplots(1,2,figsize=(12,4.3))
    for ax,key,data in [(axes[0],'recovery_time',sweep),(axes[1],'local_max_real_eigenvalue',base)]:
        for rep,frame in data.groupby('replicate'):
            frame=frame.sort_values('concentration');ax.plot(frame.concentration,frame[key],color='0.7',alpha=.6,lw=.8)
        f=data.groupby('concentration')[key].mean();ax.plot(f.index,f.values,'o-',color='#326A9B',label='반복 평균')
        ax.axvline(cfg['cases']['web2'],linestyle=':',color='#AF6341',label='먹이그물 2')
        ax.set_xlabel('기존 사슬 먹이에 대한 집중도 λ')
    axes[0].set_ylabel('회복 시간 (T)')
    axes[1].set_ylabel('Jacobian 최대 실수 고유값 (1/T)');axes[1].axhline(0,color='black',lw=.7)
    axes[0].legend(frameon=False)
    save(fig,'04_sweep')

    fig,ax=plt.subplots(figsize=(8.5,4.5))
    for case,color in zip(cases,colors):
        f=result[(result.phase=='main')&(result.case==case)].groupby('disturbance').recovery_time.mean()
        ax.plot(f.index*100,f.values,'o-',label=LABELS[case],color=color,lw=2)
    ax.set(xlabel='교란 대상 생물량 감소 (%)',ylabel='회복 시간 (T)',xticks=[x*100 for x in cfg['disturbances']])
    ax.legend(frameon=False)
    save(fig,'05_strengths')

    text=['# 세 모형의 비교','', '**이 실험은 논문 아이디어의 설명용 구현이며 원논문 사례의 정확한 재현은 아니다.**',
          '원문 접근 제한과 확인 범위는 docs/interaction_studies.md에 기록했다.','',
          '## 바꾼 것과 고정한 것','',
          '- 먹이사슬: 4종·3링크. 먹이그물 1과 2: 같은 4종·같은 6링크.',
          '- 먹이그물 1: 각 소비자에게 연결된 먹이의 가중치가 균등하다.',
          '- 먹이그물 2: 이전 사슬에서 먹던 종에 가중치가 집중된다. 새로 추가된 연결은 양수지만 약하다.',
          '- 같은 반복에서 최대 섭식률·체질량·대사율·자기제한·초기화 절차·교란 대상 종은 같다.',
          '- 같은 생리율이라도 먹이 선호가 달라 기준 평형 생물량은 다르다. 평형 생물량까지 통제한 인과 실험은 아니다.',
          '- λ는 가중치를 배분하는 실험 조작이며 실현된 상호작용 강도 그 자체가 아니다. 실제 Q와 Jacobian은 interactions.csv에 저장했다.','',
          '## 주 비교','',f"중간 소비자 S{cfg['target']}의 생물량 {cfg['primary_disturbance']:.0%} 감소, 각 조건 계획 반복 {cfg['replicates']}회.",
          '', '| 모형 | 기준 통과 | 회복 수/교란 수 | 평균 회복 시간 T | 95% t 구간 |','|---|---:|---:|---:|---|']
    for case in cases:
        f=primary[primary.case==case];b=baseline[(baseline.phase=='main')&(baseline.case==case)]
        s=summary[(summary.phase=='main')&(summary.case==case)&(summary.disturbance==cfg['primary_disturbance'])&(summary.metric=='recovery_time')]
        if len(s):
            s=s.iloc[0];text.append(f"| {LABELS[case]} | {int(b.accepted.sum())}/{len(b)} | {int(f.recovered.sum())}/{len(f)} | {s['mean']:.2f} | [{s.ci_lower:.2f}, {s.ci_upper:.2f}] |")
    text += ['', '미회복 시간은 NaN이다. 위 평균과 구간은 회복 표본에 한정되며 회복 비율을 함께 본다.','', '## 짝지은 차이','',
             '양수는 앞 모형의 회복이 더 느렸다는 뜻이다. 같은 반복끼리 차이를 냈다.']
    for _,s in paired[paired.disturbance==cfg['primary_disturbance']].iterrows():
        text.append(f"- {s.contrast}: {s['mean']:.2f} T, 95% 구간 [{s.ci_lower:.2f}, {s.ci_upper:.2f}], n={int(s.n)}")
    text += ['', '## 해석 범위','',
             '세 모형은 예시를 이해하기 위한 고정된 합성 조건이다. 이 표본의 차이를 “연결이 많으면 언제나 좋다” 또는 “강한 링크는 언제나 나쁘다”로 일반화하지 않는다.',
             '그물 2는 추가 먹이에 배분되는 비중이 매우 작아 대체 경로의 효과가 약해진 사례다. 모든 링크를 세게 하거나 대사율을 바꾼 것이 아니다.',
             '공통 설정에서 하나의 대표 구조와 교란 대상에만 결론을 한정한다. 전체 λ 범위와 20/50/80% 결과도 함께 공개한다.',
             '예비 무잡음 탐색에서 현상을 확인한 뒤 λ=0.985를 설명용 사례로 선택했다. 사전등록 실험이 아니며 독립 난수의 20회 표본은 새 무작위 표본 확인이지 외부 생태계 검증이 아니다.',
             '균등 식단이 반드시 자연스럽거나 최적이라는 뜻은 아니다. 강한 소비자 자기제한 d=1의 영향, 작은 종 수와 다른 종 교란에 대한 민감도는 남아 있다.',
             '국소 고유값과 유한 교란 회복은 다른 개념이다. 연결 밀도 C=L/S²이며 자가포식은 없다.','',
             '## 검증','',f"수치 검사: {len(pd.read_csv(out/'numerical_checks.csv'))}개. 상세는 numerical_checks.csv.",
             '모든 후보·탈락 사유·난수 시드·실제 모델·대조군과 교란군 궤도를 보존했다.']
    (out/'report.md').write_text('\n'.join(text)+'\n')
