"""Exploratory 3-species omnivory motif; not an exact published reproduction.

The numerical constants were found in a secondary teaching notebook. We do NOT
inherit its asymmetric prey-loss/gain denominators: each transfer uses one Q.
python -m foodweb.omnivory_motif --output results/omnivory-motif
"""
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd
from .model import Model, integrate
from .experiments import load_config


def motif(omega: float) -> Model:
    """omega is the top predator's allocation to the intermediate consumer."""
    if not np.isfinite(omega) or not 0<=omega<=1:
        raise ValueError('omega must be in [0,1]')
    return Model(np.array([[0.,0,0],[1,0,0],[1-omega,omega,0]]),
                 np.array([1,0,0],bool),np.ones(3),np.ones(3),
                 np.array([0.,.4,.08]),np.array([0.,.4*2.009,.08*5]),
                 np.ones(3),np.array([.5,.16129,.5]),np.zeros(3),np.ones(3))


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default='results/omnivory-motif');args=parser.parse_args()
    out=Path(args.output)
    if out.exists() and any(out.iterdir()):raise ValueError('Output must be empty')
    out.mkdir(parents=True,exist_ok=True)
    cfg=load_config('configs/default.json')|{'extinction_threshold':1e-9,'sample_step':2.,'duration':6000.,'tail_duration':2000.,'omegas':[1.,.99,.95,.9,.85,.8,.7,.6,.5]}
    (out/'config.json').write_text(json.dumps(cfg,indent=2))
    rows=[]
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True)
    for omega in cfg['omegas']:
        m=motif(omega);tr=integrate(m,np.array([1.,.6,.4]),cfg['duration'],cfg)
        np.savez_compressed(out/f'omega-{omega:g}.npz',time=tr.time,biomass=tr.biomass)
        tail=tr.biomass[tr.time>=cfg['duration']-cfg['tail_duration']]
        for s in range(3):
            rows.append({'omega':omega,'species':s,'links':int((m.weights>0).sum()),'mean_biomass':float(tail[:,s].mean()),'min_biomass':float(tail[:,s].min()),'cv':float(tail[:,s].std()/max(tail[:,s].mean(),cfg['extinction_threshold'])),'extinction_time':tr.extinctions.get(s,np.nan),'all_species_survive':len(tr.extinctions)==0})
        if omega in [1.,.95,.85]:
            k=[1.,.95,.85].index(omega);mask=tr.time>=5000
            for s,label in enumerate(['R: resource','C: consumer','P: predator']):axes[k].plot(tr.time[mask],tr.biomass[mask,s],label=label,lw=1)
            axes[k].set_title(f'omega={omega:g}; links={int((m.weights>0).sum())}; surviving species={3-len(tr.extinctions)}')
            axes[k].set_ylabel('Biomass (model U)');axes[k].legend(fontsize=8,loc='upper right')
    axes[-1].set_xlabel('Time (model T)');fig.tight_layout()
    for ext in ['png','svg']:fig.savefig(out/f'motif.{ext}',dpi=240,bbox_inches='tight')
    pd.DataFrame(rows).to_csv(out/'summary.csv',index=False)
    (out/'README.md').write_text('# 3종 잡식 모듈의 탐색 계산\n\n원논문 사례의 정확한 재현이 아니다. 매개변수는 2차 교육 자료에서 확인했고 원문과의 직접 대조는 미완료다.\n\nω=1은 사슬, ω<1은 P가 R도 먹는 3링크 잡식 그물이다. 총 최대 섭식률은 같다. ω가 작아지면 R에 대한 의존이 강해진다.\n\n본 모듈은 소비자 자기제한 없이, 전달 효율 1인 별도 모형이다. 4종 주 비교와 수치를 합치지 않는다. 같은 포식 flux로 먹이 손실과 포식자 이득을 계산한다.\n\n이 설정에서 중간 소비자가 교란 이전에 멸종하는 조건은 회복성 비교 대상으로 사용하지 않는다. 진동의 불규칙성만으로 카오스나 리아푸노프 양성을 선언하지 않는다. CV는 변동의 크기이며 교란 회복 시간과 다르다.\n\n세부 근거와 원문 접근 한계: docs/interaction_studies.md.\n')
    print(pd.DataFrame(rows).groupby('omega').all_species_survive.first().to_string())


if __name__=='__main__':main()
