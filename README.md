# How many hacked solar inverters does it take to break a feeder?

A small power-flow study of rooftop PV on a distribution feeder, and what happens to voltages when some of the inverters are taken over by an attacker.

## The problem

More and more rooftop solar, batteries and EV chargers sit at the edge of the grid. Their inverters are networked, often through vendor clouds or protocols like SunSpec Modbus, and some of them are reachable from the internet. Inverters don't just produce power: they also follow setpoints for reactive power, which is one of the main ways a distribution feeder keeps its voltage in range.

So if someone controls enough inverters at once, they could change those setpoints together and push voltages outside the normal band (0.95 to 1.05 p.u.). That can trip equipment, damage customer devices, or force the operator to curtail solar.

This project asks three questions on a standard test feeder:

1. **Hosting capacity.** How much rooftop PV can the feeder take before voltages go too high, with and without volt-var control?
2. **Overvoltage attack.** On a sunny, low-demand day, what share of inverters does an attacker need to push some bus over 1.05 p.u. while the rest of the fleet is trying to hold voltage down?
3. **Undervoltage attack.** In the evening, with high demand and little sun, can compromised inverters drag voltages below 0.95 p.u. by absorbing reactive power?

It also compares an attacker who picks inverters at **random** (roughly what you'd get from scanning for whatever is exposed) with one who targets the inverters **furthest out** on the feeder, where a change in reactive power moves voltage the most.

## Approach

- **Feeder:** IEEE 33-bus test feeder (Baran & Wu), loaded with `pandapower.networks.case33bw()`. 12.66 kV, radial, about 3.7 MW of peak load.
- **PV:** one rooftop system at every load bus, sized in proportion to that bus's peak load. "100% penetration" means total PV capacity equals peak feeder demand. Inverters are rated 10% above the panels so they have room for reactive power.
- **Volt-var:** honest inverters follow the IEEE 1547-2018 Category B default curve: inject reactive power below 0.98 p.u., absorb above 1.02 p.u., up to 44% of rating. Since each inverter reacts to its own voltage and that changes everyone else's, the power flow is rerun in a damped loop until the setpoints settle.
- **Attack:** compromised inverters ignore volt-var and sit at their maximum reactive power, either injecting (pushes voltage up) or absorbing (pulls it down). Random selections are repeated 20 times per level to show the spread.
- Each case is a single steady-state snapshot (one power flow), not a time series.

## Project layout

```
config/scenarios.yaml   all the cases and parameters, edit this to try new ones
src/grid.py             builds the feeder and adds PV
src/inverter.py         volt-var curve and inverter reactive power limit
src/simulate.py         runs one case (volt-var loop + attacker setpoints)
src/scenarios.py        hosting capacity and attack sweeps
src/plots.py            figures
run.py                  runs the scenarios, saves results/ and figures/
app.py                  interactive version (streamlit)
notebooks/results.ipynb same studies with tables and charts inline
```

## Running it

```bash
pip install -r requirements.txt

python run.py                                   # all scenarios
python run.py --scenario hosting_capacity       # just one

streamlit run app.py                            # sliders for demand, PV, attack size
jupyter notebook notebooks/results.ipynb        # walkthrough with tables and charts
```

To try a new case, copy one of the blocks in `config/scenarios.yaml`, give it a new name and change the numbers, for example a lower demand level, a different volt-var curve, or 200% penetration.

## Results

<!-- Fill these in after running. Keep the numbers to what run.py prints. -->

**Hosting capacity** (`figures/hosting_capacity.png`)

- Without volt-var, the first bus goes over 1.05 p.u. at about ___% penetration.
- With volt-var, it's about ___%.
- The first bus to go over is bus ___, which is ___.

**Overvoltage attack at 100% penetration** (`figures/attack_midday_overvoltage.png`)

- Targeting the furthest inverters: first violation at ___% compromised.
- Random inverters: first violation at ___% compromised (on average ___).

**Undervoltage attack** (`figures/attack_evening_undervoltage.png`)

- ___

**What I took from it**

- ___

## Limitations

- One small test feeder. Real feeders have voltage regulators, capacitor banks and tap-changing transformers, none of which are modelled here, and they would fight back against an attack.
- Steady state only. No dynamics, no inverter ride-through or trip settings, no protection.
- The 33-bus case has no realistic line ratings, so I only look at voltage, not line overloading.
- Inverters are idealised: instant response, exact volt-var curve, no measurement error.
- The attacker model is simple (fixed maximum setpoints). A smarter attacker could time changes or target specific buses.

## Next steps

- Move to a feeder with real line ratings (e.g. the CIGRE MV network in pandapower) and check thermal overloads too.
- Run a 24-hour time series with load and solar profiles instead of single snapshots.
- Add a voltage regulator and see how much it raises the number of inverters needed.
- Detection: honest volt-var inverters should have reactive power that matches their local voltage. Flag inverters whose setpoints don't fit the curve.
