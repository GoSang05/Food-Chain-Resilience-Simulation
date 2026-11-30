"""Build a Korean presentation and speaker guide from archived simulation results.

Run from any directory with python scripts/build_presentation.py.
PDF conversion is a separate LibreOffice step documented in presentation/README.md.
"""
from pathlib import Path
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import networkx as nx
import numpy as np
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.xmlchemy import OxmlElement
from docx import Document
from docx.shared import Pt as DocPt
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'presentation'
ASSETS = OUT / 'assets'
FONT = 'Noto Sans CJK KR'
BG, INK, GREEN, ORANGE, MUTED, LIGHT = 'F4F6F1', '16362F', '22836B', 'D57B3F', '5E716A', 'E4EBE5'
COLORS = ['#22836B', '#3C718C', '#D57B3F', '#815E99']


def charts() -> dict:
    """Use archived CSVs only; no new simulations or adjusted parameters."""
    font_path = Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if font_path.exists():
        # matplotlib selects the first TTC face, which also contains Korean glyphs.
        font_manager.fontManager.addfont(str(font_path))
        plt.rcParams['font.family'] = font_manager.FontProperties(fname=font_path).get_name()
    plt.rcParams.update({'font.size': 13, 'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.unicode_minus': False, 'axes.labelcolor': '#16362F', 'text.color': '#16362F'})
    r = pd.read_csv(ROOT / 'examples/default/results.csv')
    summary = pd.read_csv(ROOT / 'examples/default/summary.csv')
    paired = pd.read_csv(ROOT / 'examples/default/paired_B.csv')
    removal = pd.read_csv(ROOT / 'examples/removal/results.csv')
    validation = json.loads((ROOT / 'examples/validation.json').read_text())
    assert r.trial_id.nunique() == 168 and r.recovered.all()
    assert (r.secondary_extinctions == 0).all()
    assert validation['unit_tests'] == '23 passed'

    def save(fig, name):
        fig.tight_layout(pad=1.3)
        for ext in ['png', 'svg']:
            fig.savefig(ASSETS / f'{name}.{ext}', dpi=220, bbox_inches='tight', facecolor='white')
        plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, a, title in zip(axes, [np.eye(4, k=-1), np.tril(np.ones((4, 4)), -1)], ['사슬형', '고밀도 그물형']):
        g = nx.from_numpy_array(a.T, create_using=nx.DiGraph)
        pos = {0: (0, 0), 1: (-.7, 1), 2: (.7, 2), 3: (0, 3)}
        nx.draw_networkx(g, pos=pos, ax=ax, labels={i: f'S{i}' for i in range(4)},
                         node_color=['#A5D8A5', '#C3DBE3', '#C3DBE3', '#F0C49E'],
                         node_size=1200, arrowsize=24, width=2, edge_color='#6D817A', font_size=14)
        ax.set_title(f'{title}   L={int(a.sum())}, C={a.mean():.4f}', fontsize=14)
        ax.set_axis_off()
    save(fig, 'networks')

    fig, ax = plt.subplots(figsize=(8, 4.1))
    for s, color in zip([.2, .5, .8], COLORS):
        f = summary[(summary.experiment == 'A') & (summary.metric == 'recovery_time') & (summary.disturbance == s)].copy()
        link = dict(zip(['chain', 'sparse', 'medium', 'dense'], [3, 4, 5, 6]))
        f['links'] = f.kind.map(link); f = f.sort_values('links')
        ax.errorbar(f.links, f['mean'], yerr=[f['mean'] - f.ci_lower, f.ci_upper - f['mean']],
                    color=color, marker='o', linewidth=2.3, capsize=5, label=f'{s:.0%} 감소')
    ax.set(xlabel='먹이 연결 수 L (개)', ylabel='회복 시간 (T)', xticks=[3, 4, 5, 6], ylim=(0, None))
    ax.legend(frameon=False); ax.grid(axis='y', alpha=.15)
    save(fig, 'complexity')

    f = paired[paired.metric == 'recovery_time'].sort_values('disturbance')
    assert f.paired_n.eq(8).all()
    fig, ax = plt.subplots(figsize=(8, 3.8))
    delta = f.specialist_minus_balanced
    ax.axvline(0, color='#81928B', linestyle='--')
    ax.errorbar(delta, range(3), xerr=[delta-f.ci_lower, f.ci_upper-delta], fmt='o',
                color='#22836B', capsize=7, markersize=9, linewidth=2)
    ax.set(yticks=range(3), yticklabels=[f'{x:.0%} 감소' for x in f.disturbance],
           xlabel='특화 식단 − 균등 식단의 회복 시간 차이 (T)', xlim=(-4.5, 6.5))
    ax.grid(axis='x', alpha=.15)
    save(fig, 'preferences')

    roles = ['producer', 'intermediate', 'top']; labels = ['생산자', '중간 소비자', '최상위 포식자']
    f = r[(r.experiment == 'C') & (r.disturbance == .8)].groupby('role')[['recovery_time', 'max_total_decline']].mean().loc[roles]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, values, ylabel in [(axes[0], f.recovery_time, '회복 시간 (T)'),
                               (axes[1], 100*f.max_total_decline, '대조군 대비 총생물량 최대 감소 (%)')]:
        bars = ax.bar(labels, values, color=COLORS[:3], width=.58)
        ax.set_ylabel(ylabel); ax.set_ylim(0, max(values)*1.2); ax.grid(axis='y', alpha=.12)
        for bar, value in zip(bars, values):
            ax.text(bar.get_x()+bar.get_width()/2, value+max(values)*.035, f'{value:.1f}', ha='center', fontsize=14)
        ax.tick_params(axis='x', labelsize=11)
    save(fig, 'roles')

    time_series = pd.read_csv(ROOT / 'examples/default/biomass_timeseries.csv')
    fig, ax = plt.subplots(figsize=(8.4, 4.2))
    for species, color in enumerate(COLORS):
        f = time_series[(time_series.species == species) & (time_series.time <= 100)]
        ax.plot(f.time, f.disturbed_biomass / f.control_biomass, color=color, linewidth=2,
                label=['S0 생산자', 'S1 소비자', 'S2 소비자', 'S3 최상위'][species])
    ax.axhspan(.9, 1.1, color='#22836B', alpha=.1, label='대조군의 ±10%')
    ax.axhline(1, color='#88978E', linestyle='--', linewidth=1)
    ax.set(xlabel='교란 후 시간 (T)', ylabel='교란군 / 무교란 대조군 생물량', ylim=(0, 1.2), xlim=(0, 100))
    ax.legend(ncol=2, frameon=False, fontsize=11, loc='lower right')
    save(fig, 'trajectory')

    d = removal[(removal.experiment == 'C') & (removal.role == 'producer')]
    assert len(d) == 2 and d.secondary_extinctions.eq(3).all()
    fig, ax = plt.subplots(figsize=(8, 3.6))
    bars = ax.bar(['20% 감소', '50% 감소', '80% 감소', '100% 제거\n보조 실험'], [0, 0, 0, 3],
                  color=['#22836B']*3+['#D57B3F'], width=.55)
    ax.set(ylabel='추가 비대상 멸종 (종)', yticks=[0, 1, 2, 3], ylim=(0, 3.5))
    for bar, value, n in zip(bars, [0, 0, 0, 3], [8, 8, 8, 2]):
        ax.text(bar.get_x()+bar.get_width()/2, value+.1, f'{value}종 · n={n}', ha='center')
    ax.grid(axis='y', alpha=.12)
    save(fig, 'removal')
    a80 = r[(r.experiment == 'A') & (r.disturbance == .8)].groupby('kind').recovery_time.mean()
    return {'a80_chain': float(a80['chain']), 'a80_dense': float(a80['dense']),
            'b_mean_differences': delta.tolist(), 'roles80': f'생산자 6.00T, 중간 30.75T, 최상위 84.75T'}


def rgb(value):
    return RGBColor.from_string(value)


def box(slide, x, y, w, h, fill=LIGHT, radius=False):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
                                    Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid(); shape.fill.fore_color.rgb = rgb(fill); shape.line.fill.background()
    return shape


def text(slide, value, x, y, w, h, size=22, color=INK, bold=False):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shape.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(.02)
    tf.margin_top = tf.margin_bottom = Inches(.02)
    for i, line in enumerate(value.split('\n')):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line; p.font.name = FONT; p.font.size = Pt(size); p.font.bold = bold; p.font.color.rgb = rgb(color)
        p.space_after = Pt(9); p.line_spacing = 1.16
        for run in p.runs:
            rpr = run._r.get_or_add_rPr()
            ea = OxmlElement('a:ea'); ea.set('typeface', FONT); rpr.append(ea)
    return shape


def image(slide, name, x, y, w, h):
    from PIL import Image
    path = ASSETS / f'{name}.png'
    with Image.open(path) as im: iw, ih = im.size
    scale = min(w/iw, h/ih)
    pw, ph = iw*scale, ih*scale
    slide.shapes.add_picture(str(path), Inches(x+(w-pw)/2), Inches(y+(h-ph)/2), width=Inches(pw), height=Inches(ph))


SLIDES = []


def build_deck():
    prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)

    def new(title, kicker, note, seconds=35, appendix=False):
        slide = prs.slides.add_slide(prs.slide_layouts[6]); slide.background.fill.solid(); slide.background.fill.fore_color.rgb = rgb(BG)
        number = len(prs.slides)
        text(slide, kicker, .65, .32, 12, .35, size=12, color=GREEN, bold=True)
        text(slide, title, .65, .87, 12, 1.0, size=29, bold=True)
        box(slide, .65, 6.98, 12, .012, fill='CDDACF')
        text(slide, '먹이그물 탄력성  /  합성 생태계 · 시간 T · 생물량 U', .65, 7.12, 11, .23, size=10, color=MUTED)
        text(slide, f'{number:02d}', 12.05, 7.08, .65, .3, size=12, color=MUTED)
        slide.notes_slide.notes_text_frame.text = f'{number}. {title}\n권장 시간: {seconds}초\n\n{note}'
        SLIDES.append({'number': number, 'title': title, 'seconds': seconds, 'note': note, 'appendix': appendix})
        return slide

    def callout(slide, heading, body, x=9.5, y=2.0, w=3.1, h=4.4):
        box(slide, x, y, w, h, fill=LIGHT, radius=True)
        text(slide, heading, x+.22, y+.25, w-.44, 1.05, size=25, color=GREEN, bold=True)
        text(slide, body, x+.22, y+1.52, w-.44, h-1.65, size=18)

    s=new('먹이그물은 복잡할수록\n더 빨리 회복할까?', 'BIOLOGY LAB  /  COMPUTATIONAL EXPERIMENT',
          '안녕하세요. 먹이그물의 연결 수와 먹이 선호, 그리고 어느 종이 교란받는지가 생태계의 회복에 어떤 영향을 주는지 시뮬레이션으로 살펴봤습니다. 실제 생물을 관찰한 실험이 아니라, 가정을 명시한 수학적 모형의 실험입니다. 핵심은 연결 수가 많다는 것과 안정적이라는 것을 같은 뜻으로 보지 않는 것입니다.', 30)
    text(s, '먹이그물의 복잡성 · 상호작용 · 생태계 탄력성', .7, 3.1, 11.9, .6, size=23, color=MUTED)
    for x, big, small in [( .7,'4종','종 수 고정'), (4.8,'8회','조건별 반복'), (8.9,'대조군','자연 변화 보정')]:
        box(s,x,4.4,3.7,1.6,fill=LIGHT,radius=True)
        text(s,big,x+.25,4.63,3.2,.6,size=32,color=GREEN,bold=True)
        text(s,small,x+.25,5.35,3.2,.4,size=17)
    text(s,'기본 결과: 20% · 50% · 80% 생물량 감소  |  완전 제거는 별도 실험',.7,6.4,12,.35,size=15,color=MUTED)

    s=new('먹이 경로가 늘면 충격을 분산할 수 있을까?', '01  /  RESEARCH QUESTION',
          '왼쪽은 한 종이 바로 아래 종만 먹는 사슬형이고, 오른쪽은 다른 먹이로도 연결된 그물형입니다. 화살표는 먹이에서 소비자로 향하는 에너지 이동입니다. 대체 먹이가 있으면 특정 종의 감소를 견딜 가능성이 있지만, 연결이 새로운 교란 전달 경로가 될 수도 있습니다. 그래서 이 가능성을 모형 안에서 비교했습니다.',35)
    image(s,'networks',.7,1.95,8.7,4.5)
    callout(s,'세 가지 질문','A. 연결 수가 늘면?\nB. 한 먹이에 의존하면?\nC. 다른 종을 줄이면?')

    s=new('“안정적이다”를 네 가지로 나누었다', '02  /  DEFINITIONS',
          '저항성은 충격을 받았을 때 얼마나 덜 줄어드는지이고, 회복은 대조군 상태로 얼마나 빨리 돌아오는지입니다. 국소 안정성은 평형 근처의 작은 변화에 대한 수학적 성질입니다. 강건성은 종 소실 뒤 얼마나 유지되는지와 관련됩니다. 이번 발표에서는 회복 시간과 추가 멸종을 중심으로 보고, 총생물량 감소율도 따로 보겠습니다.',40)
    cards=[('저항성','충격 때 얼마나 덜 줄었나?','총생물량의 최대 감소'),('동적 회복','원래 궤도에 얼마나 빨리 돌아오나?','대조군 대비 회복 시간'),('국소 안정성','평형 근처의 작은 변화는 줄어드나?','평형 후보의 Jacobian'),('멸종 강건성','종 소실 뒤 얼마나 유지되나?','추가 비대상 멸종')]
    for i,(a,b,c) in enumerate(cards):
        x=.7+(i%2)*6.1; y=2.0+(i//2)*2.15
        box(s,x,y,5.85,1.88,radius=True)
        text(s,a,x+.23,y+.18,5.4,.5,24,GREEN,True)
        text(s,b,x+.23,y+.82,5.4,.42,19)
        text(s,c,x+.23,y+1.34,5.4,.32,14,MUTED)

    s=new('네 논문은 서로 다른 부분의 근거가 된다', '03  /  LITERATURE',
          '참고 논문은 네 편입니다. Brose 등의 연구는 체질량에 따른 생리율 변화를, Dunne 등의 연구는 구조적 종 제거와 추가 멸종을 다룹니다. Jacquet 등의 연구는 복잡성과 국소 안정성을, Williams와 Martinez의 연구는 먹이그물 생성 규칙을 다룹니다. 이번 프로그램은 이 개념들을 연결한 축약 모형이며, 논문 네 편의 실험을 그대로 재현한 것은 아닙니다.',40)
    rows=[('Brose et al. · 2006','체질량 → 대사·섭식률','동적 지속성'),('Dunne et al. · 2002','먹이그물에서 종을 제거','구조적 2차 멸종'),('Jacquet et al. · 2016','실현 상호작용과 행렬 분석','국소 안정성'),('Williams & Martinez · 2000','Niche 축과 연속 식단 범위','네트워크 생성')]
    for i,(a,b,c) in enumerate(rows):
        y=1.95+i*1.0
        box(s,.7,y,11.9,.86,fill='FFFFFF',radius=True)
        text(s,a,.9,y+.18,4.15,.5,18,GREEN,True); text(s,b,5.1,y+.18,4.3,.5,19); text(s,c,9.5,y+.2,3,.5,17,MUTED)
    text(s,'원문 전체 재현 아님 · 원문 접근 제한으로 세부 수치 검증은 미완료 · DOI는 참고문헌에 제시',.75,6.3,11.9,.4,14,MUTED)

    s=new('먹은 양과 잃은 양을 연결해 생물량을 계산했다', '04  /  BIOMASS MODEL',
          '생산자는 로지스틱 성장을 하고 소비자는 먹이를 섭취해 생물량을 얻습니다. 먹이가 잃은 양 중 동화 효율만큼만 소비자에게 전달되며 나머지는 손실입니다. 소비자에는 대사 사망과 밀도 의존 사망을 두었습니다. 먹이가 많아져도 총 섭식 능력이 자동으로 커지지 않도록 먹이 선택 가중치의 합을 1로 맞췄습니다. 수치 매개변수는 문헌에서 그대로 가져온 값이 아니라 교육용 가정입니다.',45)
    text(s,'생물량 변화 = 성장 + 동화 이득 − 포식 손실 − 대사·사망',.85,2.0,11.8,.7,25,GREEN,True)
    for i,(title,body) in enumerate([('생산자','로지스틱 성장\nr = 1, K = 1'),('소비자','체질량에 따른 생리율\n대사 + 밀도 의존 사망'),('다종 Holling II','먹이가 늘면 섭식 포화\n동화 효율 e = 0.65')]):
        x=.7+i*4.1; box(s,x,3.05,3.85,1.9,radius=True)
        text(s,title,x+.22,3.28,3.4,.5,23,GREEN,True); text(s,body,x+.22,4.0,3.4,.8,18)
    box(s,.7,5.35,11.95,.95,fill='FFFFFF',radius=True)
    text(s,'통제: 같은 반복의 종별 최대 섭식률 고정 + 식단 가중치 합 = 1',.95,5.58,11.4,.55,21,INK,True)

    s=new('구조·먹이 선호·교란 대상을 따로 비교했다', '05  /  EXPERIMENTAL DESIGN',
          '기본 실험은 4종에서 시작합니다. A에서는 먹이 연결 수를 3개부터 6개까지 바꾸고, B에서는 중간 밀도 구조를 고정해 식단만 바꿉니다. C에서는 같은 상태에서 생산자, 중간 소비자, 최상위를 각각 줄입니다. 강도는 20, 50, 80퍼센트이고 반복은 8회입니다. 반복 번호가 같으면 생리 매개변수를 공유합니다. 사슬과 가장 조밀한 구조는 가능한 형태가 하나라 반복마다 구조까지 모두 다른 것은 아닙니다.',45)
    for i,(tag,title,body) in enumerate([('A','연결 수','3 · 4 · 5 · 6개 링크\n중간 소비자 감소'),('B','먹이 선호','균등 분산 vs 90% 특화\n같은 중간 밀도 구조'),('C','교란 대상','생산자 · 중간 · 최상위\n같은 기준 상태')]):
        x=.7+i*4.1; box(s,x,2.0,3.85,2.55,radius=True)
        text(s,tag,x+.22,2.17,1,.65,34,GREEN,True);text(s,title,x+.22,2.95,3.4,.5,24,INK,True);text(s,body,x+.22,3.63,3.4,.8,18)
    text(s,'20% / 50% / 80% 감소   ×   8회 반복   +   무교란 대조군',.8,5.1,11.8,.6,25,GREEN,True)
    text(s,'총 168개 고유 교란 실행 · A/B/C 표의 일부 행은 같은 실행을 재사용',.8,6.1,11.8,.4,16,MUTED)

    s=new('회복은 “대조군과 비슷한 상태가 유지되는가”로 판단했다', '06  /  PAIRED CONTROL',
          '먼저 2500 모델 시간 동안 적분해 공존과 기준 상태를 검사했습니다. 그 상태를 복사해서 한쪽만 교란합니다. 이 그래프는 중간 밀도 그물의 생산자를 80퍼센트 줄인 한 실행이고, 세로축은 대조군에 대한 생물량 비율입니다. 모든 종이 대조군의 10퍼센트 범위로 돌아와 관측 종료까지 유지되고, 최소 100시간 단위의 유지 구간이 있어야 회복으로 판단했습니다. 회복하지 않은 경우는 임의의 시간 대신 결측값으로 남깁니다.',45)
    image(s,'trajectory',.7,2.0,8.6,4.45)
    callout(s,'±10% 안으로','모든 종이 기준 만족\n종료까지 복귀 유지\n최소 100T 관찰\n\n전체 관측: 1000T',h=4.5)

    s=new('A | 이 조건에서는 연결이 많을수록 회복이 빨랐다', '07  /  RESULT A',
          '가로축은 연결 수, 세로축은 회복 시간입니다. 점은 8회 평균이고 오차막대는 평균의 95퍼센트 t 신뢰구간입니다. 80퍼센트 감소에서는 사슬형이 평균 131, 고밀도 그물형은 평균 19 모델 시간으로 나타났습니다. 더 약한 감소에서도 같은 방향의 기술적 경향이 보였습니다. 다만 링크를 추가하면 먹이 경로와 영양단계도 바뀌므로 연결 수만의 순수한 인과 효과라고 단정할 수는 없습니다.',40)
    image(s,'complexity',.7,1.95,8.6,4.6)
    callout(s,'131T → 19T','80% 감소 조건\n사슬 → 고밀도 그물\n\n평균 ± 95% t 구간\n각 점 n = 8')

    s=new('B | 먹이 특화의 일관된 효과는 확인되지 않았다', '08  /  RESULT B',
          '여기서는 같은 네트워크와 생리 매개변수를 짝지어, 특화 식단의 회복 시간에서 균등 식단의 회복 시간을 뺐습니다. 양수면 특화 식단의 회복이 느리다는 뜻입니다. 20, 50퍼센트에서는 작은 음수이고 80퍼센트에서는 양수였지만 모든 95퍼센트 구간이 0을 포함했습니다. 따라서 이번 설정만으로 특화가 회복을 일관되게 악화시킨다고 말할 수 없습니다. 차이가 전혀 없다는 증명도 아닙니다.',40)
    image(s,'preferences',.7,2.0,8.6,4.5)
    callout(s,'구간이 모두\n0을 포함','같은 구조에서 비교\n반복별 짝지은 차이\n\n특화 효과가 없다는\n증명은 아님')

    s=new('C | 크게 줄어드는 것과 늦게 회복하는 것은 달랐다', '09  /  RESULT C',
          '이 그래프는 중간 밀도 그물에서 대상을 80퍼센트 줄인 결과입니다. 왼쪽은 회복 시간이고 오른쪽은 총생물량의 최대 감소율입니다. 생산자 감소는 전체 생물량을 크게 낮췄지만 빠르게 회복했고, 최상위 포식자 감소는 총생물량 감소가 작았지만 회복은 느렸습니다. 이 모형은 생산자의 성장률과 큰 소비자의 낮은 생리율을 가정합니다. 그래서 모든 의미의 안정성을 지표 하나로 대신할 수 없습니다.',45)
    image(s,'roles',.7,1.95,11.9,3.9)
    text(s,'80% 감소 · 중간 밀도 구조 · 각 역할 n = 8  |  저항성과 회복 속도는 다른 지표',.85,6.1,11.8,.5,20,GREEN,True)

    s=new('부분 감소와 완전 제거는 서로 다른 결과를 보였다', '10  /  SECONDARY EXTINCTION',
          '기본 실험의 모든 부분 감소에서는 추가 멸종이 없었습니다. 이를 숨기지 않고 별도로 완전 제거 실험도 실행했습니다. 이 그림은 중간 밀도 그물의 유일한 생산자를 교란했을 때입니다. 100퍼센트 제거하면 새로운 생산 에너지가 들어오지 않고, 이입도 없기 때문에 나머지 세 종이 멸종했습니다. 완전 제거는 반복 2회의 보조 실험이며, 80퍼센트 감소와 같은 실험으로 합치지 않았습니다.',40)
    image(s,'removal',.7,1.95,8.6,4.5)
    callout(s,'0종 vs 3종','유일 생산자 교란\n중간 밀도 그물\n\n완전 제거는 n = 2\n별도의 보조 실험',h=4.5)

    s=new('계산이 잘못되어 나온 차이인지도 확인했다', '11  /  VERIFICATION',
          '모형이 의도한 수학적 성질을 따르는지도 확인했습니다. 로지스틱 성장과 대사 감쇠는 알려진 해석해와 비교했고, 동화 손실을 없앴을 때 포식 전달의 질량 수지도 검사했습니다. 멸종 후 재출현 방지와 대조군 보정까지 포함해 23개 테스트가 통과했습니다. 대표 5개 실행은 더 작은 오차와 스텝으로 다시 계산했고 최대 차이가 약 2.1 곱하기 10의 마이너스 7승 생물량 단위였습니다. 이는 구현 검증이며 생물학적 타당성 전체를 증명하지는 않습니다.',40)
    for i,(big,label,body) in enumerate([('40 / 40','기준 상태 검사 통과','공존·준정상성 기준'),('23개','검증 테스트 통과','해석해 · 질량 수지 · 멸종 처리'),('5개','수치 민감도 검사','최대 차이 약 2.1 × 10⁻⁷ U')]):
        x=.7+i*4.1;box(s,x,2.15,3.85,2.9,radius=True)
        text(s,big,x+.22,2.48,3.4,.75,35,GREEN,True);text(s,label,x+.22,3.55,3.4,.55,21,INK,True);text(s,body,x+.22,4.37,3.4,.6,15,MUTED)
    text(s,'같은 설정으로 전체 기본 실험을 다시 실행 → results.csv 값 일치',.85,5.8,11.7,.6,23,GREEN,True)

    s=new('결론의 범위는 모형의 가정 안에 있다', '12  /  LIMITATIONS',
          '이번 결론은 네 가지 제한을 가집니다. 종 수가 4개이고 구조 공간이 작습니다. 소비자의 밀도 의존 사망을 강하게 가정했으며, 처음의 6종 약한 자기제한 조건은 공존에 실패했습니다. 생리 매개변수는 교육용 값으로 실제 관측치에 맞춘 것이 아닙니다. 또한 원문 접근 제한으로 네 논문의 세부 실험 조건까지 모두 검증하지 못했습니다. 다음 연구에서는 자기제한과 종 수를 포함한 민감도 분석과 실제 자료 대조가 필요합니다.',40)
    items=[('작은 구조 공간','4종 · 제한된 네트워크 형태\n반복마다 구조까지 모두 다르지는 않음'),('공존 조건을 선택','강한 소비자 자기제한 d = 1\n6종·약한 자기제한 예비 실행은 공존 실패'),('교육용 수치','현장 자료로 추정하지 않은 매개변수\nT는 일(day)이 아닌 모델 시간'),('문헌 확인 범위','원논문 전체 재현이 아님\n원문 세부 조건의 직접 검증은 미완료')]
    for i,(a,b) in enumerate(items):
        x=.7+(i%2)*6.1;y=2+(i//2)*2.15;box(s,x,y,5.85,1.9,radius=True)
        text(s,a,x+.23,y+.2,5.35,.5,23,GREEN,True);text(s,b,x+.23,y+.92,5.35,.8,17)

    s=new('연결 수만으로 “안정성”을 한 번에 설명할 수는 없다', '13  /  CONCLUSION',
          '정리하면 이번 작은 합성 생태계에서는 연결이 많은 그물이 더 빨리 회복했습니다. 그러나 먹이 특화의 일관된 효과는 확인되지 않았고, 어느 종을 교란하느냐에 따라 총생물량 감소와 회복 시간의 순서도 달랐습니다. 또 부분 감소에서 회복하더라도 유일한 생산자의 완전 소실은 연쇄 멸종으로 이어졌습니다. 따라서 연결 수, 상호작용, 교란 대상과 안정성의 정의를 함께 봐야 합니다. 감사합니다.',40)
    statements=[('01','이번 조건에서는 연결 증가와 빠른 회복이 함께 나타났다.'),('02','먹이 선호와 교란 대상의 효과는 지표·강도에 따라 달랐다.'),('03','부분 감소에서의 회복을 종의 완전 소실에 일반화할 수 없다.')]
    for i,(num,line) in enumerate(statements):
        y=2.1+i*1.25;text(s,num,.8,y,.8,.6,28,GREEN,True);text(s,line,1.8,y,10.7,.9,24,INK,True)
    text(s,'다음 단계: 종 수 · 자기제한 · 멸종 임계값의 민감도 분석 + 실제 자료 대조',.85,6.25,11.8,.4,17,MUTED)

    s=new('참고문헌', 'REFERENCE  /  발표 본문 종료 후 참고',
          '질문에 따라 참고문헌을 보여주면 됩니다. 논문마다 안정성의 정의와 방법이 다르다는 점을 다시 구분해 설명하세요. 원문을 직접 모두 읽었다고 말하지 않습니다.',0,True)
    references=[('Brose et al. (2006) · Ecology Letters','Allometric scaling enhances stability in complex food webs.','10.1111/j.1461-0248.2006.00978.x'),('Dunne, Williams & Martinez (2002) · Ecology Letters','Network structure and biodiversity loss in food webs: robustness increases with connectance.','10.1046/j.1461-0248.2002.00354.x'),('Jacquet et al. (2016) · Nature Communications','No complexity–stability relationship in empirical ecosystems.','10.1038/ncomms12573'),('Williams & Martinez (2000) · Nature','Simple rules yield complex food webs.','10.1038/35004572')]
    for i,(a,b,c) in enumerate(references):
        y=1.85+i*1.18;text(s,a,.8,y,12,.32,16,GREEN,True);text(s,b,.8,y+.38,12,.35,13);text(s,'DOI: '+c,.8,y+.79,12,.3,12,MUTED)
    text(s,'보조 확인: ATNr 공개 문서/생성 코드 · 원문 확인 범위는 docs/literature.md 참고',.8,6.73,11.9,.22,10,MUTED)

    s=new('부록 | 기본 매개변수와 실험 단위', 'APPENDIX A  /  질문 시 사용',
          '질문이 나오면 이 표를 보여줍니다. 모두 모델 단위이며 현장 자료에서 추정한 값이 아닙니다. r, x, q, d에 작은 로그정규 변동을 줬고, 같은 반복에서는 구조 간 생리율을 공유합니다. d는 소비자 밀도 의존 사망 계수입니다.',0,True)
    params=[('생산자 성장 · 수용력','r = 1 T⁻¹, K = 1 U'),('상대 체질량','Mᵢ = 10ⁱ, i = 0…3'),('소비자 대사 · 섭식 상한','xᵢ = 0.12 Mᵢ⁻⁰·²⁵, qᵢ = 0.9 Mᵢ⁻⁰·²⁵ (T⁻¹)'),('동화 효율 · 반포화','e = 0.65, H = 0.15 U'),('소비자 자기제한','d = 1.0 U⁻¹ T⁻¹'),('적분 · 관측','burn-in 2500T, 교란 후 1000T, 관측 간격 2T'),('멸종 판정 · 재현성','10⁻⁷ U에서 흡수 경계, seed = 20261130')]
    for i,(a,b) in enumerate(params):
        y=1.88+i*.61;box(s,.75,y,11.85,.55,fill='FFFFFF');text(s,a,.92,y+.07,4.1,.36,15,GREEN,True);text(s,b,5.03,y+.07,7.3,.37,15)
    text(s,'모든 기본 수치는 교육용 가정 · 소비자율의 체질량 스케일링 개념을 채택',.85,6.4,11.8,.35,15,MUTED)

    s=new('부록 | 구현한 생물량 수지와 먹이그물 생성', 'APPENDIX B  /  질문 시 사용',
          'Q는 소비자 i가 먹이 j에서 제거하는 생물량입니다. 포식자에게는 e배만 전달되고, 소비자는 먹힌 양을 모두 잃습니다. 식단 가중치의 행 합은 1이므로 상한은 q_i B_i입니다. 기본 구조는 사슬에 비순환 링크를 더한 cascade 변형이며, Niche model은 선택 옵션으로 따로 구현했습니다. 기본 결과를 Niche model 결과라고 부르면 안 됩니다.',0,True)
    text(s,'dBᵢ/dt = Pᵢ rᵢ Bᵢ (1 − Bᵢ/Kᵢ) − xᵢBᵢ − dᵢBᵢ²\n                 + eᵢ Σⱼ Qᵢⱼ − Σₖ Qₖᵢ',.9,2.0,11.7,1.4,24,GREEN,True)
    text(s,'Qᵢⱼ = qᵢ Bᵢ wᵢⱼ Bⱼ / (Hᵢ + Σₖ wᵢₖ Bₖ)\nΣⱼ wᵢⱼ = 1（消費者）',.9,3.6,11.7,1.3,24)
    text(s,'기본: 사슬 backbone + 비순환 링크 추가, C = L / S²\n선택: Niche model 변형 · 자가포식 제거 · 실현 C를 별도 계산',.9,5.4,11.7,1.0,21,MUTED)
    # Use Korean instead of CJK shorthand in the final equation caption.
    for shape in s.shapes:
        if shape.has_text_frame and '消費者' in shape.text:
            for p in shape.text_frame.paragraphs:
                for run in p.runs: run.text = run.text.replace('（消費者）', '(소비자)')
    prs.core_properties.title='먹이그물의 복잡성과 생태계 탄력성'
    prs.core_properties.subject='생물학실험 발표 · 합성 모형과 실제 실행 결과'
    prs.save(OUT/'발표자료.pptx')


QA = [
('실제 생물 실험인가요?', '아니요. 가정을 정한 생물량 미분방정식의 계산 실험입니다. 실제 생태계 자료로 보정하거나 독립 검증하지 않았습니다.'),
('왜 4종인가요? 너무 단순하지 않나요?', '발표에서 구조와 지표를 이해하기 쉬운 작은 기준 모형입니다. 처음 6종·약한 자기제한 설정은 교란 전 공존에 실패해 기록을 남겼습니다. 공존하는 4종·강한 자기제한 조건의 결과만으로 더 큰 자연 생태계를 일반화할 수 없습니다.'),
('결과가 잘 나오도록 매개변수를 바꾼 것 아닌가요?', '교란 전 공존 가능한 기준 상태를 만들기 위해 종 수와 자기제한을 바꿨고 그 예비 실패와 설정을 보존했습니다. 이는 공존 조건에 대한 선택이므로 결과 범위를 제한합니다. 교란 후 원하는 순서를 만들기 위한 결과 선택과는 구분하지만, 매개변수 민감도 분석은 아직 필요합니다.'),
('연결이 많아지면 그냥 더 많이 먹는 것 아닌가요?', '먹이 선택 가중치의 합을 소비자별로 1로 맞추고, 같은 반복에서는 종별 최대 섭식률을 고정했습니다. 따라서 단위 소비자당 총 섭식 상한은 링크 수에 따라 자동 증가하지 않습니다. 대신 기존 먹이에 대한 가중치는 바뀝니다.'),
('복잡하면 안정하다는 가설을 증명했나요?', '증명하지 않았습니다. 특정한 4종 모형에서 연결 수 증가와 회복 시간 감소가 함께 관찰됐습니다. 자기제한, 구조, 영양단계, 교란 대상이 다른 설정에도 성립하는지 추가 분석이 필요합니다.'),
('먹이 특화는 영향이 없나요?', '영향이 없다고 증명한 것은 아닙니다. n=8의 짝지은 차이 신뢰구간이 세 강도 모두 0을 포함해, 이번 표본에서는 일관된 방향을 확인하지 못했습니다.'),
('생산자를 줄였는데 왜 더 빨리 회복하나요?', '이 모형은 생산자의 성장률을 높게 두고 큰 소비자의 생리율은 체질량에 따라 작게 설정했습니다. 생산자 감소는 총생물량을 크게 줄였지만 회복은 빨랐습니다. 이는 실제 모든 생산자의 일반적 특성이 아니라 설정의 영향을 받는 결과입니다.'),
('그래프의 시간은 며칠인가요?', '일로 환산하지 않은 모델 시간 T입니다. 실제 시간과 연결하려면 현장 성장률과 대사율 자료로 보정해야 합니다.'),
('회복하지 않으면 어떻게 기록하나요?', '회복 시간을 NaN으로 두고 관측 종료 시점을 따로 저장합니다. 회복 표본만의 평균과 회복 비율을 함께 읽어야 하며 관측 종료 시간을 회복 시간으로 넣지 않습니다.'),
('대조군은 왜 필요한가요?', '교란이 없어도 생물량이 진동하거나 변할 수 있기 때문입니다. 같은 초기 상태에서 출발한 무교란 궤도와 동시점 비교해야 자연 변동을 교란 효과로 잘못 해석할 위험을 줄일 수 있습니다.'),
('왜 완전 제거에서만 연쇄 멸종이 보이나요?', '0이 된 종은 이입 없이 다시 생기지 않도록 했습니다. 기본 그물의 생산자는 하나라 완전히 사라지면 소비자에게 새로 유입되는 생산 에너지가 없습니다. 이 결과를 일부 생물량 감소와 같은 조건으로 합치지 않았습니다.'),
('8회가 모두 서로 다른 먹이그물인가요?', '아닙니다. 종별 생리 매개변수 표본은 다르지만, 사슬형과 가장 조밀한 비순환 구조는 각각 형태가 하나뿐입니다. 희소·중간 구조도 가능한 형태가 적어 구조가 반복될 수 있습니다.'),
('23개 테스트를 통과했으면 생물학적으로 맞나요?', '테스트는 수학적 구현과 프로그램의 일부 성질을 검증합니다. 실제 생태계에 대한 타당성은 별도이며, 관측 자료 대조와 다른 가정에서의 민감도 분석이 필요합니다.'),
('참고 논문을 그대로 재현했나요?', '아닙니다. 문헌의 개념과 공개 보조 구현을 참고한 독립적인 축약 모형입니다. 원문 사이트 접근 제한으로 세부 조건과 매개변수의 직접 대조가 미완료이며, 원논문 수치를 그대로 썼다고 주장하지 않습니다.'),
('Niche model로 얻은 결과인가요?', '기본 발표 결과는 사슬 backbone에 비순환 링크를 추가한 구조에서 얻었습니다. Niche model 변형은 선택 옵션으로 구현했고 별도 실행만 했습니다. 기본 그래프와 혼합하지 않았습니다.'),
('95% 신뢰구간은 무엇을 뜻하나요?', '반복을 표본 단위로 한 평균의 Student-t 구간입니다. 개별 관측값의 95% 범위나, 고정된 모수가 그 구간에 있을 확률이라고 설명하지 않습니다. B에서는 반복별 짝지은 차이에 대해 계산했습니다.'),
('AI를 사용했나요?', 'AI의 도움으로 코드와 발표 자료 초안을 작성하고 실제 계산과 자동 검증을 수행한 프로젝트입니다. 발표자는 모델의 가정, 지표, 결과와 한계를 이해하고 설명해야 하며 수업의 AI 사용 규정을 따릅니다.'),
]


def guide():
    doc = Document()
    normal = doc.styles['Normal']; normal.font.name=FONT; normal.font.size=DocPt(10.5)
    normal._element.rPr.rFonts.set(qn('w:eastAsia'), FONT)
    normal.paragraph_format.space_after=DocPt(7)
    for name in ['Title', 'Heading 1', 'Heading 2', 'Heading 3']:
        style=doc.styles[name]; style.font.name=FONT
        style._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),FONT)
    doc.add_heading('먹이그물 탄력성\n발표 대본과 예상 질문',0)
    doc.add_paragraph('본문 14장 · 약 9분 · 참고문헌/부록 3장\n실제 저장된 CSV로 작성한 발표 자료')
    doc.add_heading('지금 할 일은 두 가지',1)
    doc.add_paragraph('① 발표자료.pptx 또는 발표자료.pdf를 연다.\n② 아래 대본을 보며 한 번 소리 내어 읽는다. 시간이 부족하면 3·4·12번 슬라이드를 짧게 말한다. 과제 형식에 따라 표지에 이름·학번만 추가한다.')
    doc.add_heading('외워 둘 세 문장',1)
    cheat=['이번 4종 모형에서는 연결이 많은 먹이그물의 회복이 더 빨랐습니다.',
           '그러나 먹이 특화의 일관된 효과는 확인되지 않았고, 총생물량 감소와 회복 속도도 다른 지표였습니다.',
           '이 결과는 강한 자기제한을 둔 합성 모형의 결과이며 실제 모든 생태계에 일반화할 수 없습니다.']
    for x in cheat: doc.add_paragraph(x,style='List Bullet')
    doc.add_paragraph('U는 생물량 모델 단위, T는 시간 모델 단위입니다. T를 일(day)로 읽지 않습니다. 기본 20/50/80% 감소와 별도 100% 제거를 구분합니다.')
    doc.add_heading('슬라이드별 읽는 대본',1)
    lines=['# 발표 대본과 예상 질문','', '본문 14장, 약 9분. 참고문헌과 부록은 질문 시 사용한다.', '', '## 먼저 할 일', '',
           '발표자료를 열고 아래 대본을 한 번 소리 내어 읽는다. 필요하면 표지에 이름·학번을 추가한다.', '']
    for slide in SLIDES:
        heading=f"{slide['number']:02d}. {slide['title'].replace(chr(10),' ')}"
        doc.add_heading(heading,2)
        if slide['appendix']: doc.add_paragraph('참고/질문용 · 본문 발표 시간에 포함하지 않음')
        else: doc.add_paragraph(f"권장 {slide['seconds']}초",style='Caption')
        doc.add_paragraph(slide['note'])
        lines.extend(['## '+heading,'',slide['note'],''])
    doc.add_page_break();doc.add_heading('예상 질문과 짧은 답변',1)
    lines.extend(['# 예상 질문과 답변',''])
    for question, answer in QA:
        doc.add_heading(question,2);doc.add_paragraph(answer)
        lines.extend(['## '+question,'',answer,''])
    doc.add_heading('발표에서 피할 표현',1)
    warnings=['“논문 네 편을 그대로 재현했다” → “문헌의 개념을 반영한 축약 모형이다.”',
              '“복잡하면 항상 안정하다” → “이번 설정에서는 회복이 빨랐다.”',
              '“특화는 효과가 없다” → “일관된 효과를 확인하지 못했다.”',
              '“131일 만에 회복했다” → “131 모델 시간 단위 T였다.”',
              '“80% 감소로 연쇄 멸종했다” → “기본 부분 감소에서는 없었고, 별도 완전 제거에서 관찰됐다.”']
    for x in warnings: doc.add_paragraph(x,style='List Bullet')
    doc.save(OUT/'발표대본.docx')
    (OUT/'발표대본.md').write_text('\n'.join(lines)+'\n')
    (OUT/'한장요약.md').write_text('# 발표 직전 한 장 요약\n\n'+'\n\n'.join(cheat)+
        '\n\n- 기본: 4종, 8회 반복, 20/50/80% 감소, 무교란 대조군.\n'
        '- 기본 실행: 40개 기준 조건, 168개 고유 교란 실행, 모두 회복, 추가 멸종 0.\n'
        '- A의 80% 감소: 사슬 평균 131T, 고밀도 그물 19T.\n'
        '- B의 짝지은 회복 시간 차이: 세 강도 모두 95% 구간이 0을 포함.\n'
        '- C의 80% 감소: 생산자 6T, 중간 30.75T, 최상위 84.75T.\n'
        '- 별도 완전 제거: 중간 밀도 그물의 유일 생산자를 없애면 나머지 3종 멸종(n=2).\n'
        '- 검증: 테스트 23개, 대표 수치 민감도 5개 통과.\n'
        '- 한계: 4종·강한 자기제한·교육용 매개변수·모델 시간·원문 세부 대조 미완료.\n'
        '- 모르는 질문: “그 조건은 이번 분석 범위를 넘어가므로 추가 검증이 필요합니다.”\n')


def main():
    OUT.mkdir(exist_ok=True);ASSETS.mkdir(exist_ok=True)
    numbers=charts();build_deck();guide()
    (OUT/'data_manifest.json').write_text(json.dumps({'sources':['examples/default/results.csv','examples/default/summary.csv','examples/default/paired_B.csv','examples/default/biomass_timeseries.csv','examples/removal/results.csv'], 'slides':len(SLIDES), 'main_slides':sum(not s['appendix'] for s in SLIDES), 'recommended_seconds':sum(s['seconds'] for s in SLIDES), 'key_values':numbers},ensure_ascii=False,indent=2))
    print(f'Built {len(SLIDES)} slides and speaker guide in {OUT}')


if __name__=='__main__':main()
