"""Original-PDF topology audit and generalized agent model invariants."""
import json
from pathlib import Path
import numpy as np
from fire_abm.australia import weights,execute,NAMES,FULL,PRIMARY
C=json.loads((Path(__file__).parents[1]/'fire_abm/config_australia.json').read_text())

def test_original_diagram_and_nested_pruning():
 full=weights(True,4.);small=weights(False,4.)
 assert full.shape==(7,10) and (full>0).sum()==14 and (small>0).sum()==7
 assert np.all((small>0)<=(full>0))
 np.testing.assert_allclose(full.sum(1),1);np.testing.assert_allclose(small.sum(1),1)
 assert FULL['possum']==['eucalyptus','understory']
 assert FULL['insect']==['understory','ground']
 assert full[0,NAMES.index('ground')]==0
 assert full[NAMES.index('dingo'),NAMES.index('insect')]==0

def test_generalized_counts_control_pair_and_allowed_diets():
 c=C|{'ticks':100,'ignite_tick':50,'size':15,'fire_radius':3,'initial_counts':[8,12,12,18,3,3,3]}
 co=execute(c,39,False,False);tr=execute(c,39,False,True)
 np.testing.assert_array_equal(co[0][:50],tr[0][:50])
 assert tr[0].shape==(101,10) and (tr[0]>=0).all()
 w=weights(False,4.)
 forbidden=np.where(w[:,:7]==0)
 assert tr[2][:,forbidden[0],forbidden[1]].sum()==0
 assert tr[3][-1,1]<=29
 assert tr[0][0,7:].sum()<=225

def test_zero_population_absorbing():
 c=C|{'ticks':70,'ignite_tick':999,'size':12,'initial_counts':[8,12,12,18,0,3,3]}
 tr=execute(c,45,True,False)
 assert (tr[0][:,4]==0).all()

def test_invalid_trait_array_rejected_before_numba():
 import pytest
 for c in [C|{'food_gain':[1,2]},C|{'capture_prob':2},C|{'own_prey_preference':0}]:
  with pytest.raises(ValueError):execute(c,1,False,False)
