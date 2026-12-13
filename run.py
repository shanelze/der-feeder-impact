"""Run the studies in config/scenarios.yaml.

    python run.py                          # everything
    python run.py --scenario hosting_capacity
    python run.py --config my_cases.yaml
"""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # just saving files here, no windows
import matplotlib.pyplot as plt
import yaml

from src.plots import plot_attack, plot_heatmap, plot_hosting
from src.scenarios import hosting_capacity, run_attack, run_hosting

ROOT = Path(__file__).parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=ROOT / "config" / "scenarios.yaml")
    ap.add_argument("--scenario", default="all")
    args = ap.parse_args()

    cfg = yaml.safe_load(open(args.config))
    lim = cfg["limits"]
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "figures").mkdir(exist_ok=True)

    names = list(cfg["scenarios"]) if args.scenario == "all" else [args.scenario]
    for name in names:
        sc = cfg["scenarios"][name]
        print(f"\n== {name} ==")

        if sc["type"] == "hosting":
            df, profiles = run_hosting(cfg, sc)
            caps = hosting_capacity(df, lim["v_max"])
            for control, cap in caps.items():
                print(f"  hosting capacity ({control}): {cap}% of peak load")
            plot_hosting(df, caps, lim["v_min"], lim["v_max"], ROOT / "figures" / f"{name}.png")
            for control in sc["controls"]:
                plot_heatmap(profiles, control, lim["v_min"], lim["v_max"],
                             ROOT / "figures" / f"{name}_heatmap_{control}.png")

        elif sc["type"] == "attack":
            df = run_attack(cfg, sc)
            # print the first fraction where any trial breaks a limit
            df["violation"] = (df["buses_over"] + df["buses_under"]) > 0
            if df[df["fraction"] == 0]["violation"].any():
                print("  note: limits are already broken with no attack, lower the demand in the config")
            for selection, g in df.groupby("selection"):
                bad = g[g["violation"] & (g["fraction"] > 0)]["fraction"]
                first = f"{bad.min():.0%}" if len(bad) else "none in range"
                print(f"  first violation ({selection}): {first} compromised")
            plot_attack(df, lim["v_min"], lim["v_max"], name.replace("_", " "),
                        ROOT / "figures" / f"{name}.png")

        else:
            raise ValueError(f"unknown scenario type {sc['type']}")

        plt.close("all")
        df.to_csv(ROOT / "results" / f"{name}.csv", index=False)
        print(f"  saved results/{name}.csv and figures/{name}*.png")


if __name__ == "__main__":
    main()
