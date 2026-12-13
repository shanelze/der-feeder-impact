"""The two kinds of study: hosting capacity sweeps and attack sweeps."""

import numpy as np
import pandas as pd
from pandapower.powerflow import LoadflowNotConverged

from .grid import add_rooftop_pv, build_feeder
from .simulate import solve, summarize


def _steps(spec):
    """Turn {start, stop, step} into a list, inclusive of stop."""
    if isinstance(spec, (int, float)):
        return [spec]
    n = int(round((spec["stop"] - spec["start"]) / spec["step"]))
    return [round(spec["start"] + i * spec["step"], 6) for i in range(n + 1)]


def _make_net(cfg, sc, penetration):
    net = build_feeder(cfg["feeder"], sc["load_scaling"])
    add_rooftop_pv(net, penetration, cfg["inverter"]["oversize"], sc.get("pv_output", 1.0))
    return net


def _solver_kwargs(cfg):
    s = cfg["solver"]
    return dict(curve=cfg["inverter"]["volt_var"], max_iter=s["max_iter"],
                damping=s["damping"], tol_mvar=s["tol_mvar"])


def run_hosting(cfg, sc):
    """Sweep PV penetration for each control mode.

    Returns a results table and the voltage at every bus for every case
    (used for the heatmap).
    """
    lim = cfg["limits"]
    rows, profiles = [], {}

    for control in sc["controls"]:
        for pen in _steps(sc["penetration_pct"]):
            net = _make_net(cfg, sc, pen)
            try:
                solve(net, control=control, **_solver_kwargs(cfg))
            except LoadflowNotConverged:
                print(f"  no convergence at {pen}% ({control}), skipping")
                continue
            rows.append({"control": control, "penetration_pct": pen,
                         **summarize(net, lim["v_min"], lim["v_max"])})
            profiles[(control, pen)] = net.res_bus["vm_pu"].copy()

    return pd.DataFrame(rows), profiles


def hosting_capacity(df, v_max):
    """Highest penetration with no bus over the limit, per control mode."""
    out = {}
    for control, g in df.groupby("control"):
        ok = g[g["v_max"] <= v_max]["penetration_pct"]
        out[control] = ok.max() if len(ok) else None
    return out


def _weakest_order(cfg, sc):
    """Inverters sorted from electrically furthest to closest to the substation.

    Uses the voltage drop at full demand with the PV switched off: the lower
    the voltage, the further out the bus, and the more a change in reactive
    power there moves the voltage. (Can't use the midday case for this, because
    the PV flips the profile and the far end ends up highest.)
    """
    net = _make_net(cfg, {**sc, "load_scaling": 1.0}, sc["penetration_pct"])
    net.sgen["p_mw"] = 0.0
    solve(net, control="none", **_solver_kwargs(cfg))
    v = net.res_bus.loc[net.sgen["bus"], "vm_pu"].values
    return list(net.sgen.index[np.argsort(v)])


def run_attack(cfg, sc):
    """Sweep the share of compromised inverters.

    Honest inverters always run volt-var here, since that's the defended case.
    """
    lim = cfg["limits"]
    rng = np.random.default_rng(sc.get("seed", 0))
    rows = []

    base = _make_net(cfg, sc, sc["penetration_pct"])
    all_inv = list(base.sgen.index)
    n_inv = len(all_inv)
    weakest = _weakest_order(cfg, sc)

    for selection in sc["selection"]:
        for frac in _steps(sc["fractions"]):
            k = int(round(frac * n_inv))
            trials = sc.get("trials", 1) if selection == "random" else 1
            for t in range(trials):
                if selection == "random":
                    chosen = list(rng.choice(all_inv, size=k, replace=False))
                else:
                    chosen = weakest[:k]

                net = _make_net(cfg, sc, sc["penetration_pct"])
                try:
                    solve(net, control="volt_var", compromised=chosen,
                          attack_mode=sc["attack_mode"], **_solver_kwargs(cfg))
                except LoadflowNotConverged:
                    print(f"  no convergence: {selection}, {frac:.0%}, trial {t}")
                    continue
                rows.append({"selection": selection, "fraction": frac, "n_compromised": k,
                             "trial": t, **summarize(net, lim["v_min"], lim["v_max"])})

    return pd.DataFrame(rows)
