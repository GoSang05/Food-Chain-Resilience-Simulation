"""Australian species and exact source-PDF food web versus a nested reduction."""
from pathlib import Path
import sys,json
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import networkx as nx
from scipy.stats import t as student_t
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from fire_abm.australia import NAMES,KOREAN,ANIMALS,FULL,PRIMARY,weights
from scripts.build_comparison_deck import Deck
DATA=ROOT/'examples/australia-foodweb';OUT=ROOT/'presentation/australia-foodweb';AS=OUT/'assets'
COLORS={'reduced':'#777777','original_web':'#326A9B'};LABEL={'reduced':'연결 축소','original_web':'원본 먹이그물'}

def main():
 AS.mkdir(parents=True,exist_ok=True)
 f=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');font_manager.fontManager.addfont(str(f))
 plt.rcParams.update({'font.family':font_manager.FontProperties(fname=f).get_name(),'font.size':14,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False})
 c=json.loads((DATA/'config.json').read_text());m=pd.read_csv(DATA/'metrics.csv');n=c['replicates'];T=np.arange(c['ticks']+1)
 traces={k:{arm:np.stack([np.load(DATA/'traces'/f'{r}-{k}.npz')[arm] for r in range(n)]) for arm in ['control','treated']} for k in LABEL}
 def save(fig,name):
  fig.tight_layout(pad=1.1)
  for ext in ['png','svg']:
   p=AS/f'{name}.{ext}';fig.savefig(p,dpi=220,bbox_inches='tight',facecolor='white')
   if ext=='svg':p.write_text('\n'.join(s.rstrip() for s in p.read_text().splitlines())+'\n')
  plt.close(fig)
 # Exactly the source's three-column trophic layout.
 pos={'eucalyptus':(0,3.5),'understory':(0,2.2),'ground':(0,1),
      'koala':(1,4),'wallaby':(1,3),'possum':(1,2),'insect':(1,1),
      'dingo':(2,3.5),'fox':(2,2),'kookaburra':(2,1)}
 fig,axes=plt.subplots(1,2,figsize=(13,5.7))
 for ax,k,web in zip(axes,LABEL,[False,True]):
  w=weights(web,c['own_prey_preference']);g=nx.DiGraph();g.add_nodes_from(NAMES)
  g.add_edges_from((NAMES[j],NAMES[i]) for i,j in zip(*np.nonzero(w)))
  nx.draw_networkx_nodes(g,pos,ax=ax,node_color='white',edgecolors=COLORS[k],node_size=1900)
  nx.draw_networkx_labels(g,pos,labels=dict(zip(NAMES,KOREAN)),ax=ax,font_family=plt.rcParams['font.family'][0],font_size=11)
  nx.draw_networkx_edges(g,pos,ax=ax,arrowsize=17,node_size=1900,width=1.4,edge_color=COLORS[k])
  ax.set_title(f'{LABEL[k]}: {g.number_of_edges()}개 연결');ax.set_axis_off();ax.set_xlim(-.4,2.4);ax.set_ylim(.5,4.5)
 save(fig,'networks')
 # Audit of every arrow, independent of the population outcome.
 wfull=weights(True,c['own_prey_preference']);wsmall=weights(False,c['own_prey_preference'])
 audit=[]
 for i,j in zip(*np.nonzero(wfull)):
  audit.append({'prey':NAMES[j],'consumer':NAMES[i],'prey_ko':KOREAN[j],'consumer_ko':KOREAN[i],'retained':bool(wsmall[i,j]>0),'full_weight':wfull[i,j],'reduced_weight':wsmall[i,j]})
 pd.DataFrame(audit).to_csv(DATA/'edge_audit.csv',index=False)
 # Species-level mean populations, preserving all20 replicates.
 for arm in ['control','treated']:
  fig,axes=plt.subplots(2,4,figsize=(13.2,6),sharex=True)
  for i,ax in enumerate(axes.ravel()):
   if i==7:ax.axis('off');continue
   for k in LABEL:
    z=traces[k][arm][:,:,i];mu=z.mean(0);half=student_t.ppf(.975,n-1)*z.std(0,ddof=1)/np.sqrt(n)
    ax.plot(T,mu,color=COLORS[k],label=LABEL[k]);ax.fill_between(T,np.maximum(0,mu-half),mu+half,color=COLORS[k],alpha=.13)
   ax.axvline(1500,color='#AF6341',ls=':');ax.set(title=KOREAN[i],xlabel='시간 (프레임)',ylabel='개체 수 (마리)',ylim=(0,None))
  axes[0,0].legend(frameon=False,fontsize=9);save(fig,arm)
 fig,axes=plt.subplots(1,2,figsize=(12,4.5),sharey=True)
 for ax,k in zip(axes,LABEL):
  for arm,ls in [('control','--'),('treated','-')]:
   ax.plot(T,traces[k][arm][:,:,:7].sum(2).mean(0),ls,color='0.6' if arm=='control' else COLORS[k],label='대조군' if arm=='control' else '산불군')
  ax.axvline(1500,color='#AF6341',ls=':');ax.set(title=LABEL[k],xlabel='시간 (프레임)',ylabel='전체 동물 수 (마리)',ylim=(0,None));ax.legend(frameon=False)
 save(fig,'paired_total')
 fig,axes=plt.subplots(1,3,figsize=(12.5,4.2),sharex=True)
 for j,ax in enumerate(axes):
  for k in LABEL:
   for arm,ls in [('control','--'),('treated','-')]:
    ax.plot(T,traces[k][arm][:,:,7+j].mean(0),ls,color=COLORS[k],label=LABEL[k]+(' 대조' if arm=='control' else ' 산불'))
  ax.axvline(1500,color='#AF6341',ls=':');ax.set(title=KOREAN[7+j],xlabel='프레임',ylabel='식물 칸 수',ylim=(0,None))
 axes[0].legend(frameon=False,fontsize=8);save(fig,'plants')
 fig,ax=plt.subplots(figsize=(10.5,4.2))
 for i,k in enumerate(LABEL):
  vals=m[m.network.eq(k)].animal_species_alive.to_numpy()
  ax.scatter(np.full(n,i)+np.linspace(-.13,.13,n),vals,color=COLORS[k],alpha=.6)
  ax.plot([i-.22,i+.22],[vals.mean()]*2,color='black',lw=2)
 ax.set(xticks=[0,1],xticklabels=list(LABEL.values()),ylabel='종료 시 살아 있는 동물 분류군 수',ylim=(0,7.6),yticks=range(8));save(fig,'survival')
 fig,axes=plt.subplots(1,3,figsize=(12.5,4.3),sharey=True)
 preycolors=['#7D9A58','#D6AD60','#8974A8','#699CBB']
 meals={}
 for p,ax in enumerate(axes):
  mat=[]
  for interval in [slice(1300,1500),slice(1500,1800)]:
   z=np.stack([np.load(DATA/'traces'/f'{r}-original_web.npz')['diet'][interval,4+p,:4].sum(0) for r in range(n)]).sum(0)
   mat.append(z/z.sum() if z.sum() else np.full(4,np.nan))
  arr=np.array(mat);bottom=np.zeros(2)
  for j in range(4):ax.bar([0,1],arr[:,j]*100,bottom=bottom,color=preycolors[j],label=KOREAN[j]);bottom+=np.nan_to_num(arr[:,j])*100
  ax.set(title=KOREAN[4+p],xticks=[0,1],xticklabels=['산불 전200프레임','산불 후300프레임'],ylabel='관측 섭식량 구성 (%)',ylim=(0,100));meals[NAMES[4+p]]=arr.tolist()
 axes[0].legend(frameon=False,fontsize=9);save(fig,'realized_diet')
 (DATA/'realized_diet.json').write_text(json.dumps(meals,ensure_ascii=False,indent=2))
 eligible=m.pivot(index='replicate',columns='network',values='control_persistent').all(axis=1)
 eligible_reps=set(eligible[eligible].index)
 rows=[]
 for k in LABEL:
  z=m[m.network.eq(k)];valid=z[z.control_persistent]
  rows.append({'network':k,'trials':len(z),'pre_coexist_n':int(z.pre_coexist.sum()),'valid_controls':len(valid),'recovered_n':int(valid.recovered.sum()),'recovery_rate':valid.recovered.mean() if len(valid) else np.nan,'all7_survived_n':int(z.animal_species_alive.eq(7).sum()),'mean_species_alive':z.animal_species_alive.mean(),'mean_survival_fraction':z.animal_survival.mean(),'burned_percent':z.burned_fraction.mean()*100,'mean_postfire_deviation':z[z.replicate.isin(eligible_reps)].mean_postfire_deviation.mean(),'valid_pair_n':len(eligible_reps),'additional_losses_vs_control':z.additional_losses_vs_control.mean()})
 summary=pd.DataFrame(rows).set_index('network');summary.to_csv(DATA/'summary.csv')
 # Paired bootstrap for an explicitly descriptive all-run contrast.
 pair=m.pivot(index='replicate',columns='network',values='mean_postfire_deviation').loc[sorted(eligible_reps)];delta=(pair.original_web-pair.reduced).to_numpy();rng=np.random.default_rng(20261207)
 boots=rng.choice(delta,(5000,len(delta)),replace=True).mean(1);ci=np.quantile(boots,[.025,.975])
 (DATA/'paired_contrast.json').write_text(json.dumps({'metric':'mean_postfire_max_relative_deviation in pairs with persistent controls on both sides; lower is less deviation','valid_pair_n':len(delta),'excluded_due_to_control_extinction':sorted(set(range(n))-eligible_reps),'contrast':'original_web minus reduced','mean':float(delta.mean()),'bootstrap95percentile_ci':ci.tolist(),'bootstrap_seed':20261207,'interpretation_limit':'different equilibrium states and realized fire area; not isolated feeding-link causality or empirical wildlife inference'},indent=2))
 # Every10frames long-form species means; full resolution remains in NPZ.
 long=[]
 for k in LABEL:
  for arm in ['control','treated']:
   a=traces[k][arm]
   for t in range(0,len(T),10):
    for j,name in enumerate(NAMES):long.append({'network':k,'arm':arm,'tick':t,'species':name,'species_ko':KOREAN[j],'mean':a[:,t,j].mean(),'sd':a[:,t,j].std(ddof=1)})
 pd.DataFrame(long).to_csv(DATA/'ensemble_timeseries.csv',index=False)
 d=Deck();src='사용자 PDF4쪽 먹이망을 전사한 합성 모형 · 각20회 반복 · 실제 야생동물 개체 수 측정값과 구분'
 def plain(t,lines,note=''):return d.plain(t,lines,note or '\n'.join(lines),src)
 def pic(t,name,cap,note=''):return d.visual(t,AS/f'{name}.png',cap,note or cap,src)
 plain('호주 먹이그물과 연결을 줄인 먹이망의 산불 반응',['원본의 식물·초식동물·육식동물을 그대로 사용','같은10종에서 먹이 연결만14개 → 7개로 축소','같은 알고리즘·초기조건·산불 조건으로 비교'], '이번에는이전H1,H2,P1,P2가상4종을사용하지않는다. 사용자PDF4쪽의동물명과화살표14개를확대그림에서전사했다. 물리적먹이관계의현실성이나생리매개변수를현장검증한모형은아니다.')
 plain('이번 비교에서 유지하는 생물',['식물: 유칼립투스·하층식생·지표식생','초식: 코알라·왈라비·주머니쥐·초식성 곤충','포식: 딩고·붉은여우·쿠카부라','두 조건 모두 같은10종을 포함'], '원본의주머니쥐와초식성곤충은종보다넓은분류다. 따라서정확한열종의실제야생개체군이라고하지않고교육용기능분류군으로해석한다. 한국어이름은PDF표기를유지했다.')
 pic('원본14연결과 축소7연결','networks','화살표는 먹이 → 소비자. 원본에 없던 연결은 추가하지 않았다.')
 plain('원본 식물–초식동물 연결',['유칼립투스 → 코알라·주머니쥐','하층식생 → 왈라비·주머니쥐·초식성 곤충','지표식생 → 왈라비·초식성 곤충'], '유칼립투스에서내려오는대각선은곤충이아니라주머니쥐로향함을확대그림에서확인했다. 원본전사오류를피하기위해edge_audit.csv와토폴로지검사를포함했다.')
 plain('원본 초식–포식동물 연결',['코알라·왈라비·주머니쥐 → 딩고','주머니쥐·초식성 곤충 → 붉은여우','주머니쥐·초식성 곤충 → 쿠카부라'], '이먹이그물이실제호주야외조사에서측정된네트워크라는주장은아니다. 사용자그림의관계를가정한모형이다. 간선의존재는원본대로유지했지만체중·섭식성공률·식성의실제측정값은없다.')
 plain('연결을 어떻게 줄였나?',['유칼립투스 → 코알라','지표식생 → 왈라비 → 딩고','하층식생 → 주머니쥐 → 붉은여우','지표식생 → 초식성 곤충 → 쿠카부라'], '축소조건은하나의긴일렬사슬이아니라각소비자에게먹이한종만남긴단순사슬들의묶음이다. 모든소비자가먹이를갖고모든원본분류군이남도록구성했다. 특정한이축소망하나의결과를모든먹이사슬의성질로일반화하지않는다.')
 plain('선행모델과 이번 확장',['Wolf Sheep: 이동·섭식·에너지·번식·사망','원본 PDF: 호주 먹이관계와 산불·재생 규칙','수정본: 국소 산불·먹이 탐색·에너지 조건부 번식','이번 실험: 이를10분류군과 식단 행렬로 확장'], 'WolfSheep공식모델의코드와Info를확인했다. 관련문헌은Wilensky&Reisman2006,CognitionandInstruction24(2),171–209이다. 네트워크만분석한Dunne의알고리즘으로대체하지않는다. NetLogoFire로산불을교체하지않는다.')
 plain('공통 이동·섭식·번식 규칙',['51×51 격자 / 이동 비용−1','반경3칸에서 먹이를 탐색 / 같은 칸에서만 섭식','한 프레임에 최대 한 번 섭식','에너지가 충분해야 번식하며 부모·자손이 절반씩 분배','밀도 의존 번식식을 양쪽에 동일하게 적용'], '식단가중치는소비자별합1로정규화했다. 복잡조건에서는기본먹이가중치4,추가먹이1을정규화하며연결추가로최대섭식량이늘어나지않는다. 실제먹이점유율은먹이양에따라달라진다. 입력행렬은소비자행·먹이열이다.')
 plain('같게 고정한 초기조건',['코알라38 / 왈라비80 / 주머니쥐80 / 곤충100','딩고·붉은여우·쿠카부라 각각20','식물 초기80%, 종류별 자리비율20:30:50','대응 반복은 위치·에너지·식물 배치를 공유'], '식물종류는(x+y)%10에따라유칼립투스20%,하층30%,지표50%를배정한공간가정이다. 이는실제호주식생비율이아니며두종의초식동물이공유하는지표자원공급을명시한값이다. 식물섭취시해당칸은사라지고30프레임후같은종류로재생한다.')
 plain('수치의 출처와 공존 점검',['생물명·14개 먹이 연결: 원본 PDF','초식 섭식 보상12 / 포식 보상30: 합성 모형 설정','포획5%, 기본 번식: 코알라1.5%·기타초식4%·포식0.5%','무산불 점검을 통과한 설정을 고정하고 새 시드로 검증'], '원본의초식보상4를그대로쓰면이다종구성에서자원·에너지제약으로공존이깨졌다. 보상[4,8,12]×포획[5%,10%]를각2시드·2망에서무산불로점검했고첫전조건통과인12·5%를선택했다. 산불결과나먹이그물우월성은선택기준이아니다. 이전소규모N0·포식번식률탐색실패기록도보존한다. 이값들은실측생리율이아니다.')
 plain('산불은 양쪽에 같은 규칙 적용',['1500프레임 중앙 점화 / 주변8칸 확산','반경12칸의 국소 산불, 범위 밖은 비피해 서식지','식물70%·빈칸30% / 화재 사망85%','탄 칸은300프레임 후 재생 / 동물 강제 부활 없음'], '전멸문제수정v2의국소산불설계를유지했다. 실제식물상태에따라연소면적은달라질수있으므로같은알고리즘이완전히같은피해량을보장하지않는다. 최초식물배치와환경난수장은대응반복에서공유한다.')
 plain('대조군과 회복 판정',['각 먹이망에 무산불 대조군 포함','20프레임 평균, 모든10분류군을 비교','대조군±20%에 복귀해 종료까지 유지하고 최소30프레임 지속','미회복의 시간은NA / 대조군 종 소실은 별도 분류'], '이전실험과같은엄격한운영정의다. 작은확률적진동이계속되는모형에서판정이까다로우며이를결과를보고완화하지않았다. 식물은칸수,동물은마리로계산하므로종별대조군에정규화한편차를사용한다. 개체수0인종의자발적부활은없다.')
 plain('실제 실행 규모',['새 시드20개 × 2먹이망 × 산불 유무 = 80개 궤도','한 궤도3000프레임 / 점화1500프레임','점화 전 대응 대조군과 궤도가 같은지 자동 검사','초기 공존 실패·미회복 표본도 버리지 않고 공개'])
 pic('산불 없이도 공존하는지 먼저 확인','control','두 조건의 무산불 개체 수. 선:20회 평균 / 음영:점별95% t구간','모든반복을포함했다. 선행시드에서공존해도독립본실험에서일부소실될수있다. 공존유효성은결과표에서분모와함께보고한다.')
 pic('산불 후 종별 개체 수 비교','treated','원본 호주 생물의 실제 시뮬레이션 결과. 야외 관측값은 아니다.')
 pic('각 먹이망에서 산불과 대조군을 비교','paired_total','전체 개체 수만으로 종별 회복을 판정하지 않는다.')
 pic('세 식물 자원의 변화','plants','실선:산불 / 점선:대조군 · 동물의 먹이 이용과 함께 변화')
 pic('최종적으로 몇 동물 분류군이 남았나?','survival','각 점은 반복 하나. 가로선은 평균. 최대7분류군.')
 s=summary
 sl=d.base('두 조건의 결과 요약','회복시간이정의되지않으면임의의숫자로채우지않는다. 본표의생존은회복속도와다르다.',src)
 d.table(sl,[['지표','축소7연결','원본14연결'],['공존 유효 대조군',f"{int(s.loc['reduced','valid_controls'])}/20",f"{int(s.loc['original_web','valid_controls'])}/20"],['동물7분류군 모두 생존',f"{int(s.loc['reduced','all7_survived_n'])}/20",f"{int(s.loc['original_web','all7_survived_n'])}/20"],['엄격한 회복 판정',f"{int(s.loc['reduced','recovered_n'])}/{int(s.loc['reduced','valid_controls'])}",f"{int(s.loc['original_web','recovered_n'])}/{int(s.loc['original_web','valid_controls'])}"],['평균 연소면적',f"{s.loc['reduced','burned_percent']:.1f}%",f"{s.loc['original_web','burned_percent']:.1f}%"]],[5.3,3.1,3.1],rowh=.8,size=20)
 pic('원본 먹이그물에서 대체 먹이를 실제로 먹었나?','realized_diet','관측된 포식 횟수의 구성. 지정 가중치와 실제 식단은 다르다.','각20회포식사건을합산했다. 산불전200프레임과후300프레임은길이가달라총량이아닌구성을비교한다. 변화가산불의순수한인과효과임을이그림만으로입증하지않는다.')
 plain('편차를 수치로 비교하면',[f"산불 종료 후 평균 최대 상대편차: 축소 {s.loc['reduced','mean_postfire_deviation']:.3f}",f"원본 먹이그물 {s.loc['original_web','mean_postfire_deviation']:.3f}",f"유효 {len(delta)}쌍 대응 차이(원본−축소) {delta.mean():.3f}, 부트스트랩95% 구간 [{ci[0]:.3f}, {ci[1]:.3f}]",'작을수록 대조군과의 편차가 작음. 회복 속도 자체와는 다름.'], '각프레임모든분류군의최대상대편차를산불종료후시간평균한지표다. 양쪽대조군이모두유지된동일반복번호만포함하며대조군소실에따른0분모왜곡을막았다. 산불군에서종이소실된유효표본은포함한다. 평형상태와실제피해량의차이는남는다. paired_contrast.json에부트스트랩시드와정의를저장했다. 구간에0이포함되면방향이명확하다고하지않는다.')
 plain('이번 설정에서 비교한 결론',[f"원본14연결: 동물7분류군 생존 {int(s.loc['original_web','all7_survived_n'])}/20",f"축소7연결: 동물7분류군 생존 {int(s.loc['reduced','all7_survived_n'])}/20",'유효19쌍에서 원본 먹이그물의 평균 상대편차가 더 작았다.','그러나 엄격한 회복 기준은 양쪽 모두 미충족이었다.'], '생존비교의한회차이만으로강한우월성을주장하지않는다. 평균편차의대응부트스트랩95%구간은이모형과표본에서의차이를나타낸다. 다른식단가중치·다른축소망·다른산불범위에서는결과가달라질수있다. 실제호주생태계에대한예측이나모든복잡먹이그물의보편적우월성으로확장하지않는다.')
 plain('소실된 표본도 확인했다',['축소 조건8번: 산불군 주머니쥐 소실, 대조군은 유지','축소 조건17번: 대조군 주머니쥐·여우 소실, 산불군은 유지','17번은 회복 편차의 양쪽 유효 대응 비교에서 제외','산불군의 소실 표본을 지워 유리한 결과만 남기지 않음'], '모든표본은원자료에유지한다. 8번의산불군은7분류군생존실패로계수하고유효대응편차분석에도포함한다. 17번은대조군공존전제만으로편차비교에서제외한다. 자연적확률변동을산불의결정적효과로해석하지않는다.')
 plain('해석할 때 주의할 점',['이번에는 추상H1·H2가 아니라 원본의 생물과 연결을 사용했다.','양쪽 모두 같은 종 수·생리 규칙·산불 알고리즘이다.','생리율·식생비율은 실측값이 아닌 공존 점검용 가정이다.','하나의 축소망과 한 교란 강도의 결과를 일반화하지 않는다.'], '원본의코알라10%·다른종100%포획예외는사용하지않고공통5%성공률을사용했다. 원본의동물명과먹이망을복구한것이지원본발표의숫자실험이나실제호주생태계를정량재현한것은아니다. 확률적자연변동때문에엄격한회복기준의한계도남는다.')
 plain('코드와 결과를 다시 확인하는 방법',['python -m fire_abm.australia --output results/new-australia','food 행렬: 원본14연결 또는 부분집합7연결','edge_audit.csv : 원본 각 화살표와 유지·삭제 여부','traces/ : 모든 프레임의10분류군 개체 수·포식·사망','metrics.csv / summary.csv : 반복별·조건별 결과'])
 plain('출처와 이번 실험의 범위',['먹이그물: 사용자 제공 「생실수정.pdf」4쪽','기본 개체 모델: Wilensky(1997), Wolf Sheep Predation','관련 논문: Wilensky & Reisman(2006), Cognition and Instruction','공간·산불·번식 규칙: 기존 PDF와 수정v2를 공통 적용'], '공식모델링크 https://ccl.northwestern.edu/netlogo/models/WolfSheepPredation . 교육용합성실험이며실제개체수관측곡선과비교한것은아니다. 원래PDF의먹이망그림을실증적현장먹이망으로인용하지않는다.')
 d.prs.save(OUT/'호주먹이그물_연결축소비교.pptx')
 (OUT/'슬라이드설명.md').write_text('\n\n'.join(f"## {r['slide']}. {r['title']}\n\n{r['note']}" for r in d.records))
 print(summary.to_string());print('slides',len(d.prs.slides))
if __name__=='__main__':main()
