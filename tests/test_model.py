import copy
import numpy as np
import pytest
from foodweb.model import make_model, integrate
from foodweb.metrics import jacobian
from foodweb.experiments import load_config


@pytest.fixture
def cfg():
    return load_config('configs/default.json')


def model(cfg, a=None):
    return make_model(np.eye(3, k=-1) if a is None else a, cfg['model'], np.random.default_rng(1))


def test_logistic_against_analytic(cfg):
    m = model(cfg, np.zeros((3, 3)))
    b = np.array([.1, .3, .5])
    tr = integrate(m, b, 10, cfg)
    expected = 1 / (1 + (1 / b - 1) * np.exp(-10))
    np.testing.assert_allclose(tr.biomass[-1], expected, rtol=1e-7)
    np.testing.assert_allclose(jacobian(m, np.ones(3)), -np.eye(3), atol=1e-7)


def test_energy_accounting_and_assimilation(cfg):
    m = model(cfg)
    m.growth[:] = 0; m.metabolism[:] = 0; m.self_limitation[:] = 0
    b = np.array([.3, .2, .1])
    q = m.flux(b)
    assert m.rhs(0, b).sum() == pytest.approx(-((1 - m.efficiency) * q.sum(1)).sum())
    m.efficiency[:] = 1
    assert m.rhs(0, b).sum() == pytest.approx(0, abs=1e-14)


def test_single_prey_holling_and_saturation(cfg):
    m = model(cfg)
    b = np.array([.3, .2, .1])
    assert m.flux(b)[1, 0] == pytest.approx(b[1] * m.ingestion[1] * b[0] / (m.half_saturation[1] + b[0]))
    a = np.tril(np.ones((3, 3)), -1)
    m = model(cfg, a)
    b = np.full(3, 1e8)
    np.testing.assert_allclose(m.flux(b).sum(1), b * m.ingestion, rtol=1e-7)


def test_zero_boundary_and_no_resurrection(cfg):
    m = model(cfg)
    b = np.array([0., .2, 0.])
    assert m.rhs(0, b)[0] == 0
    assert np.all(m.flux(b) == 0)
    tr = integrate(m, b, 100, cfg)
    assert (tr.biomass[:, [0, 2]] == 0).all()
    assert (tr.biomass >= 0).all()


def test_exact_metabolic_decay_and_extinction_event(cfg):
    m = model(cfg)
    m.self_limitation[:] = 0
    tr = integrate(m, np.array([0., .01, 0.]), 1, cfg)
    assert tr.biomass[-1, 1] == pytest.approx(.01 * np.exp(-m.metabolism[1]), rel=1e-8)
    tr = integrate(m, np.array([0., .01, 0.]), 300, cfg)
    expected = np.log(.01 / cfg['extinction_threshold']) / m.metabolism[1]
    assert tr.extinctions[1] == pytest.approx(expected, rel=1e-7)
    assert tr.biomass[-1, 1] == 0


def test_extinction_before_first_output_and_all_zero(cfg):
    m = model(cfg)
    tr = integrate(m, np.array([0., cfg['extinction_threshold'] * 1.01, 0.]), 10, cfg)
    assert 0 < tr.extinctions[1] < cfg['sample_step']
    assert (tr.biomass[1:] == 0).all()
    assert (integrate(m, np.zeros(3), 10, cfg).biomass == 0).all()


def test_growth_ceiling_is_failure(cfg):
    c = cfg | {'biomass_ceiling': .6}
    with pytest.raises(RuntimeError, match='ceiling'):
        integrate(model(cfg, np.zeros((3, 3))), np.full(3, .5), 10, c)


@pytest.mark.parametrize('b', [[-.1, .2, .3], [float('nan'), .2, .3], [.1, .2]])
def test_bad_initial_conditions(cfg, b):
    with pytest.raises(ValueError):
        integrate(model(cfg), np.array(b), 10, cfg)


def test_b_preferences_preserve_physiology(cfg):
    a = np.tril(np.ones((4, 4)), -1)
    balanced = make_model(a, cfg['model'], np.random.default_rng(4), 'balanced', .05)
    specialist = make_model(a, cfg['model'], np.random.default_rng(4), 'specialist', .05)
    for field in ['ingestion', 'metabolism', 'mass', 'growth', 'self_limitation']:
        np.testing.assert_array_equal(getattr(balanced, field), getattr(specialist, field))
    assert not np.array_equal(balanced.weights, specialist.weights)


def test_adding_links_does_not_increase_ingestion_capacity(cfg):
    chain = make_model(np.eye(4, k=-1), cfg['model'], np.random.default_rng(1), jitter=.05)
    dense = make_model(np.tril(np.ones((4, 4)), -1), cfg['model'], np.random.default_rng(1), jitter=.05)
    np.testing.assert_array_equal(chain.ingestion, dense.ingestion)
    np.testing.assert_array_equal(chain.metabolism, dense.metabolism)
