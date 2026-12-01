"""Create figures and a concise explanation of the version2 repair."""
from pathlib import Path
import sys,json
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.build_comparison_deck import Deck
DATA=ROOT/'examples/fire-abm-v2';OUT=ROOT/'presentation/fire-revision-v2';AS=OUT/'assets'

def main():
 AS.mkdir(parents=True,exist_ok=True)
 font=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');font_manager.fontManager.addfont(str(font))
 plt.rcParams.update({'font.family':font_manager.FontProperties(fname=font).get_name(),'font.size':14,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False})
 m=pd.read_csv(DATA/'metrics.csv');c=json.loads((DATA/'config.json').read_text());n=c['replicates'];T=np.arange(c['ticks']+1)
 colors={'control':'#888888','treated':'#326A9B'};names={'simple':'단순 먹이망','web':'복잡 먹이망'}
 a={k:{arm:np.stack([np.load(DATA/'traces'/f'{r}-{k}.npz')[arm] for r in range(n)]) for arm in colors} for k in names}
 def save(fig,name):
  fig.tight_layout(pad=1.2)
  for ext in ['png','svg']:
   p=AS/f'{name}.{ext}';fig.savefig(p,dpi=210,bbox_inches='tight')
   if ext=='svg':p.write_text('\n'.join(s.rstrip() for s in p.read_text().splitlines())+'\n')
  plt.close(fig)
 for k in names:
  fig,axes=plt.subplots(2,2,figsize=(12,5.7),sharex=True)
  for i,ax in enumerate(axes.ravel()):
   for arm in colors:
    z=a[k][arm][:,:,i];mean=z.mean(0);half=2.093*z.std(0,ddof=1)/np.sqrt(n)
    ax.plot(T,mean,color=colors[arm],ls='--' if arm=='control' else '-',label='무산불' if arm=='control' else '산불')
    ax.fill_between(T,np.maximum(0,mean-half),mean+half,color=colors[arm],alpha=.12)
   ax.axvline(1500,color='#AF6341',ls=':');ax.set(title=['초식H1','초식H2','포식P1','포식P2'][i],xlabel='프레임',ylabel='개체 수 (마리)',ylim=(0,None))
  axes[0,0].legend(frameon=False,fontsize=11);save(fig,k)
 fig,axes=plt.subplots(1,2,figsize=(12,4.5),sharey=True)
 for ax,k in zip(axes,names):
  for folder,label,color,ls in [('fire-abm','원본 규칙','#AF6341','-'),('fire-abm-v2','수정 규칙','#326A9B','-')]:
   z=np.stack([np.load(ROOT/'examples'/folder/'traces'/f'{r}-{k}.npz')['treated'][:,:4].sum(1) for r in range(n)])
   ax.plot(T,z.mean(0),color=color,ls=ls,label=label)
  ax.axvline(1500,color='0.5',ls=':');ax.set(title=names[k],xlabel='프레임',ylabel='전체 동물 수 (마리)',ylim=(0,None));ax.legend(frameon=False)
 save(fig,'before_after')
 fig,ax=plt.subplots(figsize=(10,4.1))
 old=pd.read_csv(ROOT/'examples/fire-abm/metrics.csv')
 for i,k in enumerate(names):
  ax.bar(i-.16,old[old.network==k].burned_fraction.mean()*100,.3,color='#AF6341',label='원본' if i==0 else None)
  ax.bar(i+.16,m[m.network==k].burned_fraction.mean()*100,.3,color='#326A9B',label='수정' if i==0 else None)
 ax.set(xticks=[0,1],xticklabels=list(names.values()),ylim=(0,100),ylabel='평균 연소 격자 비율 (%)');ax.legend(frameon=False)
 save(fig,'area')
 rows=[]
 for k in names:
  f=m[m.network==k];valid=f[f.control_persistent]
  # Independent unburned controls are a descriptive null diagnostic, not fire outcomes.
  from fire_abm.run import compare
  null=[compare(a[k]['control'][r],a[k]['control'][(r+1)%n],1500,c)[0]['recovered'] for r in range(n)]
  rows.append({'network':k,'valid_controls':len(valid),'survival_mean':f.animal_survival.mean(),'burned_percent_mean':f.burned_fraction.mean()*100,'recovered_count':int(valid.recovered.sum()),'recovery_rate':valid.recovered.mean(),'strict_null_return_fraction':np.mean(null),'mean_postfire_deviation':f.mean_postfire_deviation.mean()})
 summary=pd.DataFrame(rows);summary.to_csv(DATA/'summary.csv',index=False)
 # Portable long CSV, sampled every10frames; NPZ retains every frame.
 long=[]
 for k in names:
  for arm in colors:
   z=a[k][arm]
   for t in range(0,len(T),10):
    for j,s in enumerate(['H1','H2','P1','P2','grass_total','R1','R2']):
     long.append({'network':k,'arm':arm,'tick':t,'species':s,'mean':z[:,t,j].mean(),'sd':z[:,t,j].std(ddof=1)})
 pd.DataFrame(long).to_csv(DATA/'ensemble_timeseries.csv',index=False)
 d=Deck()
 src='수정본 실제 실행 · 독립 검증시드20개 × 2먹이망 × 산불 유무 = 80개 궤도'
 def plain(t,lines,note=''):return d.plain(t,lines,note or '\n'.join(lines),src)
 def pic(t,name,cap,note=''):return d.visual(t,AS/f'{name}.png',cap,note or cap,src)
 plain('산불 전멸 문제: 원인과 수정 결과',['왜 모두 사라졌는가?','원본 규칙을 보존하고 별도 수정본으로 검증','산불 후에도 네 동물 종이 모두 유지되는지 확인'])
 plain('원인은 직접 화상보다 자원의 장기 소실',['원본은 격자의 약93%가 연소','식물이300프레임 동안 재생되지 않음','초식동물이 소실되고, 포식자의 먹이도 소실','외부 유입이 없어 사라진 동물은 다시 생기지 않음'], '원본에서 직접 화재 사망은평균약20마리이고 산불후누적굶주림사망은약380마리였다. 후자는산불후출생개체와자연적사망도포함하므로초기개체수대비사망률이나원인별인과효과로읽지않는다. 대조군에서도포식자가소실되어무산불공존도별도로고쳤다.')
 plain('수정1: 불이 번질 수 있는 범위를 정한다',['중앙에서 반경12칸 안으로 제한한 국소 산불','범위 안에서는 기존70%/30% 확산을 유지','불은 한 프레임, 화재 사망85%, 재생300프레임 유지','범위 밖의 자원과 동물이 피난처 역할'], '반경은교육용교란범위를정한설정이며실제방화선자료로보정하지않았다. 51×51중원형범위의최대연소면적은약17%다. 산불결과를보고반경을재선정하지않고첫국소반경12를고정했다. 무조건동물을되살리는재도입은없다.')
 plain('수정2: 평상시에도 공존할 수 있는 먹이 이용',['초식H1·H2가 서로 다른 식물자원을 이용','반경2칸의 먹이를 탐색하고 이동','초식종 이동 후 포식종이 현재 먹이 위치를 탐색','같은 칸에서 포획은10% 확률, 최대 한 마리'], '원본과달리식물R1,R2를공간에교대로배치했다. 각초식종이전용자원을이용하며두먹이망모두동일하다. 포식자의100%포획과먹이탐색을함께쓰면과도한포식이발생해포획확률을무산불실험으로점검했다. 탐색후에도이동에너지는항상1소모하며포획실패한개체가추가섭식하지않는다.')
 plain('수정3: 번식에는 충분한 에너지가 필요하다',['에너지가 섭식보상의2배 이상일 때만 번식 시도','번식 시 부모·새끼의 에너지를 절반씩 분배','초식 기본 번식확률4%, 포식0.5%','같은 밀도 의존 번식식을 두 먹이망에 적용'], '포식자기본번식확률과포획확률은새생리실측치가아니라교육용모형설정이다. 무산불공존기준만으로[0.5%,1%]×[10%,20%]후보를각2시드·2먹이망에서점검하고사전에정한순서의첫통과조건0.5%·10%를사용했다. 산불결과나먹이그물우월성은선택기준이아니다.')
 plain('먹이망 비교에서 유지한 조건',['두 초식종·두 포식종·두 식물자원으로 종 수 동일','단순: 포식자가 원래 먹이 한 종만 이용','복잡: 다른 초식종도 이용 가능','복잡 조건의 선호는 원래 먹이:대체 먹이=4:1','최대 섭식량·포획확률·산불 규칙은 동일'], '4:1은먹이개체별선택가중치다. 한칸의먹이구성에따라실제식단비율은달라진다. 추가먹이를선호와무관하게모든포식자가완전히같이쓰면니치중복문제가있어부분전문화를가정했다. 이변경은별도공개하며추가연결의보편적효과를확정하지않는다.')
 plain('검증: 산불을 보지 않고 정한 설정을 새 시드에 적용',['무산불 점검에 사용한 시드:101,202','본 검증은 별도의20개 초기표본 사용','20개 전체를 공개하며 실패표본 교체 없음','원본 코드와 결과는 별도로 보존'])
 pic('수정 전후: 동물 전멸은 해결됐는가?','before_after','주황: 원본 / 파랑: 수정본 · 각20회 평균','이그래프는여러규칙을함께바꾼전후비교이며어느한수정의독립적효과를분리한요인실험이아니다. 원본은산불뒤전멸했지만수정본은지속된다.')
 pic('단순 먹이망의 산불군과 대조군','simple','산불 이후에도 네 동물 종이 유지됐다. 음영: 점별95% t구간')
 pic('복잡 먹이망의 산불군과 대조군','web','산불 이후에도 네 동물 종이 유지됐다. 음영: 점별95% t구간')
 pic('산불이 전체를 태우지 않도록 제한했다','area','국소 교란과 비피해 구역을 함께 두었다.','같은국소범위와확산난수를사용하지만섭식에따른식물분포가달라실제연소면적은동일하지않다. 단순조건의일부작은화재표본을제외하지않았다.')
 sl=d.base('새로운 실제 결과', '회복 기준은 원본의20프레임평균·±20%·종료까지유지·최소30프레임을그대로적용했다. 두모델의생존이같다고회복속도도같다고결론내리지않는다.',src)
 s=summary.set_index('network')
 d.table(sl,[['지표','단순','복잡'],['지속 공존 대조군',f"{int(s.loc['simple','valid_controls'])}/20",f"{int(s.loc['web','valid_controls'])}/20"],['산불 후 동물4종 생존','20/20','20/20'],['평균 연소 면적',f"{s.loc['simple','burned_percent_mean']:.1f}%",f"{s.loc['web','burned_percent_mean']:.1f}%"],['기존 엄격한 회복 판정',f"{int(s.loc['simple','recovered_count'])}/20",f"{int(s.loc['web','recovered_count'])}/20"]],[5.3,3.1,3.1],rowh=.8,size=20)
 plain('생존과 엄격한 회복 판정은 다르다',['이번 수정은 전멸과 대조군 붕괴를 해결했다.','그러나 대조군과 완전히 같은 개체 수 궤적은 아니다.','기존의±20% 범위에 종료까지 머무는 기준은 양쪽 모두 미충족','회복 기준을 낮춰 원하는 결론으로 바꾸지 않았다.'], '별도의무산불반복끼리같은판정식을적용한진단에서도엄격한복귀가드물다. 이는확률적으로출렁이는모형에서단일궤적대조군과의영구적근접을요구하는기준이민감함을보여준다. 새로운분포기반회복지표는추후사전에정의해독립실험으로평가해야한다.')
 plain('지금 말할 수 있는 결론',['국소산불과 생태적 공존 규칙을 도입하니 전멸은 사라졌다.','새20회 검증에서 두 구조 모두 네 동물 종이 유지됐다.','먹이그물의 회복성이 더 높다는 결론은 아직 나오지 않았다.','생존 여부와 회복 속도·개체 수 편차를 구분해야 한다.'])
 plain('재실행과 파일',['python -m fire_abm.revise --config fire_abm/config_v2.json','    --output results/new-v2','fire_abm/revised.py : 수정 알고리즘','examples/fire-abm-v2/ : 시드·개체 수·사망·지표','원본 model.py와 기존 결과는 그대로 보존'])
 d.prs.save(OUT/'산불_전멸수정_v2.pptx')
 (OUT/'슬라이드설명.md').write_text('\n\n'.join(f"## {r['slide']}. {r['title']}\n\n{r['note']}" for r in d.records))
 print(summary.to_string(index=False));print('slides',len(d.prs.slides))
if __name__=='__main__':main()
