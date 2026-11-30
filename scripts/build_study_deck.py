"""Detailed, plain Korean study slides: concepts, code, algorithms, and mechanisms.

Reads archived data; run analyze_recovery_mechanism.py first if diagnostics are absent.
"""
from pathlib import Path
import json
import sys
import inspect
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
sys.path.insert(0,str(ROOT))
from foodweb.model import Model

OUT=ROOT/'presentation/study'
ASSETS=OUT/'assets'
CASES=['chain','web1','web2']
NAMES=['먹이사슬','먹이그물 1','먹이그물 2']
COLORS=['#666666','#326A9B','#AF6341']
FONT='Noto Sans CJK KR'


def assets():
    f=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if f.exists():
        font_manager.fontManager.addfont(str(f));plt.rcParams['font.family']=font_manager.FontProperties(fname=f).get_name()
    plt.rcParams.update({'font.size':15,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False})
    d=pd.read_csv(ROOT/'examples/recovery-explanation/mechanism_by_replicate.csv')
    means=d.groupby('case').mean(numeric_only=True).loc[CASES]
    species=pd.read_csv(ROOT/'examples/recovery-explanation/species_recovery.csv')
    def save(fig,name):
        fig.tight_layout(pad=1.2)
        for ext in ['png','svg']:fig.savefig(ASSETS/f'{name}.{ext}',dpi=220,bbox_inches='tight',facecolor='white')
        plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(12,4))
    for ax,case,title in zip(axes,CASES,NAMES):
        w=np.load(ROOT/f'examples/three-webs/models/{case}.npz')['weights']
        cells=[[f'{x:.4g}' for x in row] for row in w]
        table=ax.table(cellText=cells,rowLabels=['R','C1','C2','P'],colLabels=['R','C1','C2','P'],cellLoc='center',loc='center')
        table.auto_set_font_size(False);table.set_fontsize(14);table.scale(1,1.7)
        for cell in table.get_celld().values():cell.set_edgecolor('0.7');cell.set_linewidth(.6)
        ax.set_title(title);ax.set_axis_off()
    fig.supxlabel('행: 소비자 / 열: 먹이   (숫자는 선택 가중치)',fontsize=13)
    save(fig,'weights')
    food=np.linspace(0,1,300)
    fig,ax=plt.subplots(figsize=(8.5,4.5));ax.plot(food,food/(.15+food),color='#326A9B',lw=2)
    ax.axhline(1,color='0.6',linestyle='--');ax.plot([.15],[.5],'o',color='black')
    ax.text(.18,.47,'H=0.15에서 절반',fontsize=14)
    ax.set(xlabel='가중 먹이 생물량 F (U)',ylabel='섭식량 / 최대 섭식량',ylim=(0,1.08))
    save(fig,'holling')
    fig,ax=plt.subplots(figsize=(13,1.3));ax.axis('off')
    ax.text(.5,.5,r'$\frac{dB_i}{dt}=P_i r_i B_i(1-\frac{B_i}{K_i})-x_iB_i-d_iB_i^2+e_i\sum_jQ_{ij}-\sum_kQ_{ki}$',ha='center',va='center',fontsize=23)
    save(fig,'balance')
    fig,ax=plt.subplots(figsize=(11,1.5));ax.axis('off')
    ax.text(.5,.5,r'$Q_{ij}=q_iB_i\frac{w_{ij}B_j}{H_i+\sum_k w_{ik}B_k}$',ha='center',va='center',fontsize=27)
    save(fig,'flux')
    fig,ax=plt.subplots(figsize=(9,4.5))
    c1=means.C2_realized_food_share_from_C1_percent.to_numpy()
    ax.bar(NAMES,c1,color='#326A9B',label='C1에서 얻는 먹이')
    ax.bar(NAMES,100-c1,bottom=c1,color='0.8',label='R에서 얻는 먹이')
    for i,value in enumerate(c1):
        ax.text(i,value/2,f'{value:.1f}%',ha='center',va='center',color='white',fontsize=17)
    ax.set(ylabel='교란 전 C2의 실제 섭식량 구성 (%)',ylim=(0,125));ax.legend(frameon=False,fontsize=13,loc='upper right')
    save(fig,'realized_diet')
    for name,col,ylabel in [
        ('feeding_loss','C2_initial_feeding_loss_percent','C1을 80% 줄인 직후 C2 섭식량 감소 (%)'),
        ('feeding_loss_common','C2_common_state_feeding_loss_percent','같은 생물량에서 C2 섭식량 감소 (%)'),
        ('p_biomass','P_equilibrium_biomass','교란 전 P의 생물량 (U)'),
    ]:
        fig,ax=plt.subplots(figsize=(9,4.5));values=means[col].to_numpy();bars=ax.bar(NAMES,values,color=COLORS,width=.55)
        for bar,value in zip(bars,values):
            label=f'{value:.4f}' if name=='p_biomass' else f'{value:.1f}%'
            ax.text(bar.get_x()+bar.get_width()/2,value+max(values)*.045,label,ha='center',fontsize=17)
        ax.set_ylabel(ylabel);ax.set_ylim(0,max(values)*1.23)
        save(fig,name)
    curves=pd.read_csv(ROOT/'examples/recovery-explanation/species_timecourses.csv')
    fig,axes=plt.subplots(1,3,figsize=(13,4),sharey=True)
    for ax,case,title in zip(axes,CASES,NAMES):
        f=curves[(curves.case==case)&(curves.time<=450)]
        ax.axhspan(.9,1.1,color='0.93')
        for name,color in zip(['R','C1','C2','P'],['#888888','#326A9B','#AF6341','#6A5292']):
            sp=f[f.species==name];ax.plot(sp.time,sp.mean_ratio,label=name,color=color,lw=1.7)
        ax.set(title=title,xlabel='시간 (T)',ylim=(0,1.2),xticks=[0,200,400])
    axes[0].set_ylabel('교란군 / 대조군 생물량');axes[-1].legend(frameon=False,ncol=2,fontsize=12)
    save(fig,'species_curves')
    fig,ax=plt.subplots(figsize=(10,4.6));x=np.arange(4)
    for k,(case,color,title) in enumerate(zip(CASES,COLORS,NAMES)):
        v=species[species.case==case].groupby('species').recovery_time.mean().loc[['R','C1','C2','P']]
        ax.bar(x+(k-1)*.23,v,width=.22,color=color,label=title)
    ax.set(xticks=x,xticklabels=['R','C1','C2','P'],ylabel='종별 평균 회복 시간 (T)');ax.legend(frameon=False)
    save(fig,'species_recovery')
    fig,ax=plt.subplots(figsize=(9,4.4));v=-means.local_max_real_eigenvalue
    bars=ax.bar(NAMES,v,color=COLORS,width=.55)
    for bar,value in zip(bars,v):ax.text(bar.get_x()+bar.get_width()/2,value+.002,f'{value:.4f}',ha='center')
    ax.set(ylabel='국소 감쇠율 -max Re(eigenvalue) (1/T)',ylim=(0,v.max()*1.25))
    save(fig,'local_damping')
    assert (d.C2_initial_feeding_loss_percent>=0).all()
    assert means.loc['web1','C2_initial_feeding_loss_percent']<means.loc['web2','C2_initial_feeding_loss_percent']
    return means,species


def main():
    ASSETS.mkdir(parents=True,exist_ok=True)
    means,species=assets()
    prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
    content=[]
    def text(slide,value,x,y,w,h,size=22,code=False):
        shape=slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h));tf=shape.text_frame;tf.word_wrap=not code
        tf.margin_left=tf.margin_right=Inches(.02);tf.margin_top=tf.margin_bottom=Inches(.02)
        for i,line in enumerate(value.split('\n')):
            p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line
            p.font.name='DejaVu Sans Mono' if code else FONT;p.font.size=Pt(size);p.font.color.rgb=RGBColor(0,0,0)
            p.space_after=Pt(4 if code else 15);p.line_spacing=1.16
            for run in p.runs:
                ea=OxmlElement('a:ea');ea.set('typeface',FONT);run._r.get_or_add_rPr().append(ea)
        return shape
    def base(title,note='',source=''):
        slide=prs.slides.add_slide(prs.slide_layouts[6]);slide.background.fill.solid();slide.background.fill.fore_color.rgb=RGBColor(255,255,255)
        text(slide,title,.6,.3,12.1,.9,27)
        text(slide,str(len(prs.slides)),12.25,7.12,.5,.25,11)
        if source:text(slide,source,.65,7.0,11.3,.35,10)
        slide.notes_slide.notes_text_frame.text=note or title
        content.append({'slide':len(prs.slides),'title':title,'note':note,'source':source,'body':[]})
        return slide
    def plain(title,lines,note='',source=''):
        slide=base(title,note,source);text(slide,'\n'.join(lines),.85,1.55,11.65,5.2,22)
        content[-1]['body']=lines
        return slide
    def picture(slide,path,x=.75,y=1.35,w=11.8,h=4.95):
        with Image.open(path) as im:iw,ih=im.size
        scale=min(w/iw,h/ih);pw,ph=iw*scale,ih*scale
        slide.shapes.add_picture(str(path),Inches(x+(w-pw)/2), Inches(y+(h-ph)/2),width=Inches(pw),height=Inches(ph))
    def visual(title,path,caption,note='',source=''):
        slide=base(title,note,source);picture(slide,path)
        text(slide,caption,.8,6.48,11.7,.45,17);content[-1]['body']=[caption]
        return slide
    def code_slide(title,code,explanation,note='',source=''):
        slide=base(title,note,source);text(slide,code,.85,1.45,11.65,3.55,16,True)
        text(slide,explanation,.85,5.35,11.65,1.25,20);content[-1]['body']=[code,explanation]
        return slide
    data=ROOT/'examples/three-webs'

    plain('읽는 순서',[
        '1. 생물학적 개념과 선행연구 (2~9장)',
        '2. 코드가 생물량을 계산하는 방법 (10~24장)',
        '3. 세 모형의 실제 결과 (25~27장)',
        '4. 차이가 생긴 원인과 해석의 한계 (28~39장)',
        '5. 실행 방법과 참고문헌 (40~41장)',
    ],'발표용 요약이 아니라 혼자 읽는 학습 자료다. 흰 배경에 설명·코드·그림만 두었다. 같은 데이터에 대한 개념, 실제 구현, 관찰 결과, 원인 해석을 순서대로 구분한다.')
    visual('모형 속 생물은 가상의 네 종이다',data/'figures/01_networks.png',
           'R: 생산자 / C1·C2: 소비자 / P: 최상위 포식자',
           '화살표는 먹이에서 먹는 종으로 향한다. 사슬은 R→C1→C2→P다. 두 그물은 R→C2, R→P, C1→P도 갖는다. 실제 특정 동물들의 식단을 관찰한 자료가 아니다. 선 굵기와 숫자는 선택 가중치이며 실제 섭식량 비율과 다르다.',
           '원자료: examples/three-webs/models/*.npz')
    plain('생물량과 시간의 뜻',[
        'Bᵢ: i종의 생물량. 개체 수가 아니라 살아 있는 양을 나타낸다.',
        'U: 생물량의 모델 단위. g 또는 g/m²로 보정하지 않았다.',
        'T: 시간의 모델 단위. 155T를 155일이라고 읽으면 안 된다.',
        '미분방정식은 “지금 상태에서 얼마나 빨리 늘거나 줄까?”를 계산한다.',
    ],'생물량은 개체 크기와 개체 수를 합친 양이지만 이 모형에서는 실제 물리량으로 보정하지 않았다. 시간도 생산자 성장률 등을 기준으로 둔 상대 단위다. ODE는 종별 생물량 벡터 B가 주어졌을 때 변화율 dB/dt를 반환한다.', 'docs/model.md')
    plain('안정성이라는 말에는 서로 다른 뜻이 있다',[
        '저항성: 충격 때 생물량이 얼마나 덜 감소했는가?',
        '동적 회복: 대조군의 상태로 얼마나 빨리 돌아왔는가?',
        '국소 안정성: 평형 근처의 아주 작은 변화가 줄어드는가?',
        '멸종 강건성: 종 소실 뒤 다른 종들이 얼마나 유지되는가?',
        '이번 주 비교는 “80% 감소 후 회복 시간”이다.',
    ],'어느 지표가 좋아졌는지 말하지 않고 안정성이 좋아졌다고 하면 논문과 모형을 잘못 비교할 수 있다. 회복 시간, 진동 진폭, 국소 고유값, 멸종률은 동일한 측정이 아니다. 저항성은 총량 보상 때문에 종별 변화를 가릴 수도 있다.')
    plain('연결·선호·실제 영향은 구별해야 한다',[
        'Aᵢⱼ: i가 j를 먹는 연결이 있는가?  0 또는 1.',
        'wᵢⱼ: i가 먹이 j에 배분한 선택 가중치.',
        'Qᵢⱼ: 현재 생물량에서 실제로 먹히는 생물량 / 시간.',
        'Jᵢⱼ: j의 작은 변화가 i의 변화율에 미치는 영향. Jacobian 원소.',
        '같은 w라도 먹이 생물량이 달라지면 Q와 J는 달라진다.',
    ],'행렬의 행은 소비자 i, 열은 먹이 j다. 먹이그물의 화살표 방향과 행·열을 혼동하기 쉽다. 실제 Q는 비선형 기능반응으로 계산한다. J는 자기제한·성장·대사·포식을 모두 포함하는 전체 RHS의 미분이며 식단 행렬 그 자체가 아니다.', 'model.py: Model.flux / metrics.py: jacobian')
    plain('McCann·Hastings·Huxel (1998)',[
        '논문: Weak trophic interactions and the balance of nature.',
        '질문: 먹이관계의 세기는 소비자–자원 동역학에 어떤 영향을 주는가?',
        '관련 사례: 사슬에 잡식 경로를 더하고 강도의 배분을 바꾸는 모듈.',
        '정성적 핵심: 약하거나 중간인 상호작용이 진동을 완화하고 지속성을 도울 수 있다.',
        '이는 “추가된 연결은 무조건 좋다” 또는 “모든 약한 연결이 좋다”는 뜻이 아니다.',
    ],'Nature 395,794–798, DOI 10.1038/27427. 현재 원문 본문·보충자료 접근은 차단되어 있다. 이 슬라이드는 알려진 정성적 핵심과 접근 가능한 2차 자료의 요약이며 원논문의 그림별 수치나 분기점을 확인했다고 주장하지 않는다. 우리 유한 교란 회복 시간 실험은 이 논문의 지표를 그대로 측정한 것이 아니다.',
          'DOI: 10.1038/27427 · 원문 세부 조건/수치 직접 대조 미완료')
    plain('Neutel·Heesterbeek·de Ruiter (2002)',[
        '논문: Stability in real food webs: weak links in long loops.',
        '질문: 실제 먹이그물의 강도 배치와 피드백 고리는 안정성과 어떻게 연결되는가?',
        '방법의 핵심: 상호작용 행렬과 피드백 고리의 구조를 함께 분석한다.',
        '정성적 핵심: 긴 고리에 약한 연결이 배치되는 패턴이 안정성을 이해하는 데 중요하다.',
        '같은 연결 수라도 어떤 경로가 강한지는 다를 수 있다.',
    ],'Science296,1120–1123,DOI10.1126/science.1068326. 원문 본문과 경험 행렬을 직접 검증하지 못했으며 구체 표본 수나 수치를 인용하지 않는다. 여기서 안정성은 우리 80% 생물량 감소 뒤 회복 시간과 동일한 측정이 아니다. 피드백 고리는 먹이 화살표만이 아니라 종 사이 양방향 동역학적 영향에서 생길 수 있다.',
          'DOI: 10.1126/science.1068326 · 원문 세부 조건/수치 직접 대조 미완료')
    plain('피드백 고리를 직관적으로 이해하면',[
        'C1 증가 → R 감소 → C1의 먹이 공급 감소 → C1 증가가 억제됨.',
        '먹이 연결 하나도 먹이가 포식자에 주는 이득과 포식자가 먹이에 주는 손실을 만든다.',
        '여러 종을 거쳐 영향이 되돌아오는 것이 피드백이다.',
        '고리의 영향에는 경로를 이루는 상호작용들의 곱이 관여한다.',
        '고리 하나의 크기만으로 안정성을 결정할 수는 없다. 부호·다른 고리·자기제한도 중요하다.',
    ],'이 슬라이드는 개념 예시이며 Neutel 논문의 실제 먹이그물이나 계산 결과를 옮긴 그림이 아니다. 우리 기본 먹이 화살표는 비순환이지만, 먹이가 소비자 성장을 돕고 소비자가 먹이를 줄이는 두 방향의 효과 때문에 community matrix에는 피드백이 존재한다.')
    plain('논문과 내 시뮬레이션은 무엇이 다른가?',[
        'McCann: 상호작용 세기와 동역학·진동·지속성의 관계.',
        'Neutel: 경험 먹이그물의 강도 배치·고리 구조와 안정성.',
        '이번 4종 모형: 같은 종과 생리율에서 식단 배분을 바꾸고 유한 교란 후 회복을 측정.',
        '같은 점: 연결 수 하나로 설명할 수 없는 강도·구조의 중요성을 묻는다.',
        '다른 점: 생태계 자료, 매개변수, 방정식 세부와 안정성 지표가 동일하지 않다.',
    ],'현재 결과는 문헌 아이디어를 반영한 설명용 재구성이며 원논문 사례의 정확한 재현이 아니다. 원문 사이트의 도메인 접근 제한과 확인한 보조 자료는 docs/interaction_studies.md에 기록했다. 약한 링크가 진동을 줄인다는 명제와 균등 식단이 이 모형에서 회복이 빨랐다는 관찰은 같은 문장이 아니다.', 'docs/interaction_studies.md')
    plain('코드는 역할별로 나눴다',[
        'configs/three_webs.json : 종 수·반복 수·교란 강도·집중도 설정',
        'foodweb/three_webs.py : 세 시나리오 구성, 공통 난수, 실험 반복과 CSV 저장',
        'foodweb/model.py : 포식량 Q, 생물량 변화율, 수치적분과 멸종 사건 처리',
        'foodweb/metrics.py : 기준 상태 검사, 회복 판정, Jacobian 계산',
        'foodweb/three_webs_plots.py : 실제 결과의 그래프와 보고서',
    ],'이전의 일반 A/B/C 실험은 experiments.py에 있고, 지금 설명하는 세 모형 비교의 실행 진입점은 three_webs.py다. load_config는 experiments.py에서 재사용하고, preferences는 networks.py에서 재사용한다. 그림과 실험 계산을 분리했기 때문에 슬라이드를 다시 그려도 결과가 다시 조정되는 것이 아니다.')
    code_slide('실험의 전체 순서',
        'for replicate in range(20):\n    seed = shared_parameter_seed(replicate)\n    for case in [chain, web1, web2]:\n        model = scenario(config, case, seed)\n        baseline = burn_in(model)\n        control = continue_without_pulse(baseline)\n        for loss in [0.2, 0.5, 0.8]:\n            treated = reduce_C1_and_integrate(baseline, loss)\n            save(compare(control, treated))',
        '위는 흐름을 설명하는 의사코드다. 실제 함수 이름과 세부 처리는 three_webs.py에 있다.',
        '같은 반복 번호에서는 세 조건이 같은 생리 매개변수 표본을 사용한다. 각 조건마다 자신의 평형을 만든 뒤 그 평형에서 대조군과 교란군을 나눈다. 그물마다 평형 생물량은 달라지므로 초깃값까지 동일한 교란 실험은 아니다.', '실제 코드: foodweb/three_webs.py → run()')
    visual('연결 관계를 숫자 행렬로 저장한다',ASSETS/'weights.png',
           '예: W[C2, C1]은 C2가 C1에 배분한 가중치다. 생산자 R의 행은 0.',
           '사슬은 바로 아래 먹이에 1, 그물1은 먹이 수로 나누어 균등 배분한다. 그물2는 여전히 모든 추가 연결이 양수지만 거의 쓰지 않는 구조다. 각 소비자의 행 합은1이다. 행렬의 행은 소비자, 열은 먹이이며 화살표는 그 반대 방향의 에너지 이동이다.', 'three_webs.py: allocation()')
    plain('집중도 λ가 바꾸는 것',[
        'W(λ) = (1−λ) × 균등 식단 + λ × 원래 사슬 식단',
        '그물 1: λ=0.  C2는 R과 C1에 각각 0.5를 배분한다.',
        '그물 2: λ=0.985.  C2는 R에 0.0075, C1에 0.9925를 배분한다.',
        'P는 그물 2에서 R에 0.005, C1에 0.005, C2에 0.99를 배분한다.',
        '가중치는 적분 중 고정이다. 먹이가 줄었다고 스스로 다른 먹이로 선택을 바꾸지는 않는다.',
    ],'이 모형에는 적응적 먹이 전환 알고리즘이 없다. 대체 경로의 이점은 감소한 먹이 외의 공급을 기존에 확보하고 있다는 의미다. λ=0.985는 현장 관측값이 아니라 큰 배분 차이를 설명하기 위해 예비 탐색 뒤 정한 값이다. 모든 링크를 동시에 세게 한 것이 아니라 고정된 가중치 예산을 재배분했다.')
    s=base('생물량 변화율의 전체 식',
           'P_i는 생산자이면1, 소비자이면0인 지시자다. 생산자는 로지스틱 성장, 소비자는 대사와 밀도 의존 사망을 가진다. 포식 손실은 먹이에서 Q 전부를 빼고, 포식자에게는 eQ를 더한다. 이것은 상수 상호작용계수를 쓰는 gLV 그 자체가 아니라 비선형 기능반응의 생물량 모형이다.', 'model.py: Model.rhs()')
    picture(s,ASSETS/'balance.png',y=1.6,h=1.5)
    text(s,'성장 − 대사·기저 사망 − 밀도 의존 사망\n+ 먹고 동화한 양 − 다른 종에게 먹힌 양',.9,3.55,11.5,1.5,24)
    text(s,'B: 생물량 / r: 성장률 / K: 수용력 / x: 대사율 / d: 자기제한 / e: 동화 효율',.9,5.5,11.5,.7,18)
    text(s,'Pᵢ는 생산자이면 1, 소비자이면 0인 표시다. 종 이름 P와 구별한다.',.9,6.35,11.5,.4,16)
    content[-1]['body']=['생산·손실·동화를 합산하는 생물량 수지식', '식과 기호 설명은 슬라이드 그림 참조']
    plain('생산자와 소비자의 성장은 다르게 계산한다',[
        '생산자: rB(1−B/K).  작을 때 늘고 K에 가까워지면 성장이 느려진다.',
        '소비자: 먹이에서 얻는 이득이 대사·사망보다 커야 증가한다.',
        '추가 소비자 자기제한 −dB²는 밀도가 높을수록 손실을 늘린다.',
        '기본값 r=1, K=1, 소비자 d=1은 교육용 가정이다.',
        '특히 강한 자기제한이 공존과 회복을 돕기 때문에 결과 해석에 중요하다.',
    ],'생산자에게는 로지스틱 항 자체의 자기제한이 있고 추가 소비자 d항은0이다. 소비자 r성장항은 생산자 지시자가0이라 적용되지 않는다. 자연 사망은 x에 합쳐 현상론적으로 표현하고 같은 손실을 따로 또 더하지 않는다. 이 수치들이 논문의 원래 추정값인 것은 아니다.', 'docs/model.md / model.py: make_model()')
    s=base('다종 Holling II: 먹이가 많아도 섭식에는 상한이 있다',
           'F_i=Σ_k w_ik B_k는 가중 먹이 생물량이다. 전체 섭식량은 q_i B_i F_i/(H_i+F_i)이므로 q_i B_i를 넘지 않는다. H_i는 가중 먹이 생물량의 반포화 상수다. 한 먹이에 대한 Q의 분모에도 모든 먹이가 함께 들어가 다종 포화를 공유한다.', 'model.py: Model.flux()')
    picture(s,ASSETS/'flux.png',y=1.25,h=1.0)
    picture(s,ASSETS/'holling.png',y=2.4,h=3.6,w=8.5,x=.7)
    text(s,'Σⱼ wᵢⱼ = 1\n\n연결을 늘려도\n종별 최대 섭식률\nqᵢ는 고정',9.45,2.9,3.0,2.7,21)
    content[-1]['body']=['F=가중 먹이 생물량','총 섭식량 = qB × F/(H+F) ≤ qB','모든 먹이가 하나의 포화 분모를 공유']
    code_slide('포식량을 계산하는 실제 코드',
        'b = np.maximum(biomass, 0)\navailable = self.weights * b[None, :]\nreturn (\n    b * self.ingestion\n    / (self.half_saturation + available.sum(axis=1))\n)[:, None] * available',
        'available[i,j]=wᵢⱼBⱼ. 행 방향 합은 소비자 i가 이용하는 가중 먹이량이다.',
        'Model.flux의 한 줄 return을 읽기 좋게 줄바꿈한 코드다. b[None,:]는 생물량을 가로 행으로 만들어 각 소비자의 가중치 행과 곱한다. [:,None]는 소비자별 b_i q_i/(H_i+F_i)를 세로 열로 만들어 각 먹이 항에 곱한다. 출력 Q의 행은 소비자, 열은 먹이다.', 'foodweb/model.py → Model.flux()')
    code_slide('먹힌 양과 얻은 양을 계산하는 실제 코드',
        'q = self.flux(b)\nchange = (\n    self.basal * self.growth * b * (1 - b / self.capacity)\n    - self.metabolism * b - self.self_limitation * b**2\n    + self.efficiency * q.sum(axis=1)\n    - q.sum(axis=0)\n)',
        '행 합: 내가 먹은 양. 열 합: 내가 먹힌 양. 동화 효율은 얻는 쪽에만 곱한다.',
        'Model.rhs의 반환식을 change 변수로 표시한 발췌다. 소비자가 먹이에서 Q를 제거하면 자신의 생물량에는 eQ만 들어온다. e=0.65이면 나머지0.35Q는 동화되지 않는 손실이다. 생산·사망을 끄고 e=1로 하면 포식 전달의 전체 생물량 수지가0이 되는지 검증 테스트로 검사했다.', 'foodweb/model.py → Model.rhs()')
    plain('종별 생리율과 난수 표본',[
        '상대 체질량: R, C1, C2, P에 1, 10, 100, 1000을 부여한다.',
        '소비자 대사율 x=0.12M^(−0.25), 최대 섭식률 q=0.9M^(−0.25).',
        'r·x·q·d에 exp(N(0,0.05²))를 곱해 반복마다 조금 다르게 만든다.',
        '같은 반복 번호의 세 모형은 이 생리율을 그대로 공유한다.',
        '연결 추가가 체질량·대사율·최대 섭식률까지 자동 변경하지 않는다.',
    ],'체질량 스케일링은 문헌의 개념을 채택한 가정이며 계수는 교육용 수치다. 체질량을 실제 영양단계에서 역산하면 링크 추가가 q까지 바꾸는 혼동이 생길 수 있어 종별 순위에 고정했다. 로그정규 변동의 중앙값은1이지만 평균은정확히1이 아니다. 비율e=.65와반포화H=.15는 고정이다.', 'model.py: make_model() / three_webs.py: scenario()')
    plain('미분방정식을 푸는 알고리즘',[
        'SciPy solve_ivp(method="DOP853")를 사용한다.',
        '현재 B에서 변화율을 여러 번 평가해 다음 상태를 근사하는 8차 명시적 Runge–Kutta 방법이다.',
        '허용오차에 맞춰 내부 시간 간격을 자동 조정한다.',
        'rtol=10⁻⁷, atol=10⁻¹⁰, 최대 내부 간격 2T.',
        '저장 간격 2T와 내부 계산 간격은 같다는 뜻이 아니다.',
    ],'DOP853은 가변 스텝의 고차 Runge–Kutta 알고리즘이다. 단순 Euler처럼 dB/dt에 고정2T를 한 번 곱하는 방식이 아니다. max_step은 상한이며 실제 스텝은 더 작아질 수 있다. dense output으로 관측 시점 값을 얻는다. 모델의 생물학적 가정이 올바른지와 적분 근사의 오차가 작은지는 별개의 검증 문제다.', 'model.py: integrate() → solve_ivp()')
    plain('음수와 멸종은 어떻게 처리하는가?',[
        'B가 10⁻⁷ U를 아래로 통과하면 멸종 사건을 감지한다.',
        '그 시점에서 적분을 멈추고 해당 종을 0으로 둔 뒤 다시 시작한다.',
        '한 번 0이 된 종은 이입이 없어서 다시 생기지 않는다.',
        '큰 음수·비유한 값·설정한 생물량 상한 초과는 실패로 기록한다.',
        'RHS의 max(B,0)는 내부 평가점 보호이며, 음수 궤도를 그대로 허용한다는 뜻이 아니다.',
    ],'각 살아 있는 종에 방향−1인 terminal event를 둔다. 멸종 기준을 통과하면 해석 구간을 나누므로 관측 시점 사이의 멸종도 처리한다. 출력의 극소 음수만 적분 허용오차 범위에서0으로 보정하고 물질적으로 큰 음수는 실패 처리한다. 이 멸종 임계값은 실제 절멸을 경험적으로 추정한 값이 아니다.', 'model.py: integrate()의 terminal events와 재시작 루프')
    plain('교란 전부터 무너지던 모형은 제외한다',[
        '모든 종 B=0.2에서 2500T 계산해 기준 상태를 만든다.',
        '멸종 여부와 마지막 400T의 변화 양상을 확인한다.',
        '종별 상대 변화 속도가 0.001/T 미만이면 근사 평형으로 분류한다.',
        '비평형도 앞·뒤 평균 차이가 15% 미만인 준정상 후보는 허용한다.',
        '이번 세 모형의 주 비교는 60/60, 집중도 탐색은 50/50 조건이 통과했다.',
    ],'단순히 마지막 생물량이 양수라는 이유만으로 정상 공존을 가정하지 않는다. 기준 검사에서 coexistence와 평형 또는평균drift기준을 확인한다. 후자는 주기성의 증명이 아니며 느린 과도상태를 오인할 수 있다. 이번 원인 진단에 사용한60개 주 조건은 실제 상대속도도평형기준을 만족했다. 실패를 다른 난수로 대체하는 resampling은 하지 않는다.', 'metrics.py: baseline_status() / examples/three-webs/baselines.csv')
    plain('대조군·교란·회복 기준',[
        '같은 기준 상태를 복사해 대조군과 교란군을 만든다.',
        '대조군은 그대로 두고, 교란군 C1만 20%·50%·80% 줄인다.',
        '동시점에서 모든 종이 대조군의 ±10% 안에 드는지 비교한다.',
        '관측 종료까지 유지되고 그 구간이 최소 100T여야 회복이다. 총 관측은 1000T.',
        '미회복은 NaN으로 저장한다. 1000T를 회복 시간으로 넣지 않는다.',
    ],'비교식은 max_i |B_treated,i(t)−B_control,i(t)|/max(B_control,i(t),eps)≤0.1이다. 한 번 잠깐 범위 안에 들어오는 시점을 회복으로 처리하지 않는다. 진동 군집은 위상차로 대조군에서 멀어질 수 있으므로 이런 궤도 회복은 생태계 기능의 회복과 다를 수 있다. 이번 주 조건은 모두회복했지만 일반 구현은 미회복을 분리한다.', 'metrics.py: compare()')
    plain('20회 반복과 신뢰구간을 해석하는 법',[
        '한 번의 실행은 결정론적이다. 같은 입력이면 같은 궤도를 계산한다.',
        '20회는 서로 다른 생리 매개변수 표본이다. 20개의 서로 다른 구조라는 뜻은 아니다.',
        '각 조건의 평균과 95% Student-t 구간을 계산한다.',
        '그물 2−그물 1은 같은 반복 번호끼리 차이를 내어 짝지은 구간을 계산한다.',
        '회복 시간 구간은 회복한 표본에만 해당하므로 회복 비율도 함께 확인한다.',
    ],'주 비교는20반복×3모형×3강도=180개 교란 실행이다. 별도집중도탐색은10값×5반복=50개다. t구간은 표본 평균의 불확실성을 표현하며 개별관측95%범위나모수가구간에있을확률이라는뜻이아니다. 근본적인 모형 가정의 불확실성까지 포함한 구간도 아니다.', 'three_webs.py: confidence() / paired_differences.csv')
    visual('세 모형의 결과: 같은 80% 감소',data/'figures/02_recovery.png',
           '먹이사슬 155.0T / 그물 1 19.7T / 그물 2 102.8T. 각 조건 20회 모두 회복.',
           '오차막대는평균의95%t구간이다. 사슬[120.32,189.68],그물1[18.88,20.52],그물2[89.38,116.22]다. 그물2−그물1의짝지은평균차이는83.1T,95%구간[70.27,95.93]다. 그물2가사슬보다나쁜결과는아니며사슬보다도평균52.2T빠르다. 기본 부분 감소에서추가멸종은없었다.', 'examples/three-webs/results.csv / summary.csv / paired_differences.csv')
    visual('어느 종이 늦게 돌아오는가?',ASSETS/'species_curves.png',
           '종별 생물량을 자기 대조군으로 나눈 20회 평균. 회색 띠는 0.9~1.1.',
           '직접줄인종은C1이다. 사슬과그물2에서는C1의감소가C2의먹이공급과생물량을낮추고뒤이어P에영향을준다. 그물1에서는C2와P의변동이회복범위안에남는다. 종별대조군으로나누었으므로서로다른평형생물량을같은절대생물량으로맞춘그림은아니다. 평균곡선은개별표본의극값을다보여주지는않는다.', '추가 진단: examples/recovery-explanation/species_timecourses.csv')
    visual('회복의 병목은 실제로 달랐다',ASSETS/'species_recovery.png',
           '0T는 범위 이탈 없음. 병목: 사슬·그물 2는 P, 그물 1은 C1.',
           '종별로같은±10%·유지조건을계산했다. 평균R회복시간은모두0,사슬C1=20.6,C2=41.7,P=155T,그물1C1=19.7,C2=P=0,그물2C1=20.9,C2=40.8,P=102.8T다. 여기서0은관측처음부터끝까지범위를벗어나지않았다는뜻이며변화가전혀없었다는뜻은아니다. 마지막종이여럿이면동률을기록하게했고이번에는모두위와같은단일병목이었다.', '추가 진단: species_recovery.csv · 60개 전체 회복 시간이 기존 결과와 일치')
    visual('가중치 50%가 실제 먹이의 50%는 아니다',ASSETS/'realized_diet.png',
           '그물 1의 C2는 w[R]=w[C1]=0.5지만, 실제 C1 섭식 비중은 평균 17.2%.',
           '같은소비자의Q비율은w_ij B_j/Σ_k w_ik B_k다. 분모의포화항과qB는비율에서상쇄된다. 그물1의R생물량이C1보다많아R에서약82.8%공급을얻는다. 사슬은C1에서100%,그물2는C1에서95.9%공급을얻는다. 숫자는각모형의교란전평형에서계산한20회평균이며고정된선호와실제섭식구성을구분한다.', '추가 진단: mechanism_by_replicate.csv → C2_realized_food_share_from_C1_percent')
    visual('원인 1: C2가 받는 초기 먹이 충격이 다르다',ASSETS/'feeding_loss.png',
           '다른 생물량은 아직 그대로인 교란 직후, 실제 Q를 다시 계산했다.',
           'C1만80%줄인직후C2의총섭식량을교란전과비교했다. 사슬65.7%,그물1 3.4%,그물2 60.7%감소다. 가중치만읽어예상한수치가아니라모델의동일flux함수를사용한직접계산이다. 적응적먹이전환은없으며그물1은기존에확보하고있던R공급이유지되는것이다.', '추가 진단: C2_initial_feeding_loss_percent · 조건별 20회 평균')
    plain('먹이량 감소와 섭식량 감소도 같지 않다',[
        '가중 먹이량 F=ΣwB.  총 섭식량은 qB × F/(H+F)다.',
        '그물 1: C1 감소로 F는 평균 13.8% 줄지만, 실제 섭식량은 3.4% 줄었다.',
        '사슬: F가 80% 줄고, 실제 섭식량은 65.7% 줄었다.',
        '그물 1에는 R 공급이 남고, Holling II의 포화 관계도 먹이량 변화의 전달을 완충한다.',
        '따라서 C1의 감소율·가중 먹이량의 감소율·실제 Q의 감소율을 구별해야 한다.',
    ],'같은 소비자의 실제 먹이 구성은 w_ij B_j / F_i다. C1만 80% 감소시키면 F_i의 상대 감소는 0.8 곱하기 교란 전 C1 섭식 비중이다. 그물 1의 C1 비중은 평균 17.2%여서 F 감소가 약 13.8%다. Q_total은 F에 선형 비례하지 않고 F/(H+F)에 비례하므로 13.8%가 3.4%로 전달된다. 이 계산은 다른 종이 반응하기 전의 순간값이며 긴 시간의 회복을 이 한 식만으로 완전히 설명하지는 않는다.', '새 진단: C2_weighted_food_loss_percent / C2_initial_feeding_loss_percent')
    visual('생물량을 같게 둬도 배분의 직접 효과가 남는다',ASSETS/'feeding_loss_common.png',
           '세 모형 모두 B=[0.2, 0.2, 0.2, 0.2]에서 C1만 80% 줄인 순간 계산.',
           '사슬63.16%,그물1 22.22%,그물2 62.29%감소다. 실제각모형의평형차이만으로이순간공급차이가생긴것은아님을확인한다. 이공통생물량은평형이아니며별도의회복실험을수행한것이아니다. 전체회복시간차이를평형과배분으로완전히인과분해했다는뜻도아니다.', '추가 진단: C2_common_state_feeding_loss_percent · 평형이 아닌 순간 계산')
    visual('원인 2: 새로 형성된 평형 생물량도 다르다',ASSETS/'p_biomass.png',
           '같은 생리율이라도 식단이 바뀌면 평형이 달라진다. P는 그물 1에서 더 많았다.',
           'P평균생물량은사슬0.006261U,그물1 0.054027U,그물2 0.008235U다. 따라서새링크하나의직접효과만비교한것이아니다. 먹이공급을바꾸면종별평형이함께바뀌고밀도의존손실dB²의국소기울기도바뀐다. 밀도가높다고항상안정하다는법칙으로확대하지않는다.', '추가 진단: P_equilibrium_biomass · 동일 반복의 d 값은 세 모형에서 같음')
    plain('평형 변화가 감쇠에도 영향을 준다',[
        'P의 식은 B_P × [먹이에서 얻는 단위 생물량 이득 − x_P − d_P B_P]로 쓸 수 있다.',
        '자기제한 항 −d_P B_P²의 기울기는 −2d_P B_P다.',
        'P가 양수인 평형에서, 먹이 생물량을 고정한 자기 방향 기울기는 J_PP=−d_P B_P*다.',
        '따라서 이 모형에서는 P의 평형이 달라지면 같은 d라도 자기 방향 감쇠가 달라진다.',
        '전체 계의 회복은 다른 종과의 결합에도 의존한다. J_PP 하나로 결정되지 않는다.',
    ],'P는기본그물의최상위라다른종에게먹히지않으며고정된먹이생물량에서단위생물량섭식이득은P자신의생물량과무관하다. 따라서평형조건g−x=dB*를대입하면J_PP=g−x−2dB*=−dB*다. 진단에서는전체J_PP가각조건평균−0.006293,−0.054157,−0.008269/T로계산돼관계와맞는다. 이를다른종이나모든기능반응에그대로적용할수는없다.')
    visual('국소 감쇠율도 함께 바뀌었다',ASSETS/'local_damping.png',
           '이 그림은 평형 근처의 작은 변화에 대한 지표다. 80% 교란 회복 시간과는 다르다.',
           'Jacobian의최대실수고유값은사슬평균−0.008029,그물1−0.054484,그물2−0.010473/T다. 모두음수여서분석한근사평형은국소적으로안정하다. 양수로표시한감쇠율은음수고유값의부호를뒤집은값이다. 더큰국소감쇠와더빠른유한교란회복이이번모형에서는같은방향이지만두개념을같게정의한것은아니다. 대표시간−1/σ를각표본에서계산해평균한값과−1/평균σ도다르다.', 'metrics.py: jacobian() / 추가 진단: local_max_real_eigenvalue')
    visual('집중도 전체 범위에서도 확인한다',data/'figures/04_sweep.png',
           'λ 10개 값 × 5회 표본. λ=0.985는 효과를 설명하기 위해 탐색 후 고른 조건.',
           '원래사슬먹이에집중할수록추가먹이의비중은줄지만링크는계속6개다. 회복시간과국소고유값의연속변화를함께저장했다. 이경향은4종·특정교란대상·자기제한조건에서의결과다. 사전등록한대표조건이아니며, 전체스윕을공개해선택된두점만으로현상을설명하지않도록했다.', 'examples/three-webs/results.csv의 phase=sweep')
    visual('교란이 약하면 차이도 작다',data/'figures/05_strengths.png',
           '20%·50%·80%를 모두 실행했다. 80%만 수행하고 일반화한 실험은 아니다.',
           '20%에서는사슬과그물2의회복시간이관측격자에서같았고그물1과의차이도작았다. 50%에서는차이가더커지고80%에서뚜렷하다. 저장격자가2T이므로작은차이를정밀하게구분하는데제한이있다. 큰교란의비선형효과와회복범위조건때문에회복시간이교란강도에단순비례하지않는다.', 'examples/three-webs/paired_differences.csv · 모든 강도의 결과 포함')
    visual('별도 3종 잡식 모듈에서 조용함의 의미',ROOT/'examples/omnivory-motif/motif.png',
           'ω=0.85의 작은 변동은 중간 소비자 소실 뒤의 결과다. 정상 3종 공존과 구별한다.',
           '이것은McCann관련잡식아이디어를살펴본별도탐색이다. ω는P의C에대한선호이고1−ω는R에대한선호다. 사슬ω=1과잡식ω<1을비교한다. 이2차자료참고모듈은효율1·자기제한0·다른생리율을사용해주4종실험과수치를합치지않는다. ω=.85이하에서C가교란전소실해회복성비교에혼합하지않았다. 불규칙진동만으로카오스라고단정하지않는다.', 'foodweb/omnivory_motif.py · 원논문 정확 재현 아님 / 2차 자료의 수치 사용')
    plain('원인을 정리하면',[
        '그물 1의 C2는 R에서도 충분히 먹고 있어 C1 감소의 초기 충격이 작았다.',
        '그물 2의 추가 연결은 양수지만 실제 공급은 대부분 기존 사슬 경로에 의존했다.',
        '사슬과 그물 2는 C2를 거쳐 P까지 영향을 받았고, P의 복귀가 병목이 됐다.',
        '식단에 따라 평형 생물량과 감쇠도 달라져 회복 시간 차이에 함께 관여한다.',
        '확인한 것은 이 모형의 작동 방식이다. 실제 생태계의 단일 원인을 입증한 것은 아니다.',
    ],'직접계산한증거는초기flux손실,실제먹이구성,종별회복병목,평형생물량과Jacobian이다. 같은생물량에서의순간계산은배분자체의직접효과를보완하지만유한교란회복의모든차이를인과분해한것은아니다. 적응적먹이전환,실제종행동,현장측정에대한주장은포함하지않는다.', '새 진단 CSV: examples/recovery-explanation/')
    plain('검증한 것과 아직 모르는 것',[
        '기존 검증: 수학·예외 처리 테스트 30개, 대표 수치오차 민감도 3개 통과.',
        '이번 진단: 60개 주 교란 궤도의 전체 회복 시간이 기존 CSV와 모두 일치.',
        '아직 제한됨: 4종, 고정된 세 구조, 강한 자기제한, 임의의 생리 수치.',
        '평형 생물량을 통제한 전체 회복 인과 분해와 다른 종·다른 자기제한의 검증은 남아 있다.',
        '논문 원문 세부 조건의 직접 대조도 미완료다. 정확 재현이라고 부르지 않는다.',
    ],'구현테스트가통과했다고모형전체의생물학적타당성이입증되는것은아니다. 예비6종·약한자기제한조건은공존에실패해기록했다. 이번네종조건은공존이가능한설명용기준이므로선택범위가결론을제한한다. 대체모형·현장자료·매개변수민감도로확장해야한다. 새진단은기존실험을재분석했으며매개변수나결과를교체하지않았다.', 'examples/three-webs/verification.json / examples/recovery-explanation/provenance.json')
    code_slide('직접 실행하거나 코드를 다시 읽을 때',
        '\n'.join(['python -m foodweb.three_webs '+chr(92),
                   '  --config configs/three_webs.json '+chr(92),
                   '  --output results/new-three-webs','',
                   'python scripts/analyze_recovery_mechanism.py',
                   'python scripts/build_study_deck.py']),
        '권장 읽기 순서: allocation() → flux() → rhs() → integrate() → compare().',
        '위명령은저장소루트에서의예시다. 출력폴더가이미차있으면새이름을선택해야한다. 새환경에서는README대로의존성을설치한다. PPT재생성에는requirements-presentation.txt가필요하다. 진단스크립트는원궤도가남아있으면읽고없으면같은seed·설정의60개주교란을다시계산한다. 세모형원CSV와새진단CSV를함께확인하면강도·생리율·회복판정을추적할수있다.', 'README.md / requirements-presentation.txt')
    plain('참고문헌과 확인 범위',[
        'McCann, Hastings & Huxel (1998). Nature. DOI: 10.1038/27427',
        'Neutel, Heesterbeek & de Ruiter (2002). Science. DOI: 10.1126/science.1068326',
        '추가 관련: McCann & Hastings (1997), DOI: 10.1098/rspb.1997.0172',
        '추가 관련: Jacquet et al. (2016), DOI: 10.1038/ncomms12573',
        '원문 접근 제한, 읽은 2차 자료, 논문과 코드의 차이는 interaction_studies.md에 기록했다.',
    ],'전체제목과읽은공개자료의고정커밋은docs/interaction_studies.md를확인한다. 문헌의정성적핵심과실제원문수치재현은구분한다. McCann와Neutel논문의원본그림을사용하거나우리숫자를원논문숫자로표시하지않았다. 원문접근이가능해지면정확한기능반응·변수단위·매개변수·그림조건을대조해야한다.', 'docs/interaction_studies.md / docs/model.md')

    prs.core_properties.title='먹이그물 시뮬레이션: 개념·코드·결과·원인'
    prs.core_properties.subject='흰 배경 학습용 상세 설명; 문헌 결과와 모형 진단 구분'
    prs.save(OUT/'상세설명.pptx')
    lines=['# 먹이그물 시뮬레이션 상세 설명','',f'총 {len(content)}장. 발표 대본이 아닌 학습용 설명이다.','']
    for item in content:
        lines.extend([f"## {item['slide']}. {item['title']}",'',*item['body'],'',item['note'],'',item['source'],''])
    (OUT/'슬라이드별설명.md').write_text('\n'.join(lines)+'\n')
    (OUT/'contents.json').write_text(json.dumps(content,ensure_ascii=False,indent=2))
    print(f'Built {len(content)} detailed plain slides in {OUT}')


if __name__=='__main__':main()
