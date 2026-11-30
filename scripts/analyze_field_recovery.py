"""Observed sea-palm counts and explicitly adapted endpoint recovery indices.

No synthetic observations are generated. Missing endpoints remain missing.
Simulation traces are reused or reconstructed from their archived seed/config.
"""
from pathlib import Path
import sys,json,hashlib
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from foodweb.recovery_index import orwin_wardle_recovery,relative_community_distance
from foodweb.three_webs import scenario,confidence
from foodweb.model import integrate


def main():
    out=ROOT/'examples/field-recovery';out.mkdir(exist_ok=True)
    path=ROOT/'data/field_postelsia/postelsia_plots.csv';raw=pd.read_csv(path)
    assert raw[['site_id','year','total','plot_area_m2','season']].notna().all().all()
    assert (raw.total>=0).all() and (raw.plot_area_m2>0).all()
    # Same area-weighted aggregation and canonical seasons as author Script 02.
    annual=raw.groupby(['site_id','georegion','year','season'],as_index=False)[['total','plot_area_m2']].sum()
    annual['density']=annual.total/annual.plot_area_m2
    annual=annual[((annual.site_id<=12)&annual.season.eq('Summer'))|((annual.site_id>=13)&annual.season.eq('Spring'))].copy()
    annual.to_csv(out/'observed_density.csv',index=False)
    rows=[];normalized=[]
    for site,series in annual.groupby('site_id'):
        series=series.set_index('year');pre=series.loc[series.index.isin([2010,2011,2012,2013]),'density']
        record={'site_id':int(site),'reference_years':'2010-2013','reference_observations':len(pre),'event_end_year':2016,'endpoint_year':2021,'elapsed_years':5,
                'reference_density':float(pre.mean()) if len(pre) else np.nan,
                'density_2016':float(series.loc[2016,'density']) if 2016 in series.index else np.nan,
                'density_2021':float(series.loc[2021,'density']) if 2021 in series.index else np.nan}
        reasons=[]
        if len(pre)<2:reasons.append('fewer_than_two_reference_years')
        if not len(pre) or pre.mean()<=0:reasons.append('no_positive_reference')
        if 2016 not in series.index:reasons.append('missing_2016')
        if 2021 not in series.index:reasons.append('missing_2021')
        if not reasons and record['density_2016']>=record['reference_density']:reasons.append('no_decline_at_2016_anchor')
        record['status']='included' if not reasons else ';'.join(reasons)
        record['recovery_index']=np.nan
        if not reasons:
            ref=record['reference_density'];n0=record['density_2016'];nh=record['density_2021']
            record['initial_distance']=abs(n0-ref);record['endpoint_distance']=abs(nh-ref)
            record['recovery_index']=orwin_wardle_recovery(abs(n0-ref),abs(nh-ref))
            record['endpoint_above_reference']=nh>ref
            for year,r in series.iterrows():
                normalized.append({'site_id':int(site),'year':int(year),'observed_density':r.density,'reference_density':ref,'ratio_to_reference':r.density/ref})
        rows.append(record)
    field=pd.DataFrame(rows);field.to_csv(out/'field_index_all_sites.csv',index=False)
    pd.DataFrame(normalized).to_csv(out/'field_series_included.csv',index=False)
    archive=ROOT/'examples/three-webs';cfg=json.loads((archive/'config.json').read_text())
    r=pd.read_csv(archive/'results.csv');r=r[(r.phase=='main')&(r.disturbance==.8)]
    scores=[];curves=[];recomputed=0
    for _,row in r.iterrows():
        trace=ROOT/'results/three-webs/traces'/f'{row.baseline_id}-d0.8.npz'
        if trace.exists():
            tr=np.load(trace);time=tr['time'];control=tr['control'];treated=tr['biomass']
        else:
            m=scenario(cfg,cfg['cases'][row['case']],int(row.parameter_seed))
            burn=integrate(m,np.full(4,.2),cfg['burn_in'],cfg)
            initial=burn.biomass[-1].copy();initial[1]*=.2
            c=integrate(m,burn.biomass[-1],cfg['horizon'],cfg);t=integrate(m,initial,cfg['horizon'],cfg)
            time,control,treated=t.time,c.biomass,t.biomass;recomputed+=1
        d=relative_community_distance(control,treated,cfg['extinction_threshold'])
        values=orwin_wardle_recovery(d[0],d)
        for horizon in [50,100,200,1000]:
            k=np.flatnonzero(np.isclose(time,horizon,rtol=0,atol=1e-9));assert len(k)==1
            k=int(k[0]);scores.append({'case':row['case'],'replicate':int(row.replicate),'horizon_T':horizon,
                                     'initial_distance':d[0],'endpoint_distance':d[k],'recovery_index':values[k]})
        for k,t in enumerate(time):curves.append({'case':row['case'],'replicate':int(row.replicate),'time':t,'recovery_index':values[k]})
    scores=pd.DataFrame(scores);scores.to_csv(out/'simulation_indices.csv',index=False)
    stats=[]
    for (case,h),frame in scores.groupby(['case','horizon_T']):stats.append({'case':case,'horizon_T':h,**confidence(frame.recovery_index)})
    pd.DataFrame(stats).to_csv(out/'simulation_summary.csv',index=False)
    pd.DataFrame(curves).groupby(['case','time']).recovery_index.mean().reset_index().to_csv(out/'simulation_mean_curve.csv',index=False)
    provenance={
        'field_source':'https://github.com/fgerraty/Postelsia_Collapse','field_commit':'cfada318dc35fb5996a5301265b432d169b50e3b',
        'dataset_doi':'10.5281/zenodo.18274746','input_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'measurement':'Postelsia individuals per square metre; original plot counts and areas supplied',
        'author_aggregation_reused':'sum counts / sum areas within site/year/season; Summer at sites1-12, Spring at13-17',
        'our_added_analysis':'2010-2013 reference mean, 2016 endpoint of heatwave period, 2021 five-year follow-up; at least2 reference observations',
        'field_index_is_authors_published_index':False,
        'all_sites':len(field),'included_sites':int(field.status.eq('included').sum()),
        'exclusions_saved':True,'missing_endpoints_imputed':False,'simulation_recomputed_runs':recomputed,
        'index':'Orwin-Wardle endpoint formula; scalar-abundance reference substituted by pre-event mean for field data; max relative species deviation for simulation',
        'limits':'Endpoint state recovery, not recovery speed. Field multi-stressor event has no unperturbed counterfactual; do not numerically rank field five years against simulation100T.'}
    (out/'provenance.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2))
    print(field[['site_id','status','recovery_index']].to_string(index=False))
    print(pd.DataFrame(stats)[pd.DataFrame(stats).horizon_T==100].to_string(index=False))


if __name__=='__main__':main()
