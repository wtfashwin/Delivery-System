# Delivery System

Delivery System is a command-line logistics simulator for exploring package assignments and delivery distances between warehouses, agents, and destinations.

## What it does

- Reads warehouse, agent, and package coordinates from JSON.
- Assigns packages to the nearest agent using the agent's starting distance from the warehouse.
- Visits each assigned package in input order and calculates straight-line travel distances.
- Prints an ASCII map and per-agent statistics, then writes JSON and CSV reports.

## Getting started

Requires Python 3. The script uses only the Python standard library.

```bash
python3 delivery_system.py data.json simulation-report.json
```

The first argument is the input file; the second is the JSON report path. Without arguments, the defaults are `data.json` and `report.json`. The CSV report is written next to it with the extension changed to `.csv` (`report` becomes `report.csv`, and an output that already ends in `.csv` gets `.csv` added). Existing output files are overwritten.

Input needs `warehouses`, `agents`, and `packages`. Warehouses and agents may be dictionaries of IDs to coordinates or lists containing `id` and `location`. Each package needs `id`, `warehouse` or `warehouse_id`, and `destination`. See `data.json` and `base_case.json` for examples.

## Project structure

- `delivery_system.py` — normalization, assignment, simulation, visualization, and exports.
- `data.json`, `base_case.json`, `test_case_*.json` — example inputs.
- `test_delivery_system.py` — unit tests.
- `report.json`, `report.csv` — checked-in example outputs.

## Status and limits

This is a simulation, not a road-routing or dispatch service. Assignment uses starting positions and does not optimize the complete route. Random delays are enabled by default, and a random agent may be added before assignment, so runs can differ. The Python function `run_simulation` exposes switches for these behaviors; the CLI only accepts file paths.

Run the unit tests with `python3 -m unittest`. They cover input normalization, assignment, distance arithmetic, best-agent selection and the report paths. The `test_case_*.json` files are inputs, not assertions.

## License

No license file is included.
