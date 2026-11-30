"""Paired A/B/C experiments; no outcome-dependent parameter tuning or resampling."""
from __future__ import annotations
import copy
import json
import platform
import subprocess
from pathlib import Path
import importlib.metadata
import numpy as np
import pandas as pd
from scipy.stats import t as student_t
from .networks import generate, describe, target_species
from .model import make_model, integrate
from .metrics import baseline_status, local_eigenvalue, compare, jacobian


def load_config(path: str | Path) -> dict:
    path = Path(path)
    cfg = json.loads(path.read_text())
    if "extends" in cfg:
        base = load_config(path.parent / cfg.pop("extends"))
        base.update(cfg)
        cfg = base
    validate_config(cfg)
    return cfg


def validate_config(c: dict) -> None:
    for key in ("species", "replicates"):
        if isinstance(c[key], bool) or not isinstance(c[key], int) or c[key] < (3 if key == "species" else 1):
            raise ValueError(f"Invalid {key}")
    for key in ("burn_in", "horizon", "sample_step", "extinction_threshold", "recovery_tolerance", "recovery_dwell", "baseline_window", "rtol", "atol", "max_step", "biomass_ceiling"):
        if not np.isfinite(c[key]) or c[key] <= 0:
            raise ValueError(f"Invalid {key}")
    if c["baseline_window"] > c["burn_in"] or c["baseline_window"] < 4 * c["sample_step"]:
        raise ValueError("Baseline window must fit burn-in and contain at least four intervals")
    if c["recovery_dwell"] >= c["horizon"]:
        raise ValueError("Recovery dwell must be shorter than horizon")
    if not c["disturbances"] or any(not np.isfinite(x) or not 0 <= x <= 1 for x in c["disturbances"]):
        raise ValueError("Disturbances must be fractions between zero and one")
    if not 0 <= c["model"]["efficiency"] <= 1:
        raise ValueError("Assimilation efficiency outside [0,1]")
    for k, v in c["model"].items():
        if not np.isfinite(v) or (k != "allometric_exponent" and v < 0):
            raise ValueError(f"Invalid model parameter {k}")
    if min(c["model"][k] for k in ("capacity", "half_saturation", "mass_ratio")) <= 0:
        raise ValueError("Capacity, half saturation and mass ratio must be positive")


def summarize(results: pd.DataFrame) -> pd.DataFrame:
    """Independent replicate-level Student-t CIs; recovery conditional on recovery."""
    records = []
    keys = ["experiment", "kind", "mode", "role", "disturbance"]
    for group, frame in results.groupby(keys, dropna=False):
        for metric in ["recovery_time", "recovered", "resistance", "max_total_decline", "secondary_extinction_fraction", "survival_fraction"]:
            values = frame[metric].dropna().astype(float).to_numpy()
            n = len(values)
            mean = float(values.mean()) if n else np.nan
            width = float(student_t.ppf(.975, n - 1) * values.std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan
            records.append(dict(zip(keys, group)) | {"metric": metric, "n": n, "trials": len(frame),
                           "mean": mean, "ci_lower": mean - width, "ci_upper": mean + width,
                           "ci_method": "Student-t; descriptive; proportions may exceed [0,1]"})
    return pd.DataFrame(records)


def run(cfg: dict, destination: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Save every candidate, model, seed, control, perturbation and failure."""
    validate_config(cfg)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "trajectories").mkdir(exist_ok=True)
    (destination / "models").mkdir(exist_ok=True)
    (destination / "config.json").write_text(json.dumps(cfg, indent=2))
    version = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
    metadata = {"python": platform.python_version(), "git_commit": version.stdout.strip(),
                "git_dirty": bool(subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout),
                "packages": {p: importlib.metadata.version(p) for p in ["numpy", "scipy", "networkx", "matplotlib", "pandas"]}}
    (destination / "metadata.json").write_text(json.dumps(metadata, indent=2))
    results, baselines, numerical, interactions, species_metrics = [], [], [], [], []
    master = np.random.SeedSequence(cfg["seed"])
    seeds = iter(master.generate_state(cfg["replicates"] * 4, dtype=np.uint32))
    for rep in range(cfg["replicates"]):
        parameter_seed = int(np.random.SeedSequence([cfg["seed"], rep, 999]).generate_state(1)[0])
        for kind in ["chain", "sparse", "medium", "dense"]:
            seed = int(next(seeds))
            a = generate(cfg["species"], kind, cfg["connectance"].get(kind, 0), np.random.default_rng(seed), cfg["generator"])
            try:
                description = describe(a)
            except np.linalg.LinAlgError:
                baselines.append({"baseline_id": f"{kind}-{rep}", "replicate": rep, "kind": kind,
                                  "seed": seed, "accepted": False, "reason": "undefined_trophic_levels"})
                continue
            for mode in (["balanced", "specialist"] if kind == "medium" else ["balanced"]):
                ident = f"{kind}-{rep}-{mode}"
                model = make_model(a, cfg["model"], np.random.default_rng(parameter_seed), mode, cfg["parameter_jitter"])
                w = model.weights[model.weights > 0]
                base_record = {"baseline_id": ident, "replicate": rep, "kind": kind, "mode": mode, "seed": seed, "parameter_seed": parameter_seed,
                               **description, "weight_mean": float(w.mean()) if len(w) else 0,
                               "weight_sd": float(w.std()) if len(w) else 0,
                               "diet_concentration": float(np.mean(np.sum(model.weights[~model.basal]**2, axis=1))) if (~model.basal).any() else 0}
                np.savez_compressed(destination / "models" / f"{ident}.npz", adjacency=a, **model.__dict__)
                try:
                    burn = integrate(model, np.full(len(a), 0.2), cfg["burn_in"], cfg)
                    status = baseline_status(model, burn, cfg)
                    base_record.update(status)
                    base_record["local_max_real_eigenvalue"] = local_eigenvalue(model, burn.biomass[-1]) if status["accepted"] and status["baseline_regime"] == "equilibrium" else np.nan
                    np.savez_compressed(destination / "trajectories" / f"{ident}-burn.npz", time=burn.time, biomass=burn.biomass)
                    if not status["accepted"]:
                        baselines.append(base_record)
                        print(ident, status["reason"], flush=True)
                        continue
                    control = integrate(model, burn.biomass[-1], cfg["horizon"], cfg)
                    flux = model.flux(burn.biomass[-1])
                    community = jacobian(model, burn.biomass[-1])
                    for i in range(len(a)):
                        for j in range(len(a)):
                            interactions.append({"baseline_id": ident, "consumer_or_row": i, "prey_or_column": j,
                                                 "diet_weight": model.weights[i, j], "feeding_flux": flux[i, j],
                                                 "jacobian_entry": community[i, j]})
                    np.savez_compressed(destination / "trajectories" / f"{ident}-control.npz", time=control.time, biomass=control.biomass)
                    baselines.append(base_record)
                    tasks = []
                    if mode == "balanced":
                        tasks.append(("A", "intermediate"))
                    if kind == "medium":
                        tasks.append(("B", "intermediate"))
                        if mode == "balanced":
                            tasks.extend(("C", role) for role in ["producer", "intermediate", "top"])
                    cache = {}
                    for experiment, role in tasks:
                        target = target_species(a, role)
                        if target is None:
                            continue  # explicit target availability in baseline table below
                        for strength in cfg["disturbances"]:
                            key = (target, strength)
                            trial_id = f"{ident}-s{target}-d{strength:g}"
                            if key not in cache:
                                initial = burn.biomass[-1].copy()
                                initial[target] *= 1 - strength
                                tr = integrate(model, initial, cfg["horizon"], cfg)
                                cache[key] = compare(control, tr, target, cfg)
                                for s in range(len(a)):
                                    species_metrics.append({"trial_id": trial_id, "species": s,
                                        "before": float(control.biomass[0, s]), "after": float(tr.biomass[-1, s]),
                                        "control_final": float(control.biomass[-1, s]),
                                        "max_control_relative_decline": float(np.maximum(0, (control.biomass[:, s] - tr.biomass[:, s]) / np.maximum(control.biomass[:, s], cfg["extinction_threshold"])).max()),
                                        "extinction_time": tr.extinctions.get(s, np.nan)})
                                np.savez_compressed(destination / "trajectories" / f"{trial_id}.npz", time=tr.time, biomass=tr.biomass, control=control.biomass)
                                if strength == max(cfg["disturbances"]) and role == "intermediate" and rep == 0:
                                    tight = copy.deepcopy(cfg)
                                    tight.update(rtol=cfg["rtol"] / 10, atol=cfg["atol"] / 10, max_step=cfg["max_step"] / 2)
                                    checked = integrate(model, initial, cfg["horizon"], tight)
                                    error = float(np.max(abs(tr.biomass - checked.biomass)))
                                    numerical.append({"trial_id": trial_id, "max_absolute_biomass_error": error,
                                                      "same_extinct_species": set(tr.extinctions) == set(checked.extinctions),
                                                      "passed": error < 1e-4 and set(tr.extinctions) == set(checked.extinctions)})
                            results.append({**base_record, "trial_id": trial_id, "experiment": experiment, "role": role,
                                            "target": target, "disturbance": strength, **cache[key]})
                    baselines[-1].update({f"target_{role}": target_species(a, role) for role in ["producer", "intermediate", "top"]})
                    print(ident, "accepted", flush=True)
                except (RuntimeError, ValueError, FloatingPointError) as exc:
                    # A partially completed candidate must not contaminate summaries.
                    results[:] = [r for r in results if r['baseline_id'] != ident]
                    baselines[:] = [r for r in baselines if r['baseline_id'] != ident]
                    interactions[:] = [r for r in interactions if r['baseline_id'] != ident]
                    species_metrics[:] = [r for r in species_metrics if not r['trial_id'].startswith(ident + '-')]
                    numerical[:] = [r for r in numerical if not r['trial_id'].startswith(ident + '-')]
                    failure = base_record | {"accepted": False, "reason": "numerical_or_model_failure", "error": str(exc)}
                    baselines.append(failure)
                    print(ident, str(exc), flush=True)
    frames = pd.DataFrame(results), pd.DataFrame(baselines)
    frames[0].to_csv(destination / "results.csv", index=False)
    frames[1].to_csv(destination / "baselines.csv", index=False)
    pd.DataFrame(numerical, columns=["trial_id", "max_absolute_biomass_error", "same_extinct_species", "passed"]).to_csv(destination / "numerical_checks.csv", index=False)
    pd.DataFrame(interactions).to_csv(destination / "interactions.csv", index=False)
    pd.DataFrame(species_metrics).to_csv(destination / "species_metrics.csv", index=False)
    if len(frames[0]):
        summarize(frames[0]).to_csv(destination / "summary.csv", index=False)
        paired_differences(frames[0]).to_csv(destination / "paired_B.csv", index=False)
    return frames


def paired_differences(results: pd.DataFrame) -> pd.DataFrame:
    """B: specialist minus balanced, matched by replicate and pulse strength."""
    b = results[results.experiment == 'B']
    rows = []
    for strength, frame in b.groupby('disturbance'):
        for metric in ['recovery_time', 'resistance', 'secondary_extinction_fraction']:
            pivot = frame.pivot(index='replicate', columns='mode', values=metric)
            if not {'specialist', 'balanced'} <= set(pivot.columns):
                continue
            delta = (pivot.specialist - pivot.balanced).dropna()
            n = len(delta)
            mean = delta.mean() if n else np.nan
            width = student_t.ppf(.975, n-1) * delta.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan
            rows.append({'disturbance': strength, 'metric': metric, 'paired_n': n,
                         'specialist_minus_balanced': mean, 'ci_lower': mean-width, 'ci_upper': mean+width})
    return pd.DataFrame(rows)
