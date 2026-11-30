"""Explain the archived three-web experiment without changing its parameters.

Run from the repository root: python scripts/analyze_recovery_mechanism.py
Uses original traces if retained; otherwise recomputes the same 60 primary runs.
"""
from pathlib import Path
import sys
import json
import hashlib
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from foodweb.three_webs import scenario
from foodweb.model import integrate
from foodweb.metrics import jacobian


def recovery_index(time, relative_error, cfg):
    outside=np.flatnonzero(relative_error>cfg['recovery_tolerance'])
    k=int(outside[-1]+1) if len(outside) else 0
    return float(time[k]) if k<len(time) and time[-1]-time[k]>=cfg['recovery_dwell'] else np.nan


def main():
    archive=ROOT/'examples/three-webs';raw=ROOT/'results/three-webs';out=ROOT/'examples/recovery-explanation'
    out.mkdir(exist_ok=True)
    cfg=json.loads((archive/'config.json').read_text())
    results=pd.read_csv(archive/'results.csv')
    primary=results[(results.phase=='main')&(results.disturbance==cfg['primary_disturbance'])]
    diagnostics=[];species_rows=[];trajectories={};recomputed=0
    for _,row in primary.iterrows():
        model=scenario(cfg,cfg['cases'][row['case']],int(row.parameter_seed))
        burn_path=raw/'traces'/f'{row.baseline_id}-burn.npz'
        if burn_path.exists():
            start=np.load(burn_path)['biomass'][-1]
        else:
            start=integrate(model,np.full(cfg['species'],.2),cfg['burn_in'],cfg).biomass[-1]
        trace_path=raw/'traces'/f'{row.baseline_id}-d{cfg["primary_disturbance"]:g}.npz'
        if trace_path.exists():
            tr=np.load(trace_path);time=tr['time'];biomass=tr['biomass'];control=tr['control']
        else:
            c=integrate(model,start,cfg['horizon'],cfg)
            initial=start.copy();initial[cfg['target']]*=1-cfg['primary_disturbance']
            t=integrate(model,initial,cfg['horizon'],cfg)
            time,biomass,control=t.time,t.biomass,c.biomass;recomputed+=1
        assert np.isfinite(biomass).all() and (biomass>=0).all()
        assert np.max(abs(model.rhs(0,start))/np.maximum(start,cfg['extinction_threshold']))<cfg['equilibrium_tolerance']
        initial=start.copy();initial[cfg['target']]*=1-cfg['primary_disturbance']
        q_before=model.flux(start);q_after=model.flux(initial)
        common=np.full(4,.2);common_after=common.copy();common_after[cfg['target']]*=1-cfg['primary_disturbance']
        qc=model.flux(common);qca=model.flux(common_after)
        j=jacobian(model,start);pole=float(np.linalg.eigvals(j).real.max())
        diagnostics.append({'case':row['case'],'replicate':int(row.replicate),'parameter_seed':int(row.parameter_seed),
            'C2_weighted_food_before':float(model.weights[2]@start),
            'C2_weighted_food_loss_percent':100*(1-(model.weights[2]@initial)/(model.weights[2]@start)),
            'C2_initial_feeding_loss_percent':100*(1-q_after[2].sum()/q_before[2].sum()),
            'C2_common_state_feeding_loss_percent':100*(1-qca[2].sum()/qc[2].sum()),
            'C2_realized_food_share_from_C1_percent':100*q_before[2,1]/q_before[2].sum(),
            'P_realized_food_share_from_C2_percent':100*q_before[3,2]/q_before[3].sum(),
            'C2_initial_per_capita_growth':model.rhs(0,initial)[2]/initial[2],
            'P_equilibrium_biomass':start[3],'P_self_limitation_jacobian_term':-2*model.self_limitation[3]*start[3],
            'P_full_diagonal_jacobian':j[3,3],'local_max_real_eigenvalue':pole,'local_slow_timescale':-1/pole if pole<0 else np.nan,
            **{f'{name}_equilibrium_biomass':start[i] for i,name in enumerate(['R','C1','C2','P'])}})
        ratio=biomass/np.maximum(control,cfg['extinction_threshold'])
        errors=abs(ratio-1)
        species_recovery=[recovery_index(time,errors[:,i],cfg) for i in range(4)]
        all_recovery=recovery_index(time,np.max(errors,axis=1),cfg)
        assert np.isclose(all_recovery,row.recovery_time,atol=1e-8)
        for i,name in enumerate(['R','C1','C2','P']):
            species_rows.append({'case':row['case'],'replicate':int(row.replicate),'species':name,
                'recovery_time':species_recovery[i],'limits_community_recovery':bool(np.isclose(species_recovery[i],all_recovery)),
                'max_relative_decline':float(np.maximum(0,1-ratio[:,i]).max())})
        trajectories.setdefault(row['case'],[]).append(ratio)
    d=pd.DataFrame(diagnostics);sp=pd.DataFrame(species_rows)
    d.to_csv(out/'mechanism_by_replicate.csv',index=False);sp.to_csv(out/'species_recovery.csv',index=False)
    d.groupby('case').mean(numeric_only=True).to_csv(out/'mechanism_means.csv')
    lines=[]
    for case,curves in trajectories.items():
        curves=np.stack(curves)
        for t_idx,t in enumerate(time):
            for s_idx,s in enumerate(['R','C1','C2','P']):
                values=curves[:,t_idx,s_idx]
                lines.append({'case':case,'time':t,'species':s,'mean_ratio':values.mean(),'min_ratio':values.min(),'max_ratio':values.max()})
    pd.DataFrame(lines).to_csv(out/'species_timecourses.csv',index=False)
    meta={'purpose':'post-hoc mechanism diagnostics; original experiment unchanged','replicates_per_case':20,
          'all_60_primary_recovery_times_match_archive':True,'new_pulse_runs_needed':recomputed,
          'common_state':[.2,.2,.2,.2],'common_state_is_equilibrium':False,
          'interpretation':'instantaneous feeding calculation supports a direct allocation effect; not a complete causal decomposition',
          'sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [archive/'results.csv',archive/'config.json',ROOT/'foodweb/model.py',ROOT/'foodweb/three_webs.py']}}
    (out/'provenance.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
    print(d.groupby('case')[['C2_initial_feeding_loss_percent','C2_common_state_feeding_loss_percent','C2_realized_food_share_from_C1_percent','P_equilibrium_biomass','local_max_real_eigenvalue','local_slow_timescale']].mean().to_string())
    print(sp[sp.limits_community_recovery].groupby(['case','species']).size().to_string())


if __name__=='__main__':main()
