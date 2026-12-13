"""Interactive version: streamlit run app.py

Change the conditions with the sliders and see the voltage along the feeder.
"""

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
import yaml
from pandapower.powerflow import LoadflowNotConverged

from src.grid import add_rooftop_pv, build_feeder
from src.scenarios import _weakest_order
from src.simulate import solve, summarize

cfg = yaml.safe_load(open("config/scenarios.yaml"))
lim = cfg["limits"]

st.title("Rooftop PV and compromised inverters on a distribution feeder")
st.caption("IEEE 33-bus test feeder, pandapower power flow")

with st.sidebar:
    st.header("Conditions")
    load_scaling = st.slider("Demand (% of peak)", 10, 100, 30, 5) / 100
    penetration = st.slider("PV capacity (% of peak load)", 0, 300, 100, 10)
    pv_output = st.slider("PV output (% of rated)", 0, 100, 100, 5) / 100
    control = st.radio("Honest inverters", ["volt_var", "none"])

    st.header("Attack")
    frac = st.slider("Inverters compromised (%)", 0, 100, 0, 5) / 100
    attack_mode = st.radio("Attacker setpoint", ["max_q_injection", "max_q_absorption"])
    selection = st.radio("Which inverters", ["weakest", "random"])
    seed = st.number_input("Random seed", value=42, step=1)

sc = {"load_scaling": load_scaling, "pv_output": pv_output, "penetration_pct": penetration}
net = build_feeder(cfg["feeder"], load_scaling)
add_rooftop_pv(net, penetration, cfg["inverter"]["oversize"], pv_output)

k = int(round(frac * len(net.sgen)))
if selection == "weakest":
    chosen = _weakest_order(cfg, sc)[:k]
else:
    chosen = list(np.random.default_rng(int(seed)).choice(net.sgen.index, size=k, replace=False))

try:
    solve(net, control=control, curve=cfg["inverter"]["volt_var"], compromised=chosen,
          attack_mode=attack_mode, max_iter=cfg["solver"]["max_iter"],
          damping=cfg["solver"]["damping"], tol_mvar=cfg["solver"]["tol_mvar"])
except LoadflowNotConverged:
    st.error("Power flow didn't converge for these settings. Try less extreme values.")
    st.stop()

s = summarize(net, lim["v_min"], lim["v_max"])
c1, c2, c3, c4 = st.columns(4)
c1.metric("Max voltage", f"{s['v_max']:.3f} p.u.")
c2.metric("Min voltage", f"{s['v_min']:.3f} p.u.")
c3.metric("Buses out of limits", s["buses_over"] + s["buses_under"])
c4.metric("Compromised", f"{k} of {len(net.sgen)}")

vm = net.res_bus["vm_pu"]
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(vm.index, vm.values, marker="o", ms=3, label="bus voltage")
hit = net.sgen.loc[chosen, "bus"] if chosen else []
if len(hit):
    ax.scatter(hit, vm.loc[hit], color="black", zorder=3, label="compromised inverter")
for v in (lim["v_min"], lim["v_max"]):
    ax.axhline(v, color="red", ls="--", lw=1)
ax.set_xlabel("Bus (0 = substation)")
ax.set_ylabel("Voltage (p.u.)")
ax.legend()
st.pyplot(fig)

with st.expander("Inverter setpoints"):
    st.dataframe(net.sgen[["bus", "p_mw", "q_mvar", "sn_mva"]].round(4))
