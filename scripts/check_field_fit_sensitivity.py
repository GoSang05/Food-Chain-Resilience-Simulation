"""Training-only bound sensitivity; never replaces the predefined primary fit."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from foodweb.field_population import observations,simulate,errors


def main():
    out=ROOT/'results/field-population-fit'
    meta=json.loads((out/'fit.json').read_text());cfg=meta['config'];series,cover=observations(cfg)
    train=(series.year<=cfg['train_last_year'])&(series.index>0);test=series.year>cfg['train_last_year']
    allowed=cover[cover.used_in_primary_fit_or_forecast]
    def pred(theta):return simulate(series.time,meta['initial_count'],series.time.iloc[0],theta,'heatwave_competition',meta['capacity_from_pre_event_counts'],allowed.time,allowed.fraction,meta['reference_mussel_fraction'],cfg)
    def residual(theta):return np.log1p(pred(theta)[train])-np.log1p(series.loc[train,'count'].to_numpy())
    rows=[];original=np.array(meta['models']['heatwave_competition']['values'])
    for cap in [5.,10.,20.,40.,100.]:
        starts=[np.minimum(original,[2.99,9.99,cap*.999]),np.array([.5,1.,min(1.,cap/2)])]
        fits=[least_squares(residual,x,bounds=([.001,0,0],[3,10,cap]),max_nfev=2000,ftol=1e-10,xtol=1e-10,gtol=1e-10,x_scale='jac') for x in starts]
        fit=min(fits,key=lambda f:np.sum(f.fun**2));p=pred(fit.x)
        rows.append({'competition_cap':cap,'r':fit.x[0],'heat_mortality':fit.x[1],'competition':fit.x[2],
                     'training_log1p_sse':float(np.sum(fit.fun**2)),'r_at_upper_bound':fit.active_mask[0]==1,'c_at_upper_bound':fit.active_mask[2]==1,
                     **{f'validation_{k}':v for k,v in errors(series.loc[test,'count'],p[test]).items()},
                     **{f'prediction_{int(year)}':float(value) for year,value in zip(series.loc[test,'year'],p[test])}})
    pd.DataFrame(rows).to_csv(out/'bound_sensitivity.csv',index=False)
    print(pd.DataFrame(rows).to_string(index=False))


if __name__=='__main__':main()
