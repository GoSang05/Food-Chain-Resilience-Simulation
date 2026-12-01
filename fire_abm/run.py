"""python -m fire_abm.run --output results/fire-abm"""
from pathlib import Path
import argparse,json,hashlib,time
import numpy as np
import pandas as pd
from .model import simulate

ROOT=Path(__file__).resolve().parents[1]
NAMES=['H1','H2','P1','P2','grass']

def execute(c,seed,web,fire):
 if c['size']<1 or c['ticks']<1 or len(c['initial_counts'])!=4 or min(c['initial_counts'])<0:
  raise ValueError('Positive grid/time and four nonnegative initial counts required')
 if sum(c['initial_counts'])>=c['capacity_guard']:
  raise ValueError('Initial population exceeds agent storage guard')
 if not all(0<=c[k]<=1 for k in ['grass_fraction','spread_fuel','spread_bare','fire_death_prob']):
  raise ValueError('Probabilities must be in[0,1]')
 return simulate(seed,web,fire,c['size'],c['ticks'],c['ignite_tick'],c['grass_fraction'],
 np.array(c['initial_counts']),np.array(c['food_gain']),np.array(c['birth_prob']),c['density_feedback'],
 c['turn_degrees'],c['move_cost'],c['grass_regrowth'],c['burn_regrowth'],c['spread_fuel'],c['spread_bare'],
 c['fire_death_prob'],c['capacity_guard'])

def compare(ctrl,tr,end,c):
 k=c['ignite_tick'];w=c['smooth_window']
 # Causal trailing window; no information from future frames.
 def smooth(a):
  cs=np.vstack([np.zeros((1,a.shape[1])),np.cumsum(a,axis=0)])
  idx=np.arange(len(a));lo=np.maximum(0,idx-w+1)
  return (cs[idx+1]-cs[lo])/(idx-lo+1)[:,None]
 C=smooth(ctrl);B=smooth(tr)
 dist=np.max(abs(B-C)/np.maximum(C,1),axis=1)
 pre=bool((ctrl[k-200:k,:4]>0).all())
 valid=pre and bool((ctrl[k:,:4]>0).all())
 start=max(k,end+1);outside=np.flatnonzero(dist[start:]>c['recovery_band'])
 first=start if not len(outside) else start+outside[-1]+1
 recovered=valid and first<len(ctrl) and len(ctrl)-1-first>=c['recovery_dwell']
 # Recovery must have departed; otherwise report no detectable departure.
 impacted=bool((dist[k:]>c['recovery_band']).any())
 return {'pre_coexist':pre,'control_persistent':valid,'detected_departure':impacted,
 'recovered':bool(recovered and impacted),'recovery_time':float(first-start) if recovered and impacted else np.nan,
 'recovery_status':('control_not_persistent' if not valid else 'no_detectable_departure' if not impacted else 'recovered' if recovered else 'not_recovered_by_end'),
 'animal_survival':float((tr[-1,:4]>0).mean()),'secondary_extinctions_vs_control':int(((tr[-1,:4]==0)&(ctrl[-1,:4]>0)).sum()),
 'endpoint_max_deviation':float(dist[-1]),'mean_postfire_deviation':float(dist[start:].mean()),
 'fire_end':end,'recovery_followup':int(c['ticks']-start)},dist

def main():
 p=argparse.ArgumentParser();p.add_argument('--config',default=str(ROOT/'fire_abm/config.json'));p.add_argument('--output',required=True);p.add_argument('--replicates',type=int)
 a=p.parse_args();c=json.loads(Path(a.config).read_text());out=Path(a.output)
 if a.replicates:c['replicates']=a.replicates
 out.mkdir(parents=True,exist_ok=True)
 if (out/'metrics.csv').exists():raise ValueError('Choose fresh output')
 (out/'traces').mkdir(exist_ok=True);(out/'config.json').write_text(json.dumps(c,indent=2))
 rows=[];events=[];start=time.time()
 for rep in range(c['replicates']):
  seed=int(np.random.SeedSequence([c['seed'],rep]).generate_state(1)[0]%2147483647)
  for web,label in [(False,'simple'),(True,'web')]:
   ctrl,cd,cf,cs,ce=execute(c,seed,web,False)
   tr,dd,diet,fs,end=execute(c,seed,web,True)
   assert np.array_equal(ctrl[:c['ignite_tick']],tr[:c['ignite_tick']])
   assert np.isfinite(tr).all() and (tr>=0).all()
   m,dist=compare(ctrl,tr,end,c)
   rows.append({'replicate':rep,'seed':seed,'network':label,**m,'burned_fraction':fs[-1,1]/c['size']**2,
    'starvation_after_fire':int(dd[c['ignite_tick']:,0].sum()),'direct_fire_deaths':int(dd[:,2].sum()),
    'P1_on_H2_after_fire':int(diet[c['ignite_tick']:,2,1].sum()),'P2_on_H1_after_fire':int(diet[c['ignite_tick']:,3,0].sum())})
   np.savez_compressed(out/'traces'/f'{rep}-{label}.npz',control=ctrl,treated=tr,death=dd,diet=diet,fire=fs,distance=dist)
   print(rep,label,m['recovery_status'],'burned',round(rows[-1]['burned_fraction'],3),flush=True)
 pd.DataFrame(rows).to_csv(out/'metrics.csv',index=False)
 meta={'seconds':time.time()-start,'species':NAMES,'source':'new spatial ABM; user PDF mechanics; not empirical calibration',
 'source_sha256':hashlib.sha256((ROOT/'fire_abm/model.py').read_bytes()).hexdigest(),
 'initialization':'paired seed, same counts/positions/energy/grass across network and fire/control',
 'environment':'per-tick fire random field shared; fire footprint may differ because actual grass differs',
 'recovery':'20-tick causal mean, all5variables within20%, remains until end at least30frames; measured after final fire; no return time assigned to nonrecoveries',
 'simplification':'abstract2herbivores2predators, 4vs6feedinglinks; no species-specific koala exception; equal diet opportunity, one prey per tick',
 'fire_difference':'one selected original rule70%fuel30%bare for both networks, bounded8neighbors, hazard85%, regrowth300',
 'extinction':'zero individuals absorbing; no immigration or reseeding'}
 (out/'metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
 print(pd.DataFrame(rows).groupby('network')[['pre_coexist','control_persistent','recovered','animal_survival','burned_fraction']].mean())
if __name__=='__main__':main()
