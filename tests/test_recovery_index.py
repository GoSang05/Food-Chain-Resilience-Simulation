import numpy as np
import pytest
from foodweb.recovery_index import orwin_wardle_recovery,relative_community_distance


def test_observed_abundance_example_and_interpretation():
    # Reference100; immediately20; later80 -> distances80 and20, score0.6.
    assert orwin_wardle_recovery(80,20)==pytest.approx(.6)
    assert orwin_wardle_recovery(80,0)==1
    assert orwin_wardle_recovery(80,80)==0
    assert orwin_wardle_recovery(80,160)==pytest.approx(-1/3)
    assert np.isnan(orwin_wardle_recovery(0,0))
    assert np.isnan(orwin_wardle_recovery(0,5))


def test_unit_invariance_bounds_and_array_support():
    a=np.array([1,80,1e300]);b=np.array([2,20,1e300])
    score=orwin_wardle_recovery(a,b)
    np.testing.assert_allclose(score,[-1/3,.6,0])
    np.testing.assert_allclose(orwin_wardle_recovery(80000,20000),orwin_wardle_recovery(80,20))
    assert ((score>=-1)&(score<=1)).all()


@pytest.mark.parametrize('bad',[-1,float('nan'),float('inf')])
def test_invalid_distance(bad):
    with pytest.raises(ValueError):orwin_wardle_recovery(1,bad)


def test_community_extension_detects_small_species_and_common_scale():
    c=np.array([100.,1.]);b=np.array([100.,.2])
    assert relative_community_distance(c,b)==pytest.approx(.8)
    assert relative_community_distance(c*10,b*10)==pytest.approx(.8)
    assert relative_community_distance(c,c)==0
    with pytest.raises(ValueError):relative_community_distance(c,np.array([1.]))
    with pytest.raises(ValueError):relative_community_distance(c,np.array([100.,-1.]))
