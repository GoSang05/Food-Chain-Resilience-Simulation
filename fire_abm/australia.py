"""Simulate the exact topology transcribed from page4 of the user's PDF."""
from pathlib import Path
import json,argparse,hashlib
import numpy as np,pandas as pd
from .australia_model import simulate
ROOT=Path(__file__).resolve().parents[1]
ANIMALS=['koala','wallaby','possum','insect','dingo','fox','kookaburra']
PLANTS=['eucalyptus','understory','ground']
NAMES=ANIMALS+PLANTS
KOREAN=['코알라','왈라비','주머니쥐','초식성 곤충','딩고','붉은여우','쿠카부라','유칼립투스','하층식생','지표식생']
# consumer -> resources, independently traced on the enlarged source image.
FULL={'koala':['eucalyptus'],'wallaby':['understory','ground'],
 'possum':['eucalyptus','understory'],'insect':['understory','ground'],
 'dingo':['koala','wallaby','possum'],'fox':['possum','insect'],'kookaburra':['possum','insect']}
PRIMARY={'koala':'eucalyptus','wallaby':'ground','possum':'understory','insect':'ground',
 'dingo':'wallaby','fox':'possum','kookaburra':'insect'}

def weights(web: bool, preference: float) -> np.ndarray:
 """Keep exactly the original14 links or a nested7-link subset; row sums1."""
 w=np.zeros((7,10))
 for i,sp in enumerate(ANIMALS):
  for prey in (FULL[sp] if web else [PRIMARY[sp]]):w[i,NAMES.index(prey)]=preference if prey==PRIMARY[sp] else 1.
  w[i]/=w[i].sum()
 return w

def execute(c: dict, seed: int, web: bool, fire: bool) -> tuple:
 if len(c['initial_counts'])!=7 or min(c['initial_counts'])<0 or sum(c['initial_counts'])>=c['capacity_guard']:
  raise ValueError('Seven nonnegative animal counts within storage guard required')
 for key in ['food_gain','birth_prob']:
  if len(c[key])!=7 or not np.isfinite(c[key]).all():raise ValueError('Seven finite values required for '+key)
 if c['size']<1 or c['ticks']<1 or c['own_prey_preference']<=0 or min(c['food_gain'])<=0:
  raise ValueError('Positive grid, time, gains and preference required')
 if not all(0<=c[key]<=1 for key in ['capture_prob','grass_fraction','spread_fuel','spread_bare','fire_death_prob']):
  raise ValueError('Probabilities outside[0,1]')
 return simulate(seed,web,fire,c['size'],c['ticks'],c['ignite_tick'],c['grass_fraction'],
 np.array(c['initial_counts']),np.array(c['food_gain']),np.array(c['birth_prob']),c['density_feedback'],
 c['turn_degrees'],c['move_cost'],c['grass_regrowth'],c['burn_regrowth'],c['spread_fuel'],c['spread_bare'],
 c['fire_death_prob'],c['capacity_guard'],c['fire_radius'],c['sense_radius'],c['birth_energy_factor'],
 c['own_prey_preference'],c['capture_prob'],weights(web,c['own_prey_preference']))

def smooth(a,w):
 cs=np.vstack([np.zeros((1,a.shape[1])),np.cumsum(a,axis=0)]);i=np.arange(len(a));lo=np.maximum(0,i-w+1)
 return (cs[i+1]-cs[lo])/(i-lo+1)[:,None]

def compare(co,tr,end,c):
 k=c['ignite_tick'];C=smooth(co,c['smooth_window']);B=smooth(tr,c['smooth_window'])
 dist=np.max(abs(B-C)/np.maximum(C,1),axis=1)
 pre=bool((co[max(0,k-200):k,:7]>0).all());valid=pre and bool((co[k:,:7]>0).all())
 start=max(k,end+1);outside=np.flatnonzero(dist[start:]>c['recovery_band']);first=start if not len(outside) else start+outside[-1]+1
 departure=bool((dist[k:]>c['recovery_band']).any())
 rec=valid and departure and first<len(co) and len(co)-1-first>=c['recovery_dwell']
 return {'pre_coexist':pre,'control_persistent':valid,'recovered':bool(rec),'recovery_time':float(first-start) if rec else np.nan,
 'recovery_status':'control_not_persistent' if not valid else 'no_detectable_departure' if not departure else 'recovered' if rec else 'not_recovered_by_end',
 'animal_survival':float((tr[-1,:7]>0).mean()),'animal_species_alive':int((tr[-1,:7]>0).sum()),
 'additional_losses_vs_control':int(((tr[-1,:7]==0)&(co[-1,:7]>0)).sum()),'fire_end':end,
 'mean_postfire_deviation':float(dist[start:].mean()),'endpoint_deviation':float(dist[-1])},dist

def main():
 p=argparse.ArgumentParser();p.add_argument('--config',default=str(ROOT/'fire_abm/config_australia.json'));p.add_argument('--output',required=True);p.add_argument('--baseline-only',action='store_true');a=p.parse_args()
 c=json.loads(Path(a.config).read_text());out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
 if (out/'metrics.csv').exists():raise ValueError('Choose fresh output')
 (out/'traces').mkdir(exist_ok=True);(out/'config.json').write_text(json.dumps(c,indent=2));rows=[]
 for r in range(c['replicates']):
  seed=int(np.random.SeedSequence([c['seed'],r]).generate_state(1)[0]%2147483647)
  for web,key in [(False,'reduced'),(True,'original_web')]:
   co,cd,_,_,_=execute(c,seed,web,False)
   b={'replicate':r,'seed':seed,'network':key}
   if a.baseline_only:
    b.update(coexist=bool((co[c['ignite_tick']-200:,:7]>0).all()),final_counts=co[-1,:7].tolist());rows.append(b);print(b,flush=True);continue
   tr,dd,diet,fire,end=execute(c,seed,web,True);np.testing.assert_array_equal(co[:c['ignite_tick']],tr[:c['ignite_tick']])
   metric,dist=compare(co,tr,end,c);rows.append(b|metric|{'burned_fraction':fire[-1,1]/c['size']**2,'fire_deaths':int(dd[:,2].sum())})
   np.savez_compressed(out/'traces'/f'{r}-{key}.npz',control=co,treated=tr,control_death=cd,death=dd,diet=diet,fire=fire,distance=dist)
   print(r,key,metric['recovery_status'],'alive',metric['animal_species_alive'],flush=True)
 pd.DataFrame(rows).to_csv(out/'metrics.csv',index=False)
 (out/'metadata.json').write_text(json.dumps({'species':NAMES,'korean_names':KOREAN,'source':'user-provided PDF page4 enlarged diagram; topology not independently field-validated',
 'full_diets':FULL,'primary_diets':PRIMARY,'weights':{str(w):weights(w,c['own_prey_preference']).tolist() for w in [False,True]},
 'model_sha256':hashlib.sha256((ROOT/'fire_abm/australia_model.py').read_bytes()).hexdigest(),
 'algorithm':'version2 shared mechanics; generalized species/diet arrays;3plant types;7animal types','baseline_only':a.baseline_only},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
