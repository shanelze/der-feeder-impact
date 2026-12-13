"""Building the feeder and adding rooftop PV."""

import pandapower as pp
import pandapower.networks as pn

FEEDERS = {
    "case33bw": pn.case33bw,
}


def build_feeder(name="case33bw", load_scaling=1.0):
    if name not in FEEDERS:
        raise ValueError(f"unknown feeder '{name}', options are {list(FEEDERS)}")
    net = FEEDERS[name]()
    net.load["scaling"] = load_scaling
    return net


def add_rooftop_pv(net, penetration_pct, oversize=1.1, pv_output=1.0):
    """Put one PV system at every load bus.

    Each one is sized in proportion to the peak load at its bus, so
    penetration_pct=100 means total PV capacity equals peak feeder demand.
    pv_output is how much of that capacity is actually generating (1.0 = full sun).
    """
    peak_by_bus = net.load.groupby("bus")["p_mw"].sum()
    for bus, p_load in peak_by_bus.items():
        rated = penetration_pct / 100 * p_load
        pp.create_sgen(
            net,
            bus=bus,
            p_mw=rated * pv_output,
            q_mvar=0.0,
            sn_mva=rated * oversize,
            type="PV",
            name=f"pv_{bus}",
        )
    return net
