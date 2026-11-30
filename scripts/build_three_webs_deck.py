"""Plain five-slide guide to the three-web comparison; reads archived results."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.oxml.xmlchemy import OxmlElement

ROOT=Path(__file__).resolve().parents[1]


def main() -> None:
    archive=ROOT/'examples/three-webs';out=ROOT/'presentation';out.mkdir(exist_ok=True)
    font=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if font.exists():
        font_manager.fontManager.addfont(str(font));plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
    plt.rcParams.update({'font.size':17,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False})
    r=pd.read_csv(archive/'results.csv');sweep=r[r.phase=='sweep']
    fig,ax=plt.subplots(figsize=(9,4.5))
    for rep,f in sweep.groupby('replicate'):
        f=f.sort_values('concentration');ax.plot(f.concentration,f.recovery_time,color='0.7',lw=.8)
    means=sweep.groupby('concentration').recovery_time.mean();ax.plot(means.index,means.values,'o-',color='#326A9B',lw=2)
    ax.set_xlabel('기존 사슬의 먹이에 집중하는 정도 λ');ax.set_ylabel('회복 시간 (T)')
    fig.tight_layout();sweep_image=out/'three-webs-sweep.png';fig.savefig(sweep_image,dpi=220,bbox_inches='tight');plt.close(fig)
    prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
    def text(slide,value,x,y,w,h,size=26):
        shape=slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h));tf=shape.text_frame;tf.word_wrap=True
        for i,line in enumerate(value.split('\n')):
            p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.name='Noto Sans CJK KR';p.font.size=Pt(size);p.font.color.rgb=RGBColor(0,0,0)
            for run in p.runs:
                ea=OxmlElement('a:ea');ea.set('typeface','Noto Sans CJK KR');run._r.get_or_add_rPr().append(ea)
    def slide(title,path,caption,notes):
        sl=prs.slides.add_slide(prs.slide_layouts[6]);sl.background.fill.solid();sl.background.fill.fore_color.rgb=RGBColor(255,255,255)
        text(sl,title,.6,.3,12.1,.8,27)
        if path:
            with Image.open(path) as im:w,h=im.size
            scale=min(12.0/w,5.3/h);pw,ph=w*scale,h*scale
            sl.shapes.add_picture(str(path),Inches((13.333-pw)/2), Inches(1.25+(5.3-ph)/2),width=Inches(pw),height=Inches(ph))
        text(sl,caption,.7,6.85,12,.42,15)
        sl.notes_slide.notes_text_frame.text=notes
        return sl
    slide('비교할 세 모형',archive/'figures/01_networks.png','R: 생산자 · C1/C2: 소비자 · P: 최상위. 선의 굵기와 숫자는 먹이 선호 비율.',
          '먹이사슬은3개 링크, 그물1과2는 같은6개 링크다. 그물1은 균등, 그물2는 기존 사슬 먹이에 약99~99.25%가 배분된다. 같은 반복 번호에서는 생리율·체질량·섭식 상한이 정확히 같다. 생산자와 종수도 고정한다. 링크를 더하면서 섭식 상한을 키우지 않았다. 가중치는 실제 섭식량이나 Jacobian 강도와 다르며 이들은 별도로 계산했다.')
    slide('같은 종 C1을 80% 줄인 뒤',archive/'figures/03_return.png','대조군과의 차이가 작아질수록 회복. 진한 선: 20회 평균, 연한 선: 각 실행.',
          '모든 종의 상대 차이 중 가장 큰 값을 나타낸다. 0.1 이하가 회복 범위다. 모든 종이 대조군의10% 범위 안에 관측 종료까지 머물고, 최소100T를 유지해야 회복이다. 그래프는 회복이 가장 늦은 표본까지 볼 수 있는 구간을 표시하며 전체 적분은1000T다. 단위T는 일이 아니다. 근사평형으로 공존한 뒤 같은 초깃값에서 대조군과교란군을 비교했다.')
    slide('연결 수가 같아도 회복 시간은 달랐다',archive/'figures/02_recovery.png','80% 감소 · 20회 평균과 95% 구간. 두 먹이그물의 연결은 모두 6개.',
          '사슬155.0T, 그물1 19.7T, 그물2 102.8T다. 모두20회회복했다. 같은표본끼리그물2−그물1의 차이는83.1T,95%구간[70.27,95.93]다. 추가 연결을 거의 쓰지 않으면 충분히 이용하는 경우만큼의 회복 효과가 나타나지 않는 설명용사례다. 그물2가 사슬보다 나쁘다는 결과는 아니며, 실제로는 사슬보다도 빨리 회복했다.')
    slide('먹이 배분을 조금씩 바꿔 봐도',sweep_image,'연결은 계속 6개. λ=0은 균등, λ가 1에 가까우면 기존 먹이에 집중.',
          '0,.25,.5,.75,.9,.95,.98,.985,.99,.995 전체 값을각5회반복했다. 진한선은평균이다. λ=.985를 설명용그물2로 선택했고 예비탐색뒤의선택을문서화했다.원하는결과만보이지않도록 전체범위를공개한다. 같은 최대섭식률에서도 배분이 극단적으로 쏠리면 추가먹이가 존재한다는 사실만으로 회복을 예측하기 어렵다. 4종과강한자기제한조건의결과다.')
    sl=slide('관련 연구',None,'이번 그림은 문헌 아이디어의 설명용 모형. 원논문 사례의 정확한 재현은 미완료.',
             'McCann,Hastings&Huxel(1998),Weak trophic interactions and the balance of nature,DOI10.1038/27427. Neutel,Heesterbeek&de Ruiter(2002),Stability in real food webs:weak links in long loops,DOI10.1126/science.1068326. 전자는 진동·공존,후자는국소안정성과고리구조의문제다. 본실험은 유한교란회복시간이므로동일한측정이아니다. 원문사이트접근이차단돼세부조건을직접대조하지못했으며, 원문논문이 이4종·균등/99%배분실험을했다고주장하지않는다. 별도3종잡식모듈은2차자료숫자를참고해전달수지를수정한축약모형이다. docs/interaction_studies.md에 확인범위와차이를기록했다.')
    text(sl,'McCann · Hastings · Huxel (1998)\nWeak trophic interactions and the balance of nature\n먹이관계의 세기와 진동 · DOI: 10.1038/27427',.8,1.8,11.8,1.65,21)
    text(sl,'Neutel · Heesterbeek · de Ruiter (2002)\nStability in real food webs: weak links in long loops\n약한 연결의 위치와 안정성 · DOI: 10.1126/science.1068326',.8,4.1,11.8,1.65,21)
    prs.core_properties.title='먹이사슬과 두 먹이그물 비교';prs.save(out/'세모형비교.pptx')
    print('Created five plain slides:',out/'세모형비교.pptx')


if __name__=='__main__':main()
