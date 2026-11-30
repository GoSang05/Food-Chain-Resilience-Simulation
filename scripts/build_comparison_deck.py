"""Build a plain Korean study deck, with field data and reproducible model results.

The user supplied a 15-page image PDF as a layout reference. All text, diagrams,
and charts here are newly authored; the reference's wildfire results are not reused.
Run after: python -m foodweb.field_population --output results/ppt-reference-fit
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'presentation/comparison'
ASSETS = OUT / 'assets'
FONT = 'Noto Sans CJK KR'
RED = '#681F1D'
BLUE = '#326A9B'
ORANGE = '#AF6341'
GRAY = '#999999'
MODEL_IDS = ['logistic', 'heatwave', 'heatwave_competition']
MODEL_NAMES = ['자연 증가만', '폭염 추가', '폭염 + 경쟁']
COLORS = [GRAY, ORANGE, BLUE]


def rgb(value):
    return RGBColor.from_string(value.lstrip('#'))


def make_assets(data: Path):
    """Generate presentation charts directly from saved observations/predictions."""
    ASSETS.mkdir(parents=True, exist_ok=True)
    font = Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    font_manager.fontManager.addfont(str(font))
    plt.rcParams.update({'font.family': font_manager.FontProperties(fname=font).get_name(),
                         'font.size': 16, 'axes.spines.top': False,
                         'axes.spines.right': False, 'axes.unicode_minus': False})
    p = pd.read_csv(data / 'observed_vs_simulated.csv')
    curves = pd.read_csv(data / 'continuous_simulations.csv')
    metrics = pd.read_csv(data / 'metrics.csv')
    indices = pd.read_csv(data / 'recovery_indices.csv')
    meta = json.loads((data / 'fit.json').read_text())
    validation = metrics[metrics.phase.eq('validation')].set_index('model')

    def save(fig, name):
        fig.tight_layout(pad=1.0)
        for ext in ['png', 'svg']:
            path = ASSETS / f'{name}.{ext}'
            fig.savefig(path, dpi=220, facecolor='white', bbox_inches='tight')
            if ext == 'svg':
                path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines()) + '\n')
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(11.8, 4.6))
    ax.axvspan(2014, 2017, color='0.93', label='폭염 입력 기간')
    ax.axhline(meta['capacity_from_pre_event_counts'], color='0.55', ls='--', lw=1.4,
               label='2010~2013년 평균')
    ax.plot(p.time, p['count'], 'o-', color='black', ms=6, lw=1.2, label='실제 조사 개체 수')
    for year in [2013, 2015, 2021, 2024]:
        row = p[p.year.eq(year)].iloc[0]
        ax.annotate(f'{int(row["count"]):,}', (row.time, row['count']),
                    xytext=(0, 12), textcoords='offset points', ha='center', fontsize=15)
    ax.set(xlabel='조사 연도', ylabel='38㎡ 조사구 개체 수 (개체)', ylim=(0, 2270),
           xlim=(2010, 2024.9))
    ax.legend(frameon=False, fontsize=13, loc='upper right')
    save(fig, 'observed')

    fig, ax = plt.subplots(figsize=(11.8, 4.7))
    ax.axvspan(2014, 2017, color='0.93')
    ax.axvline(2021, color='0.5', lw=1.2, ls=':')
    for model, label, color in zip(MODEL_IDS, MODEL_NAMES, COLORS):
        f = curves[curves.model.eq(model)]
        ax.plot(f.time.where(f.time < 2021), f.predicted_count, color=color, lw=2, label=label)
        start = max(0, np.flatnonzero(f.time.to_numpy() >= 2021)[0] - 1)
        ax.plot(f.time.iloc[start:], f.predicted_count.iloc[start:], color=color, lw=2, ls='--')
    tr = ~p.split.eq('validation')
    ax.plot(p.loc[tr, 'time'], p.loc[tr, 'count'], 'ko', ms=5, label='실제 관측')
    ax.plot(p.loc[~tr, 'time'], p.loc[~tr, 'count'], 'o', mfc='white', mec='black', ms=7,
            label='추정에 쓰지 않은 관측')
    ax.set(xlabel='조사 연도', ylabel='38㎡ 조사구 개체 수 (개체)', ylim=(0, 2250),
           xlim=(2010, 2024.9))
    ax.legend(frameon=False, fontsize=12, loc='upper right', ncol=2)
    save(fig, 'overlay')

    v = p[p.split.eq('validation')]
    fig, ax = plt.subplots(figsize=(11.6, 4.6))
    ax.plot(v.year, v['count'], 'ko-', lw=1.5, ms=7, label='실제 관측')
    for model, label, color in zip(MODEL_IDS[1:], MODEL_NAMES[1:], COLORS[1:]):
        ax.plot(v.year, v[model], 'o--', color=color, lw=2, label=label)
    ax.plot(v.year, v.last_observation_benchmark, ':', color=GRAY, lw=2, label='2020년 값 유지')
    ax.set(xlabel='추정에 쓰지 않은 연도', ylabel='38㎡ 조사구 개체 수 (개체)',
           xticks=v.year, ylim=(0, 1450))
    ax.legend(frameon=False, fontsize=13, loc='upper left', ncol=2)
    save(fig, 'validation')

    labels = MODEL_NAMES + ['2020년 값 유지']
    ids = MODEL_IDS + ['last_observation_benchmark']
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    values = validation.loc[ids, 'rmse_counts'].to_numpy()
    ax.barh(labels[::-1], values[::-1], color=(COLORS + ['#CCCCCC'])[::-1], height=.57)
    for i, value in enumerate(values[::-1]):
        ax.text(value + 13, i, f'{value:.1f}', va='center')
    ax.set(xlabel='2021~2024년 예측 RMSE (개체) · 작을수록 좋음', xlim=(0, 1100))
    save(fig, 'errors')

    fig, ax = plt.subplots(figsize=(10.5, 4.4))
    order = ['observed', 'heatwave', 'heatwave_competition']
    values = indices.set_index('model').loc[order, 'R_2016_to_2021'].to_numpy()
    ax.bar(['실제 관측', '폭염 추가', '폭염 + 경쟁'], values, color=['#333333', ORANGE, BLUE], width=.5)
    for i, value in enumerate(values):
        ax.text(i, value + .025, f'{value:.3f}', ha='center')
    ax.axhline(0, color='black', lw=.8)
    ax.set(ylabel='2016→2021년 회복 지수 R (무차원)', ylim=(0, .65))
    save(fig, 'indices')

    forcing = pd.read_csv(data / 'mussel_forcing_audit.csv')
    f = forcing[forcing.year.ge(2010)]
    used = f[f.used_in_primary_fit_or_forecast]
    unused = f[~f.used_in_primary_fit_or_forecast]
    fig, ax = plt.subplots(figsize=(11.7, 4.1))
    ax.step(np.r_[used.time, 2024.8], np.r_[used.fraction, used.fraction.iloc[-1]] * 100,
            where='post', color=BLUE, lw=2, label='모델에 넣은 홍합 피복률')
    ax.plot(used.time, used.fraction * 100, 'o', color=BLUE)
    ax.plot(unused.time, unused.fraction * 100, 'x', color='0.5', ms=9, label='입력하지 않은 2023년 관측')
    ax.axhline(meta['reference_mussel_fraction'] * 100, color='0.5', ls='--', label='기준 피복률')
    ax.axvline(2021, color='0.6', ls=':')
    ax.set(xlabel='연도', ylabel='홍합 피복률 (%)', xlim=(2010, 2024.8), ylim=(0, 100))
    ax.legend(frameon=False, fontsize=12, ncol=2, loc='upper left')
    save(fig, 'forcing')

    fig, ax = plt.subplots(figsize=(10, 3.9))
    x = np.linspace(-1, 10, 350)
    y = np.where(x < 0, 100., 100 - 70 * np.exp(-np.maximum(x, 0) / 2))
    ax.axhline(100, color='0.65', ls='--', lw=1)
    ax.plot(x[x < 0], y[x < 0], color='black', lw=2)
    ax.plot(x[x >= 0], y[x >= 0], color=BLUE, lw=2)
    ax.plot([0, 0], [100, 30], color=RED, lw=2)
    ax.annotate('충격 직후 감소', xy=(0, 55), xytext=(1.1, 40),
                arrowprops={'arrowstyle': '->'}, color=RED)
    ax.text(4.6, 78, '시간이 지나며 기준으로 복귀', color=BLUE)
    ax.set(xlabel='교란 이후 시간 (설명용)', ylabel='개체 수 (설명용)', ylim=(0, 120), xticks=[])
    save(fig, 'concept')

    return p, validation, indices, meta


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333333)
        self.prs.slide_height = Inches(7.5)
        self.records = []

    def text(self, slide, value, x, y, w, h, size=23, color='#222222', bold=False):
        shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = shape.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(.015)
        tf.margin_top = tf.margin_bottom = Inches(.015)
        for i, line in enumerate(value.split('\n')):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = line
            p.font.name = FONT
            p.font.size = Pt(size)
            p.font.bold = bold
            p.font.color.rgb = rgb(color)
            p.space_after = Pt(11)
            p.line_spacing = 1.16
            for run in p.runs:
                rpr = run._r.get_or_add_rPr()
                for tag in ['a:ea', 'a:cs']:
                    node = OxmlElement(tag)
                    node.set('typeface', FONT)
                    rpr.append(node)
        return shape

    def base(self, title, note, source=''):
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = rgb('#FFFFFF')
        self.text(slide, title, .6, .35, 12.1, .85, 29, RED, True)
        self.text(slide, source, .65, 7.02, 11.8, .32, 9, '#666666')
        self.text(slide, str(len(self.prs.slides)), 12.48, 7.02, .35, .3, 10, '#777777')
        # A tiny, muted echo of the supplied PDF's triangular footer.
        tri = slide.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, Inches(12.55), Inches(6.65), Inches(.6), Inches(.3))
        tri.fill.solid()
        tri.fill.fore_color.rgb = rgb('#E5D6D3')
        tri.line.fill.background()
        slide.notes_slide.notes_text_frame.text = note + ('\n\n출처: ' + source if source else '')
        self.records.append({'slide': len(self.prs.slides), 'title': title, 'note': note, 'source': source})
        return slide

    def plain(self, title, lines, note, source='', takeaway=None):
        slide = self.base(title, note, source)
        self.text(slide, '\n'.join(lines), .9, 1.65, 11.65, 4.65, 24)
        if takeaway:
            self.text(slide, takeaway, .9, 6.28, 11.6, .55, 20, RED, True)
        return slide

    def picture(self, slide, path, x=.65, y=1.35, w=12.0, h=4.85):
        with Image.open(path) as im:
            iw, ih = im.size
        scale = min(w / iw, h / ih)
        pw, ph = iw * scale, ih * scale
        return slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                                        width=Inches(pw), height=Inches(ph))

    def visual(self, title, path, caption, note, source=''):
        slide = self.base(title, note, source)
        self.picture(slide, path)
        self.text(slide, caption, .85, 6.35, 11.7, .55, 19, RED)
        return slide

    def box(self, slide, label, x, y, w, h=.8, size=22, color='#F6F3F2'):
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(color)
        shape.line.fill.background()
        self.text(slide, label, x + .13, y + .11, w - .26, h - .15, size)

    def arrow(self, slide, x, y, w=.55):
        self.text(slide, '→', x, y, w, .55, 26, RED, True)

    def table(self, slide, rows, widths, x=.85, y=1.65, rowh=.67, size=20):
        table = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y),
                                       Inches(sum(widths)), Inches(rowh * len(rows))).table
        for j, width in enumerate(widths):
            table.columns[j].width = Inches(width)
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                cell = table.cell(i, j)
                cell.fill.solid()
                cell.fill.fore_color.rgb = rgb('#F0E7E5' if i == 0 else '#FFFFFF')
                cell.margin_left = Inches(.12)
                cell.margin_top = Inches(.09)
                cell.text = str(value)
                for para in cell.text_frame.paragraphs:
                    para.font.name = FONT
                    para.font.size = Pt(size)
                    para.font.bold = i == 0
                    para.font.color.rgb = rgb(RED if i == 0 else '#222222')
        return table

    def save(self):
        self.prs.core_properties.title = '먹이관계와 생태계 회복: 이론, 현장 연구, 시뮬레이션 비교'
        self.prs.core_properties.subject = '실제 개체 수 자료와 동역학 모델의 직접 비교'
        self.prs.core_properties.author = 'Foodweb resilience project'
        self.prs.save(OUT / '생태계회복_연구와시뮬레이션.pptx')
        (OUT / 'slides.json').write_text(json.dumps(self.records, ensure_ascii=False, indent=2))
        notes = ['# 슬라이드별 설명', '', 'PPT 본문은 짧게, 계산 근거와 해석은 발표자 노트에 담았다.', '']
        for record in self.records:
            notes += [f'## {record["slide"]}. {record["title"]}', '', record['note'], '',
                      ('출처: ' + record['source']) if record['source'] else '출처: 본 자료의 구성·연구 질문', '']
        (OUT / '슬라이드설명.md').write_text('\n'.join(notes))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT / 'examples/field-population-fit')
    args = parser.parse_args()
    p, validation, indices, meta = make_assets(args.data)
    d = Deck()
    fieldsrc = 'Gerraty et al. (2026) · MARINe 저자 공개 원자료 재분석 · 현장 12, 여름, 총 38㎡'
    fitsrc = '우리 모형의 실행 결과 · observed_vs_simulated.csv / fit.json / metrics.csv'
    owsrc = 'Orwin & Wardle (2004) · DOI: 10.1016/j.soilbio.2004.04.036 · 과거 평균 기준으로 응용'
    websrc = '설명용 4종 모형 · examples/three-webs · 실제 현장 먹이망의 재현과 구분'

    sl = d.base('먹이관계가 다르면 생태계의 회복도 달라질까?',
        '첨부한 생실수정.pdf의 흰 배경, 짧은 제목, 그림과 계산 규칙 중심의 흐름을 참고해 새로 구성했다. '
        '참고 PDF의 산불·격자 시뮬레이션 자료를 실제 관측값으로 재사용하지 않는다. '
        '이번 자료는 가상 먹이그물에서 개념을 이해한 뒤, 실제 해안 해조류 개체 수로 후보 모델을 보정·비교한다. '
        '사용자에게 필요한 것은 이론만 나열한 발표 자료가 아니라 모델이 무엇을 계산하고 어디에서 틀리는지 이해하는 자료다.')
    d.text(sl, '이론과 배경\n실제 생태계 연구\n알고리즘과 관측값 비교', .95, 2.0, 11.4, 2.8, 35, RED, True)
    d.text(sl, '개체 수가 줄어든 뒤, 얼마나 돌아오는지를 계산한다.', 1.0, 5.65, 11.3, .65, 23)

    d.plain('목차', ['1. 먹이관계와 회복성의 기본 개념', '2. 실제 생태계에서는 어떤 일이 있었나?',
        '3. 그것을 어떤 알고리즘으로 계산했나?', '4. 시뮬레이션은 실제 개체 수와 얼마나 비슷한가?'],
        '본문은 기본 개념, 실제 연구, 알고리즘, 실제 비교의 순서다. 공식의 유도와 기존 산불 모형과의 차이는 뒤의 보충 슬라이드에 둔다. '
        '실제 현장 사례와 이론적 모델 연구의 역할을 구분한다.')

    d.plain('연구 질문', ['먹이가 여러 종류라면, 한 먹이가 줄어도 버틸 수 있을까?',
        '연결은 있어도 거의 이용하지 않는 먹이라면?', '포식자가 줄면, 경쟁자를 통해 간접 피해가 생길까?'],
        '대체 먹이는 특정 자원에 대한 의존을 낮출 수 있지만, 연결의 수와 실제 영향은 다르다. '
        '강한 경로에 영향이 집중될 수 있고 포식자가 경쟁자를 억제하는 간접 경로도 존재한다. '
        '이 질문들을 보편적인 정답으로 확정하지 않고 조건별 계산과 실제 관측을 연결한다.',
        takeaway='연결의 수와 함께, 누구와 얼마나 강하게 연결되는지를 본다.')

    d.visual('먹이사슬과 먹이그물', ROOT / 'examples/three-webs/figures/01_networks.png',
        '화살표: 먹이 → 먹는 종. 두 먹이그물은 연결 수가 같고 배분이 다르다.',
        '가상의 네 종 R, C1, C2, P다. 사슬은 세 연결, 두 그물은 여섯 연결이다. '
        '소비자별 선택 가중치 합을 1로 정규화하고 최대 섭식 능력은 유지한다. '
        '그물 1은 균등 배분, 그물 2는 원래 사슬 먹이에 약 99%를 배분한다. '
        '이 극단적 배분은 기전을 보여주려는 설명용 선택이며 실제 식단 측정값이나 원논문 재현 조건이 아니다.', websrc)

    d.visual('저항성과 회복성은 다른 질문이다', ASSETS / 'concept.png',
        '저항성: 충격 때 얼마나 덜 줄었나?   회복성: 이후 기준으로 얼마나 돌아왔나?',
        '이 그림은 개념 설명을 위한 가상 곡선이다. 실제 자료나 분석 결과가 아니다. '
        '회복 시간은 복귀 속도, 일정 시점의 회복 지수는 그때 기준과의 거리다. '
        '국소 안정성은 작은 교란의 선형 근사이며, 종 소실 후의 강건성과도 구별해야 한다. '
        '한 종의 개체 수와 전체 군집 조성의 회복도 서로 다르다.', '개념 설명용 도식 · 실제 관측과 구분')

    sl = d.base('선행연구: 서로 다른 안정성을 측정했다',
        'Dunne et al.(2002)은 경험적 먹이망에서 종을 제거하고 먹이를 모두 잃는 구조적 2차 멸종을 분석했다. '
        'Jacquet et al.(2016)은 경험적 정량 먹이망의 국소 안정성과 복잡성 관계를 분석했다. '
        'Dunne의 연결 밀도와 강건성의 양의 관계는 그 연구의 자료와 제거 실험 범위에서 해석한다. '
        '각 연구의 강건성과 국소 안정성을 실제 큰 교란 뒤 회복 시간으로 바꿔 읽으면 안 된다. '
        '원문 전체와 보충자료의 모든 수치를 검증한 것은 아니므로 구체적인 효과 크기나 미확인 숫자를 넣지 않았다.',
        'Dunne et al. 2002: 10.1046/j.1461-0248.2002.00354.x · Jacquet et al. 2016: 10.1038/ncomms12573')
    d.table(sl, [['연구', '측정한 것', '보고한 관계'],
        ['Dunne 등 (2002)', '종 제거 뒤 2차 멸종', '연결 밀도와 강건성의 양의 관계'],
        ['Jacquet 등 (2016)', '평형 주변 국소 안정성', '복잡성과 안정성의 단순한 관계 없음']], [3.1, 3.5, 5.1], size=21, rowh=.95)
    d.text(sl, '같은 “안정성”이라는 말도, 측정 대상과 방법을 먼저 확인해야 한다.', .9, 5.55, 11.5, .9, 24, RED, True)

    d.plain('선행연구: 연결의 세기와 생물의 특성도 중요하다',
        ['McCann 등 (1998): 상호작용 강도에 따라 먹이그물 동역학이 달라진다.',
         'Brose 등 (2006): 체질량에 따른 생리율을 고려하면 지속성이 달라진다.',
         '공통점: 연결선의 개수만으로 결과를 판단하지 않는다.'],
        'McCann, Hastings & Huxel(1998)의 Weak trophic interactions and the balance of nature는 '
        '먹이망의 강도 배분과 동역학을 연결하는 배경이다. 모든 약한 연결이 안정화한다는 보편 명제는 아니다. '
        'Brose et al.(2006)의 allometric scaling은 체질량과 생리율을 연결한 생물에너지 모델이다. '
        '이 논문들이 이번 실제 해조류의 회복 계수를 제공한 것은 아니며, 우리 4종 모형이나 현장 모델이 원논문의 그림을 재현한 것도 아니다. '
        '문헌 방법론의 확인 범위는 docs/literature.md 및 docs/interaction_studies.md에 공개되어 있다.',
        'McCann et al. 1998: 10.1038/27427 · Brose et al. 2006: 10.1111/j.1461-0248.2006.00978.x')

    d.visual('가상 실험에서는 이런 차이가 나타났다', ROOT / 'examples/three-webs/figures/02_recovery.png',
        '80% 감소 후 평균 회복 시간: 사슬 155.0T / 그물 1 19.7T / 그물 2 102.8T',
        '각 20회 생리율 표본을 세 구조가 짝지어 공유한 설명용 모형의 결과다. '
        '중간 소비자 C1을 20, 50, 80% 줄인 결과를 모두 표시했다. '
        '회복은 모든 종이 동시점 무교란 대조군 대비 5% 이내로 들어와 관측 종료까지 유지되고 최소 유지 시간을 충족할 때다. '
        '시간 T는 실제 연도나 일이 아니다. 두 그물의 연결 수는 같지만 그물 2에서는 대체 먹이를 거의 쓰지 않는다. '
        '80% 교란 조건에서도 모두 생존하므로 이 결과를 연쇄 멸종의 증거로 쓰지 않는다. '
        '가중치의 직접 효과와 서로 달라지는 평형 상태의 효과를 완전히 분리하지 못한다.', websrc)

    d.plain('이 결과를 실제 생태계에도 적용할 수 있을까?',
        ['가상 모형의 155T는 실제 155년이 아니다.', '생물량 변화가 실제 개체 수 변화와 같은 것도 아니다.',
         '따라서 사건과 관측값이 있는 실제 자료에 별도의 모델을 만든다.'],
        '이 전환이 이번 작업의 핵심이다. 앞의 세 먹이망 결과는 기전 설명용이고, 뒤의 현장 분석은 실제 단위로 적합한 새 후보 모델이다. '
        '현장 자료가 앞의 4종 전체 먹이망을 검증했다고 말하지 않는다. '
        '실제 모델의 출력은 동일 면적 조사구의 해조류 기대 개체 수이고 시간은 연도다.',
        takeaway='다음부터는 실제 연도와 실제 조사 개체 수로 비교한다.')

    d.plain('실제 연구 1: 불가사리가 돌아와도 군집은 같지 않았다',
        ['미국 오리건·북부 캘리포니아의 13개 현장, 15년 실험·관측.',
         '2014~2016년 해양 폭염과 불가사리 소모성 질병이 겹쳤다.',
         '두 해안 권역에서 해조류 중심 → 무척추동물 중심의 전환이 나타났다.',
         '불가사리 밀도가 회복된 뒤에도 교란 전 군집과는 달랐다.'],
        'Meunier, Hacker & Menge(2024), Regime shifts in rocky intertidal communities associated with '
        'a marine heatwave and disease outbreak, Nature Ecology & Evolution. '
        '저자 공개 연구 요약과 R 분석 코드를 확인했다. 네 해안 권역 모두가 같은 방향으로 변했다고 하지 않는다. '
        '저자 코드는 before-to-after의 1−Bray–Curtis dissimilarity를 Resilience로 표시한다. '
        '전체 본문 수치표와 그래프를 그대로 재현하지 않았으며 다음 해조류 개체 수 자료와도 별개의 연구다.',
        'Meunier et al. (2024) · DOI: 10.1038/s41559-024-02425-5',
        takeaway='한 종의 복귀와 전체 생태계의 복귀는 다를 수 있다.')

    d.plain('실제 연구 2: 해조류의 회복을 방해한 것은 무엇일까?',
        ['Gerraty 등 (2026): 해조류 Postelsia의 17개 현장 장기 자료.',
         '폭염으로 해조류가 줄고, 핵심 포식자의 기능도 약해졌다.',
         '홍합의 확장이 해조류의 회복을 방해하는 경로가 보고됐다.',
         '저자가 공개한 개체 수와 홍합 피복률 자료를 사용했다.'],
        'Gerraty et al.(2026), Marine heatwave and keystone predator loss drive broad-scale decline '
        'and hinder recovery of a rocky intertidal kelp, Ecological Applications. '
        '20년 이상, 17개 현장의 MARINe 관측을 다루는 저자 공개 자료를 확인했다. '
        '우리 모델이 논문의 GAM 분석이나 인과 효과 전체를 재현하는 것은 아니다. '
        'DOI 10.5281/zenodo.18274746은 공개 데이터·코드의 DOI이고 저널 논문 DOI로 표시하지 않는다.',
        'Gerraty et al. (2026) · 자료·코드 DOI: 10.5281/zenodo.18274746')

    sl = d.base('실제 사례의 관계를 간단히 그리면',
        '불가사리는 홍합을 먹고, 홍합과 해조류는 암반 공간을 두고 경쟁한다. '
        '질병으로 불가사리가 감소하면 홍합에 대한 포식 압력이 약해질 수 있고 해조류의 공간 경쟁 압력이 커질 수 있다. '
        '이것은 현장 연구에서 제안된 기전의 도식이다. 이번 ODE에서 불가사리 개체 수와 홍합 자체의 동역학을 동시에 풀지는 않는다. '
        '실제로 계산하는 상태 변수는 해조류 N 하나이며, 홍합 피복률은 외생 입력이다.',
        '현장 연구의 기전 도식 · 아래 경로 전체를 동역학으로 재현한 것은 아님')
    d.box(sl, '질병', .9, 1.6, 2.2)
    d.arrow(sl, 3.25, 1.72)
    d.box(sl, '불가사리 감소', 4.0, 1.6, 3.1)
    d.arrow(sl, 7.35, 1.72)
    d.box(sl, '홍합 포식 압력 감소', 8.1, 1.6, 4.1)
    d.box(sl, '홍합이 차지한 공간 증가', .9, 3.5, 4.7)
    d.arrow(sl, 5.85, 3.65)
    d.box(sl, '해조류 회복 제한', 6.6, 3.5, 4.7)
    d.text(sl, '폭염은 해조류에 직접 피해도 준다.', 1.05, 5.38, 11.2, .7, 26, RED, True)
    d.text(sl, '이번 계산: 해조류 개체 수 + 관측 홍합 피복률 + 폭염 기간', 1.05, 6.2, 11.2, .5, 20)

    d.visual('실제 개체 수는 이렇게 변했다', ASSETS / 'observed.png',
        '2013년 2,008개체 → 2015년 52개체. 이후에도 이전 수준으로 일정하게 돌아오지 않았다.',
        '저자 원자료를 현장 12의 여름 관측으로 제한해 두 고정 조사구의 개체 수를 더했다. '
        '모든 표시 연도에 면적 합은 38㎡로 같다. 지역 전체 개체 수로 확대 추정하지 않는다. '
        '2013년 하나만 기준으로 삼지 않고 2010~2013년 평균 1330.25개체를 기준으로 사용한다. '
        '선은 관측 순서를 보여주는 연결선이며 이 슬라이드에는 시뮬레이션이 없다. '
        '질병·폭염 등 복합 교란이 존재하므로 이 곡선만으로 원인별 효과를 분리할 수 없다.', fieldsrc)

    d.plain('비교할 자료와 단위를 고정했다',
        ['대상: 익명 현장 12, 여름, 고정된 총 38㎡ 조사구.',
         '기간: 2010~2024년. 매년 실제 조사 날짜를 사용했다.',
         '출력: 조사구의 기대 개체 수 N. 시간 단위는 년.',
         '기준 K₀ = 2010~2013년 평균 = 1,330.25개체.'],
        'Postelsia palmaeformis가 모델의 대상이다. 연속 미분방정식은 정수 개체의 탄생·사망을 하나씩 추적하지 않고 평균적인 기대 개체 수를 출력한다. '
        '소수 개체 예측은 이를 뜻하며 실제 관측값을 소수로 바꾸어 만든 자료가 아니다. '
        'K₀를 과거 평균으로 둔 것은 우리의 단순화이며 현장에서 독립 측정한 일정한 수용력이라고 확정하지 않는다. '
        '현장 선택과 시간분할은 이미 살펴본 자료에 대한 사후 설계이며 사전등록이 아니다.', fieldsrc)

    sl = d.base('세 후보 모델을 같은 자료에 적용했다',
        '여기서 세 모델은 앞의 사슬·그물1·그물2가 아니라 실제 개체 수를 예측하는 세 과정 가설이다. '
        'r, μ, c는 각 후보별로 같은 훈련 자료에서 별도로 추정한다. '
        '따라서 파란 곡선과 주황 곡선의 차이가 경쟁항 한 개를 더한 직접 효과만은 아니다. '
        '각 후보의 나머지 계수도 다시 추정된 결과다. 논문의 계수를 가져왔다고 주장하지 않는다.', fitsrc)
    d.table(sl, [['후보', '포함하는 과정', '추정하는 계수'],
        ['모델 1', '자연 증가', 'r'], ['모델 2', '자연 증가 + 폭염 피해', 'r, μ'],
        ['모델 3', '자연 증가 + 폭염 피해 + 홍합 경쟁', 'r, μ, c']], [2.0, 6.5, 3.0], rowh=.9, size=21)
    d.text(sl, '각 모델은 같은 초기값에서 시작하고, 후보별 계수는 따로 추정한다.', .9, 5.9, 11.6, .8, 22, RED)

    sl = d.base('모델 1: 자연 증가만 계산하면',
        '로지스틱 증가는 단순 개체군 모델이다. N이 K₀보다 작으면 증가하고 크면 감소한다. '
        '아주 낮은 밀도에서 성장률이 달라지는 Allee 효과, 유생 유입, 자원 변동 등은 포함하지 않는다. '
        '폭염이나 경쟁이 없는 경우의 기준 후보지만 실제 무교란 대조 현장을 관측한 것은 아니다.', '우리의 로지스틱 기준 후보')
    d.text(sl, 'dN/dt = rN(1 − N/K₀)', 1.1, 1.85, 11.0, 1.0, 34, RED, True)
    d.text(sl, 'N이 적을 때: 늘어날 공간이 많아 증가한다.\nN이 K₀에 가까울 때: 증가가 느려진다.\n이 모델에는 폭염으로 갑자기 감소하는 규칙이 없다.', 1.1, 3.4, 11.1, 2.6, 25)

    sl = d.base('모델 2: 폭염에 의한 추가 사망을 넣으면',
        '폭염 기간을 2014년 시작부터 2017년 시작 전까지의 이진 함수로 근사했다. '
        '관측된 매일의 수온이나 폭염 세기를 쓰지 않는다. μ는 이 기간에만 작용하는 연간 추가 손실률이다. '
        '시간 단위가 년이므로 임의의 프레임당 사망 확률과 직접 비교하면 안 된다. '
        '폭염이 끝나면 이 항은 0이 되므로 모델 2는 장기적으로 K₀로 복귀하려는 성질이 있다.', '폭염 입력은 실제 기간을 단순화한 가정')
    d.text(sl, 'dN/dt = rN(1 − N/K₀) − μH(t)N', 1.0, 1.8, 11.4, 1.0, 31, RED, True)
    d.text(sl, 'H(t) = 1 : 2014~2016년\nH(t) = 0 : 그 밖의 기간\nμ가 클수록 폭염 기간의 감소 압력이 커진다.', 1.1, 3.3, 11.0, 2.5, 25)

    sl = d.base('모델 3: 폭염이 끝나도 경쟁이 남아 있다면',
        'M은 0~1의 홍합 피복률이다. Mref=0.431954는 기준 연도의 관측 평균이다. '
        '기준보다 높아진 피복률만 추가 경쟁으로 취급한다. c는 그 추가 피복률이 개체군 감소 압력으로 연결되는 대용 계수다. '
        '홍합의 포식자가 줄어드는 과정을 직접 계산하지 않고 관측된 홍합 상태를 입력으로 사용한다. '
        '이 항은 공간 경쟁, 유생 정착 제한 등을 매우 단순하게 집약한 가정이다.', '경쟁항은 이번 프로젝트의 축약 가정 · 원논문의 식을 그대로 재현하지 않음')
    d.text(sl, 'dN/dt = rN(1 − N/K₀) − μH(t)N\n               − c · max(M(t) − Mref, 0) · N', 1.0, 1.75, 11.4, 1.65, 29, RED, True)
    d.text(sl, '홍합이 기준보다 늘어난 만큼 추가 압력이 생긴다.\n폭염이 끝나도 홍합 피복률이 높으면 이 압력은 남는다.\n따라서 예전 개체 수까지 돌아오지 않을 수 있다.', 1.1, 4.0, 11.1, 2.1, 24)

    d.visual('홍합 피복률은 이렇게 입력했다', ASSETS / 'forcing.png',
        '2020년까지만 입력. 이후는 마지막 값을 유지하며 2023년 관측은 넣지 않았다.',
        '홍합 피복률은 해조류를 센 38㎡와 동일한 조사구에서 측정한 직접 경쟁량이 아니다. '
        '같은 현장의 별도 MARINe CBS 격자 조사 자료이며 장소 수준의 외생 대용 입력이다. '
        '연도만 있는 자료는 연도+0.5로 놓고 다음 관측까지 유지한다. '
        '2020년 이후의 실제 피복률을 입력하면 미래 정보를 쓰는 문제가 있으므로 제외했다. '
        '계수 추정에 넣지 않은 2023년 피복률도 회색 x로 공개한다.',
        '원자료: mussel_percent_cover.csv · 같은 현장의 별도 격자 조사')

    sl = d.base('무엇을 자료에서 얻고, 무엇을 추정했나?',
        'N0와 K₀, Mref는 관측으로 계산하고 r, μ, c는 훈련 자료에 맞춰 추정했다. '
        '모델 3의 r≈2.636/년, μ≈3.089/년, c=20이다. '
        'c의 단위는 피복률 1 단위당 1/년이다. 피복률을 0~1 대신 %로 쓰면 숫자가 달라진다. '
        'c는 계산 범위의 상한에 도달했다. 따라서 이를 신뢰구간이 좁은 정확한 생물학적 상수라고 해석하면 안 된다. '
        'r 범위 .001~3, μ 범위 0~10, c 범위 0~20은 계산 설정이며 논문에서 측정된 값이 아니다.', fitsrc)
    d.table(sl, [['변수', '값 또는 의미', '어떻게 정했나'],
        ['N₀', '2010년 1,531개체', '실제 첫 관측'],
        ['K₀ / Mref', '1,330.25개체 / 0.431954', '교란 전 자료 평균'],
        ['r / μ / c', '성장 / 폭염 손실 / 경쟁 압력', '2011~2020년 자료로 추정']], [2.1, 5.1, 4.3], rowh=.83, size=20)
    d.text(sl, '모델 3 추정값: r=2.636/년, μ=3.089/년, c=20.  c는 설정 상한에 도달.', .9, 5.7, 11.6, .85, 21, RED)

    d.plain('계산 알고리즘',
        ['① 실제 2010년 개체 수에서 시작한다.',
         '② 현재 폭염 여부와 홍합 피복률로 증가·감소율을 정한다.',
         '③ 다음 입력 변경일 또는 조사일까지 방정식을 계산한다.',
         '④ 끝까지 반복한다. 중간에 실제 개체 수로 덮어쓰지 않는다.'],
        '실제 조사일을 소수 연도로 바꾼다. 입력이 바뀌는 모든 날짜에서 구간을 나누어 방정식을 계산한다. '
        '각 구간의 방정식은 dN/dt=aN−bN²이며 해석해를 사용하므로 관측점을 보간해 곡선을 만든 것이 아니다. '
        'N은 항상 비음수로 유지되며 0에서 임의로 다시 생겨나지 않는다. '
        '각 후보는 같은 초기값을 쓰지만 별도로 추정한 계수를 사용한다. 구간별 정확한 식은 보충 슬라이드에 있다.',
        'foodweb/field_population.py · simulate() / exact_step()')

    sl = d.base('모르는 계수는 어떻게 찾았나?',
        'SciPy least_squares로 로그1p 잔차 제곱합을 최소화했다. '
        'log1p는 개체 수가 0이어도 정의되며 큰 개체 수 한두 점만 손실을 지배하는 현상을 줄인다. '
        '각 모델은 20개 시작점에서 최적화하고 훈련 손실이 가장 작은 결과를 선택한다. '
        '시드는 20261130이며 같은 공통 시작점 배열에서 후보별 필요한 차원을 사용한다. '
        '이는 20개의 독립 현장이나 20회 생태학적 반복이 아니다. 결정론적 후보 하나의 수치 최적화 시작점을 바꾸는 것이다. '
        '추정 목적함수와 나중에 보고하는 개체 수 RMSE는 서로 다른 오차 척도다.', fitsrc)
    d.text(sl, '오차 = Σ [log(1 + 예측값) − log(1 + 관측값)]²', 1.0, 1.8, 11.4, .95, 28, RED, True)
    d.text(sl, 'r, μ, c를 바꾸며 훈련 오차를 줄인다.\n시작점을 20개로 바꾸어 한 출발점에만 의존하지 않게 했다.\n첫 관측은 초기조건이므로 맞춘 실적으로 세지 않는다.', 1.1, 3.5, 11.1, 2.7, 24)

    sl = d.base('자료를 맞추는 구간과 비교하는 구간을 나눴다',
        '초기값은 2010년 관측이다. 2011~2020년 10개 관측을 추정에 사용하고 2021~2024년 4개 개체 수는 추정에서 제외했다. '
        '시계열을 이미 살펴본 뒤 정한 시간분할이므로 사전등록 예측이나 새로 수집한 독립 자료의 전향적 검증은 아니다. '
        '미래 관측을 바꾸어도 계수와 예측이 변하지 않는 코드 테스트로 계산상 누출은 점검했다. '
        '단순 기준은 2020년 349개체가 그대로 유지된다는 예측이다.', '시간분할 점검 · 검증 개체 수와 2020년 이후 홍합 피복률은 계수 추정에서 제외')
    d.box(sl, '2010년\n초기값 고정', .9, 2.1, 2.35, 1.5, 23)
    d.arrow(sl, 3.4, 2.65)
    d.box(sl, '2011~2020년\n10개 관측으로 계수 추정', 4.1, 2.1, 4.3, 1.5, 23)
    d.arrow(sl, 8.6, 2.65)
    d.box(sl, '2021~2024년\n4개 관측과 비교', 9.3, 2.1, 3.2, 1.5, 23)
    d.text(sl, '미래의 홍합 관측도 입력하지 않았다.\n이미 본 과거 자료를 나눈 점검이므로, 외부 독립 검증과는 구분한다.', .95, 4.8, 11.5, 1.4, 24, RED)

    d.plain('코드는 이렇게 나누었다',
        ['data/field_postelsia/ : 저자 원자료와 출처',
         'configs/field_population_fit.json : 기간·시드·계수 범위',
         'foodweb/field_population.py : 집계·방정식·계수 추정',
         'foodweb/field_population_plots.py : 그래프와 결과표',
         'tests/test_field_population.py : 해석해·경계조건·미래 정보 차단 검사'],
        'observations()가 같은 면적의 개체 수를 집계하고, simulate()가 상태를 시간에 따라 계산한다. '
        'run()이 공통 시작점과 후보별 최적화를 관리하고 결과 CSV와 메타데이터를 저장한다. '
        '그림은 저장된 관측·예측값을 읽어 그린다. 테스트는 해석해를 독립 solve_ivp 계산과 비교하고, '
        '음수 입력·0 상태·경계 변경일과 미래 자료 변경에 대한 불변성을 확인한다. '
        '전체 테스트 41개 통과 기록과 재현 실행 수치는 저장소에 있다.', '실행: python -m foodweb.field_population --output results/new-fit')

    d.visual('시뮬레이션과 실제 개체 수를 겹치면', ASSETS / 'overlay.png',
        '검은 점: 실제 관측. 실선: 보정 구간. 점선: 추정에 쓰지 않은 연도의 예측.',
        '회색 자연 증가 모델은 사건 뒤의 붕괴를 설명하지 못한다. '
        '주황색 폭염 모델은 큰 감소 뒤 K₀로 복귀하려 하므로 후반 개체 수를 과대예측한다. '
        '파란색은 높은 홍합 피복률의 압력이 남아 낮은 개체 수를 유지한다. '
        '다만 2013년 급증, 2015년 극저점, 후반 연도별 변화는 정확히 맞추지 못한다. '
        '서로 다른 후보의 r과 μ도 각각 추정됐으므로 곡선 차이를 경쟁항 하나의 순수 인과 효과라고 보지 않는다.', fitsrc)

    d.visual('추정에 쓰지 않은 4년만 따로 보면', ASSETS / 'validation.png',
        '경쟁을 넣어 과도한 회복 예측은 줄였지만, 실제의 연간 오르내림은 놓쳤다.',
        '실제 2021~2024년 개체 수는 669, 241, 538, 163이다. '
        '모델 3은 약 396.3, 387.5, 384.0, 382.3개체다. '
        '모델 2는 약 819.6, 1038.8, 1173.4, 1250.7개체를 예측했다. '
        '2020년 값 유지라는 단순한 기준도 함께 그렸다. '
        '연결선은 연간 관측과 예측을 읽기 쉽게 이은 것으로, 실제 조사 사이의 매일 개체 수를 관측한 것은 아니다.', fitsrc)

    d.visual('어느 정도 비슷했는지 오차로 확인했다', ASSETS / 'errors.png',
        '경쟁 모델의 RMSE는 204.7개체. 단순 기준 214.7개체보다 약 4.6% 작았다.',
        'RMSE는 sqrt(mean((예측−관측)^2))이며 개체 단위다. 큰 오차를 강하게 벌점화한다. '
        '폭염만 모델 749.3개체보다 경쟁 모델 204.7개체가 훨씬 작다. '
        '하지만 단순 기준 대비 개선은 4.6%에 그친다. 로그 RMSLE는 경쟁 .5769, 단순 기준 .5742로 오히려 조금 나쁘다. '
        '검증점이 4개이고 계수의 경계 의존성도 있어 확실한 예측 우월성을 입증했다고 하지 않는다.', fitsrc)

    sl = d.base('회복성을 하나의 수치로 나타내면',
        'Orwin & Wardle(2004)의 endpoint 공식을 과거 평균 기준으로 응용했다. '
        'D0=|N2016−K₀|, DH=|N2021−K₀|다. 이 숫자는 2016년에서 2021년까지 기준과의 거리가 얼마나 줄었는지를 뜻한다. '
        '실제 무교란 대조군 대신 과거 평균을 쓰는 우리의 재분석이며 Gerraty 논문이 보고한 지수는 아니다. '
        '2016년을 순간 교란 직후라고 확정하지 않고 장기 복합 교란 기간 말의 기준점으로 정했다. '
        '정확한 두 조사일 사이가 5.000년인 것은 아니므로 2016→2021년 지수라고 표시한다. '
        'R=0.3은 개체 수 30% 복구와 다르며, 회복 속도 자체도 아니다. D0=0이면 정의하지 않는다.', owsrc)
    d.text(sl, 'R = (D₀ − D_H) / (D₀ + D_H)', 1.1, 1.75, 11.0, 1.0, 34, RED, True)
    d.text(sl, 'D₀ : 2016년 개체 수와 교란 전 기준의 거리\nD_H : 2021년 개체 수와 같은 기준의 거리\nR=1 : 기준 복귀    R=0 : 초기 이탈과 같음\nR<0 : 초기보다 기준에서 더 멀어짐', 1.05, 3.2, 11.3, 2.9, 24)

    d.visual('회복 지수도 관측값과 비교했다', ASSETS / 'indices.png',
        '실제 R=0.302 / 폭염 모델 0.404 / 폭염+경쟁 모델 0.140',
        '기준 K₀=1330.25개체다. 실제 N2016=96, N2021=669이므로 D0=1234.25, DH=661.25, R=.3022949다. '
        '모델 3은 2021년의 회복을 과소예측한다. 모델 2는 이 한 시점의 지수에는 더 가깝지만 2022~2024년 전체 예측 오차는 훨씬 크다. '
        '회복 지수 한 개와 전체 궤도의 적합도는 다른 평가라는 뜻이다. '
        '사건 항이 없는 자연 증가 모델에는 회복 지수를 부여하지 않았다. '
        '각 곡선 자신의 2016·2021년 예측값을 쓰므로 모델의 초기 피해 깊이도 다르다.', owsrc)

    d.plain('실제값과 시뮬레이션이 달라진 이유',
        ['폭염만 모델: 폭염이 끝나면 이전 기준까지 돌아오려 한다.',
         '경쟁 모델: 홍합 피복률이 높으면 회복 뒤의 수준도 낮아진다.',
         '실제 생태계: 유생 유입, 매년의 환경, 추가 교란도 달라질 수 있다.',
         '이번 모델은 이런 연도별 변화까지 계산하지 않았다.'],
        '모델 3에서 폭염이 끝난 뒤 추가 압력 L=c·max(M−Mref,0)이 일정하면 '
        'dN/dt=(r−L)N−(r/K₀)N²다. 양의 평형은 r>L일 때 K₀(1−L/r)이고, '
        'r≤L이면 외부 유입이 없는 이 모델은 0으로 감소한다. '
        '따라서 지속 경쟁이 낮은 회복 수준을 만드는 것은 방정식의 성질이다. '
        '실제의 후반 급락이 반드시 누락한 폭염 때문이라는 뜻은 아니며, 누락 원인은 가능한 가설로만 제시한다.',
        '방정식의 결과와 실제 생태계에 대한 가설을 구분')

    d.plain('이번 비교가 설명하는 범위',
        ['큰 감소와 낮은 회복 수준을 함께 나타내는 후보 모델을 만들었다.',
         '하지만 4개의 검증점만으로 예측력을 확정하기는 어렵다.',
         '경쟁 계수 c가 상한에 걸려 정확한 강도를 확정할 수 없다.',
         '홍합과 불가사리의 개체 수 변화까지 직접 풀지는 않았다.'],
        '경쟁 계수 상한을 20에서 40·100으로 넓힌 훈련 민감도에서 훈련 손실은 작아졌지만 '
        'r이 상한 3에 도달하고 검증 RMSE는 약 226.6개체로 커졌다. '
        '이것은 계수의 식별과 설정 의존성을 드러낸다. 검증 오차를 보고 상한을 골라 주 결과를 바꾸지 않았다. '
        '같은 현장의 별도 홍합 격자를 쓰므로 직접 공간 경쟁과 상관된 스트레스를 분리한 실험도 아니다. '
        '여러 현장, 더 긴 미래 기간, 실제 수온·가입량 및 관측오차 모델로 확대해야 한다.',
        'bound_sensitivity.csv · 사후 시간분할 점검 · 장소 수준의 경쟁 대용 입력')

    d.plain('결론',
        ['가상 실험: 연결 수가 같아도 먹이에 대한 의존도가 다르면 회복이 달랐다.',
         '현장 사례: 폭염 피해와 이후 남은 상호작용을 함께 볼 필요가 있었다.',
         '모델 비교: 경쟁을 넣으면 과도한 회복 예측을 줄일 수 있었다.',
         '남은 문제: 실제의 연간 변동과 재감소는 충분히 재현하지 못했다.'],
        '이론적 설명, 실제 현장 연구의 관찰, 우리의 모델 계산 결과를 각각 정리한다. '
        '실제 사례만으로 연결 수 효과를 직접 검증하거나 보편 법칙을 확인한 것은 아니다. '
        '또한 가상 사슬과 그물의 효과 크기를 실제 해안으로 옮겨 해석할 수 없다. '
        '우리가 할 수 있었던 것은 실제 개체 수를 같은 단위로 예측하고 틀린 지점까지 공개하는 것이다.',
        takeaway='연결 수만 세기보다, 교란 뒤에도 남는 영향이 무엇인지 봐야 한다.')

    d.plain('참고문헌 1 · 이론적 배경',
        ['Dunne et al. (2002), Ecology Letters\n10.1046/j.1461-0248.2002.00354.x',
         'Jacquet et al. (2016), Nature Communications\n10.1038/ncomms12573',
         'McCann et al. (1998), Nature\n10.1038/27427',
         'Brose et al. (2006), Ecology Letters\n10.1111/j.1461-0248.2006.00978.x'],
        'Dunne: Network structure and biodiversity loss in food webs: robustness increases with connectance. '
        'Jacquet: No complexity–stability relationship in empirical ecosystems. '
        'McCann: Weak trophic interactions and the balance of nature. '
        'Brose: Allometric scaling enhances stability in complex food webs. '
        '방법론 배경으로 사용하며 원문 전체의 매개변수·그림을 재현한 것은 아니다.',
        '확인 범위: docs/literature.md / docs/interaction_studies.md')

    d.plain('참고문헌 2 · 실제 사례와 회복 지수',
        ['Meunier et al. (2024), Nature Ecology & Evolution\n10.1038/s41559-024-02425-5',
         'Gerraty et al. (2026), Ecological Applications\n공개 데이터·코드: 10.5281/zenodo.18274746',
         'Orwin & Wardle (2004), Soil Biology and Biochemistry\n10.1016/j.soilbio.2004.04.036'],
        'Meunier 저자 공개 코드: github.com/zechmeunier/intertidal-regime-shifts, '
        '확인 커밋 327b458d5fad1a3641dded188b0268cf62773cc0. '
        'Gerraty 데이터·코드: github.com/fgerraty/Postelsia_Collapse, '
        '확인 커밋 cfada318dc35fb5996a5301265b432d169b50e3b. '
        '원논문 그림을 복사하거나 전체 분석을 재현한 것이 아니라 공개 개체 수 자료를 다시 집계해 후보 모델과 비교했다. '
        '현장 연구 요약과 코드, 원자료는 확인했으며 원문 사이트 제한으로 저널 본문의 모든 세부 수치표를 대조하지는 못했다. '
        'Orwin–Wardle 지수를 과거 평균에 적용한 것은 우리의 확장이다.',
        '원자료·자료 사전·MIT 라이선스: data/field_postelsia/')

    sl = d.base('보충 · 방정식은 실제로 어떻게 계산했나?',
        '구간별 a=r−μH−c·max(M−Mref,0), b=r/K₀다. 입력이 일정한 구간의 로지스틱 해석해를 사용한다. '
        'exprel(z)=(exp(z)−1)/z이며 z=0에서는 극한 1을 사용한다. '
        '따라서 a=0일 때도 N다음=N현재/(1+bN현재Δ)로 유한하다. '
        'Δ=0이면 상태를 유지하고 N=0이면 0을 유지한다. '
        '각 스텝을 SciPy solve_ivp의 독립 고정밀 해와 비교하는 테스트가 있다. '
        '앞의 가상 4종 모델은 solve_ivp를 사용하지만 이번 단일 상태 현장 모델은 구간 해석해를 사용한다.',
        'foodweb/field_population.py · exact_step() · 단위: Δ는 년')
    d.text(sl, '입력이 일정한 구간: dN/dt = aN − bN²', 1.0, 1.65, 11.4, .8, 28, RED, True)
    d.text(sl, 'N다음 = N현재 · exp(aΔ)\n              / [1 + bN현재Δ · exprel(aΔ)]', 1.1, 2.85, 11.1, 1.5, 27)
    d.text(sl, 'a = r − μH − c·max(M − Mref, 0)\nb = r/K₀\n입력이 바뀌는 날마다 구간을 나누어 반복한다.', 1.1, 4.6, 11.1, 1.85, 23)

    sl = d.base('보충 · 첨부한 산불 모형과 이번 모형의 차이',
        '첨부 PDF 생실수정.pdf는 51×51 격자의 이동·섭식·번식·산불 확산을 이용한 개체기반 모형을 설명한다. '
        '그 PDF의 생존 결과를 이번 현장 관측값이나 이번 코드의 결과라고 사용하지 않았다. '
        '이번에는 실제 개체 수 자료와 비교할 수 있도록 다른 생태계와 단순한 연속시간 모델을 선택했다. '
        '따라서 산불 사망 확률, 프레임, 이동 규칙을 그대로 년 단위 계수로 바꾼 것이 아니다. '
        '형식은 참고했지만 모델과 자료의 출처는 명확하게 구분한다.', '첨부 PDF는 구성 참고 · 기존 결과를 실제 자료로 전용하지 않음')
    d.table(sl, [['구분', '첨부 PDF의 모형', '이번 현장 비교'],
        ['대상', '산불과 육상 먹이관계', '폭염과 해안 해조류'],
        ['계산', '격자에서 개체 이동·섭식', '조사구 기대 개체 수의 변화율'],
        ['시간', '시뮬레이션 프레임', '실제 연도·실제 조사 날짜'],
        ['검증', '가상 모형끼리 비교', '관측 개체 수와 예측 직접 비교']], [1.7, 4.9, 4.9], rowh=.8, size=20)

    d.save()
    # Keep a machine-readable record of the actual numbers used in this deck.
    manifest = {'input_directory': str(args.data.relative_to(ROOT)) if args.data.is_relative_to(ROOT) else str(args.data),
                'slide_count': len(d.prs.slides), 'fit_code_sha256': meta['code_sha256'],
                'validation_metrics': validation.reset_index().to_dict('records'),
                'recovery_indices': json.loads(indices.to_json(orient='records')),
                'reference_pdf': 'user-supplied 생실수정.pdf; composition reference only',
                'field_units': 'expected individuals in38m2; years',
                'empirical_counts_unchanged': True}
    (OUT / 'build_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(f'Created {len(d.prs.slides)} slides in {OUT}')


if __name__ == '__main__':
    main()
