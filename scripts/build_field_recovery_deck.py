"""Plain slides on actual field observations and the chosen recovery score."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.oxml.xmlchemy import OxmlElement

ROOT=Path(__file__).resolve().parents[1]


def main():
    data=ROOT/'examples/field-recovery';out=ROOT/'presentation/field-recovery';assets=out/'assets';assets.mkdir(parents=True,exist_ok=True)
    font=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if font.exists():
        font_manager.fontManager.addfont(str(font));plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
    plt.rcParams.update({'font.size':14,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False})
    field=pd.read_csv(data/'field_index_all_sites.csv');selected=field[field.status=='included']
    annual=pd.read_csv(data/'observed_density.csv')
    def save(fig,name):
        fig.tight_layout(pad=1.2)
        for ext in ['png','svg']:fig.savefig(assets/f'{name}.{ext}',dpi=220,bbox_inches='tight',facecolor='white')
        plt.close(fig)
    fig,axes=plt.subplots(2,4,figsize=(13,6.2));axes=axes.ravel()
    for ax,(_,s) in zip(axes,selected.iterrows()):
        f=annual[(annual.site_id==s.site_id)&(annual.year>=2010)].set_index('year').sort_index()
        f=f.reindex(np.arange(2010,2025))
        ax.axvspan(2014,2016,color='0.9');ax.axhline(s.reference_density,color='0.5',ls='--',lw=1)
        ax.plot(f.index,f.density,'o-',color='#326A9B',ms=3,lw=1)
        ax.set(title=f'현장 {int(s.site_id)}',xlabel='연도',ylim=(0,None),xticks=[2010,2016,2024]);ax.tick_params(labelsize=10)
    axes[0].set_ylabel('개체/㎡');axes[4].set_ylabel('개체/㎡');axes[-1].set_axis_off()
    save(fig,'observed_counts')
    fig,ax=plt.subplots(figsize=(9,4.7));values=selected.recovery_index
    ax.bar(selected.site_id.astype(int).astype(str),values,color=['#326A9B' if v>=0 else '#AF6341' for v in values]);ax.axhline(0,color='black',lw=.8)
    ax.set(xlabel='익명 현장 ID',ylabel='2016년 기준점 이후 5년 회복 지수 R',ylim=(-1,1))
    for i,v in enumerate(values):ax.text(i,v+(.04 if v>=0 else -.09),f'{v:.3f}',ha='center')
    save(fig,'field_index')
    summary=pd.read_csv(data/'simulation_summary.csv');summary=summary[summary.horizon_T==100].set_index('case').loc[['chain','web1','web2']]
    fig,ax=plt.subplots(figsize=(9,4.5));ax.bar(['먹이사슬','먹이그물 1','먹이그물 2'],summary['mean'],color=['#666666','#326A9B','#AF6341'],width=.55)
    ax.errorbar(range(3),summary['mean'],yerr=[summary['mean']-summary.ci_lower,summary.ci_upper-summary['mean']],fmt='none',color='black',capsize=4)
    for i,v in enumerate(summary['mean']):ax.text(i,v+.035,f'{v:.4f}',ha='center')
    ax.set(ylabel='R(100T)',ylim=(0,1.15))
    save(fig,'simulation_index')
    fig,ax=plt.subplots(figsize=(11,1.7));ax.axis('off')
    ax.text(.5,.5,r'$R(H)=\frac{D_0-D_H}{D_0+D_H}$',ha='center',va='center',fontsize=37);save(fig,'formula')
    prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
    notes=[]
    def text(slide,value,x,y,w,h,size=22):
        sh=slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h));tf=sh.text_frame;tf.word_wrap=True
        for i,line in enumerate(value.split('\n')):
            p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.name='Noto Sans CJK KR';p.font.size=Pt(size);p.font.color.rgb=RGBColor(0,0,0);p.space_after=Pt(16)
            for run in p.runs:
                ea=OxmlElement('a:ea');ea.set('typeface','Noto Sans CJK KR');run._r.get_or_add_rPr().append(ea)
    def slide(title,note,source=''):
        sl=prs.slides.add_slide(prs.slide_layouts[6]);sl.background.fill.solid();sl.background.fill.fore_color.rgb=RGBColor(255,255,255)
        text(sl,title,.6,.35,12,.8,27);text(sl,source,.65,7.05,11.5,.3,10)
        text(sl,str(len(prs.slides)),12.3,7.05,.5,.3,10);sl.notes_slide.notes_text_frame.text=note
        notes.append({'slide':len(prs.slides),'title':title,'note':note});return sl
    def pic(sl,name,y=1.5,h=4.8):
        path=assets/f'{name}.png'
        with Image.open(path) as im:w,ih=im.size
        scale=min(11.9/w,h/ih);pw,ph=w*scale,ih*scale
        sl.shapes.add_picture(str(path),Inches((13.333-pw)/2), Inches(y+(h-ph)/2),width=Inches(pw),height=Inches(ph))
    sl=slide('실제 현장 연구 1: 불가사리는 돌아왔지만 군집은 달랐다',
             'Meunier, Hacker & Menge(2024), Nature Ecology & Evolution, DOI10.1038/s41559-024-02425-5. 저자 공개 저장소의 연구 요약과 Bray–Curtis 분석 코드를 확인했다. 미국13개 현장·4개 해안권역의15년 현장 천이 실험에서 해양폭염·질병 전후를 비교했다. 저자들은 포식자 밀도와 수온이 회복된 뒤에도 군집이 이전과 달랐다고 보고한다. 모든 현장이 똑같이 반응했다고 말하지 않으며, 공개 코드에 없는 원자료를 생성하거나 정확한 저자 수치표를 복제하지 않았다.',
             'Meunier et al. 2024 · DOI:10.1038/s41559-024-02425-5 · 저자 공개 요약·코드 확인')
    text(sl,'실제 장소: 오리건·북부 캘리포니아 13개 현장, 15년 관측·실험.\n사건: 2014~2016년 해양 폭염 + 불가사리 질병.\n관찰: 해조류 감소, 홍합·거북손 등 무척추동물 우점 증가.\n포식자 밀도가 회복된 뒤에도 군집 구조는 교란 전과 달랐다.\n저자는 before-to-after 군집 유사성(1−Bray–Curtis)을 회복성으로 평가했다.',.8,1.65,11.7,4.8)
    sl=slide('실제 현장 연구 2: 해조류의 개체 수를 직접 셌다',
             'Gerraty et al.(2026), Ecological Applications. 공개 데이터와 코드 DOI10.5281/zenodo.18274746이며 저널 논문 DOI와 구분한다. MARINe의 Postelsia palmaeformis 실제 개체 수·조사 면적 원자료를 읽었다.17개 현장,20년 이상 장기 관측에서 폭염과 포식자 소실의 복합 영향을 보고한다. 해양 폭염 뒤 홍합 확장이 해조류 회복을 방해했다는 것은 저자의 해석이고, 우리의 단순 지수표만으로 인과 효과를 다시 추정한 것은 아니다.',
             'Gerraty et al.2026 · 저자 자료:github.com/fgerraty/Postelsia_Collapse · MARINe')
    text(sl,'대상: 해조류 Postelsia palmaeformis. 17개 현장의 장기 조사.\n사건: 2014~2016년 해양 폭염과 포식자 불가사리의 기능 소실.\n원자료 total은 실제 개체 수, plot_area_m2는 조사 면적이다.\n개체 수 합 / 면적 합으로 밀도(개체/㎡)를 다시 계산했다.\n해조류의 직접 피해와 홍합 확장에 의한 회복 방해가 함께 보고됐다.',.8,1.65,11.7,4.8)
    sl=slide('실제로 관측된 개체 밀도의 감소와 이후 변화',
             '회색은2014~2016년 사건 기간,점선은2010~2013년 기준 밀도다. 지수 분석에서 명시한 계산 조건에 맞는7개 현장을 모두 표시했다. 사전등록 연구가 아니다. 원17개 현장의 포함·제외 이유를 저장했다. 실선은 연속 연도에 관측이 있을 때만 연결하며 빠진 해는0으로 채우지 않았다. 현장마다 y축 범위가 다르므로 현장 내 전후 변화를 본다. 이 그림은 원논문의 그림을 복제한 것이 아니라 저자 개체 수 자료를 재집계한 것이다.',
             '원자료: data/field_postelsia/postelsia_plots.csv · 저자와 같은 계절·면적 집계')
    pic(sl,'observed_counts');text(sl,'회색: 사건 기간. 점선: 기준 밀도. 축 범위는 현장별로 다름. 빠진 관측은 보간하지 않음.',.7,6.5,12,.45,16)
    sl=slide('하나의 수치로 나타낼 회복 지수',
             'Orwin & Wardle(2004)의 endpoint 회복 지수 공식을 사용한다. 방법론 논문은 실제 현장 사례 논문과 별개다. Meunier 논문이 이 공식을 사용했다는 뜻이 아니다. 같은 공식이라도 기준 상태·측정 변수·시간을 지정해야 한다. 단일 변수에 대한 차이를 현장 과거 평균과 모형 다종 최대 상대 거리로 확장한 점을 문서화했다.',
             '방법론: Orwin & Wardle2004 · Soil Biology and Biochemistry36,1907–1912')
    pic(sl,'formula',y=1.55,h=1.6)
    text(sl,'D₀: 지정한 교란 직후 시점의 기준 상태와의 거리.\nD_H: H만큼 지난 뒤 기준 상태와의 거리.\nR=1이면 기준 복귀, R=0이면 초기 이탈과 같음, R<0이면 더 멀어짐.\n초기 이탈 D₀=0이면 이 회복 지수는 정의하지 않는다.',.9,3.5,11.5,3.0)
    sl=slide('R=0.6이 개체 수 60% 회복이라는 뜻은 아니다',
             '기준100,초기20,이후80인 예는 실제 현장 관측값이 아니라 공식 이해용 계산 예시다. R=(80−20)/(80+20)=0.6이다. 현재 거리20은 초기 거리80의1/4이다. 회복 지수는 회복된 개체 수 비율이 아니라 상대적인 이탈 감소를 나타낸다. 기준보다 과도하게 커진 경우에도 절댓값 거리를 사용하므로 무조건1이 되지 않는다.',
             '공식 이해용 가상 숫자 예시 · 실제 현장 관측과 구분')
    text(sl,'기준 상태 100개 → 교란 후 20개 → 나중에 80개.\n초기 거리 D₀=80, 나중 거리 D_H=20.\nR=(80−20)/(80+20)=0.6.\n이는 기준과의 거리가 처음의 1/4로 줄었다는 뜻이다.\n이 지수는 정해진 시점의 복귀 정도다. 회복 속도 자체는 아니다.',.8,1.65,11.7,4.8)
    sl=slide('실제 현장 자료에 적용한 5년 후 지수',
             '이것은 우리의 새 재분석이며 Gerraty 논문 저자가 보고한 지수가 아니다. 기준은2010~2013년 평균,초기 기준점은2016년,후속은2021년이다.2회 이상 기준 관측이 있고 두 연도가 관측됐으며2016년에 감소한7개 현장을 모두 표시했다. 계절 선택과 면적 집계는 저자를 따랐다. 무교란 대조군 대신 과거 평균을 썼으므로 자연 변동과 복합 교란을 제거한 인과 회복 지표는 아니다. 현장5는 기준보다 증가했지만 정확한 기준 복귀와는 달라 R<1이다.',
             '우리 재분석: 2010~2013 기준 평균 / 2016 기준점 / 2021 평가 · 17개 전체 상태표 보존')
    pic(sl,'field_index');text(sl,'단위: 개체/㎡로부터 계산한 무차원 지수. 누락 자료를 0으로 바꾸지 않았다.',.7,6.5,12,.45,16)
    sl=slide('우리 시뮬레이션의 R(100T)',
             '4종 공동체 거리로 이미 회복 판정에 쓰던 max_i |B_i−C_i|/max(C_i,eps)를 사용한다. 이는 단일 변수 차이의 프로젝트용 확장이다. 초기 거리0.8,100T 후의 거리로 같은 endpoint 공식을 계산했다. 사슬0.7284,그물1 0.9997,그물2 0.7833이며 각20회 평균이다.95%t구간도 저장했다. 평가 시점은 새 지수 설명용이며50,100,200,1000T 전체 값을 공개했다. 원래 회복 시간 결과나 매개변수를 바꾸지 않았다.',
             '다종 거리 확장: max 종별 상대 이탈 · 80% C1 감소 · 각20회 평균±95% 구간')
    pic(sl,'simulation_index');text(sl,'같은 평가 시점에서는 큰 R이 기준 상태에 더 가까움을 뜻한다.',.7,6.5,12,.45,16)
    sl=slide('지수를 쓸 때 같이 적어야 하는 것',
             '형태가 같은 무차원 지수라도 서로 다른 시간·상태·대조 조건에서 얻은 수치를 생태계의 절대 우열로 비교할 수 없다. 현장5년과 모형100T는 대응하지 않는다. 모형은 아직 실제 종과 시간에 보정하지 않았다. 단일 종 복귀와 공동체 구조 복귀도 다르다. 수치 하나를 정의하되 그것이 측정하는 상태를 생략하지 않는다.',
             '자료·정의·제약: docs/empirical_recovery.md')
    text(sl,'언제: 현장 5년 후인가, 모형 100T 후인가?\n무엇: 한 종 개체 밀도인가, 네 종의 생물량인가?\n기준: 교란 전 평균인가, 동시점 무교란 대조군인가?\n같은 R이라도 이 조건이 다르면 직접 우열 비교할 수 없다.\n불가사리 개체 수 복귀가 곧 전체 군집 복귀는 아니라는 것이 현장 연구의 핵심이다.',.8,1.65,11.7,4.8)
    sl=slide('확인한 출처와 범위',
             'Meunier의 저자 공개 요약과 분석 코드, Gerraty의 원자료·자료 사전·집계 코드를 직접 읽었다. 저널 원문 사이트 접근 제한으로 모든 본문 수치표를 직접 대조한 것은 아니다. 원자료 재분석을 저자 논문의 전체 재현이라고 하지 않는다. Orwin–Wardle형 endpoint 공식에 기준 상태와 다종 거리를 확장한 점을 별도로 표시했다.',
             '원자료·코드·라이선스 및 재생성 절차는 저장소에 포함')
    text(sl,'Meunier et al.(2024)\nDOI:10.1038/s41559-024-02425-5\nGerraty et al.(2026) 공개 데이터·코드\nDOI:10.5281/zenodo.18274746\nOrwin & Wardle(2004) 회복 지수 방법\nDOI:10.1016/j.soilbio.2004.04.036',.8,1.55,11.7,5.2,21)
    prs.core_properties.title='실제 생태계의 교란 후 회복 연구와 회복 지수';prs.save(out/'현장연구와회복지수.pptx')
    (out/'notes.json').write_text(json.dumps(notes,ensure_ascii=False,indent=2))
    print('Created',len(prs.slides),'plain slides in',out)


if __name__=='__main__':main()
