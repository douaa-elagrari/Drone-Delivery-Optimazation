"""
Drone Delivery Optimization - Metaheuristics
=============================================
1. 2-opt local search (intra-route)
2. Or-opt / Relocate (inter-route)
3. Simulated Annealing (global optimizer)
"""

import math
import copy
import random
from typing import List, Dict, Tuple
from drone_model import Customer, Drone, Depot, NoFlyZone, route_energy, route_feasible
from heuristics import Solution, total_energy, unserved_customers


# ─── 2-opt intra-route improvement ──────────────────────────────────────────

def two_opt(route: List[Customer], drone: Drone, depot: Depot,
            no_fly_zones: List[NoFlyZone]) -> List[Customer]:
    """Improve a single route with 2-opt swaps."""
    best = list(route)
    best_e = route_energy(best, depot, drone)
    improved = True
    while improved:
        improved = False
        for i in range(1, len(best) - 1):
            for j in range(i + 1, len(best)):
                candidate = best[:i] + best[i:j+1][::-1] + best[j+1:]
                if route_feasible(candidate, depot, drone, no_fly_zones):
                    e = route_energy(candidate, depot, drone)
                    if e < best_e - 1e-9:
                        best, best_e = candidate, e
                        improved = True
    return best


def two_opt_all(solution: Solution, drones: List[Drone], depot: Depot,
                no_fly_zones: List[NoFlyZone]) -> Solution:
    drone_map = {d.id: d for d in drones}
    improved = {}
    for did, route in solution.items():
        if len(route) >= 2:
            improved[did] = two_opt(route, drone_map[did], depot, no_fly_zones)
        else:
            improved[did] = route
    return improved


# ─── Or-opt / Relocate (inter-route) ────────────────────────────────────────

def relocate(solution: Solution, drones: List[Drone], depot: Depot,
             no_fly_zones: List[NoFlyZone]) -> Solution:
    """Try moving each customer to a different drone's route if it saves energy."""
    drone_map = {d.id: d for d in drones}
    sol = copy.deepcopy(solution)
    improved = True
    while improved:
        improved = False
        for src_did, src_route in sol.items():
            for idx, cust in enumerate(src_route):
                for tgt_did, tgt_route in sol.items():
                    if src_did == tgt_did:
                        continue
                    # Try inserting cust at every position in tgt_route
                    for ins in range(len(tgt_route) + 1):
                        new_src = src_route[:idx] + src_route[idx+1:]
                        new_tgt = tgt_route[:ins] + [cust] + tgt_route[ins:]
                        if (route_feasible(new_src, depot, drone_map[src_did], no_fly_zones) and
                                route_feasible(new_tgt, depot, drone_map[tgt_did], no_fly_zones)):
                            old_e = (route_energy(src_route, depot, drone_map[src_did]) +
                                     route_energy(tgt_route, depot, drone_map[tgt_did]))
                            new_e = (route_energy(new_src, depot, drone_map[src_did]) +
                                     route_energy(new_tgt, depot, drone_map[tgt_did]))
                            if new_e < old_e - 1e-9:
                                sol[src_did] = new_src
                                sol[tgt_did] = new_tgt
                                improved = True
                                break
                    if improved:
                        break
                if improved:
                    break
    return sol


# ─── Simulated Annealing ─────────────────────────────────────────────────────

def simulated_annealing(
    initial_solution: Solution,
    customers: List[Customer],
    drones: List[Drone],
    depot: Depot,
    no_fly_zones: List[NoFlyZone],
    T_init: float = 5.0,       # initial temperature (Wh)
    T_final: float = 0.001,
    alpha: float = 0.995,
    max_iter: int = 10_000,
    seed: int = 42,
) -> Tuple[Solution, List[float]]:
    """
    SA with two neighbourhood operators:
      - swap two customers within a route
      - move one customer from one route to another
    """
    rng = random.Random(seed)
    drone_map = {d.id: d for d in drones}
    drone_ids = [d.id for d in drones]

    current = copy.deepcopy(initial_solution)
    current_e = total_energy(current, drones, depot)
    best = copy.deepcopy(current)
    best_e = current_e
    history = [current_e]

    T = T_init
    for iteration in range(max_iter):
        # Choose neighbourhood move
        move = rng.choice(["swap", "relocate", "2opt_segment"])
        candidate = copy.deepcopy(current)

        if move == "swap":
            # Swap two customers within the same route
            did = rng.choice([d for d in drone_ids if len(candidate[d]) >= 2])
            route = candidate[did]
            i, j = rng.sample(range(len(route)), 2)
            route[i], route[j] = route[j], route[i]
            if not route_feasible(route, depot, drone_map[did], no_fly_zones):
                route[i], route[j] = route[j], route[i]  # revert
                candidate = current
                continue

        elif move == "relocate":
            # Move one customer between two routes
            src_did = rng.choice([d for d in drone_ids if len(candidate[d]) >= 1])
            tgt_did = rng.choice(drone_ids)
            if src_did == tgt_did:
                continue
            src_route = candidate[src_did]
            tgt_route = candidate[tgt_did]
            idx = rng.randrange(len(src_route))
            ins = rng.randint(0, len(tgt_route))
            cust = src_route[idx]
            new_src = src_route[:idx] + src_route[idx+1:]
            new_tgt = tgt_route[:ins] + [cust] + tgt_route[ins:]
            if (route_feasible(new_src, depot, drone_map[src_did], no_fly_zones) and
                    route_feasible(new_tgt, depot, drone_map[tgt_did], no_fly_zones)):
                candidate[src_did] = new_src
                candidate[tgt_did] = new_tgt
            else:
                continue

        elif move == "2opt_segment":
            did = rng.choice([d for d in drone_ids if len(candidate[d]) >= 3])
            route = candidate[did]
            i = rng.randrange(1, len(route) - 1)
            j = rng.randrange(i + 1, len(route))
            new_route = route[:i] + route[i:j+1][::-1] + route[j+1:]
            if route_feasible(new_route, depot, drone_map[did], no_fly_zones):
                candidate[did] = new_route
            else:
                continue

        cand_e = total_energy(candidate, drones, depot)
        delta = cand_e - current_e

        if delta < 0 or rng.random() < math.exp(-delta / T):
            current = candidate
            current_e = cand_e

        if current_e < best_e:
            best = copy.deepcopy(current)
            best_e = current_e

        T = max(T * alpha, T_final)
        if iteration % 100 == 0:
            history.append(best_e)

    print(f"SA finished. Best energy: {best_e:.4f} Wh  (T_final={T:.6f})")
    return best, history


# ─── Collision Detection (Advanced) ─────────────────────────────────────────

def check_collisions(solution: Solution, drones: List[Drone], depot: Depot,
                     safe_dist: float = 50.0) -> List[Tuple]:
    """
    Approximate time-based collision check.
    Returns list of (drone_i, drone_j, time_s, position) collision events.
    """
    from drone_model import DRONE_SPEED_MS, euclidean
    drone_map = {d.id: d for d in drones}
    timelines = {}   # drone_id → list of (time, x, y)

    for did, route in solution.items():
        t = 0.0
        pos = depot.position()
        events = [(t, pos[0], pos[1])]
        for cust in route:
            dist = euclidean(pos, cust.position())
            t += dist / DRONE_SPEED_MS
            pos = cust.position()
            events.append((t, pos[0], pos[1]))
            t += 30.0   # delivery time
        # return to depot
        dist = euclidean(pos, depot.position())
        t += dist / DRONE_SPEED_MS
        events.append((t, depot.x, depot.y))
        timelines[did] = events

    collisions = []
    dids = list(timelines.keys())
    for i in range(len(dids)):
        for j in range(i+1, len(dids)):
            d1, d2 = dids[i], dids[j]
            # Sample at 5-second intervals
            max_t = max(timelines[d1][-1][0], timelines[d2][-1][0])
            for t in range(0, int(max_t), 5):
                p1 = _interpolate(timelines[d1], t)
                p2 = _interpolate(timelines[d2], t)
                if p1 and p2:
                    dist = euclidean(p1, p2)
                    if dist < safe_dist:
                        collisions.append((d1, d2, t, p1, p2, dist))
    return collisions


def _interpolate(events, t):
    for k in range(len(events)-1):
        t0, x0, y0 = events[k]
        t1, x1, y1 = events[k+1]
        if t0 <= t <= t1:
            if t1 == t0:
                return (x0, y0)
            frac = (t - t0) / (t1 - t0)
            return (x0 + frac*(x1-x0), y0 + frac*(y1-y0))
    return None
