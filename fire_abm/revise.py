"""Version2 experiment; calibrate only on unperturbed coexistence first."""
from pathlib import Path
import json,argparse,hashlib
import numpy as np,pandas as pd
from .revised import simulate
from .run import compare
ROOT=Path(__file__).resolve().parents[1]

def execute(c: dict, seed: int, web: bool, fire: bool) -> tuple:
 """Run one arm with fixed version2 rules; invalid probabilities are rejected."""
 if not 0<=c['capture_prob']<=1 or c['sense_radius']<0 or c['fire_radius']<0:
  raise ValueError('Invalid capture probability, search radius or fire radius')
 if sum(c['initial_counts'])>=c['capacity_guard']:
  raise ValueError('Initial population exceeds storage guard')
 return simulate(seed,web,fire,c['size'],c['ticks'],c['ignite_tick'],c['grass_fraction'],
 np.array(c['initial_counts']),np.array(c['food_gain']),np.array(c['birth_prob']),c['density_feedback'],
 c['turn_degrees'],c['move_cost'],c['grass_regrowth'],c['burn_regrowth'],c['spread_fuel'],c['spread_bare'],c['fire_death_prob'],c['capacity_guard'],
 c['fire_radius'],c['sense_radius'],c['birth_energy_factor'],c['own_prey_preference'],c['capture_prob'])

def main():
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--output',required=True);p.add_argument('--baseline-only',action='store_true');a=p.parse_args()
 c=json.loads(Path(a.config).read_text());out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
 if (out/'metrics.csv').exists():raise ValueError('Fresh output required')
 (out/'traces').mkdir(exist_ok=True);(out/'config.json').write_text(json.dumps(c,indent=2));rows=[]
 for rep in range(c['replicates']):
  seed=int(np.random.SeedSequence([c['seed'],rep]).generate_state(1)[0]%2147483647)
  for web,k in [(False,'simple'),(True,'web')]:
   co,_,_,_,_=execute(c,seed,web,False)
   base={'replicate':rep,'seed':seed,'network':k,'coexist':bool((co[c['ignite_tick']-200:,:4]>0).all())}
   if a.baseline_only:
    rows.append(base);print(base,flush=True);continue
   tr,death,diet,fire,end=execute(c,seed,web,True)
   np.testing.assert_array_equal(co[:c['ignite_tick']],tr[:c['ignite_tick']])
   m,dist=compare(co,tr,end,c)
   rows.append(base|m|{'burned_fraction':fire[-1,1]/c['size']**2,'direct_fire_deaths':int(death[:,2].sum()),'starvation_after_fire':int(death[c['ignite_tick']:,0].sum())})
   np.savez_compressed(out/'traces'/f'{rep}-{k}.npz',control=co,treated=tr,death=death,diet=diet,fire=fire,distance=dist)
   print(rep,k,m['recovery_status'],'burned',round(rows[-1]['burned_fraction'],3),'survival',m['animal_survival'],flush=True)
 pd.DataFrame(rows).to_csv(out/'metrics.csv',index=False)
 (out/'metadata.json').write_text(json.dumps({'model_sha256':hashlib.sha256((ROOT/'fire_abm/revised.py').read_bytes()).hexdigest(),'baseline_only':a.baseline_only,'changes':['local food search','reproduce only with energy>=2*food gain','two plant resources, separate herbivore diets','10% capture probability, predator birth0.5%','partial dietary preference for original prey','circular fire perimeter, no immigrant reseeding'],'recovery_definition':'unchanged relative to v1'},indent=2))
if __name__=='__main__':main()
