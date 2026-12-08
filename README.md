*This project has been created as part of the 42 curriculum by alvicent.*

# Fly-in

## Description

TODO: what Fly-in is, the goal (route N drones from the start hub to the end
hub in the minimum number of turns) and a short overview of the solution.

## Instructions

### Requirements

- Python 3.10 or later
- `make`

### Installation

```bash
make install
```

Creates a virtual environment in `.venv/` and installs the project with its
dependencies (`pygame`) and development tools (`flake8`, `mypy`, `pytest`).

### Usage

```bash
make run MAP=maps/hard/02_capacity_hell.txt
make visual MAP=maps/hard/02_capacity_hell.txt
.venv/bin/python main.py <map_file> [--visual] [--no-color]
```

| Option | Effect |
|---|---|
| `--visual` | Opens the pygame viewer after the simulation |
| `--no-color` | Plain output without ANSI colors |

### Makefile rules

| Rule | Description |
|---|---|
| `install` | Create the virtual environment and install dependencies |
| `run` | Run the simulation on `MAP` |
| `visual` | Run the simulation and open the graphical viewer |
| `debug` | Run the program under `pdb` |
| `test` | Run the test suite with `pytest` |
| `lint` | `flake8` + `mypy` with the flags required by the subject |
| `lint-strict` | `flake8` + `mypy --strict` |
| `clean` | Remove caches |
| `fclean` | `clean` + remove the virtual environment |

## Algorithm

TODO: time-expanded network, max-flow, search for the minimum number of
turns, flow decomposition into per-drone paths, complexity and memory usage.

## Visual representation

TODO: terminal colors and pygame viewer, controls, and how they help to
understand the simulation.

## Example

TODO: input map and the corresponding output.

## Benchmarks

| Map | Drones | Optimum | Result |
|---|---|---|---|
| easy/01_linear_path | 2 | 4 | TODO |
| easy/02_simple_fork | 4 | 4 | TODO |
| easy/03_basic_capacity | 4 | 4 | TODO |
| medium/01_dead_end_trap | 5 | 8 | TODO |
| medium/02_circular_loop | 6 | 10 | TODO |
| medium/03_priority_puzzle | 5 | 6 | TODO |
| hard/01_maze_nightmare | 8 | 13 | TODO |
| hard/02_capacity_hell | 12 | 16 | TODO |
| hard/03_ultimate_challenge | 15 | 26 | TODO |
| challenger/01_the_impossible_dream | 25 | 43 | TODO |

## Resources

TODO: references (max-flow, time-expanded networks, Dijkstra, pygame docs).

### Use of AI

TODO: which tasks and which parts of the project used AI.
