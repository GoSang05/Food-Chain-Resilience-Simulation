"""Meaningful invariant checks for synchronous spread and matched experiments."""
import json
from pathlib import Path
import numpy as np
from fire_abm.model import ignite_step
from fire_abm.run import execute,compare

CFG=json.loads((Path(__file__).parents[1]/'fire_abm/config.json').read_text())

def test_fire_bounded_synchronous_and_refractory():
 g=np.ones((4,4),dtype=bool);b=np.zeros_like(g);b[0,0]=True
 r=np.zeros((4,4),dtype=np.int64);u=np.zeros((4,4,9))
 out=ignite_step(g,b,r,u,1.,1.)
 assert out.sum()==3 and not out[3,3] and not out[2,2] and not out[0,0]
 r[1,1]=2
 assert ignite_step(g,b,r,u,1.,1.).sum()==2
 assert ignite_step(g,b,r,np.ones_like(u),0.,0.).sum()==0

def test_sham_exact_and_diets_obey_topology():
 c=CFG|{'ticks':90,'ignite_tick':500,'size':15,'initial_counts':[20,20,4,4]}
 a=execute(c,173,False,False);b=execute(c,173,False,True)
 for x,y in zip(a[:4],b[:4]):np.testing.assert_array_equal(x,y)
 assert a[2][:,2,1].sum()==0 and a[2][:,3,0].sum()==0
 assert (a[0]>=0).all() and a[0].dtype.kind=='i'
 # Predators cannot eat more than one prey per updating individual per step.
 assert np.all(a[2].sum(axis=(1,2))[1:]<=a[0][:-1,2:4].sum(axis=1))

def test_prefire_pair_and_no_immigration():
 c=CFG|{'ticks':80,'ignite_tick':40,'size':15,'initial_counts':[20,20,0,0]}
 a=execute(c,918,True,False);b=execute(c,918,True,True)
 np.testing.assert_array_equal(a[0][:40],b[0][:40])
 assert not b[0][:,2:4].any()
 assert (b[3][:,0]>=0).all() and b[4]>=40

def test_recovery_censoring_and_no_effect():
 c=CFG|{'ignite_tick':210,'smooth_window':1,'recovery_dwell':30}
 ctrl=np.full((500,5),100)
 treated=ctrl.copy();treated[210:300]=20
 m,_=compare(ctrl,treated,220,c)
 assert m['recovered'] and m['recovery_time']==79
 treated[300:]=20
 m,_=compare(ctrl,treated,220,c)
 assert not m['recovered'] and np.isnan(m['recovery_time'])
 m,_=compare(ctrl,ctrl,220,c)
 assert m['recovery_status']=='no_detectable_departure' and np.isnan(m['recovery_time'])
 ctrl[400:,2]=0
 m,_=compare(ctrl,treated,220,c)
 assert m['recovery_status']=='control_not_persistent'

def test_grass_regrowth_waits_full_thirty_frames():
 c=CFG|{'ticks':35,'ignite_tick':500,'size':1,'grass_fraction':1.,'initial_counts':[1,0,0,0],
        'move_cost':0.,'birth_prob':[0.,0.,0.,0.]}
 trace=execute(c,5,False,False)[0]
 assert trace[0,4]==1 and (trace[1:31,4]==0).all() and trace[31,4]==1

def test_invalid_config_fails_before_compiled_allocation():
 import pytest
 for c in [CFG|{'capacity_guard':2},CFG|{'size':0},CFG|{'spread_bare':2.}]:
  with pytest.raises(ValueError):execute(c,1,False,False)
