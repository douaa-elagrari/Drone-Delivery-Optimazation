"""
Drone Delivery Optimization - Main Runner
==========================================
Run the full pipeline:
  1. Generate / load dataset
  2. Solve with Nearest-Neighbour heuristic
  3. Solve with Clarke-Wright savings
  4. Improve with 2-opt + Or-opt local search
  5. Optimise with Simulated Annealing
  6. Check for collisions (advanced constraint)
  7. Export results and plots
"""

import os
import sys
import json
import time
import copy

# Make sure imports from src/ work
sys.path.insert(0, os.path.dirname(__file__))

from drone_model  import Customer, Drone, Depot, NoFlyZone, route_energy, route_feasible
from data_generator import generate_dataset, save_dataset, load_dataset
from heuristics     import nearest_neighbor, clarke_wright, total_energy, unserved_customers
from optimizer      import two_opt_all, relocate, simulated_annealing, check_collisions
from visualizer     import (plot_routes, plot_energy_comparison,
                             plot_sa_convergence, plot_drone_utilization)

RESULTS_DIR = "../results"
DATA_DIR    = "../data"


def print_solution(label: str, solution, customers, drones, depot):
    drone_map = {d.id: d for d in drones}
    print(f"\n{'='*60}")
    print(f"  {label}")
    print(f"{'='*60}")
    for did, route in solution.items():
        e = route_energy(route, depot, drone_map[did])
        load = sum(c.demand for c in route)
        cap  = drone_map[did].battery_capacity_wh
        ids  = [c.id for c in route]
        print(f"  Drone {did}: {ids}  |  {e:.2f}/{cap:.1f} Wh  |  {load:.2f} kg")
    te = total_energy(solution, drones, depot)
    unserved = unserved_customers(solution, customers)
    print(f"  Total energy: {te:.4f} Wh")
    print(f"  Unserved customers: {[c.id for c in unserved]}")


def run(instance_name: str = "medium", regenerate: bool = True):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    os.makedirs(DATA_DIR,    exist_ok=True)

    # ── 1. Dataset ────────────────────────────────────────────────────────────
    data_path = f"{DATA_DIR}/{instance_name}_instance.json"

    if regenerate or not os.path.exists(data_path):
        nc_map = {"small": 15, "medium": 25, "large": 40}
        nc = nc_map.get(instance_name, 25)
        data = generate_dataset(n_customers=nc, n_drones=4, n_no_fly=3, seed=42)
        save_dataset(data, data_path)
    else:
        data = load_dataset(data_path)

    depot        = data["depot"]
    customers    = data["customers"]
    drones       = data["drones"]
    no_fly_zones = data["no_fly_zones"]

    print(f"\nInstance: {instance_name}")
    print(f"  Customers : {len(customers)}")
    print(f"  Drones    : {len(drones)}")
    print(f"  NFZ       : {len(no_fly_zones)}")

    energy_results = {}

    # ── 2. Nearest Neighbour ─────────────────────────────────────────────────
    t0 = time.time()
    nn_sol = nearest_neighbor(customers, drones, depot, no_fly_zones)
    print_solution("Nearest Neighbour", nn_sol, customers, drones, depot)
    energy_results["Nearest Neighbour"] = total_energy(nn_sol, drones, depot)
    print(f"  Time: {time.time()-t0:.3f}s")

    # ── 3. Clarke-Wright ──────────────────────────────────────────────────────
    t0 = time.time()
    cw_sol = clarke_wright(customers, drones, depot, no_fly_zones)
    print_solution("Clarke-Wright Savings", cw_sol, customers, drones, depot)
    energy_results["Clarke-Wright"] = total_energy(cw_sol, drones, depot)
    print(f"  Time: {time.time()-t0:.3f}s")

    # ── 4. Local Search (2-opt + Relocate) ────────────────────────────────────
    t0 = time.time()
    # Start from best of NN and CW
    start = nn_sol if energy_results["Nearest Neighbour"] <= energy_results["Clarke-Wright"] else cw_sol
    ls_sol = two_opt_all(start, drones, depot, no_fly_zones)
    ls_sol = relocate(ls_sol, drones, depot, no_fly_zones)
    ls_sol = two_opt_all(ls_sol, drones, depot, no_fly_zones)  # second pass
    print_solution("Local Search (2-opt + Relocate)", ls_sol, customers, drones, depot)
    energy_results["Local Search"] = total_energy(ls_sol, drones, depot)
    print(f"  Time: {time.time()-t0:.3f}s")

    # ── 5. Simulated Annealing ────────────────────────────────────────────────
    t0 = time.time()
    sa_sol, sa_history = simulated_annealing(
        ls_sol, customers, drones, depot, no_fly_zones,
        T_init=8.0, T_final=0.001, alpha=0.995, max_iter=15_000, seed=42
    )
    # Final local search polish
    sa_sol = two_opt_all(sa_sol, drones, depot, no_fly_zones)
    sa_sol = relocate(sa_sol,    drones, depot, no_fly_zones)
    print_solution("Simulated Annealing (+ LS polish)", sa_sol, customers, drones, depot)
    energy_results["Simulated Annealing"] = total_energy(sa_sol, drones, depot)
    print(f"  Time: {time.time()-t0:.3f}s")

    # ── 6. Collision Detection ────────────────────────────────────────────────
    collisions = check_collisions(sa_sol, drones, depot)
    print(f"\n  Collision events detected: {len(collisions)}")
    for col in collisions[:5]:
        print(f"    Drone {col[0]} vs {col[1]} at t={col[2]}s  dist={col[5]:.1f}m")

    # ── 7. Export Results ─────────────────────────────────────────────────────
    prefix = f"{RESULTS_DIR}/{instance_name}"

    # Routes plot for each method
    plot_routes(nn_sol,  customers, depot, no_fly_zones, drones,
                title="Nearest Neighbour Routes", save_path=f"{prefix}_nn_routes.png")
    plot_routes(cw_sol,  customers, depot, no_fly_zones, drones,
                title="Clarke-Wright Routes",     save_path=f"{prefix}_cw_routes.png")
    plot_routes(sa_sol,  customers, depot, no_fly_zones, drones,
                title="Simulated Annealing (Best) Routes", save_path=f"{prefix}_sa_routes.png")

    plot_energy_comparison(energy_results, save_path=f"{prefix}_energy_comparison.png")
    plot_sa_convergence(sa_history,         save_path=f"{prefix}_sa_convergence.png")
    plot_drone_utilization(sa_sol, drones, depot, save_path=f"{prefix}_utilization.png")

    # JSON summary
    summary = {
        "instance": instance_name,
        "n_customers": len(customers),
        "n_drones": len(drones),
        "energy_results_wh": {k: round(v, 4) for k, v in energy_results.items()},
        "improvement_pct": round(
            100*(energy_results["Nearest Neighbour"] - energy_results["Simulated Annealing"])
            / energy_results["Nearest Neighbour"], 2),
        "collisions": len(collisions),
        "best_solution": {
            str(did): [c.id for c in route]
            for did, route in sa_sol.items()
        }
    }
    with open(f"{prefix}_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nSummary saved: {prefix}_summary.json")
    print(f"Improvement over NN: {summary['improvement_pct']}%")

    return summary, sa_sol, sa_history


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--instance", default="medium",
                        choices=["small","medium","large"])
    parser.add_argument("--no-regen", action="store_true",
                        help="Load existing dataset instead of regenerating")
    args = parser.parse_args()
    run(instance_name=args.instance, regenerate=not args.no_regen)
