"""Matrices use A[predator, prey]; visual arrows point from prey to predator."""
from __future__ import annotations

import networkx as nx
import numpy as np
from numpy.typing import NDArray

Array = NDArray[np.float64]


def preferences(adjacency: Array, mode: str = "balanced") -> Array:
    """Unit row sums keep total ingestion capacity independent of degree."""
    if mode not in {"balanced", "specialist"}:
        raise ValueError("Unknown preference mode")
    w = np.zeros_like(adjacency, dtype=float)
    for i, row in enumerate(adjacency):
        prey = np.flatnonzero(row)
        if len(prey):
            w[i, prey] = 1 / len(prey)
            if mode == "specialist" and len(prey) > 1:
                w[i, prey] = 0.1 / (len(prey) - 1)
                w[i, prey[0]] = 0.9  # fixed lowest-index prey; no outcome selection
    return w


def trophic_levels(adjacency: Array) -> Array:
    """Diet-averaged structural TL; raises for closed consumer-only cycles."""
    levels = np.linalg.solve(np.eye(len(adjacency)) - preferences(adjacency), np.ones(len(adjacency)))
    if not np.isfinite(levels).all() or np.any(levels < 1 - 1e-8):
        raise np.linalg.LinAlgError("Undefined trophic levels")
    return levels


def niche_web(n: int, connectance: float, rng: np.random.Generator) -> Array:
    """Williams–Martinez niche construction, with self-links removed (variant).

    n_i ~ U(0,1), x_i ~ Beta(1, 1/(2C)-1), range=n_i*x_i,
    centre ~ U(range/2, n_i). C is a generating parameter, not an exact L/S².
    """
    if not 0 < connectance < 0.5:
        raise ValueError("Niche connectance must be between 0 and 0.5")
    niche = np.sort(rng.uniform(size=n))
    width = niche * rng.beta(1, 1 / (2 * connectance) - 1, n)
    centre = rng.uniform(width / 2, niche)
    a = ((niche[None, :] >= (centre - width / 2)[:, None]) &
         (niche[None, :] <= (centre + width / 2)[:, None])).astype(float)
    np.fill_diagonal(a, 0)
    return a


def generate(n: int, kind: str, connectance: float, rng: np.random.Generator,
             generator: str = "cascade") -> Array:
    """Chain backbone plus sampled acyclic links, or independent niche samples."""
    if n < 3:
        raise ValueError("At least three species required")
    if kind == "chain":
        return np.eye(n, k=-1)
    if generator == "niche":
        return niche_web(n, connectance, rng)
    if generator != "cascade":
        raise ValueError("generator must be cascade or niche")
    target = int(np.floor(connectance * n * n + 0.5))
    if not n - 1 <= target <= n * (n - 1) // 2:
        raise ValueError("Cascade connectance incompatible with chain backbone and acyclicity")
    a = np.eye(n, k=-1)
    candidates = [(i, j) for i in range(n) for j in range(i - 1)]
    for k in rng.choice(len(candidates), target - (n - 1), replace=False):
        a[candidates[k]] = 1
    return a


def describe(a: Array) -> dict:
    tl = trophic_levels(a)
    g = nx.from_numpy_array(a.T, create_using=nx.DiGraph)
    return {"species": len(a), "links": int(a.sum()), "connectance": float(a.mean()),
            "basal_count": int((a.sum(axis=1) == 0).sum()),
            "top_count": int((a.sum(axis=0) == 0).sum()),
            "max_trophic_level": float(tl.max()),
            "weakly_connected": nx.is_weakly_connected(g)}


def target_species(a: Array, role: str) -> int | None:
    basal = a.sum(axis=1) == 0
    top = (~basal) & (a.sum(axis=0) == 0)
    candidates = np.flatnonzero({"producer": basal, "intermediate": (~basal) & (~top), "top": top}[role])
    if not len(candidates):
        return None
    tl = trophic_levels(a)
    if role == "intermediate":
        return int(candidates[np.argmin(abs(tl[candidates] - (1 + tl.max()) / 2))])
    return int(candidates[0])
