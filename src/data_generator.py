"""
Drone Delivery Optimization - Dataset Generator
================================================
Randomly generates customer locations, demands, drone specs, and no-fly zones.
"""

import numpy as np
import json
import os
from drone_model import Customer, Drone, Depot, NoFlyZone

SEED = 42


def generate_dataset(
    n_customers: int = 20,
    n_drones: int = 4,
    grid_size: float = 5000.0,      # 5 km x 5 km area (metres)
    n_no_fly: int = 3,
    battery_wh: float = 150.0,      # 150 Wh ≈ realistic high-end delivery drone
    payload_kg: float = 5.0,
    seed: int = SEED,
) -> dict:
    rng = np.random.default_rng(seed)

    depot = Depot(x=0.0, y=0.0)

    customers = []
    for i in range(n_customers):
        angle = rng.uniform(0, 2*np.pi)
        radius = rng.uniform(300, grid_size / 2)
        x = radius * np.cos(angle)
        y = radius * np.sin(angle)
        demand = round(rng.uniform(0.2, 2.5), 2)  # 200 g – 2.5 kg
        priority = int(rng.choice([1, 2], p=[0.8, 0.2]))
        customers.append(Customer(id=i+1, x=round(x,1), y=round(y,1),
                                   demand=demand, priority=priority))

    drones = [Drone(id=i+1, battery_capacity_wh=battery_wh,
                    payload_capacity_kg=payload_kg)
              for i in range(n_drones)]

    no_fly_zones = []
    for _ in range(n_no_fly):
        cx = rng.uniform(-grid_size/2, grid_size/2)
        cy = rng.uniform(-grid_size/2, grid_size/2)
        r  = rng.uniform(200, 600)
        no_fly_zones.append(NoFlyZone(cx=round(cx,1), cy=round(cy,1), radius=round(r,1)))

    return {
        "depot": depot,
        "customers": customers,
        "drones": drones,
        "no_fly_zones": no_fly_zones,
        "grid_size": grid_size,
    }


def save_dataset(data: dict, path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out = {
        "depot": {"x": data["depot"].x, "y": data["depot"].y},
        "customers": [
            {"id": c.id, "x": c.x, "y": c.y, "demand": c.demand, "priority": c.priority}
            for c in data["customers"]
        ],
        "drones": [
            {"id": d.id, "battery_capacity_wh": d.battery_capacity_wh,
             "payload_capacity_kg": d.payload_capacity_kg}
            for d in data["drones"]
        ],
        "no_fly_zones": [
            {"cx": z.cx, "cy": z.cy, "radius": z.radius}
            for z in data["no_fly_zones"]
        ],
        "grid_size": data["grid_size"],
    }
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
    print(f"Dataset saved to {path}")


def load_dataset(path: str) -> dict:
    with open(path) as f:
        raw = json.load(f)
    depot = Depot(**raw["depot"])
    customers = [Customer(**c) for c in raw["customers"]]
    drones    = [Drone(id=d["id"], battery_capacity_wh=d["battery_capacity_wh"],
                       payload_capacity_kg=d["payload_capacity_kg"])
                 for d in raw["drones"]]
    no_fly_zones = [NoFlyZone(**z) for z in raw["no_fly_zones"]]
    return {
        "depot": depot,
        "customers": customers,
        "drones": drones,
        "no_fly_zones": no_fly_zones,
        "grid_size": raw["grid_size"],
    }


if __name__ == "__main__":
    for name, nc in [("small", 15), ("medium", 30), ("large", 50)]:
        data = generate_dataset(n_customers=nc, n_drones=4,
                                seed=SEED + nc)
        save_dataset(data, f"../data/{name}_instance.json")
