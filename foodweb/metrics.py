"""Operational stability metrics, always relative to the paired control."""
from __future__ import annotations
import numpy as np
from .model import Model, Trajectory
from .networks import Array


def shannon(b: Array) -> float:
    """Biomass-based Shannon entropy (nats); not species richness."""
    p = b[b > 0] / b.sum() if b.sum() else np.array([])
    return float(-np.sum(p * np.log(p)))


def baseline_status(model: Model, tr: Trajectory, cfg: dict) -> dict:
    tail = tr.biomass[tr.time >= tr.time[-1] - cfg["baseline_window"]]
    half = len(tail) // 2
    drift = float(np.max(abs(tail[:half].mean(0) - tail[half:].mean(0)) /
                         np.maximum(tail.mean(0), cfg["extinction_threshold"])))
    speed = float(np.max(abs(model.rhs(0, tr.biomass[-1])) /
                         np.maximum(tr.biomass[-1], cfg["extinction_threshold"])))
    coexist = not tr.extinctions and bool((tail > cfg["extinction_threshold"]).all())
    equilibrium = speed < cfg["equilibrium_tolerance"]
    accepted = coexist and (equilibrium or drift < cfg["baseline_drift_tolerance"])
    return {"accepted": accepted, "coexist": coexist, "baseline_drift": drift,
            "relative_speed": speed, "baseline_regime": "equilibrium" if equilibrium else "bounded_non_equilibrium",
            "reason": "accepted" if accepted else ("pre_disturbance_extinction" if not coexist else "nonstationary_baseline")}


def jacobian(model: Model, b: Array) -> Array:
    """Realized community matrix d(dB_i/dt)/dB_j, units inverse time."""
    h = 1e-6 * np.maximum(b, 0.01)
    return np.column_stack([(model.rhs(0, b + np.eye(len(b))[i] * h[i]) -
                            model.rhs(0, b - np.eye(len(b))[i] * h[i])) / (2 * h[i]) for i in range(len(b))])


def local_eigenvalue(model: Model, b: Array) -> float:
    """Largest real eigenvalue; equilibrium interpretation only near equilibrium."""
    return float(np.linalg.eigvals(jacobian(model, b)).real.max())


def compare(control: Trajectory, treated: Trajectory, target: int, cfg: dict) -> dict:
    if not np.array_equal(control.time, treated.time):
        raise ValueError("Control and treatment grids differ")
    c, b, t = control.biomass, treated.biomass, treated.time
    eps = cfg["extinction_threshold"]
    deviation = np.max(abs(b - c) / np.maximum(c, eps), axis=1)
    inside = deviation <= cfg["recovery_tolerance"]
    # Recovery must persist through end of observation, for at least dwell time.
    last_outside = np.flatnonzero(~inside)
    first = int(last_outside[-1] + 1) if len(last_outside) else 0
    recovered = first < len(t) and t[-1] - t[first] >= cfg["recovery_dwell"]
    recovery = float(t[first]) if recovered else np.nan
    control_dead = c[-1] <= eps
    treatment_dead = b[-1] <= eps
    secondary = treatment_dead & (~control_dead)
    secondary[target] = False
    total_drop = np.maximum(0, (c.sum(1) - b.sum(1)) / np.maximum(c.sum(1), eps))
    species_drop = np.maximum(0, (c - b) / np.maximum(c, eps))
    return {"recovery_time": recovery, "recovered": bool(recovered), "censor_time": float(t[-1]),
            "max_total_decline": float(total_drop.max()), "resistance": float(1 - total_drop.max()),
            "max_species_decline": float(species_drop.max()),
            "survival_fraction": float((~treatment_dead).mean()),
            "secondary_extinctions": int(secondary.sum()),
            "secondary_extinction_fraction": float(secondary.sum() / (len(secondary) - 1)),
            "control_extinctions": int(control_dead.sum()), "target_extinct": bool(treatment_dead[target]),
            "richness_before": int((c[0] > eps).sum()), "richness_after": int((~treatment_dead).sum()),
            "shannon_before": shannon(c[0]), "shannon_after": shannon(b[-1]),
            "shannon_control_final": shannon(c[-1]), "final_total_biomass": float(b[-1].sum()),
            "final_control_biomass": float(c[-1].sum()), "peak_relative_deviation": float(deviation.max())}
