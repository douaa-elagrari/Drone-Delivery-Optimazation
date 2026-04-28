"""
Drone Delivery Optimization - Core Models
=========================================
Defines Drone, Customer, Depot, NoFlyZone, and Route data structures.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Tuple, Optional

# ─── Constants & Assumptions ────────────────────────────────────────────────
DRONE_SPEED_MS       = 15.0          # m/s (~54 km/h) – typical commercial drone
HOVER_POWER_W        = 300.0         # Watts at hover
CRUISE_POWER_W       = 200.0         # Watts at cruise (forward flight more efficient)
DELIVERY_TIME_S      = 30.0          # seconds to land, release package, and take off
BATTERY_VOLTAGE      = 22.2          # Volts (6S LiPo)
SAFE_DISTANCE_M      = 50.0          # minimum separation between simultaneous drones
EARTH_RADIUS_M       = 6_371_000.0   # for lat/lon distance if needed


@dataclass
class Customer:
    id: int
    x: float            # x coordinate (metres from depot)
    y: float            # y coordinate
    demand: float       # package weight in kg
    priority: int = 1   # 1=normal, 2=urgent

    def position(self) -> Tuple[float, float]:
        return (self.x, self.y)


@dataclass
class Depot:
    x: float = 0.0
    y: float = 0.0

    def position(self) -> Tuple[float, float]:
        return (self.x, self.y)


@dataclass
class Drone:
    id: int
    battery_capacity_wh: float   # Watt-hours
    payload_capacity_kg: float   # kg
    current_charge_wh: float = field(init=False)

    def __post_init__(self):
        self.current_charge_wh = self.battery_capacity_wh

    def energy_for_segment(self, dist_m: float) -> float:
        """Energy in Wh to fly a segment of dist_m metres."""
        travel_time_s = dist_m / DRONE_SPEED_MS
        energy_j = CRUISE_POWER_W * travel_time_s + HOVER_POWER_W * DELIVERY_TIME_S
        return energy_j / 3600.0   # Joules → Wh

    def can_serve_route(self, route_distances: List[float], demands: List[float]) -> bool:
        total_energy = sum(self.energy_for_segment(d) for d in route_distances)
        total_demand = sum(demands)
        return (total_energy <= self.battery_capacity_wh and
                total_demand <= self.payload_capacity_kg)


@dataclass
class NoFlyZone:
    """Circular no-fly zone."""
    cx: float   # centre x
    cy: float   # centre y
    radius: float

    def blocks_segment(self, p1: Tuple[float,float], p2: Tuple[float,float]) -> bool:
        """Check if line segment p1→p2 intersects this circle."""
        x1, y1 = p1
        x2, y2 = p2
        dx, dy = x2 - x1, y2 - y1
        fx, fy = x1 - self.cx, y1 - self.cy
        a = dx*dx + dy*dy
        if a == 0:
            return (fx*fx + fy*fy) <= self.radius**2
        b = 2*(fx*dx + fy*dy)
        c = fx*fx + fy*fy - self.radius**2
        discriminant = b*b - 4*a*c
        if discriminant < 0:
            return False
        discriminant = np.sqrt(discriminant)
        t1 = (-b - discriminant) / (2*a)
        t2 = (-b + discriminant) / (2*a)
        return (0 <= t1 <= 1) or (0 <= t2 <= 1) or (t1 < 0 < t2)


def euclidean(p1: Tuple[float,float], p2: Tuple[float,float]) -> float:
    return np.sqrt((p1[0]-p2[0])**2 + (p1[1]-p2[1])**2)


def route_total_distance(route: List[Customer], depot: Depot) -> float:
    """Total distance of a route including depot→first and last→depot."""
    if not route:
        return 0.0
    pts = [depot.position()] + [c.position() for c in route] + [depot.position()]
    return sum(euclidean(pts[i], pts[i+1]) for i in range(len(pts)-1))


def route_energy(route: List[Customer], depot: Depot, drone: Drone) -> float:
    if not route:
        return 0.0
    pts = [depot.position()] + [c.position() for c in route] + [depot.position()]
    segments = [euclidean(pts[i], pts[i+1]) for i in range(len(pts)-1)]
    # energy for travel + delivery hover time at each customer stop
    travel_energy = sum(CRUISE_POWER_W * (d/DRONE_SPEED_MS) / 3600.0 for d in segments)
    hover_energy  = len(route) * HOVER_POWER_W * DELIVERY_TIME_S / 3600.0
    return travel_energy + hover_energy


def route_feasible(route: List[Customer], depot: Depot, drone: Drone,
                   no_fly_zones: List[NoFlyZone]) -> bool:
    """Check battery, payload, and no-fly-zone constraints."""
    if not route:
        return True
    if route_energy(route, depot, drone) > drone.battery_capacity_wh:
        return False
    if sum(c.demand for c in route) > drone.payload_capacity_kg:
        return False
    pts = [depot.position()] + [c.position() for c in route] + [depot.position()]
    for i in range(len(pts)-1):
        for nfz in no_fly_zones:
            if nfz.blocks_segment(pts[i], pts[i+1]):
                return False
    return True
