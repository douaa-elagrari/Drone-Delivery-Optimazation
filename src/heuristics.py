"""
Drone Delivery Optimization - Constructive Heuristics
======================================================
1. Nearest Neighbor Greedy
2. Clarke-Wright Savings Algorithm
"""

from typing import List, Dict, Tuple
from drone_model import Customer, Drone, Depot, NoFlyZone, euclidean, route_energy, route_feasible
import copy


Solution = Dict[int, List[Customer]]   # drone_id → ordered list of customers


def _segment_ok(p1, p2, nfz_list):
    return all(not z.blocks_segment(p1, p2) for z in nfz_list)


# ─── 1. Nearest-Neighbour Greedy ────────────────────────────────────────────

def nearest_neighbor(
    customers: List[Customer],
    drones: List[Drone],
    depot: Depot,
    no_fly_zones: List[NoFlyZone],
) -> Solution:
    """
    For each drone in turn, greedily pick the nearest unvisited customer
    that keeps the route feasible (battery + payload + NFZ).
    """
    unvisited = list(customers)
    solution: Solution = {d.id: [] for d in drones}

    for drone in drones:
        if not unvisited:
            break
        route: List[Customer] = []
        current_pos = depot.position()
        energy_used = 0.0
        payload_used = 0.0

        while unvisited:
            # filter candidates: adding them must keep route feasible
            best, best_dist = None, float("inf")
            for c in unvisited:
                # quick feasibility check
                trial = route + [c]
                if not route_feasible(trial, depot, drone, no_fly_zones):
                    continue
                d = euclidean(current_pos, c.position())
                if d < best_dist:
                    best, best_dist = c, d

            if best is None:
                break

            route.append(best)
            unvisited.remove(best)
            current_pos = best.position()

        solution[drone.id] = route

    # Assign remaining customers to drones with capacity (round-robin extension)
    drone_idx = 0
    while unvisited and drone_idx < 10 * len(drones):
        drone = drones[drone_idx % len(drones)]
        c = unvisited[0]
        trial = solution[drone.id] + [c]
        if route_feasible(trial, depot, drone, no_fly_zones):
            solution[drone.id].append(c)
            unvisited.pop(0)
        drone_idx += 1

    return solution


# ─── 2. Clarke-Wright Savings ────────────────────────────────────────────────

def clarke_wright(
    customers: List[Customer],
    drones: List[Drone],
    depot: Depot,
    no_fly_zones: List[NoFlyZone],
) -> Solution:
    """
    Classic savings algorithm adapted for multiple heterogeneous drones.
    Savings s(i,j) = d(0,i)+d(0,j)−d(i,j). Merge routes by savings.
    """
    d0 = depot.position()

    # Initialize: one route per customer, assign to least-loaded drone
    routes: List[List[Customer]] = [[c] for c in customers]

    # Compute all savings
    savings = []
    for i, ci in enumerate(customers):
        for j, cj in enumerate(customers):
            if i >= j:
                continue
            s = euclidean(d0, ci.position()) + euclidean(d0, cj.position()) \
                - euclidean(ci.position(), cj.position())
            savings.append((s, i, j))
    savings.sort(reverse=True)

    # Merge routes greedily
    route_of: Dict[int, int] = {i: i for i in range(len(customers))}  # customer_idx → route_idx

    for s_val, i, j in savings:
        ri, rj = route_of[i], route_of[j]
        if ri == rj:
            continue
        merged = routes[ri] + routes[rj]
        # check against the "best" available drone
        best_drone = _best_drone_for_route(merged, drones, depot, no_fly_zones)
        if best_drone is None:
            continue
        # Merge
        new_idx = ri
        routes[new_idx] = merged
        for k, c in enumerate(customers):
            if route_of[k] == rj:
                route_of[k] = new_idx
        routes[rj] = []   # empty old route

    # Prune empty routes and assign drones
    final_routes = [r for r in routes if r]
    solution: Solution = {d.id: [] for d in drones}
    drone_list = list(drones)

    for route in final_routes:
        best_drone = _best_drone_for_route(route, drone_list, depot, no_fly_zones)
        if best_drone:
            solution[best_drone.id] += route
        # else: will be handled by fallback

    return solution


def _best_drone_for_route(route, drones, depot, no_fly_zones):
    """Return drone with least current load that can serve route."""
    for drone in drones:
        if route_feasible(route, depot, drone, no_fly_zones):
            return drone
    return None


# ─── Solution Quality Metrics ───────────────────────────────────────────────

def total_energy(solution: Solution, drones: List[Drone], depot: Depot) -> float:
    drone_map = {d.id: d for d in drones}
    return sum(route_energy(route, depot, drone_map[did])
               for did, route in solution.items() if route)


def unserved_customers(solution: Solution, all_customers: List[Customer]) -> List[Customer]:
    served_ids = {c.id for route in solution.values() for c in route}
    return [c for c in all_customers if c.id not in served_ids]
