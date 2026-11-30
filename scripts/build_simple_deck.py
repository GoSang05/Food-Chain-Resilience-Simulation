"""Build six plain visual slides for understanding, using archived CSVs."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.oxml.xmlchemy import OxmlElement

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'presentation'
ASSETS = OUT / 'simple-assets'
FONT = 'Noto Sans CJK KR'
BLUE = '#326A9B'


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    font = Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if font.exists():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams['font.family'] = font_manager.FontProperties(fname=font).get_name()
    plt.rcParams.update({'font.size': 18, 'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.unicode_minus': False, 'axes.labelpad': 12})
    results = pd.read_csv(ROOT / 'examples/default/results.csv')
    removal = pd.read_csv(ROOT / 'examples/removal/results.csv')
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    def label(slide, value, x, y, width, height, size=26):
        shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(width), Inches(height))
        tf = shape.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = 0
        p = tf.paragraphs[0]; p.text = value
        p.font.name = FONT; p.font.size = Pt(size); p.font.color.rgb = RGBColor(0, 0, 0)
        for run in p.runs:
            ea = OxmlElement('a:ea'); ea.set('typeface', FONT)
            run._r.get_or_add_rPr().append(ea)

    def add(title, fig, name, caption, notes):
        fig.tight_layout(pad=1.1)
        path = ASSETS / f'{name}.png'
        fig.savefig(path, dpi=180, bbox_inches='tight', facecolor='white')
        plt.close(fig)
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.background.fill.solid(); slide.background.fill.fore_color.rgb = RGBColor(255, 255, 255)
        label(slide, title, .65, .35, 12, .65)
        from PIL import Image
        with Image.open(path) as im: w, h = im.size
        scale = min(11.8/w, 5.35/h)
        pw, ph = w*scale, h*scale
        slide.shapes.add_picture(str(path), Inches((13.333-pw)/2), Inches(1.2+(5.35-ph)/2), width=Inches(pw), height=Inches(ph))
        label(slide, caption, .8, 6.85, 11.8, .43, 16)
        slide.notes_slide.notes_text_frame.text = notes

    fig, axes = plt.subplots(2, 1, figsize=(11, 4.5))
    labels = {0:'생산자', 1:'소비자 1', 2:'소비자 2', 3:'소비자 3'}
    pos = {i: (i, 0) for i in range(4)}
    for ax, a, title in zip(axes, [np.eye(4, k=-1), np.tril(np.ones((4, 4)), -1)], ['사슬형', '그물형']):
        for prey, consumer in zip(*np.nonzero(a.T)):
            ax.annotate('', xy=pos[consumer], xytext=pos[prey],
                        arrowprops={'arrowstyle':'-|>', 'lw':1.5, 'color':'black',
                                    'shrinkA':38, 'shrinkB':38,
                                    'connectionstyle':f'arc3,rad={0 if consumer==prey+1 else -.22}'})
        for i in range(4):
            ax.text(i, 0, labels[i], ha='center', va='center', fontsize=18,
                    bbox={'facecolor':'white','edgecolor':'none','pad':1}, zorder=3)
        ax.set_title(title, loc='left', fontsize=18)
        ax.set(xlim=(-.5, 3.5), ylim=(-.15, 1)); ax.set_axis_off()
    add('먹는 관계만 바꾼다', fig, '01_networks', '4종은 그대로.  화살표는 먹이 → 먹는 종.',
        '가상 종 4개를 유지한다. 위는 사슬형 3개 링크, 아래는 고밀도 비순환 그물형 6개 링크다. 실제 네 종의 동물 식단을 묘사한 그림이 아니다. 같은 반복에서는 체질량과 최대 섭식 능력이 같다.')

    series = pd.read_csv(ROOT / 'examples/default/biomass_timeseries.csv')
    f = series[(series.species == 0) & (series.time <= 35)]
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    ax.axhspan(90, 110, color='0.94')
    ax.plot([-5, 35], [100, 100], '--', color='0.5', linewidth=1.6, label='줄이지 않음')
    x = [-5, 0, *f.time.to_list()]
    y = [100, 100, *(100*f.disturbed_biomass/f.control_biomass).to_list()]
    ax.plot(x, y, color=BLUE, linewidth=2.6, label='80% 줄임')
    ax.set(xlim=(-5, 35), ylim=(0, 125), xlabel='시간 (모델 단위)', ylabel='대조군 대비 생물량 (%)', yticks=[0,20,50,100])
    ax.text(23, 113, '회복 범위', fontsize=16, color='0.35')
    ax.legend(frameon=False, loc='lower right', fontsize=17)
    add('80% 줄인 뒤 기다린다', fig, '02_pulse', '대조군의 ±10% 안으로 돌아와 계속 머무르면 회복.',
        '중간 밀도 그물의 생산자를 80% 줄인 한 실행이다. 가로축은 일이 아닌 모델 시간이다. 회색 띠는 동시점 대조군의 90~110%다. 실제 회복 지표는 이 종만이 아니라 모든 종이 범위 안에 관측 종료까지 머물고, 최소 100T를 유지해야 한다. 전체 관측은 1000T이며 여기서는 초기 35T만 확대했다.')

    a = results[(results.experiment=='A') & (results.disturbance==.8)]
    names = ['chain','sparse','medium','dense']
    values = a.groupby('kind').recovery_time.mean().loc[names].to_numpy()
    assert np.allclose(values,[131,40,30.75,19])
    fig, ax = plt.subplots(figsize=(10.5,4.8))
    bars = ax.bar([3,4,5,6],values,color='0.45',width=.48)
    ax.set(xlabel='먹이 연결 수 (개)',ylabel='회복 시간 (모델 단위)',xticks=[3,4,5,6],ylim=(0,155))
    for bar, value in zip(bars,values):
        ax.text(bar.get_x()+bar.get_width()/2,value+4,f'{value:g}',ha='center')
    add('연결이 많을수록 빨리 회복했다',fig,'03_links','80% 감소 · 각 조건 8회 평균 · 이번 4종 모형의 결과',
        'A 실험에서 중간 소비자 생물량을 80% 줄인 조건이다. 회복 시간 평균은 사슬 131T, 링크4개 40T, 링크5개 30.75T, 링크6개 19T다. 그림은 평균만 보여 준다. 신뢰구간은 examples/default/summary.csv에 있다. 연결 추가는 영양단계와 경로도 바꾸므로 연결 수 하나의 순수 인과 효과로 단정하지 않는다.')

    b = results[results.experiment=='B']
    fig, ax = plt.subplots(figsize=(10.5,4.8))
    x = np.arange(3)
    for offset, mode, color, title in [(-.16,'balanced','0.7','골고루 먹음'),(.16,'specialist','0.25','한 먹이에 90% 의존')]:
        means = b[b['mode']==mode].groupby('disturbance').recovery_time.mean().loc[[.2,.5,.8]]
        ax.bar(x+offset,means,width=.3,color=color,label=title)
    ax.set(xticks=x,xticklabels=['20% 감소','50% 감소','80% 감소'],ylabel='회복 시간 (모델 단위)',ylim=(0,42))
    ax.legend(frameon=False,loc='upper left',fontsize=17)
    add('먹이 취향을 바꾸면',fig,'04_preferences','8회 평균.  이번에는 뚜렷한 차이를 확인하지 못했다.',
        '균등 식단과 한 먹이에 90% 가중치를 주는 특화 식단을 같은 구조·생리율로 비교했다. 평균 회복 시간은 균등 5.5/15.25/30.75T, 특화 5.25/14.5/32T다. 반복별 짝지은 차이의 95% t 구간은 세 강도 모두 0을 포함한다. 효과가 아예 없다는 증명은 아니다. 선호별 기준 상태는 따로 형성한다. 그림은 평균만 나타낸다.')

    c = results[(results.experiment=='C') & (results.disturbance==.8)]
    means = c.groupby('role').recovery_time.mean().loc[['producer','intermediate','top']]
    fig, ax = plt.subplots(figsize=(10.5,4.8))
    bars = ax.bar(['생산자','중간 소비자','최상위 포식자'],means,color='0.45',width=.48)
    ax.set(ylabel='회복 시간 (모델 단위)',ylim=(0,105))
    for bar, value in zip(bars,means):
        ax.text(bar.get_x()+bar.get_width()/2,value+3,f'{value:g}',ha='center')
    add('어떤 종을 줄였는가',fig,'05_roles','같은 그물에서 각각 80% 감소 · 8회 평균',
        '같은 중간 밀도 그물에서 역할별 대표 종을 80% 줄였다. 생산자 평균6T, 중간30.75T, 최상위84.75T다. 생산자 성장률과 체질량에 따른 소비자 생리율을 가정한 모형의 결과이므로 모든 실제 생산자가 항상 더 빨리 회복한다는 뜻은 아니다. 최대 감소율과 회복 시간은 별개의 지표다.')

    partial = c[c.role=='producer'].secondary_extinctions
    full = removal[(removal.experiment=='C') & (removal.role=='producer')].secondary_extinctions
    assert partial.eq(0).all() and full.eq(3).all()
    fig, ax = plt.subplots(figsize=(10.5,4.8))
    bars = ax.bar(['80% 감소\n조금 남음','100% 제거\n아예 없음'],[partial.mean(),full.mean()],color=['0.65','0.25'],width=.42)
    ax.set(ylabel='추가로 멸종한 종 (개)',ylim=(0,3.8),yticks=[0,1,2,3])
    for bar,value in zip(bars,[0,3]):
        ax.text(bar.get_x()+bar.get_width()/2,value+.13,f'{value}종',ha='center')
    add('조금 남는 것과 아예 없는 것은 다르다',fig,'06_removal','유일한 생산자 감소(n=8) / 제거(n=2).  가상 4종의 결과.',
        '같은 중간 밀도 구조에서 유일 생산자의 80% 감소와 별도100% 제거 실험을 구분한다. 부분 감소는8회 모두 추가 멸종0, 완전 제거는2회 모두 비대상3종이 멸종했다. 이입과 재출현이 없고 유일한 생산자가 공급하는 에너지에 의존하기 때문이다. 전체 기본 168개 부분 교란에서도 추가 멸종은 없었다. 모든 그림은 강한 소비자 자기제한을 둔 가상4종 모형의 결과이며, 실제 생태계 전체의 법칙이나 원논문 전체 재현이 아니다.')

    prs.core_properties.title='먹이그물 이해용'
    prs.save(OUT/'이해용.pptx')
    print('Saved six plain slides:',OUT/'이해용.pptx')


if __name__ == '__main__':
    main()
