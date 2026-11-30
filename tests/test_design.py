import numpy as np
import pytest
from foodweb.networks import generate, preferences, trophic_levels, niche_web, target_species
from foodweb.model import Trajectory
from foodweb.metrics import compare
from foodweb.experiments import load_config, validate_config


def test_chain_orientation_trophic_levels_and_roles():
    a = generate(4, 'chain', 0, np.random.default_rng(1))
    np.testing.assert_allclose(trophic_levels(a), [1, 2, 3, 4])
    assert a.sum() == 3
    assert target_species(a, 'producer') == 0
    assert target_species(a, 'top') == 3


def test_exact_links_and_normalization():
    for mode in ['balanced', 'specialist']:
        for kind, c in [('sparse', .25), ('medium', .3125), ('dense', .375)]:
            a = generate(4, kind, c, np.random.default_rng(1))
            assert a.mean() == c
            w = preferences(a, mode)
            np.testing.assert_allclose(w.sum(1)[1:], 1)
            assert np.all(w[a == 0] == 0)


def test_generation_reproducible():
    np.testing.assert_array_equal(niche_web(30, .15, np.random.default_rng(4)), niche_web(30, .15, np.random.default_rng(4)))
    assert np.diag(niche_web(20, .2, np.random.default_rng(4))).sum() == 0
    with pytest.raises(ValueError): niche_web(5, .6, np.random.default_rng(1))
    with pytest.raises(ValueError): generate(4, 'dense', .9, np.random.default_rng(1))
    with pytest.raises(np.linalg.LinAlgError): trophic_levels(np.array([[0., 1.], [1., 0.]]))


def trajectory(b):
    return Trajectory(np.arange(len(b), dtype=float), np.asarray(b, dtype=float), {}, 0)


def test_identical_oscillations_are_not_disturbance_effect():
    cfg = load_config('configs/default.json') | {'recovery_dwell': 10}
    b = np.column_stack([1 + .3 * np.sin(np.arange(200)), np.ones(200)])
    m = compare(trajectory(b), trajectory(b), 0, cfg)
    assert m['recovery_time'] == 0
    assert m['max_total_decline'] == 0


def test_nonrecovery_is_nan_and_control_extinctions_excluded():
    cfg = load_config('configs/default.json') | {'recovery_dwell': 5}
    c = np.ones((20, 4)); b = c.copy()
    c[-1, 3] = 0
    b[:, 0] = 0; b[:, 1] = 0; b[-1, 3] = 0
    m = compare(trajectory(c), trajectory(b), 0, cfg)
    assert not m['recovered'] and np.isnan(m['recovery_time'])
    assert m['secondary_extinctions'] == 1
    assert m['control_extinctions'] == 1


def test_recovery_requires_dwell_and_no_later_departure():
    cfg = load_config('configs/default.json') | {'recovery_dwell': 5}
    c = np.ones((20, 2)); b = c.copy(); b[0] = .2; b[-2] = .2
    assert not compare(trajectory(c), trajectory(b), 0, cfg)['recovered']
    b[-2] = 1
    assert compare(trajectory(c), trajectory(b), 0, cfg)['recovery_time'] == 1


@pytest.mark.parametrize('key,value', [('replicates', 0), ('disturbances', [1.2]), ('sample_step', -1), ('species', 2), ('rtol', float('nan'))])
def test_invalid_config(key, value):
    cfg = load_config('configs/default.json'); cfg[key] = value
    with pytest.raises(ValueError): validate_config(cfg)
