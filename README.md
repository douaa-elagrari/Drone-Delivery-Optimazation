# Drone-Based Delivery Optimization — Project 3

## Quick Start

```bash
# Install dependencies
pip install numpy matplotlib

# Run full pipeline (small / medium / large)
cd src
python main.py --instance medium
```

Results (plots + JSON summary) are saved to `results/`.

## Project Structure

```
drone_delivery/
├── src/
│   ├── drone_model.py      # Data structures, energy model, NFZ, feasibility
│   ├── data_generator.py   # Random dataset generator & JSON I/O
│   ├── heuristics.py       # Nearest-Neighbour, Clarke-Wright, metrics
│   ├── optimizer.py        # 2-opt, Relocate, Simulated Annealing, collision check
│   ├── visualizer.py       # Route maps, energy charts, convergence, utilization
│   └── main.py             # Full pipeline runner
├── data/
│   ├── small_instance.json   (15 customers)
│   ├── medium_instance.json  (25 customers)
│   └── large_instance.json   (40 customers)
├── results/
│   ├── *_nn_routes.png         Nearest-Neighbour route map
│   ├── *_cw_routes.png         Clarke-Wright route map
│   ├── *_sa_routes.png         Best (SA) route map
│   ├── *_energy_comparison.png Bar chart of all methods
│   ├── *_sa_convergence.png    SA energy vs iteration
│   ├── *_utilization.png       Battery usage per drone
│   └── *_summary.json          Numerical results
└── report/
    └── Drone_Delivery_Optimization_Report.docx
```

## Assumptions

| Parameter          | Value     |
|--------------------|-----------|
| Cruise speed       | 15 m/s    |
| Cruise power       | 200 W     |
| Hover power        | 300 W     |
| Battery capacity   | 150 Wh    |
| Payload capacity   | 5 kg      |
| Delivery hover     | 30 s/stop |
| Safe separation    | 50 m      |

## Algorithms

1. **Nearest Neighbour** — Greedy constructive, O(n²)
2. **Clarke-Wright Savings** — Merge singleton routes by savings
3. **Local Search** — 2-opt (intra) + Or-opt Relocate (inter)
4. **Simulated Annealing** — 15,000 iterations, T: 8→0.001 Wh, α=0.995

## Results Summary

| Instance | NN (Wh) | SA Best (Wh) | Improvement |
|----------|---------|--------------|-------------|
| Small    | 106.69  | 93.41        | 12.45%      |
| Medium   | 95.66   | 90.47        | 5.42%       |
| Large    | 97.42   | 96.23        | 1.22%       |
