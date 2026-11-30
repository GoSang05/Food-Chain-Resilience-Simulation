"""Count-based mechanistic simulation fitted to observed field populations.

python -m foodweb.field_population --output results/field-population-fit

Within constant forcing intervals dN/dt=aN-bN² is solved analytically, not
interpolated through observed counts. Future N never resets the simulated state.
"""
from __future__ import annotations
import argparse
import json
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from scipy.special import exprel
from .recovery_index import orwin_wardle_recovery

ROOT=Path(__file__).resolve().parents[1]
MODELS={'logistic':1,'heatwave':2,'heatwave_competition':3}
LABELS={'logistic':'로지스틱만','heatwave':'폭염 추가','heatwave_competition':'폭염 + 홍합 경쟁'}


def decimal_year(value) -> float:
    date=pd.Timestamp(value)
    start=pd.Timestamp(year=date.year,month=1,day=1)
    end=pd.Timestamp(year=date.year+1,month=1,day=1)
    return date.year+(date-start).total_seconds()/(end-start).total_seconds()


def exact_step(n: float, dt: float, a: float, b: float) -> float:
    """Exact nonnegative logistic step, including a=0 and N=0 limits."""
    if not np.isfinite([n,dt,a,b]).all() or n<0 or dt<0 or b<0:
        raise ValueError('Finite state, nonnegative N/dt/b required')
    z=a*dt
    if abs(z)>700:raise ValueError('Step exceeds numerical exponent range')
    return float(n*np.exp(z)/(1+b*n*dt*exprel(z)))


def simulate(times, initial_n: float, initial_time: float, parameters, model: str,
             capacity: float, cover_times, covers, reference_cover: float, cfg: dict) -> np.ndarray:
    """Piecewise-exact deterministic trajectory with observed exogenous forcing.

    Covers are fractions0..1. Only training-period forcing is passed in by the
    fitting workflow; the last available cover is held into the forecast.
    """
    times=np.asarray(times,dtype=float);cover_times=np.asarray(cover_times,dtype=float);covers=np.asarray(covers,dtype=float)
    theta=np.asarray(parameters,dtype=float)
    if model not in MODELS or len(theta)!=MODELS[model] or np.any(theta<0) or not np.isfinite(theta).all():
        raise ValueError('Invalid model parameters')
    if times.ndim!=1 or not len(times) or not np.isfinite(times).all() or np.any(np.diff(times)<0) or times[0]<initial_time:
        raise ValueError('Sorted finite times after initial time required')
    if capacity<=0 or not np.isfinite(capacity) or not len(covers) or len(cover_times)!=len(covers) or np.any(np.diff(cover_times)<=0):
        raise ValueError('Positive capacity and sorted cover observations required')
    if not np.isfinite(covers).all() or np.any((covers<0)|(covers>1)) or not 0<=reference_cover<=1:
        raise ValueError('Cover fractions outside [0,1]')
    r=theta[0];mu=theta[1] if len(theta)>1 else 0.;c=theta[2] if len(theta)>2 else 0.
    switches=np.unique(np.r_[cover_times,cfg['heatwave_start'],cfg['heatwave_end']])
    output=[];now=float(initial_time);n=float(initial_n)
    for target in times:
        cuts=np.r_[switches[(switches>now)&(switches<target)],target]
        for end in cuts:
            midpoint=(now+end)/2
            index=np.searchsorted(cover_times,midpoint,side='right')-1
            # Before the first dated covariate, use the training reference cover.
            cover=covers[index] if index>=0 else reference_cover
            heat=float(cfg['heatwave_start']<=midpoint<cfg['heatwave_end'])
            excess=max(float(cover)-reference_cover,0.)
            a=r-mu*heat-c*excess
            n=exact_step(n,float(end-now),a,r/capacity);now=float(end)
        output.append(n)
    return np.asarray(output)


def observations(cfg: dict) -> tuple[pd.DataFrame,pd.DataFrame]:
    raw=pd.read_csv(ROOT/'data/field_postelsia/postelsia_plots.csv')
    raw=raw[(raw.site_id==cfg['site_id'])&raw.season.eq(cfg['season'])&raw.year.between(cfg['first_year'],cfg['last_year'])].copy()
    raw['date']=pd.to_datetime(raw.survey_date,format='%m/%d/%y')
    if raw.groupby('year').date.nunique().max()!=1:
        raise ValueError('This workflow requires one count survey date per year')
    series=raw.groupby('year',as_index=False).agg(count=('total','sum'),area_m2=('plot_area_m2','sum'),date=('date','first'))
    series['time']=series.date.map(decimal_year)
    if not series.area_m2.eq(series.area_m2.iloc[0]).all():
        raise ValueError('Count comparison requires fixed sampled area; use a density model otherwise')
    cover=pd.read_csv(ROOT/'data/field_postelsia/mussel_percent_cover.csv')
    cover=cover[cover.site_id==cfg['site_id']].sort_values('year').copy()
    cover['fraction']=cover.percent_cover/100.;cover['time']=cover.year+.5
    cover['used_in_primary_fit_or_forecast']=cover.year<=cfg['train_last_year']
    return series.sort_values('time').reset_index(drop=True),cover


def errors(observed, predicted) -> dict:
    y=np.asarray(observed,dtype=float);p=np.asarray(predicted,dtype=float)
    return {'n':len(y),'rmse_counts':float(np.sqrt(np.mean((p-y)**2))),
            'mae_counts':float(np.mean(abs(p-y))),
            'rmsle':float(np.sqrt(np.mean((np.log1p(p)-np.log1p(y))**2)))}


def run(cfg: dict, out: Path) -> None:
    if out.exists() and any(out.iterdir()):raise ValueError('Output must be empty')
    out.mkdir(parents=True,exist_ok=True)
    series,cover=observations(cfg)
    training=(series.year<=cfg['train_last_year'])&(series.index>0)
    validation=series.year>cfg['train_last_year']
    if training.sum()<5 or validation.sum()<2:raise ValueError('Insufficient training or validation data')
    reference=series[series.year.isin(cfg['reference_years'])]
    capacity=float(reference['count'].mean())
    reference_cover=float(cover[cover.year.isin(cfg['reference_years'])].fraction.mean())
    if not np.isfinite(reference_cover):raise ValueError('Reference mussel cover missing')
    allowed=cover[cover.used_in_primary_fit_or_forecast]
    ct,cv=allowed.time.to_numpy(),allowed.fraction.to_numpy()
    t0=float(series.time.iloc[0]);n0=float(series['count'].iloc[0])
    rng=np.random.default_rng(cfg['seed'])
    fits={};metrics=[];trajectories=[];predictions=series.copy();optimizer=[];index_rows=[]
    common_starts=np.column_stack([rng.uniform(.03,2.,cfg['optimizer_starts']),rng.uniform(.05,4.,cfg['optimizer_starts']),rng.uniform(.05,8.,cfg['optimizer_starts'])])
    common_starts[0]=[.5,1.,1.]
    bounds=np.array([cfg['r_bounds'],cfg['heat_mortality_bounds'],cfg['competition_bounds']])
    for model,k in MODELS.items():
        def residual(theta):
            p=simulate(series.loc[training,'time'],n0,t0,theta,model,capacity,ct,cv,reference_cover,cfg)
            return np.log1p(p)-np.log1p(series.loc[training,'count'].to_numpy())
        trials=[]
        for start_id,start in enumerate(common_starts[:,:k]):
            fit=least_squares(residual,start,bounds=(bounds[:k,0],bounds[:k,1]),max_nfev=2000,
                              ftol=1e-10,xtol=1e-10,gtol=1e-10,x_scale='jac')
            loss=float(np.sum(fit.fun**2));trials.append((loss,fit))
            optimizer.append({'model':model,'start':start_id,'loss_training_log1p':loss,'success':fit.success,'nfev':fit.nfev,
                              **{name:float(fit.x[i]) for i,name in enumerate(['r','heat_mortality','competition'][:k])}})
        loss,fit=min(trials,key=lambda x:x[0]);theta=fit.x
        if not fit.success:raise RuntimeError(f'Optimizer did not converge for {model}')
        fits[model]={'parameter_names':['r','heat_mortality','competition'][:k],'values':theta.tolist(),
                     'training_log1p_sse':loss,'optimizer_success':bool(fit.success),'active_bounds':fit.active_mask.tolist(),
                     'jacobian_condition_number':float(np.linalg.cond(fit.jac)),
                     'uncertainty_note':'point estimates only; no confidence interval or causal identification claimed'}
        pred=simulate(series.time,n0,t0,theta,model,capacity,ct,cv,reference_cover,cfg)
        predictions[model]=pred
        for phase,mask in [('training',training),('validation',validation)]:
            metrics.append({'model':model,'phase':phase,**errors(series.loc[mask,'count'],pred[mask])})
        grid=np.unique(np.r_[np.linspace(t0,float(series.time.iloc[-1]),800),series.time])
        continuous=simulate(grid,n0,t0,theta,model,capacity,ct,cv,reference_cover,cfg)
        trajectories.extend({'model':model,'time':float(t),'predicted_count':float(n),'phase':'training' if t<cfg['train_last_year']+1 else 'validation'} for t,n in zip(grid,continuous))
        for year in [2016,2021]:
            assert len(series[series.year==year])==1
        n2016=float(pred[series.year.eq(2016)].item());n2021=float(pred[series.year.eq(2021)].item())
        index_rows.append({'model':model,'reference':capacity,'initial_2016':n2016,'endpoint_2021':n2021,
                           'R_2016_to_2021':orwin_wardle_recovery(abs(n2016-capacity),abs(n2021-capacity)) if model!='logistic' else np.nan,
                           'status':'defined' if model!='logistic' else 'no_disturbance_term; not a recovery test'})
    persistence=float(series.loc[series.year<=cfg['train_last_year'],'count'].iloc[-1])
    predictions['last_observation_benchmark']=np.where(validation,persistence,np.nan)
    metrics.append({'model':'last_observation_benchmark','phase':'validation',**errors(series.loc[validation,'count'],np.full(validation.sum(),persistence))})
    observed_initial=float(series.loc[series.year.eq(2016),'count'].iloc[0]);observed_endpoint=float(series.loc[series.year.eq(2021),'count'].iloc[0])
    index_rows.append({'model':'observed','reference':capacity,'initial_2016':observed_initial,'endpoint_2021':observed_endpoint,
                      'R_2016_to_2021':orwin_wardle_recovery(abs(observed_initial-capacity),abs(observed_endpoint-capacity)),
                      'status':'defined'})
    predictions['split']=np.where(validation,'validation',np.where(training,'training','fixed_initial_condition'))
    predictions.to_csv(out/'observed_vs_simulated.csv',index=False)
    pd.DataFrame(trajectories).to_csv(out/'continuous_simulations.csv',index=False)
    pd.DataFrame(metrics).to_csv(out/'metrics.csv',index=False)
    pd.DataFrame(optimizer).to_csv(out/'optimizer_starts.csv',index=False)
    pd.DataFrame(index_rows).to_csv(out/'recovery_indices.csv',index=False)
    cover.to_csv(out/'mussel_forcing_audit.csv',index=False)
    meta={'config':cfg,'capacity_from_pre_event_counts':capacity,'reference_mussel_fraction':reference_cover,
          'initial_date':str(series.date.iloc[0].date()),'initial_count':n0,'models':fits,
          'training_count_observations':int(training.sum()),'validation_count_observations':int(validation.sum()),
          'validation_counts_used_for_parameter_estimation':False,'future_cover_after_training_used':False,
          'trajectory_reset_to_later_observed_counts':False,'selection':'all predefined models reported; primary model fixed as heatwave_competition',
          'forcing_footprint':'mussel cover is from a separate site-level MARINe CBS grid, not the same38m2 kelp count plots; a proxy pressure',
          'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'source_sha256':{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in ['data/field_postelsia/postelsia_plots.csv','data/field_postelsia/mussel_percent_cover.csv']}}
    (out/'fit.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
    from .field_population_plots import render
    render(out)
    print(pd.DataFrame(metrics).to_string(index=False))
    print(pd.DataFrame(index_rows).to_string(index=False))


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',default='configs/field_population_fit.json')
    parser.add_argument('--output',default='results/field-population-fit')
    args=parser.parse_args();run(json.loads(Path(args.config).read_text()),Path(args.output))


if __name__=='__main__':main()
