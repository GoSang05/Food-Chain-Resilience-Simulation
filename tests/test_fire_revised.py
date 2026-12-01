"""Revision invariants; fixed new ecological rules, unchanged recovery definition."""
import json
from pathlib import Path
import numpy as np
from fire_abm.revise import execute
C=json.loads((Path(__file__).parents[1]/'fire_abm/config_v2.json').read_text())

def test_perimeter_niches_and_prefire_matching():
 c=C|{'size':15,'ticks':120,'ignite_tick':60,'fire_radius':3,'initial_counts':[20,20,5,5]}
 a=execute(c,317,False,False);b=execute(c,317,False,True)
 np.testing.assert_array_equal(a[0][:60],b[0][:60])
 assert np.all(b[0][:,4]==b[0][:,5]+b[0][:,6])
 assert (b[0]>=0).all() and b[0].dtype.kind=='i'
 assert b[3][-1,1]<=sum(dx*dx+dy*dy<=9 for dx in range(-3,4) for dy in range(-3,4))
 assert a[2][:,2,1].sum()==0 and a[2][:,3,0].sum()==0

def test_capture_failure_and_absorbing_extinction():
 c=C|{'ticks':70,'size':12,'ignite_tick':1000,'capture_prob':0.,'initial_counts':[20,20,3,0]}
 a=execute(c,11,True,False)
 assert a[2].sum()==0 and (a[0][:,3]==0).all()

def test_no_ignition_sham_exact():
 c=C|{'ticks':90,'size':12,'ignite_tick':1000,'initial_counts':[20,20,4,4]}
 a=execute(c,91,True,False);b=execute(c,91,True,True)
 for x,y in zip(a[:4],b[:4]):np.testing.assert_array_equal(x,y)
