"""Orwin–Wardle-style recovery of a specified distance to a reference state.

The endpoint formula is literature-based. Using the existing maximum relative
species deviation as a community distance is our explicit extension.
"""
from __future__ import annotations
import numpy as np


def orwin_wardle_recovery(initial_distance, current_distance):
    """R=(D0-Dt)/(D0+Dt), bounded [-1,1]; no initial departure gives NaN.

    Distances must be finite and nonnegative. R=0 means unchanged departure,
    R=1 exact return, R<0 greater departure. It is not a recovery rate and
    requires an explicit endpoint/horizon and reference definition.
    """
    a,b=np.broadcast_arrays(np.asarray(initial_distance,dtype=float),np.asarray(current_distance,dtype=float))
    if not np.isfinite(a).all() or not np.isfinite(b).all() or (a<0).any() or (b<0).any():
        raise ValueError('Distances must be finite and nonnegative')
    scale=np.maximum(a,b)
    x=np.divide(a,scale,out=np.zeros_like(a),where=scale>0)
    y=np.divide(b,scale,out=np.zeros_like(b),where=scale>0)
    result=np.divide(x-y,x+y,out=np.full_like(a,np.nan),where=(a>0)&(x+y>0))
    return float(result) if result.ndim==0 else result


def relative_community_distance(control, treated, floor: float=1e-7):
    """Max_i |treated_i-control_i|/max(control_i,floor), species last.

    This distance already defines recovery in our simulation. It is NOT the
    original scalar-abundance distance of the soil index paper.
    """
    c=np.asarray(control,dtype=float);b=np.asarray(treated,dtype=float)
    if c.shape!=b.shape or c.ndim==0 or c.shape[-1]==0:
        raise ValueError('Matching, nonempty species axes required')
    if not np.isfinite(c).all() or not np.isfinite(b).all() or (c<0).any() or (b<0).any() or not np.isfinite(floor) or floor<=0:
        raise ValueError('Nonnegative finite states and positive floor required')
    return np.max(abs(b-c)/np.maximum(c,floor),axis=-1)
