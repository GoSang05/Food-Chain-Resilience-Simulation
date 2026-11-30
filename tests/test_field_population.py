import json
import numpy as np
import pytest
from scipy.integrate import solve_ivp
from foodweb import field_population as fp


def test_exact_logistic_step_matches_independent_ode_integration():
    n,a,b,dt=150.,.8,.004,2.3
    solution=solve_ivp(lambda t,y:a*y-b*y*y,(0,dt),[n],method='DOP853',rtol=1e-12,atol=1e-12)
    assert fp.exact_step(n,dt,a,b)==pytest.approx(solution.y[0,-1],rel=1e-10)
    assert fp.exact_step(fp.exact_step(n,1.,a,b),1.3,a,b)==pytest.approx(fp.exact_step(n,dt,a,b),rel=1e-12)


def test_zero_growth_zero_population_and_equilibrium():
    assert fp.exact_step(10,2,0,.1)==pytest.approx(10/3)
    assert fp.exact_step(0,2,1,.1)==0
    assert fp.exact_step(100,50,1,.01)==pytest.approx(100)
    with pytest.raises(ValueError):fp.exact_step(-1,1,1,.1)


def test_forcing_switches_integrated_at_their_boundaries():
    cfg={'heatwave_start':2014.,'heatwave_end':2017.}
    y=fp.simulate([2013,2014,2015,2017,2018],100,2013,[0,np.log(2)],'heatwave',100,[2000],[0],0,cfg)
    np.testing.assert_allclose(y,[100,100,50,12.5,12.5],rtol=1e-12)


def test_competition_is_piecewise_observed_excess():
    cfg={'heatwave_start':100.,'heatwave_end':101.}
    y=fp.simulate([0,1,2],100,0,[0,0,1],'heatwave_competition',100,[0,1],[.2,.8],0,cfg)
    np.testing.assert_allclose(y,[100,100*np.exp(-.2),100*np.exp(-1.)],rtol=1e-12)


def test_validation_counts_and_future_cover_cannot_change_fit_or_prediction(tmp_path,monkeypatch):
    from foodweb import field_population_plots
    cfg=json.loads((fp.ROOT/'configs/field_population_fit.json').read_text())|{'optimizer_starts':2}
    data,cover=fp.observations(cfg)
    monkeypatch.setattr(field_population_plots,'render',lambda out:None)
    monkeypatch.setattr(fp,'observations',lambda cfg:(data.copy(),cover.copy()))
    fp.run(cfg,tmp_path/'original')
    altered=data.copy();altered.loc[altered.year>cfg['train_last_year'],'count']*=100
    future=cover.copy();future.loc[future.year>cfg['train_last_year'],'fraction']=.001
    monkeypatch.setattr(fp,'observations',lambda cfg:(altered.copy(),future.copy()))
    fp.run(cfg,tmp_path/'altered')
    import pandas as pd
    a=pd.read_csv(tmp_path/'original/observed_vs_simulated.csv');b=pd.read_csv(tmp_path/'altered/observed_vs_simulated.csv')
    for model in fp.MODELS:
        np.testing.assert_array_equal(a[model],b[model])
        assert a[model].iloc[0]==data['count'].iloc[0]
    ja=json.loads((tmp_path/'original/fit.json').read_text());jb=json.loads((tmp_path/'altered/fit.json').read_text())
    assert ja['models']==jb['models']
