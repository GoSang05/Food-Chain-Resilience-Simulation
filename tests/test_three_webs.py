import numpy as np
import pytest
from foodweb.three_webs import allocation, scenario
from foodweb.omnivory_motif import motif
from foodweb.experiments import load_config


def test_same_six_links_different_strengths_fixed_physiology():
    cfg=load_config('configs/three_webs.json')
    models=[scenario(cfg,x,17) for x in [None,0,.985]]
    assert [(m.weights>0).sum() for m in models]==[3,6,6]
    np.testing.assert_array_equal(models[1].weights>0,models[2].weights>0)
    for field in ['growth','capacity','metabolism','ingestion','half_saturation','efficiency','self_limitation','mass']:
        for other in models[1:]:np.testing.assert_array_equal(getattr(models[0],field),getattr(other,field))
    for m in models:
        np.testing.assert_allclose(m.weights.sum(1),[0,1,1,1])
        saturated=np.full(4,1e9)
        np.testing.assert_allclose(m.flux(saturated).sum(1),m.ingestion*saturated,rtol=1e-7)


def test_vanishing_added_weights_continuously_approach_chain():
    cfg=load_config('configs/three_webs.json')
    a=scenario(cfg,None,1);b=scenario(cfg,1-1e-8,1)
    np.testing.assert_allclose(a.rhs(0,np.array([.8,.2,.1,.05])),b.rhs(0,np.array([.8,.2,.1,.05])),atol=1e-8)
    assert (b.weights>0).sum()==6


@pytest.mark.parametrize('bad',[1,1.1,-.1,float('nan')])
def test_invalid_concentration(bad):
    with pytest.raises(ValueError):allocation(4,bad)


def test_motif_uses_one_flux_for_each_transfer():
    m=motif(.9);m.growth[:]=0;m.metabolism[:]=0
    assert abs(m.rhs(0,np.array([.8,.2,.3])).sum())<1e-12
    with pytest.raises(ValueError):motif(-.1)
