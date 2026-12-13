# How many hacked solar inverters does it take to break a feeder?

A power-flow study of rooftop solar on a distribution feeder, and what happens to voltages when an attacker takes over some of the inverters.

## The problem

Rooftop solar inverters are networked (vendor clouds, SunSpec Modbus) and some are reachable from the internet. Besides producing power, they control reactive power, one of the main ways a feeder keeps voltage in range.

One hacked inverter does nothing. An attacker controlling many at once could change their setpoints together and push voltages outside the normal band (0.95 to 1.05 p.u.), damaging customer equipment or tripping large numbers of inverters offline.

## How this fits into DER security research

Research on grid-edge DER security usually runs in three stages:

| Stage | Question | This project |
|---|---|---|
| Measurement | How many devices are exposed, and which ones? | Assumed: sweeps 0 to 100% compromised |
| Grid impact | What can an attacker do with them on a real feeder? | **This is what's modelled here** |
| Detection | How do you spot it and limit the damage? | Next step (see below) |

This project is a small version of the grid-impact stage. One working assumption is that some share of inverters is already compromised, which I sweep from 0 to 100% rather than trying to estimate. The measurement stage is what would pin that number down.

## Guiding Questions

1. **Hosting capacity:** how much solar can the feeder take before voltage goes over 1.05 p.u., with and without volt-var?
2. **Midday overvoltage attack:** what share of compromised inverters, injecting maximum reactive power, breaks the limit while the rest run volt-var?
3. **Evening undervoltage attack:** same, but absorbing reactive power to pull voltage below 0.95 p.u.

Attacks compare inverters picked at **random** (roughly, whatever is exposed) with the **weakest** ones: those furthest out electrically, where reactive power moves voltage the most.

## Approach and Key Assumptions

- **Feeder:** IEEE 33-bus test feeder (`pandapower.networks.case33bw()`), 12.66 kV, radial, about 3.7 MW peak load.
- **Solar:** one system per load bus, sized to that bus's peak load (100% penetration = PV capacity equals peak demand). Inverters are rated 10% above the panels to leave room for reactive power.
- **Volt-var:** honest inverters follow the IEEE 1547-2018 Category B curve (inject below 0.98 p.u., absorb above 1.02, up to 44% of rating), solved in a damped loop until setpoints settle.
- **Attack:** compromised inverters ignore volt-var and sit at maximum reactive power. Random picks are repeated 20 times per level.
- Each case is a single steady-state power flow.

## Results

**Hosting capacity** (30% demand, full sun)
- **130%** penetration without volt-var, **150%** with it.
- Bus 17 (end of the trunk) crosses 1.05 first, then the end of the long branch. Buses 18 to 21, next to the substation, barely move even at 300%.

**Midday overvoltage attack** (100% penetration)
- No limit broken even at 100% compromised. The feeder is well below its hosting limit, and at full sun inverters have little reactive headroom left.

**Evening undervoltage attack** (60% demand, 20% sun)
- Weakest inverters: voltage drops below 0.95 p.u. at **20%** compromised.
- Random: about **33%** on average, with the worst draws breaking at 20 to 30%.
- Compromising the last 20% (closest to the substation) adds almost nothing.

**Takeaways**
- Volt-var buys about 20 points of hosting capacity with no new equipment, but runs out once inverters hit their reactive limit.
- Which inverters are hacked matters as much as how many. A hacked inverter lowers voltage at another bus roughly in proportion to the wire their paths to the substation share, so inverters at the far end of long branches do the most damage.
- Evenings are riskier. An inverter's rating caps real and reactive power combined (S² = P² + Q²). At full sun, real power uses most of it, leaving about 0.46 of the panel rating for reactive power. At 20% sun it's about 1.08, so each hacked inverter can absorb more than twice as much reactive power and pull voltage down much harder.

## Running it

```bash
pip install -r requirements.txt
python run.py                                  # all scenarios -> results/, figures/
python run.py --scenario hosting_capacity      # one scenario
jupyter notebook notebooks/results.ipynb       # walkthrough with tables and charts
streamlit run app.py                           # sliders for demand, solar, attack size
```

Cases live in `config/scenarios.yaml`. Copy a block and change the numbers to add a new one.

```
config/scenarios.yaml   cases and parameters
src/grid.py             feeder and PV
src/inverter.py         volt-var curve, reactive power limit
src/simulate.py         one case: volt-var loop + attacker setpoints
src/scenarios.py        hosting and attack sweeps
src/plots.py            figures
```

## Limitations and next steps

- **Attacker reach is assumed.** Plug in real exposure data from measurement instead of a 0 to 100% sweep.
- **Attacker capability is assumed.** Check which setpoints are actually writable through exposed protocols.
- **One small test feeder** with no regulators, capacitor banks or realistic line ratings. Next: the CIGRE MV network in pandapower, checking line overloads too.
- **Snapshots only.** Next: a 24-hour time series with inverter trip settings.
- **Detection.** Honest volt-var inverters should have Q that matches their local voltage. Flag the ones that don't.
- Rerun the midday attack near the hosting limit (e.g. 140%), where volt-var is only just holding.