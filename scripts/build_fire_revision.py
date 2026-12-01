"""Rebuild the user's PDF as a documented, controlled ABM study presentation."""
from pathlib import Path
import json,sys,shutil
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import networkx as nx
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.build_comparison_deck import Deck
OUT=ROOT/'presentation/fire-revision';AS=OUT/'assets';DATA=ROOT/'examples/fire-abm'
C={'simple':'#777777','web':'#326A9B'};LABEL={'simple':'단순 먹이망','web':'복잡 먹이망'}

def main():
 OUT.mkdir(exist_ok=True,parents=True);AS.mkdir(exist_ok=True)
 font=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');font_manager.fontManager.addfont(str(font))
 plt.rcParams.update({'font.family':font_manager.FontProperties(fname=font).get_name(),'font.size':15,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False})
 cfg=json.loads((DATA/'config.json').read_text());m=pd.read_csv(DATA/'metrics.csv');n=cfg['replicates'];T=np.arange(cfg['ticks']+1)
 traces={k:{arm:np.stack([np.load(DATA/'traces'/f'{r}-{k}.npz')[arm] for r in range(n)]) for arm in ['control','treated']} for k in C}
 def save(fig,name):
  fig.tight_layout(pad=1.1)
  for ext in ['png','svg']:
   p=AS/f'{name}.{ext}';fig.savefig(p,dpi=200,bbox_inches='tight',facecolor='white')
   if ext=='svg':p.write_text('\n'.join(s.rstrip() for s in p.read_text().splitlines())+'\n')
  plt.close(fig)
 fig,axes=plt.subplots(1,2,figsize=(12,4.4))
 pos={'R':(0,0),'H1':(-1,1),'H2':(1,1),'P1':(-1,2),'P2':(1,2)}
 edges=[('R','H1'),('R','H2'),('H1','P1'),('H2','P2')]
 for ax,k in zip(axes,C):
  G=nx.DiGraph();G.add_nodes_from(pos);G.add_edges_from(edges+([('H1','P2'),('H2','P1')] if k=='web' else []))
  nx.draw_networkx(G,pos,ax=ax,node_color='white',edgecolors=C[k],node_size=1700,font_size=16,arrowsize=22,width=2)
  ax.set_title(f'{LABEL[k]}: {G.number_of_edges()}개 연결');ax.set_axis_off();ax.set_ylim(-.4,2.5)
 save(fig,'networks')
 # Export complete ensemble means and pointwise95% t intervals.
 rows=[]
 for k in C:
  for arm in ['control','treated']:
   z=traces[k][arm];mean=z.mean(0);half=2.093*z.std(0,ddof=1)/np.sqrt(n)
   for i,name in enumerate(['H1','H2','P1','P2','grass']):
    rows.extend({'network':k,'arm':arm,'tick':int(t),'species':name,'mean':float(v),'ci_low':float(l),'ci_high':float(h)} for t,v,l,h in zip(T,mean[:,i],mean[:,i]-half[:,i],mean[:,i]+half[:,i]))
 pd.DataFrame(rows).to_csv(DATA/'ensemble_timeseries.csv',index=False)
 def curves(name,arm):
  fig,axes=plt.subplots(2,2,figsize=(12,5.5),sharex=True)
  for i,ax in enumerate(axes.ravel()):
   for k in C:
    z=traces[k][arm][:,:,i];mu=z.mean(0);half=2.093*z.std(0,ddof=1)/np.sqrt(n)
    ax.plot(T,mu,color=C[k],label=LABEL[k]);ax.fill_between(T,np.maximum(0,mu-half),mu+half,color=C[k],alpha=.15)
   ax.axvline(cfg['ignite_tick'],ls=':',color='#AF6341');ax.set(title=['초식 H1','초식 H2','포식 P1','포식 P2'][i],xlabel='시간 (프레임)',ylabel='개체 수 (마리)',ylim=(0,None))
  axes[0,0].legend(frameon=False,fontsize=11);save(fig,name)
 curves('control','control');curves('fire','treated')
 fig,axes=plt.subplots(1,2,figsize=(12,4.3),sharey=True)
 for ax,k in zip(axes,C):
  for arm,ls,label in [('control','--','무산불 대조군'),('treated','-','산불 실험군')]:
   ax.plot(T,traces[k][arm][:,:,:4].sum(2).mean(0),ls,color=('#999999' if arm=='control' else C[k]),label=label)
  ax.axvline(1500,color='#AF6341',ls=':');ax.set(title=LABEL[k],xlabel='시간 (프레임)',ylabel='전체 동물 수 (마리)',ylim=(0,None));ax.legend(frameon=False,fontsize=11)
 save(fig,'paired')
 fig,ax=plt.subplots(figsize=(11.7,4.4))
 for k in C:
  for arm,ls in [('control','--'),('treated','-')]:ax.plot(T,traces[k][arm][:,:,4].mean(0),ls,color=C[k],label=LABEL[k]+(' 대조군' if arm=='control' else ' 산불'))
 ax.axvline(1500,color='#AF6341',ls=':');ax.set(xlabel='시간 (프레임)',ylabel='식물이 있는 격자 수 (칸)',ylim=(0,2601));ax.legend(frameon=False,fontsize=12,ncol=2)
 save(fig,'grass')
 fig,ax=plt.subplots(figsize=(10.5,4.4))
 for i,k in enumerate(C):
  v=m[m.network.eq(k)].burned_fraction.to_numpy()*100
  ax.scatter(np.full(n,i)+np.linspace(-.12,.12,n),v,color=C[k],s=23);ax.plot([i-.25,i+.25],[v.mean()]*2,color='black',lw=2)
 ax.set(xticks=[0,1],xticklabels=list(LABEL.values()),ylabel='한 번 이상 불붙은 격자 (%)',ylim=(0,100))
 save(fig,'exposure')
 summary=[]
 for k in C:
  f=m[m.network.eq(k)];valid=f[f.control_persistent]
  summary.append({'network':k,'trials':len(f),'pre_coexist_n':int(f.pre_coexist.sum()),'valid_controls_n':len(valid),'recovered_n':int(valid.recovered.sum()),'recovery_rate':float(valid.recovered.mean()) if len(valid) else np.nan,'mean_recovery_time':float(valid.recovery_time.mean()) if len(valid) else np.nan,'animal_survival_mean':float(f.animal_survival.mean()),'burned_percent_mean':float(f.burned_fraction.mean()*100),'secondary_extinctions_mean':float(f.secondary_extinctions_vs_control.mean())})
 pd.DataFrame(summary).to_csv(DATA/'summary.csv',index=False)
 d=Deck();source='이번에 구현·실행한 공간 개체 기반 모형 · 각 조건20회 · 실제 야생동물 관측값과 구분'
 def plain(title,lines,note='',src=source,take=None):return d.plain(title,lines,note or '\n'.join(lines),src,takeaway=take)
 def visual(title,name,cap,note=''):return d.visual(title,AS/f'{name}.png',cap,note or cap,source)
 plain('산불 이후, 먹이 연결이 많으면 더 잘 회복할까?', ['기존 PDF의 규칙을 코드로 재구현','같은 생물·같은 산불 알고리즘으로 먹이관계만 비교','무산불 대조군과 회복 측도로 결과를 점검'], '이 자료는 첨부 PDF의 스타일과 계산 규칙을 토대로 새로 실행한 실험이다. 원하는 결론을 만들기 위해 산불 결과를 보고 매개변수를 바꾸지 않았다. 원래 PDF의 생존 결과를 새 모델의 결과로 재사용하지 않았다.')
 plain('연구의 순서',['1. Wolf Sheep 선행모델과 계산 원리','2. 같은 조건에서 단순·복잡 먹이망 구성','3. 산불·에너지·이동·번식 규칙','4. 대조군과 회복성 지표','5. 실제 실행 결과와 해석의 한계'])
 plain('선행모델: Wolf Sheep Predation',['Wilensky(1997)의 풀–양–늑대 개체 기반 모형','개체가 이동하고, 먹고, 에너지를 소비한다.','에너지가 부족하면 죽고, 확률적으로 번식한다.','먹힌 풀은 일정 시간이 지나면 다시 자란다.'], '공식 NetLogo 모델 코드와 Info를 직접 확인했다. Wilensky & Reisman(2006)은 모델 구축을 설명하는 관련 교육 연구다. 이 모델이 산불이나 먹이그물 복잡성 효과를 검증한 논문이라고 설명하지 않는다.', 'Wilensky1997 · 공식 WolfSheepPredation 모델 / Wilensky & Reisman2006, Cognition and Instruction24(2),171–209')
 plain('선행모델에서 가져온 계산 규칙',['이동: 한 프레임마다 에너지 −1','섭식: 초식 +4 / 포식 +20','번식: 부모의 에너지를 절반씩 나눔','사망: 에너지 < 0 / 먹힌 개체 제거','자원: 먹힌 풀은 30프레임 후 재생'], '이 값들은 공식 모델의 배포 설정이며 실제 생리량 측정값이 아니다. 네 PDF에도 비슷한 규칙이 있다. 공식 모델의 번식 확률은 고정이고 이번 구현은 PDF의 밀도 의존 번식식을 두 조건 모두 적용했다.', '공식 배포 모델 코드 대조 · 실측 생리 매개변수로 해석하지 않음')
 plain('이번에 추가한 실험',['선행모델: 자원·포식·번식으로 개체군이 어떻게 변할까?','이번 실험: 같은 산불 아래 먹이 경로가 다르면?','추가 요소: 두 초식종·두 포식종, 산불, 대조군, 회복 판정'], '이번 코드는 독립적으로 작성했다. 선행모델의 결과가 먹이그물의 산불 회복 우월성을 보여줬다는 뜻은 아니다. 대체 먹이가 실제 섭식과 생존에 연결되는지 살펴보는 확장 실험이다.')
 visual('두 먹이망: 종은 같고, 먹이 연결만 다르게','networks','R: 식물 / H1·H2: 초식종 / P1·P2: 포식종', '둘 다 다섯 종류다. 단순 먹이망은 두 짧은 사슬로 구성되며 각 포식자는 한 초식종만 먹는다. 복잡 먹이망은 각 포식자가 두 초식종을 먹는다. 단순 조건을 하나의 긴 순수 먹이사슬이라고 부르지 않는다. 종을 호랑이·코알라 등 실제 동물로 대응시키지 않는다.')
 plain('공정한 비교를 위해 고정한 것',['51×51 격자, 초기 식물 비율80%','H1·H2 각각100마리 / P1·P2 각각25마리','같은 성장·이동·에너지·번식 규칙','포식자는 한 프레임에 최대 한 마리만 먹는다.','같은 반복 번호의 초기 위치·에너지·식물 배치 공유'], '연결이 늘어나도 추가 섭식 턴을 주지 않는다. 복잡 조건에서는 같은 칸에 있는 먹을 수 있는 개체 중 균등하게 한 마리를 선택한다. 단순 조건은 각자의 지정 먹이만 선택한다. 원 PDF의 코알라10% 예외, 먹이종 우선순위, 서로 다른 종 수와 섭식 보상은 제거해 연결 수 효과와 섞이지 않게 했다.')
 plain('이동과 섭식',['방향은 매 프레임 −7.2°~+7.2° 변화','한 칸 이동하고 에너지1 감소','동물은 격자 경계를 넘으면 반대편으로 연결','같은 칸의 식물 또는 허용된 먹이만 섭취'], '좌표는 x=(x+cosθ)mod51, y=(y+sinθ)mod51이다. 위치는 연속값이고 내림한 격자를 만남 판정에 쓴다. 업데이트 순서는 매 프레임 무작위로 섞고 이미 먹힌 개체는 행동하지 못한다. 식물 한 칸은 한 번 먹히면 즉시 비어 중복 섭취가 불가능하다.')
 plain('에너지·번식·사망',['E다음 = E현재 − 1 + 섭식 보상','p = p₀ × exp[−2 × max(0, N/N₀ − 1)]','p₀: 초식4%, 포식5% / N₀: 해당 종 초기 개체 수','번식하면 부모·자손이 에너지를 절반씩 나눔','굶주림·포식·화재 사망을 따로 기록'], 'PDF의 밀도 의존 번식식을 적용한다. p₀는 PDF에서 모든 종 값이 주어지지 않아 NetLogo 설정을 활용한 교육용 기본값이다. 초기 에너지는0~섭식보상 두 배 사이 균등 추출이다. 새끼는 다음 프레임부터 행동한다. 0마리가 된 종은 외부 유입이 없어 다시 나타나지 않는다.')
 plain('산불: 두 조건에 같은 알고리즘 적용',['1500프레임에 중앙 한 칸에서 시작','주변8칸으로 전파 / 격자 경계에서 멈춤','식물 있는 칸70%, 없는 칸30% 확률','각 칸의 불은 한 프레임 / 탄 칸은300프레임 재발화 금지','탄 식물은300프레임 후 재생'], '원 PDF는 두 생태계의 확산 규칙이 달랐다. 이번에는 식물 유무에 따른70/30 규칙을 양쪽에 동일하게 적용한다. 동시에 여러 불이 이웃하면 각 불→목표 칸에 독립 확률을 부여하며 하나라도 성공하면 점화한다. 한 단계의 새 불이 그 단계에서 다시 퍼지는 비동기 오류를 막았다.')
 plain('동물은 불을 어떻게 피하나?',['이동하려는 칸이 불타면 반대 방향 한 칸으로 회피','그래도 불타는 칸에 있으면85% 확률로 사망','불로 식물이 사라지면 이후 굶주림 위험도 증가'], 'PDF의 한 칸 회피와85% 사망 규칙을 실행 가능하게 구체화했다. 전방 목적지가 불타면 방향을 뒤집어 한 칸 이동한다. 반대쪽도 불이면85% 사망 판정을 받는다. 주변 전체를 탐색하는 최적 탈출 알고리즘은 아니다. 이를 원본 코드의 정확한 복제라고 주장하지 않는다.')
 plain('프레임마다 실행하는 순서',['① 점화·산불 확산 후보 계산','② 동물 이동과 에너지 소모','③ 화재 사망 → 섭식 → 굶주림 → 번식','④ 식물·재발화 대기시간 갱신','⑤ 다음 불 상태로 교체하고 개체 수 저장'], '불은 현재 상태로 해당 프레임 피해를 주고 새로 옮겨붙은 불은 다음 프레임에 피해를 준다. 먼저 점화해진 칸의 식물은 먹을 수 없다. 산불 난수와 동물 행동 난수를 프레임별로 분리하여 불의 난수 사용이 그 자체로 동물 난수열을 밀어내는 문제를 줄였다.')
 plain('무산불 대조군이 필요한 이유',['개체 수는 산불이 없어도 변한다.','각 먹이망마다 산불 있음·없음을 한 쌍으로 계산','점화 전까지 두 궤도가 정확히 같은지 검사','산불 전후 차이만으로 회복을 판정하지 않는다.'], '20개 독립 초기 표본×2먹이망×2교란 조건=80개 궤도다. 같은 반복에서 초기 위치·에너지·식물·난수 시드를 공유한다. 두 먹이망은1500프레임 전에 이미 서로 다르게 진화할 수 있다. 이것은 먹이관계의 효과이며 초기조건을 따로 조정하지 않는다.')
 plain('결과를 보기 전에 정한 회복 측도',['20프레임 이동평균을 사용','모든 종의 수가 동시점 대조군의 ±20% 안에 복귀','관측 종료까지 유지하며 최소30프레임 지속','마지막 불이 꺼진 뒤부터 회복 시간을 측정','조건 미충족: 기간 내 미회복 / 시간을 임의로 대입하지 않음'], '식물 포함5개 상태를 확인한다. 종별 상대 차이의 최댓값 D=max_i |산불−대조|/max(대조,1)을 쓴다. 대조군에서 동물 종이 사라지면 정상 공존 상태로의 회복 지표를 유효하게 해석할 수 없어 별도 상태로 분류한다. 처음부터 허용 범위를 벗어나지 않으면 무반응으로 분리한다. 임계값은 교육용 운영 정의이며 문헌 표준값이 아니다.')
 plain('회복과 생존은 따로 평가한다',['회복 성공률: 유효 대조군 중 회복한 비율','회복 시간: 회복한 실험에서만 계산','동물 종 생존율: 종료 시 남은 동물 종 수 / 4','추가 소실: 대조군에는 남았지만 산불군에서 사라진 종'], '대조군 유효 표본 수가0이면 회복 성공률도0%가 아니라 계산 불가(NA)다. 회복 시간 평균에서 미회복을0이나관측종료시간으로 대체하지 않는다. 최종 생존율은 회복이 아니며 포식자 소실 뒤 초식동물만 늘어난 상태를 회복으로 판정하지 않는다.')
 plain('실제 실행 설계',['3000프레임 × 20회 반복','단순·복잡 각각 산불군과 대조군','전체80개 궤도, 시드·설정·사망 원인·섭식 기록 저장','원하는 결론에 맞춰 산불 결과를 고르지 않음'], '난수 기준 시드는20261202다. 원래 규칙으로 공존이 성립하지 않더라도 해당 표본을 빼고 원하는 표본으로 교체하지 않는다. 별도 무산불 초기밀도 점검도 부록 자료에 공개했으며 이 점검으로 주 결과를 교체하지 않았다.')
 visual('먼저 대조군: 산불 전에도 종이 유지됐나?','control','회색·파랑: 각20회 평균 / 음영: 점별95% t구간', '각종의 대조군 궤도다. 초기부터 포식자의 감소와 종 소실이 나타난다. 이는 산불 효과가 아니다. 모든 표본을 평균했으며 살아남은 표본만 골라 그리지 않았다. 밴드는 모형 내 초기표본 평균의 불확실성이고 현실 예측구간은 아니다.')
 s=pd.DataFrame(summary).set_index('network')
 plain('회복 비교의 전제부터 확인했다',[f"산불 직전200프레임 공존: 단순 {int(s.loc['simple','pre_coexist_n'])}/20, 복잡 {int(s.loc['web','pre_coexist_n'])}/20",f"산불 이후에도 전 종 유지한 대조군: 단순 {int(s.loc['simple','valid_controls_n'])}/20, 복잡 {int(s.loc['web','valid_controls_n'])}/20",'대조군부터 공존하지 않으면 전체 생태계의 회복 우열을 판정할 수 없다.'], '주 지표의 유효 분모는 지속 공존 대조군이다. 대조군의 종 소실을 화재 때문에 생긴 결과로 섞지 않는다. 이 실험의 실패한 전제까지 결과로 공개한다.')
 visual('산불을 넣으면 개체 수는 어떻게 변했나?','fire','같은 산불 규칙 아래, 두 조건 모두 동물 개체군이 소실됐다.', '산불군 각20회 평균이다. 그래프가0으로 모이는 것은 안정적인 공존이나 회복이 아니라 멸종이다. 생산자만 재생되어도 동물이 외부에서 들어오지 않으므로 소실된 종은 복귀하지 않는다.')
 visual('각 먹이망의 산불군과 대조군 비교','paired','점선: 무산불 / 실선: 산불 / 세로선: 점화 시점', '전체 동물 합만으로는 종 구성 변화를 알 수 없으므로 앞의 종별 그림과 함께 읽는다. 일부 포식자 소실 뒤 초식동물이 남는 대조군과, 모든 동물이 사라지는 산불군을 구분한다.')
 visual('식물은 돌아와도 동물은 돌아오지 않았다','grass','식물 칸의 재생은 전체 생태계의 회복과 다르다.', '산불 뒤 초식동물이 사라지면 섭식 압력도 사라져 식물이 대조군보다 많이 남을 수 있다. 이 초과 상태를 정상 회복이라고 판정하지 않는다. 처음 빈 땅은 자동으로 나무가 생기는 규칙이 없지만 불탄 칸은300프레임 후 식물이 재생되는 원본식 규칙이다.')
 visual('산불 피해 면적도 함께 확인했다','exposure',f"평균 연소 격자: 단순 {s.loc['simple','burned_percent_mean']:.1f}% / 복잡 {s.loc['web','burned_percent_mean']:.1f}%", '같은 알고리즘과 프레임별 확산 난수를 공유했지만 실제 식물 배치는 섭식에 따라 달라져 불의 최종 지도가 완전히 같지는 않다. 따라서 같은 확산 규칙은 정확히 같은 피해 강도를 뜻하지 않는다. 점은20개 반복, 가로선은평균이다.')
 sl=d.base('최종 비교: 계산할 수 있는 것과 없는 것','회복 성공률의 분모가0인 경우 NA다. 불 때문에 회복에 실패한 유효 공존 표본0/20이라고 표현하지 않는다. 두 모델의 관측 종료 동물 생존이0%라는 사실과 회복력 우열이 식별되지 않았다는 결론은 구분된다.',source)
 d.table(sl,[['지표','단순 먹이망','복잡 먹이망'],['유효한 지속 공존 대조군',f"{int(s.loc['simple','valid_controls_n'])}/20",f"{int(s.loc['web','valid_controls_n'])}/20"],['회복 성공률 / 회복 시간','계산 불가(NA)','계산 불가(NA)'],['종료 시 동물 종 생존율','0%','0%'],['평균 연소 격자 비율',f"{s.loc['simple','burned_percent_mean']:.1f}%",f"{s.loc['web','burned_percent_mean']:.1f}%"]],[5.1,3.2,3.2],rowh=.8,size=20)
 plain('왜 차이가 뚜렷하게 나오지 않았을까?',['① 무산불 상태에서도 포식자 등의 소실이 발생','② 식물 없는 칸에도30% 확산 → 피해가 넓게 연결','③ 300프레임 자원 공백 동안 에너지가 소진','④ 대체 먹이도 함께 사라지면 추가 연결의 이점을 쓰기 어려움'], '이것은 규칙과 관측 궤도에 근거한 설명 가설이다. 각요인의 인과 기여를 완전히 분리한 요인실험을 수행했다는 뜻은 아니다. 사망 원인과 교차 섭식 기록을 CSV·NPZ로 보존했다. 산불이 모든 개체를 직접 죽였다고 단정하지 않는다. 굶주림과 포식도 함께 작용한다.')
 plain('선행모델과 비교해서 알게 된 점',['Wolf Sheep는 에너지·자원 재생으로 공존과 소실을 계산한다.','이번 확장은 같은 원리 위에 종과 산불을 추가했다.','규칙을 추가했다고 공존이 자동으로 유지되지는 않았다.','따라서 연결 수와 회복성의 관계를 검증하려면 공존 조건 확보가 먼저다.'], '공식 모델은 풀의 동역학을 포함하면 일반적으로 더 지속적인 공존을 보인다고 설명하지만 모든 매개변수에서 공존을 보장하지 않는다. 이번 결과가 선행모델의 결과를 반박하거나 확인하는 동일조건 재현이라고 주장하지 않는다. 종 수·공간·번식식·화재 등 여러 부분을 확장했다.')
 plain('원본 PDF와 달라진 부분을 공개한다',['같은 종 수·같은 초기 개체 수·같은 섭식 보상','산불 확산을 양쪽 모두70%/30%로 통일','코알라 예외와 고정 먹이 우선순위는 사용하지 않음','실제 동물 이름 대신 가상 기능종 사용','기존 발표의 생존 수치를 새 실행 결과로 사용하지 않음'], '원본 전체 동물종과 식물종을 정확히 복제하면 종 수·생리율·먹이 수·산불 강도가 모두 달라 연결수효과를 분리할 수 없다. 이번에는 핵심계산규칙을 유지하되 종 구성을 맞춘 통제재구현을 했다. 이는 원본 코드가 제공되지 않은 상태의 독립 구현이며 원본 실험의 정확한 재현이 아니다.')
 plain('결론',['두 조건에 같은 알고리즘을 적용한 실험은 완료했다.','이번 설정에서는 두 조건 모두 산불 뒤 동물이 소실됐다.','대조군 공존도 충족하지 않아 회복성 우열은 결론낼 수 없다.','“먹이그물이 더 잘 회복한다”는 주장은 이번 결과로 지지되지 않았다.'], '회복의 기준을 낮추거나 멸종을0일회복으로 바꾸지 않았다. 이 결과는 모든 먹이그물에 대한 보편 명제가 아니라 현재규칙과매개변수범위의 결과다. 추후에는 산불 결과를 보기 전에 무산불 공존을 확보하고 동일한 영향범위의 교란을 설계한 뒤 독립 시드로 주실험을 진행해야 한다.',take='모형이 비교 가능한 상태인지 확인하는 것도 시뮬레이션 연구의 결과다.')
 plain('코드·데이터·재현 방법',['fire_abm/model.py : 공간·섭식·번식·산불','fire_abm/run.py : 대조군·반복·회복 판정','fire_abm/config.json : 모든 설정값','examples/fire-abm/ : 개체 수 궤도·지표·시드','python -m fire_abm.run --output results/new-fire-run'], '기본 파이썬 의존성 외에 requirements-fire.txt를 설치한다. Numba는 계산속도를 위한 JIT이며 모델의 확률규칙을 바꾸지 않는다. 각 프레임 전체종 개체수와사망원인,식단,화재크기를압축NPZ에저장했다. 집계CSV와 PPT생성코드도포함한다.')
 plain('참고문헌',['Wilensky, U. (1997). NetLogo Wolf Sheep Predation model.','Wilensky & Reisman (2006). Thinking Like a Wolf, a Sheep, or a Firefly.','Cognition and Instruction, 24(2), 171–209.','사용자 제공 「생실수정.pdf」: 산불·이동·에너지·번식 규칙'], '공식모델: https://ccl.northwestern.edu/netlogo/models/WolfSheepPredation ; 공식소스: https://github.com/NetLogo/models/blob/master/Sample%20Models/Biology/Wolf%20Sheep%20Predation.nlogox ; 관련논문링크: https://ccl.northwestern.edu/papers/wolfsheep.pdf . 공식모델소스와설명은확인했으나2006논문전체결과를직접재현한것은아니다. 산불은사용자규칙이고NetLogoFire모델로교체하지않았다.',src='모델 알고리즘의 출처와 이번 확장 부분을 구분')
 d.prs.core_properties.title='산불 이후 먹이구조별 생존과 회복: 원본 규칙의 통제 재구현'
 d.prs.save(OUT/'산불_먹이망비교_수정본.pptx')
 (OUT/'slides.json').write_text(json.dumps(d.records,ensure_ascii=False,indent=2))
 (OUT/'슬라이드설명.md').write_text('\n\n'.join(f"## {r['slide']}. {r['title']}\n\n{r['note']}\n\n출처: {r['source']}" for r in d.records))
 print('Saved',len(d.prs.slides),'slides');print(pd.DataFrame(summary).to_string(index=False))
if __name__=='__main__':main()
