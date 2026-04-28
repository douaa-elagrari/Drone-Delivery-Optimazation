"""
Drone Delivery Optimization - Visualization
============================================
Generates route maps, energy charts, SA convergence plots.
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from typing import List, Dict
from drone_model import Customer, Drone, Depot, NoFlyZone, route_energy
from heuristics import Solution, total_energy

COLORS = ["#E63946","#2196F3","#4CAF50","#FF9800","#9C27B0","#00BCD4","#F44336","#8BC34A"]


def plot_routes(solution: Solution, customers: List[Customer], depot: Depot,
                no_fly_zones: List[NoFlyZone], drones: List[Drone],
                title: str = "Drone Delivery Routes", save_path: str = None):

    fig, ax = plt.subplots(figsize=(10, 10), facecolor="#0d1117")
    ax.set_facecolor("#0d1117")

    # Grid
    ax.grid(True, color="#1e2a38", linewidth=0.5, linestyle="--")

    # No-fly zones
    for i, nfz in enumerate(no_fly_zones):
        circle = patches.Circle((nfz.cx, nfz.cy), nfz.radius,
                                  color="#FF5252", alpha=0.15, zorder=2)
        edge   = patches.Circle((nfz.cx, nfz.cy), nfz.radius,
                                  fill=False, edgecolor="#FF5252", linewidth=1.5,
                                  linestyle="--", zorder=3)
        ax.add_patch(circle)
        ax.add_patch(edge)
        ax.text(nfz.cx, nfz.cy, "NFZ", color="#FF5252", fontsize=7,
                ha="center", va="center", alpha=0.8)

    drone_map = {d.id: d for d in drones}

    # Routes
    for idx, (did, route) in enumerate(solution.items()):
        if not route:
            continue
        color = COLORS[idx % len(COLORS)]
        pts = [depot.position()] + [c.position() for c in route] + [depot.position()]
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=color, linewidth=2, zorder=4, alpha=0.85,
                solid_capstyle="round", solid_joinstyle="round")

        # Arrows for direction
        for k in range(len(pts)-1):
            mx = (pts[k][0]+pts[k+1][0])/2
            my = (pts[k][1]+pts[k+1][1])/2
            dx = pts[k+1][0]-pts[k][0]
            dy = pts[k+1][1]-pts[k][1]
            ax.annotate("", xy=(mx+dx*0.01, my+dy*0.01),
                         xytext=(mx-dx*0.01, my-dy*0.01),
                         arrowprops=dict(arrowstyle="->", color=color, lw=1.2))

        # Customer markers
        for c in route:
            ax.scatter(c.x, c.y, color=color, s=80, zorder=6, edgecolors="white", linewidth=0.8)
            ax.text(c.x+60, c.y+60, str(c.id), color="white", fontsize=7, zorder=7)

        e = route_energy(route, depot, drone_map[did])
        ax.plot([], [], color=color, linewidth=3,
                label=f"Drone {did} ({len(route)} stops, {e:.1f} Wh)")

    # Depot
    ax.scatter(depot.x, depot.y, color="#FFD700", s=300, zorder=8,
               marker="*", edgecolors="white", linewidth=1)
    ax.text(depot.x+80, depot.y+80, "DEPOT", color="#FFD700", fontsize=9,
            fontweight="bold", zorder=9)

    # Priority customers (larger marker)
    for c in customers:
        if c.priority == 2:
            ax.scatter(c.x, c.y, s=180, marker="D", color="none",
                       edgecolors="#FF9800", linewidth=1.5, zorder=7)

    ax.set_title(title, color="white", fontsize=14, fontweight="bold", pad=12)
    ax.tick_params(colors="gray")
    for spine in ax.spines.values():
        spine.set_edgecolor("#1e2a38")
    legend = ax.legend(loc="upper left", framealpha=0.2, labelcolor="white",
                       facecolor="#0d1117", edgecolor="#1e2a38", fontsize=8)

    total_e = total_energy(solution, drones, depot)
    ax.set_xlabel("X (metres)", color="gray", fontsize=10)
    ax.set_ylabel("Y (metres)", color="gray", fontsize=10)
    fig.text(0.5, 0.01, f"Total Energy: {total_e:.2f} Wh  |  Drones: {len(drones)}  |  Customers: {len(customers)}",
             ha="center", color="#aaa", fontsize=9)

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
        print(f"Route map saved: {save_path}")
    plt.close()


def plot_energy_comparison(results: Dict[str, float], save_path: str = None):
    """Bar chart comparing total energy across methods."""
    fig, ax = plt.subplots(figsize=(8, 5), facecolor="#0d1117")
    ax.set_facecolor("#0d1117")

    methods = list(results.keys())
    energies = list(results.values())
    colors_bar = [COLORS[i % len(COLORS)] for i in range(len(methods))]

    bars = ax.bar(methods, energies, color=colors_bar, width=0.5, zorder=3)
    ax.grid(axis="y", color="#1e2a38", linestyle="--", zorder=0)

    for bar, val in zip(bars, energies):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                f"{val:.2f} Wh", ha="center", color="white", fontsize=10, fontweight="bold")

    ax.set_title("Energy Consumption by Method", color="white", fontsize=13, fontweight="bold")
    ax.set_ylabel("Total Energy (Wh)", color="gray")
    ax.tick_params(colors="white")
    for spine in ax.spines.values():
        spine.set_edgecolor("#1e2a38")

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
        print(f"Comparison chart saved: {save_path}")
    plt.close()


def plot_sa_convergence(history: List[float], save_path: str = None):
    """SA convergence curve."""
    fig, ax = plt.subplots(figsize=(9, 4), facecolor="#0d1117")
    ax.set_facecolor("#0d1117")

    iters = [i * 100 for i in range(len(history))]
    ax.plot(iters, history, color="#2196F3", linewidth=2)
    ax.fill_between(iters, history, alpha=0.15, color="#2196F3")

    ax.set_title("Simulated Annealing Convergence", color="white", fontsize=13, fontweight="bold")
    ax.set_xlabel("Iteration", color="gray")
    ax.set_ylabel("Best Total Energy (Wh)", color="gray")
    ax.tick_params(colors="white")
    ax.grid(True, color="#1e2a38", linestyle="--")
    for spine in ax.spines.values():
        spine.set_edgecolor("#1e2a38")

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
        print(f"Convergence plot saved: {save_path}")
    plt.close()


def plot_drone_utilization(solution: Solution, drones: List[Drone], depot: Depot,
                           save_path: str = None):
    """Stacked bar: energy used vs remaining capacity per drone."""
    drone_map = {d.id: d for d in drones}
    ids = [d.id for d in drones]
    used  = [route_energy(solution[did], depot, drone_map[did]) for did in ids]
    remaining = [drone_map[did].battery_capacity_wh - u for did, u in zip(ids, used)]

    fig, ax = plt.subplots(figsize=(8, 5), facecolor="#0d1117")
    ax.set_facecolor("#0d1117")

    x = np.arange(len(ids))
    ax.bar(x, used,      label="Energy Used",      color="#E63946", width=0.5)
    ax.bar(x, remaining, bottom=used, label="Remaining", color="#1e2a38", width=0.5)

    ax.set_xticks(x)
    ax.set_xticklabels([f"Drone {i}" for i in ids], color="white")
    ax.set_ylabel("Wh", color="gray")
    ax.set_title("Drone Battery Utilization", color="white", fontsize=13, fontweight="bold")
    ax.legend(labelcolor="white", facecolor="#0d1117", edgecolor="#1e2a38")
    ax.tick_params(colors="white")
    ax.grid(axis="y", color="#1e2a38", linestyle="--")
    for spine in ax.spines.values():
        spine.set_edgecolor("#1e2a38")

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
        print(f"Utilization chart saved: {save_path}")
    plt.close()
