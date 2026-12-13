"""Figures for each study. Pass a path to save; each function returns the figure
so it also shows up in a notebook."""

import matplotlib.pyplot as plt
import numpy as np


def _limits(ax, v_min, v_max, horizontal=True):
    for v in (v_min, v_max):
        (ax.axhline if horizontal else ax.axvline)(v, color="red", ls="--", lw=1)


def plot_hosting(df, caps, v_min, v_max, path=None):
    fig, ax = plt.subplots(figsize=(8, 5))
    for control, g in df.groupby("control"):
        line, = ax.plot(g["penetration_pct"], g["v_max"], marker="o", ms=3,
                        label=f"max voltage ({control})")
        if caps.get(control) is not None:
            ax.axvline(caps[control], color=line.get_color(), ls=":", lw=1)
            ax.annotate(f"{caps[control]:.0f}%", (caps[control], ax.get_ylim()[0]),
                        xytext=(3, 5), textcoords="offset points", color=line.get_color())
    _limits(ax, v_min, v_max)
    ax.set_xlabel("PV capacity (% of peak feeder load)")
    ax.set_ylabel("Highest bus voltage (p.u.)")
    ax.set_title("Hosting capacity: when does the feeder go over 1.05 p.u.?")
    ax.legend()
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig


def plot_heatmap(profiles, control, v_min, v_max, path=None):
    """Voltage at every bus (y) for every penetration level (x)."""
    keys = sorted(p for c, p in profiles if c == control)
    if not keys:
        return None
    grid = np.column_stack([profiles[(control, p)].values for p in keys])

    fig, ax = plt.subplots(figsize=(9, 6))
    # centre the colour scale on 1.0 so over and under voltage read differently
    span = max(abs(grid.max() - 1), abs(grid.min() - 1), v_max - 1)
    im = ax.imshow(grid, aspect="auto", origin="lower", cmap="RdBu_r",
                   vmin=1 - span, vmax=1 + span,
                   extent=[keys[0], keys[-1], -0.5, grid.shape[0] - 0.5])
    ax.contour(np.linspace(keys[0], keys[-1], len(keys)), np.arange(grid.shape[0]),
               grid, levels=[v_min, v_max], colors="k", linewidths=1)
    fig.colorbar(im, ax=ax, label="Voltage (p.u.)")
    ax.set_xlabel("PV capacity (% of peak feeder load)")
    ax.set_ylabel("Bus")
    ax.set_title(f"Bus voltages vs PV penetration ({control}); black lines = limits")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig


def plot_attack(df, v_min, v_max, title, path=None):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))

    # if the attack pushes voltage down, the interesting number is v_min
    metric = "v_max" if df["v_max"].max() - 1 >= 1 - df["v_min"].min() else "v_min"
    count = "buses_over" if metric == "v_max" else "buses_under"

    for selection, g in df.groupby("selection"):
        s = g.groupby("fraction")[metric]
        line, = ax1.plot(s.mean().index * 100, s.mean().values, marker="o", ms=3,
                         label=f"{selection} (mean)")
        if g["trial"].nunique() > 1:
            ax1.fill_between(s.min().index * 100, s.min().values, s.max().values,
                             color=line.get_color(), alpha=0.15, label=f"{selection} (range)")
        c = g.groupby("fraction")[count].mean()
        ax2.plot(c.index * 100, c.values, marker="o", ms=3, label=selection)

    _limits(ax1, v_min, v_max)
    ax1.set_xlabel("Inverters compromised (%)")
    ax1.set_ylabel(f"{'Highest' if metric == 'v_max' else 'Lowest'} bus voltage (p.u.)")
    ax1.legend()
    ax2.set_xlabel("Inverters compromised (%)")
    ax2.set_ylabel(f"Buses {'over' if metric == 'v_max' else 'under'} the limit")
    ax2.legend()
    fig.suptitle(title)
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig
