"""Same species and physiology; topology versus allocation of feeding effort.

python -m foodweb.three_webs --output results/three-webs
This is an explanatory extension, not a reproduction of a published figure.
"""
from __future__ import annotations
import argparse
import dataclasses
import json
from pathlib import Path
import subprocess
import numpy as np
import pandas as pd
from scipy.stats import t as student_t
from .experiments import load_config
from .model import Model, make_model, integrate
from .metrics import baseline_status, compare, jacobian, local_eigenvalue
from .networks import preferences

LABELS = {'chain':'먹이사슬', 'web1':'먹이그물 1', 'web2':'먹이그물 2'}


def allocation(n: int, concentration: float | None) -> np.ndarray:
    """W=(1-lambda)W_uniform + lambda W_chain; None means chain topology."""
    chain = np.eye(n, k=-1)
    if concentration is None:
        return chain
    if not np.isfinite(concentration) or not 0 <= concentration < 1:
        raise ValueError('Concentration must be in [0,1); 1 removes links')
    uniform = preferences(np.tril(np.ones((n,n)), -1))
    return (1-concentration)*uniform + concentration*chain


def scenario(cfg: dict, concentration: float | None, parameter_seed: int) -> Model:
    """Only weights change. All species parameters match exactly between cases."""
    n = cfg['species']
    model = make_model(np.eye(n,k=-1),cfg['model'],np.random.default_rng(parameter_seed),jitter=cfg['parameter_jitter'])
    model.weights = allocation(n, concentration)
    return model


def confidence(values: pd.Series) -> dict:
    x = values.dropna().astype(float).to_numpy(); n = len(x)
    mean = float(x.mean()) if n else np.nan
    half = float(student_t.ppf(.975,n-1)*x.std(ddof=1)/np.sqrt(n)) if n>1 else np.nan
    return {'n':n,'mean':mean,'ci_lower':mean-half,'ci_upper':mean+half}


def run(cfg: dict, out: Path) -> None:
    if out.exists() and any(out.iterdir()):
        raise ValueError('Choose an empty output directory')
    out.mkdir(parents=True, exist_ok=True)
    (out/'traces').mkdir(); (out/'models').mkdir()
    (out/'config.json').write_text(json.dumps(cfg,indent=2))
    rev=subprocess.run(['git','rev-parse','HEAD'],capture_output=True,text=True).stdout.strip()
    (out/'metadata.json').write_text(json.dumps({'git_commit':rev,'git_dirty':bool(subprocess.run(['git','status','--porcelain'],capture_output=True,text=True).stdout),'model':'existing Holling-II biomass model; allometry and self-limitation unchanged','purpose':'illustrative mechanism experiment; not exact paper replication'},indent=2))
    baselines, rows, numeric, edges = [], [], [], []
    tasks = [('main',rep,case,bias) for rep in range(cfg['replicates']) for case,bias in cfg['cases'].items()]
    tasks += [('sweep',rep,f'lambda-{bias:g}',bias) for rep in range(cfg['sweep_replicates']) for bias in cfg['concentration_sweep']]
    for phase,rep,case,bias in tasks:
        seed=int(np.random.SeedSequence([cfg['seed'],rep,101 if phase=='main' else 202]).generate_state(1)[0])
        model=scenario(cfg,bias,seed); ident=f'{phase}-{rep}-{case}'
        base={'phase':phase,'replicate':rep,'case':case,'concentration':bias,'parameter_seed':seed,'baseline_id':ident,'links':int((model.weights>0).sum()),'connectance':float((model.weights>0).mean())}
        np.savez_compressed(out/'models'/f'{ident}.npz',**dataclasses.asdict(model))
        try:
            burn=integrate(model,np.full(cfg['species'],.2),cfg['burn_in'],cfg)
            status=baseline_status(model,burn,cfg)
            base.update(status)
            base['local_max_real_eigenvalue']=local_eigenvalue(model,burn.biomass[-1]) if status['accepted'] and status['baseline_regime']=='equilibrium' else np.nan
            baselines.append(base)
            np.savez_compressed(out/'traces'/f'{ident}-burn.npz',time=burn.time,biomass=burn.biomass)
            if not status['accepted']:
                print(ident,status['reason'],flush=True);continue
            start=burn.biomass[-1]; q=model.flux(start); j=jacobian(model,start)
            for i,k in zip(*np.nonzero(model.weights)):
                edges.append(base|{'consumer':int(i),'prey':int(k),'weight':model.weights[i,k],'flux':q[i,k],'d_consumer_d_prey':j[i,k],'d_prey_d_consumer':j[k,i]})
            control=integrate(model,start,cfg['horizon'],cfg)
            disturbances=cfg['disturbances'] if phase=='main' else [cfg['primary_disturbance']]
            for strength in disturbances:
                initial=start.copy();initial[cfg['target']]*=1-strength
                tr=integrate(model,initial,cfg['horizon'],cfg)
                metrics=compare(control,tr,cfg['target'],cfg)
                rows.append(base|{'target':cfg['target'],'disturbance':strength}|metrics)
                np.savez_compressed(out/'traces'/f'{ident}-d{strength:g}.npz',time=tr.time,biomass=tr.biomass,control=control.biomass,
                                    max_relative_distance=np.max(abs(tr.biomass-control.biomass)/np.maximum(control.biomass,cfg['extinction_threshold']),axis=1))
                if phase=='main' and rep==0 and strength==cfg['primary_disturbance']:
                    tight=cfg|{'rtol':cfg['rtol']/10,'atol':cfg['atol']/10,'max_step':cfg['max_step']/2}
                    other=integrate(model,initial,cfg['horizon'],tight)
                    delta=float(abs(tr.biomass-other.biomass).max())
                    numeric.append({'case':case,'max_biomass_difference':delta,'passed':delta<1e-4 and set(tr.extinctions)==set(other.extinctions)})
            print(ident,'accepted',flush=True)
        except RuntimeError as exc:
            rows[:]=[r for r in rows if r['baseline_id']!=ident]
            baselines[:]=[b for b in baselines if b['baseline_id']!=ident]
            baselines.append(base|{'accepted':False,'reason':'integration_failure','error':str(exc)})
    result=pd.DataFrame(rows); baseline=pd.DataFrame(baselines)
    result.to_csv(out/'results.csv',index=False);baseline.to_csv(out/'baselines.csv',index=False)
    pd.DataFrame(edges).to_csv(out/'interactions.csv',index=False)
    pd.DataFrame(numeric).to_csv(out/'numerical_checks.csv',index=False)
    if result.empty:raise RuntimeError('No accepted baseline')
    stats=[]
    for keys, frame in result.groupby(['phase','case','disturbance']):
        for metric in ['recovery_time','recovered','secondary_extinctions','resistance']:
            stats.append(dict(zip(['phase','case','disturbance'],keys))|{'metric':metric,'trials':len(frame),**confidence(frame[metric])})
    pd.DataFrame(stats).to_csv(out/'summary.csv',index=False)
    pairs=[]
    main=result[result.phase=='main']
    for strength, f in main.groupby('disturbance'):
        pivot=f.pivot(index='replicate',columns='case',values='recovery_time')
        for first,second in [('chain','web1'),('web2','web1'),('chain','web2')]:
            if first in pivot and second in pivot:
                pairs.append({'disturbance':strength,'contrast':f'{first}_minus_{second}',**confidence(pivot[first]-pivot[second])})
    pd.DataFrame(pairs).to_csv(out/'paired_differences.csv',index=False)
    from .three_webs_plots import render
    render(out,cfg)
    if any(not x['passed'] for x in numeric) or baseline.reason.eq('integration_failure').any():
        raise RuntimeError('Integration validation failed; inspect saved diagnostics')


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',default='configs/three_webs.json')
    parser.add_argument('--output',default='results/three-webs')
    args=parser.parse_args();run(load_config(args.config),Path(args.output))


if __name__=='__main__':main()
