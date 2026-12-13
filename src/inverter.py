"""Inverter reactive power: the volt-var curve and the capability limit."""

import numpy as np


def q_limit(sn_mva, p_mw):
    """Max reactive power left over once active power is taken out of the kVA rating."""
    sn = np.asarray(sn_mva, dtype=float)
    p = np.asarray(p_mw, dtype=float)
    return np.sqrt(np.maximum(sn**2 - p**2, 0.0))


def volt_var_q(v_pu, sn_mva, p_mw, curve):
    """Reactive power each inverter wants at its local voltage.

    Piecewise linear: inject below v2, nothing between v2 and v3, absorb above v3.
    np.interp holds the end values flat outside v1..v4, which is what we want.
    """
    vs = [curve["v1"], curve["v2"], curve["v3"], curve["v4"]]
    qs = [curve["q1"], 0.0, 0.0, curve["q4"]]
    q = np.interp(v_pu, vs, qs) * np.asarray(sn_mva, dtype=float)

    # can't ask for more than the inverter has left after real power
    lim = q_limit(sn_mva, p_mw)
    return np.clip(q, -lim, lim)
