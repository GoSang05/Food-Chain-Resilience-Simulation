"""Plot actual observed sea-palm counts at a fixed-area monitoring site."""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT=Path(__file__).resolve().parents[1]


def main() -> None:
    path=ROOT/'data/field_postelsia/postelsia_plots.csv'
    raw=pd.read_csv(path)
    sample=raw[(raw.site_id==12)&raw.season.eq('Summer')&(raw.year>=2010)]
    observed=sample.groupby('year',as_index=False)[['total','plot_area_m2']].sum().sort_values('year')
    assert len(observed)>0 and observed.plot_area_m2.eq(38).all()
    assert np.equal(observed.total,np.floor(observed.total)).all()
    # Preserve observations in CSV; missing years are not observations or zeroes.
    observed['site_id']=12
    observed['density_per_m2']=observed.total/observed.plot_area_m2
    out=ROOT/'examples/field-recovery'
    observed.to_csv(out/'site12_observed_counts.csv',index=False)
    grid=observed.set_index('year').reindex(range(2010,2025))
    baseline=observed[observed.year.between(2010,2013)].total.mean()
    font=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if font.exists():
        font_manager.fontManager.addfont(str(font));plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
    plt.rcParams.update({'font.size':15,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False})
    for measure,ylabel,name in [('total','38㎡ 조사구에서 센 개체 수 (개체)','observed_population_counts'),
                                ('density_per_m2','개체 밀도 (개체/㎡)','site12_observed_density')]:
        fig,ax=plt.subplots(figsize=(11.5,5.8))
        ax.axvspan(2014,2016,color='0.92',label='해양 폭염 기간')
        reference=baseline if measure=='total' else baseline/38
        ax.axhline(reference,color='0.5',ls='--',lw=1.2,label='2010~2013년 평균')
        ax.plot(grid.index,grid[measure],'-o',color='#326A9B',lw=2.2,ms=6,label='실제 관측')
        for year,offset in [(2013,(-30,14)),(2015,(-25,18)),(2021,(-10,15)),(2024,(-43,15))]:
            value=float(observed.loc[observed.year==year,measure].iloc[0])
            label=f'{int(value):,}개체' if measure=='total' else f'{value:.2f}'
            ax.annotate(label,(year,value),xytext=offset,textcoords='offset points',fontsize=14)
        ax.set(xlabel='조사 연도',ylabel=ylabel,xticks=range(2010,2025,2),xlim=(2009.7,2024.5),ylim=(0,float(observed[measure].max())*1.18))
        ax.set_title('실제로 센 해조류 개체 수의 변화' if measure=='total' else '같은 자료를 개체 밀도로 표시',loc='left',pad=20,fontsize=20)
        ax.legend(frameon=False,fontsize=12,loc='upper right')
        fig.text(.08,.025,'현장 12 · 매년 여름 · Postelsia palmaeformis · Gerraty et al.(2026) / MARINe 공개 원자료',fontsize=11)
        fig.tight_layout(rect=(0,.055,1,1))
        for suffix in ['png','svg','pdf']:fig.savefig(out/f'{name}.{suffix}',dpi=260,bbox_inches='tight',facecolor='white')
        plt.close(fig)
    print(observed[['year','total','plot_area_m2']].to_string(index=False))


if __name__=='__main__':main()
