"""Running one power flow case, with optional volt-var and compromised inverters."""

import numpy as np
import pandapower as pp

from .inverter import q_limit, volt_var_q

ATTACK_MODES = ("max_q_injection", "max_q_absorption")


def solve(net, control="none", curve=None, compromised=(), attack_mode="max_q_injection",
          max_iter=50, damping=0.5, tol_mvar=1e-4):
    """Run the power flow and return the solved net.

    control: "none" (honest inverters at q=0) or "volt_var"
    compromised: sgen indices the attacker controls. They ignore volt-var and
                 sit at a fixed setpoint given by attack_mode.
    """
    if attack_mode not in ATTACK_MODES:
        raise ValueError(f"attack_mode must be one of {ATTACK_MODES}")

    sg = net.sgen
    compromised = [i for i in sg.index if i in set(compromised)]
    honest = [i for i in sg.index if i not in set(compromised)]

    # attacker setpoints don't depend on voltage, so set them once
    if compromised:
        lim = q_limit(sg.loc[compromised, "sn_mva"], sg.loc[compromised, "p_mw"])
        sign = 1.0 if attack_mode == "max_q_injection" else -1.0
        net.sgen.loc[compromised, "q_mvar"] = sign * lim

    net.sgen.loc[honest, "q_mvar"] = 0.0
    pp.runpp(net)

    if control != "volt_var" or not honest:
        return net

    # Volt-var: each honest inverter looks at its own bus voltage and adjusts.
    # Changing q changes the voltages, so loop until it settles. Damping stops
    # it from bouncing back and forth.
    buses = sg.loc[honest, "bus"].values
    sn = sg.loc[honest, "sn_mva"].values
    p = sg.loc[honest, "p_mw"].values

    for _ in range(max_iter):
        v = net.res_bus.loc[buses, "vm_pu"].values
        target = volt_var_q(v, sn, p, curve)
        old = net.sgen.loc[honest, "q_mvar"].values
        new = old + damping * (target - old)
        net.sgen.loc[honest, "q_mvar"] = new
        pp.runpp(net)
        if np.max(np.abs(new - old)) < tol_mvar:
            break

    return net


def summarize(net, v_min=0.95, v_max=1.05):
    vm = net.res_bus["vm_pu"]
    return {
        "v_max": vm.max(),
        "v_min": vm.min(),
        "bus_v_max": int(vm.idxmax()),
        "bus_v_min": int(vm.idxmin()),
        "buses_over": int((vm > v_max).sum()),
        "buses_under": int((vm < v_min).sum()),
        "pv_p_mw": net.sgen["p_mw"].sum(),
        "pv_q_mvar": net.sgen["q_mvar"].sum(),
        "losses_mw": net.res_line["pl_mw"].sum(),
    }
