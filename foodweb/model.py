"""Biomass-conserving trophic transfers with assimilation losses and allometry."""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.integrate import solve_ivp
from .networks import Array, preferences


@dataclass
class Model:
    weights: Array
    basal: Array
    growth: Array
    capacity: Array
    metabolism: Array
    ingestion: Array
    efficiency: Array
    half_saturation: Array
    self_limitation: Array
    mass: Array

    def flux(self, biomass: Array) -> Array:
        """Q_ij: biomass removed from prey j by consumer i per unit time."""
        b = np.maximum(biomass, 0)
        available = self.weights * b[None, :]
        return (b * self.ingestion / (self.half_saturation + available.sum(axis=1)))[:, None] * available

    def rhs(self, time: float, biomass: Array) -> Array:
        b = np.maximum(biomass, 0)
        q = self.flux(b)
        return (self.basal * self.growth * b * (1 - b / self.capacity)
                - self.metabolism * b - self.self_limitation * b**2
                + self.efficiency * q.sum(axis=1) - q.sum(axis=0))


def make_model(a: Array, settings: dict, rng: np.random.Generator,
               mode: str = "balanced", jitter: float = 0.0) -> Model:
    """All numerical defaults are illustrative assumptions, not fitted paper values."""
    n = len(a)
    basal = a.sum(axis=1) == 0
    # Fixed species identities across networks: adding links must not alter q_i.
    # Rank increases with size; realized trophic level is measured separately.
    mass = settings["mass_ratio"] ** np.arange(n, dtype=float)
    scale = mass ** settings["allometric_exponent"]
    noise = rng.lognormal(0, jitter, (4, n))
    return Model(preferences(a, mode), basal,
                 settings["growth"] * noise[0], np.full(n, settings["capacity"]),
                 settings["metabolism"] * scale * (~basal) * noise[1],
                 settings["ingestion"] * scale * (~basal) * noise[2],
                 np.full(n, settings["efficiency"]), np.full(n, settings["half_saturation"]),
                 settings["consumer_self_limitation"] * (~basal) * noise[3], mass)


@dataclass
class Trajectory:
    time: Array
    biomass: Array  # time x species
    extinctions: dict[int, float]
    evaluations: int


def integrate(model: Model, initial: Array, duration: float, cfg: dict) -> Trajectory:
    """Integrate with terminal extinction events and absorbing zero boundaries.

    Dense output is evaluated only inside each event-bounded segment. Restarting
    after removal prevents numerical resurrection and arbitrary negative clipping.
    """
    initial = np.asarray(initial, dtype=float)
    if initial.shape != model.basal.shape or not np.isfinite(initial).all() or (initial < 0).any():
        raise ValueError("Invalid initial biomass")
    if duration <= 0 or cfg["sample_step"] <= 0:
        raise ValueError("Duration and sample step must be positive")
    if np.max(initial) >= cfg["biomass_ceiling"]:
        raise RuntimeError("Initial biomass reaches biomass ceiling")
    times = np.linspace(0, duration, int(np.ceil(duration / cfg["sample_step"])) + 1)
    out = np.full((len(times), len(initial)), np.nan)
    b = initial.copy()
    eps = cfg["extinction_threshold"]
    dead = b <= eps
    b[dead] = 0
    extinct = {int(i): 0.0 for i in np.flatnonzero(dead)}
    start, evaluations = 0.0, 0
    out[0] = b
    while start < duration:
        active = np.flatnonzero(~dead)
        if not len(active):
            out[times >= start] = 0
            break
        events = []
        for i in active:
            def event(t, y, index=i):
                return y[index] - eps
            event.terminal, event.direction = True, -1
            events.append(event)
        def ceiling(t, y):
            return cfg["biomass_ceiling"] - np.max(y)
        ceiling.terminal, ceiling.direction = True, -1
        events.append(ceiling)
        sol = solve_ivp(model.rhs, (start, duration), b, method="DOP853", dense_output=True,
                        rtol=cfg["rtol"], atol=cfg["atol"], max_step=cfg["max_step"], events=events)
        evaluations += sol.nfev
        if not sol.success:
            raise RuntimeError(sol.message)
        end = sol.t[-1]
        mask = (times > start) & (times <= end)
        values = sol.sol(times[mask]).T if mask.any() else np.empty((0, len(b)))
        if values.size and (not np.isfinite(values).all() or values.min() < -10 * cfg["atol"]):
            raise RuntimeError("Nonfinite or materially negative integration result")
        out[mask] = np.maximum(values, 0)
        if len(sol.t_events[-1]):
            raise RuntimeError("Biomass ceiling reached; diagnose parameter/model instability")
        if end >= duration:
            break
        b = sol.y[:, -1].copy()
        newly_dead = (~dead) & (b <= eps * (1 + 1e-6))
        if not newly_dead.any():
            raise RuntimeError("Extinction event made no progress")
        for i in np.flatnonzero(newly_dead):
            extinct[int(i)] = float(end)
        dead |= newly_dead
        b[dead] = 0
        start = end
    if not np.isfinite(out).all():
        raise RuntimeError("Incomplete integration output")
    return Trajectory(times, out, extinct, evaluations)
