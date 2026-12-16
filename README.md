*This project has been created as part of the 42 curriculum by alvicent.*

# Fly-in

## Description

Fly-in routes a fleet of drones through a network of zones, from a start
hub to an end hub, in the **minimum possible number of simulation turns**.

The map is a graph. Each zone has a type that changes how drones move
through it:

| Zone type | Effect |
|---|---|
| `normal` | Entering costs 1 turn |
| `priority` | Entering costs 1 turn; preferred when two routes are equally fast |
| `restricted` | Entering costs 2 turns: the drone spends one turn on the connection |
| `blocked` | Drones can never enter it |

Zones and connections also have capacities (`max_drones`,
`max_link_capacity`), so drones cannot all take the same route at the same
time. They have to queue, wait or spread over several paths.

The program reads a map file, computes an optimal plan, checks every rule
on it, and prints the moves turn by turn. It can also replay the plan in a
graphical window.

**Results:** every map shipped with the subject is solved in its exact
optimum, including the challenger map *The Impossible Dream* (43 turns).

## Instructions

### Requirements

- Python 3.10 or later
- `make`

### Installation

```bash
make install
```

This creates a virtual environment in `.venv/` and installs the project
with its dependency (`pygame-ce`, for the graphical viewer) and its
development tools (`flake8`, `mypy`, `pytest`).

### Usage

```bash
make run MAP=maps/hard/02_capacity_hell.txt
make visual MAP=maps/hard/02_capacity_hell.txt
.venv/bin/python main.py <map_file> [--visual] [--no-color]
```

| Option | Effect |
|---|---|
| `--visual` | Opens the graphical viewer after printing the simulation |
| `--no-color` | Prints plain text, without ANSI colours |

Errors (invalid map, unreadable file, map with no solution) are printed
as `Error: <reason>` on the standard error, and the program exits with
status 1. Invalid maps report the line of the problem, for example
`Error: line 4: invalid zone type 'fast'`.

### Makefile rules

| Rule | Description |
|---|---|
| `install` | Create the virtual environment and install dependencies |
| `run` | Run the simulation on `MAP` (`ARGS` adds options) |
| `visual` | Run the simulation and open the graphical viewer |
| `debug` | Run the program under `pdb` |
| `test` | Run the whole test suite with `pytest` |
| `bench` | Run the benchmarks and show the time of each one |
| `lint` | `flake8` + `mypy` with the flags required by the subject |
| `lint-strict` | `flake8` + `mypy --strict` |
| `clean` | Remove caches |
| `fclean` | `clean` + remove the virtual environment |
| `re` | `fclean` + `install` |

## Example

Input (`maps/custom/valid/subject_example.txt`):

```
nb_drones: 5
start_hub: hub 0 0 [color=green]
end_hub: goal 10 10 [color=yellow]
hub: roof1 3 4 [zone=restricted color=red]
hub: roof2 6 2 [zone=normal color=blue]
hub: corridorA 4 3 [zone=priority color=green max_drones=2]
hub: tunnelB 7 4 [zone=normal color=red]
hub: obstacleX 5 5 [zone=blocked color=gray]
connection: hub-roof1
connection: hub-corridorA
connection: roof1-roof2
connection: roof2-goal
connection: corridorA-tunnelB [max_link_capacity=2]
connection: tunnelB-goal
```

Output:

```
D1-hub-roof1 D2-corridorA
D1-roof1 D2-tunnelB D3-hub-roof1 D4-corridorA
D1-roof2 D2-goal D3-roof1 D4-tunnelB D5-corridorA
D1-goal D3-roof2 D4-goal D5-tunnelB
D3-goal D5-goal
```

Each line is one turn, and each `D<id>-<zone>` is a move. `D1-hub-roof1`
means that drone 1 is flying over the connection `hub-roof1` toward the
restricted zone `roof1`, which it reaches on the next turn. Drones that do
not move in a turn are not printed. Every drone reaches `goal` in 5 turns,
the optimum for this map.

## Algorithm

### Idea: add time to the graph

Choosing a shortest path for each drone one by one does not work: drones
block each other, and the best route for one drone can make the others
wait much longer. The problem has to be solved for every drone at once.

The solution is a **time-expanded network**. For a guess of T turns, the
graph is copied once per turn (0, 1, ..., T), so that a node means "zone X
at turn t". In that network:

- a drone that **moves** from A to B goes from "A at turn t" to "B at turn
  t + 1" (or t + 2 if B is restricted);
- a drone that **waits** goes from "A at turn t" to "A at turn t + 1";
- **zone capacities** are enforced by splitting each node into an *in* and
  an *out* node joined by an edge of capacity `max_drones`;
- **connection capacities** use a shared node per connection and turn,
  which every drone crossing that connection in that turn must go through,
  in either direction.

Now each drone is one unit of flow from "start at turn 0" to "end at turn
T". All the drones fit in T turns **if and only if the maximum flow of
that network equals the number of drones**. Capacities and timing are
respected by construction, so the flow can never break a rule.

### Steps

1. **Parsing** (`fly_in/parsing`): the map file becomes a `DroneMap`.
   Every line is checked, and errors report their line number.
2. **Graph** (`fly_in/graph`): an adjacency list without blocked zones.
   Dijkstra gives the minimum turns from the start to every zone and from
   every zone to the end. This proves that a path exists, gives the lower
   bound for T, and **prunes** every node that cannot be on time (a zone
   that cannot be reached by turn t, or from which the end cannot be
   reached in the turns left).
3. **Search of the minimum T** (`fly_in/planning/planner.py`): "all the
   drones fit in T turns" is monotonic (if they fit in T, they fit in
   T + 1 by waiting at the end). The planner tries T = lowest, lowest + 1,
   lowest + 3, lowest + 7... (*galloping*) until one fits, then a **binary
   search** finds the smallest T in the last gap. Each try is one max flow
   (Edmonds-Karp: BFS on the residual network).
4. **Priority zones**: on the final T only, a **minimum-cost flow**
   (SPFA, Bellman-Ford with a queue) is run instead, where entering a
   non-priority zone costs 1. Among all the optimal plans, it picks the one
   that uses priority zones the most.
5. **Decomposition** (`fly_in/planning/decomposer.py`): the flow is split
   into one path per drone by following the edges that carry flow from the
   source to the sink.
6. **Validation** (`fly_in/simulation/validator.py`): an independent
   checker replays the plan and verifies every rule (moves along existing
   connections, restricted zones, zone and connection capacities, every
   drone delivered). An invalid plan stops the program instead of being
   printed.

### Complexity and memory

With Z zones, C connections, N drones and T turns:

- the time-expanded network has O(T · (Z + C)) nodes and edges, and
  pruning removes many of them;
- one max flow needs at most N augmenting paths, each found with a BFS in
  O(T · (Z + C));
- the search runs O(log T) max flows instead of one per value of T, and
  T is at most `lowest + 2 · N`;
- memory is O(T · (Z + C)) for the network, plus O(N · T) for the plan.

The result is **optimal by construction**: the smallest T for which the
max flow carries every drone is, by definition, the minimum number of
turns.

### Design choices

- **Simulation separated from display**: the planner produces a `Plan`
  (the position of every drone at every turn). The terminal output and the
  graphical viewer only read it, so a new output never changes the
  algorithm.
- **Immutable models**: `Zone`, `Connection` and `DroneMap` are frozen
  dataclasses, so nothing can change them by mistake after parsing.
- **Own exception hierarchy**: every expected error is a `FlyInError`
  subclass, caught in a single place in `main.py`.
- **Strict typing**: the whole project passes `mypy --strict`.

## Visual representation

### Terminal colours

Each move is painted with the colour of the zone the drone goes to, taken
from the `color` metadata of the map (`rainbow` paints each letter in a
different colour). You can follow a group of drones by colour and spot at
a glance which areas of the map are busy at each turn.

Colours are only used when the output is a terminal: when it is
redirected to a file or a pipe, the output is plain text, so it keeps the
exact format required. `--no-color` turns them off by hand.

### Graphical viewer (`--visual`)

A pygame window replays the plan on the map:

- zones are drawn at their coordinates, in their colour, with their name
  and their occupancy (`drones / capacity`);
- priority zones have a solid ring, restricted zones a dashed ring, and
  blocked zones are crossed out;
- connections are thicker when their capacity is higher, and show how many
  drones use them in the current turn;
- drones move smoothly between turns, also over the connections toward
  restricted zones, and change colour when they reach the end hub;
- the side panel shows the turn, the delivered drones, the moves of the
  turn and a legend;
- hovering over a zone shows its type, colour and occupancy.

| Key | Action |
|---|---|
| `Space` | Play / pause |
| `→` / `←` | Next / previous turn |
| `↑` / `↓` | Faster / slower |
| `R` | Restart |
| `Q` / `Esc` | Quit |

The text output shows *what* happens. The viewer shows *why*: it makes
the bottlenecks, the queues in front of full zones and the choice between
alternative routes visible.

## Benchmarks

Optimum turns from the subject, compared with the result of this program.
Times are approximate, measured on a laptop.

| Map | Drones | Optimum | Result | Time |
|---|---|---|---|---|
| easy/01_linear_path | 2 | 4 | 4 | < 0.1 s |
| easy/02_simple_fork | 4 | 4 | 4 | < 0.1 s |
| easy/03_basic_capacity | 4 | 4 | 4 | < 0.1 s |
| medium/01_dead_end_trap | 5 | 8 | 8 | < 0.1 s |
| medium/02_circular_loop | 6 | 10 | 10 | < 0.1 s |
| medium/03_priority_puzzle | 5 | 6 | 6 | < 0.1 s |
| hard/01_maze_nightmare | 8 | 13 | 13 | < 0.1 s |
| hard/02_capacity_hell | 12 | 16 | 16 | < 0.1 s |
| hard/03_ultimate_challenge | 15 | 26 | 26 | 0.1 s |
| challenger/01_the_impossible_dream | 25 | 43 | 43 | 0.7 s |

`make bench` runs these checks again and prints the time of each one.

## Testing

```bash
make test
make bench
make lint-strict
```

The tests (`tests/`) cover:

- the parser, with a valid and an invalid map for each rule;
- the graph and Dijkstra;
- the max flow and the time-expanded network;
- the validator;
- the planner on every map;
- the text and colour output.

Two kinds of test go further:

- **Benchmarks** (`tests/test_benchmarks.py`) check the margin required by
  the subject, the exact optimum and the running time.
- **A stress test** (`tests/test_stress.py`) builds 100 random maps. For
  each one it checks that the plan is valid and that it is optimal (one
  turn less is not enough), or that the map really has no solution.

`maps/custom/` holds extra maps:

- `valid/` holds edge cases: a single drone, start linked straight to the
  end, a one-drone bottleneck and huge capacities;
- `invalid/` holds one broken map per parser rule;
- `unsolvable/` holds maps where the end hub cannot be reached.

## Resources

- T. H. Cormen et al., *Introduction to Algorithms*, chapters on shortest
  paths (Dijkstra) and maximum flow (Ford-Fulkerson, Edmonds-Karp).
- L. R. Ford and D. R. Fulkerson, *Flows in Networks* (1962), where flows
  over time and time-expanded networks were introduced.
- M. Skutella, *An Introduction to Network Flows over Time* (2009).
- [cp-algorithms: Maximum flow, Edmonds-Karp](https://cp-algorithms.com/graph/edmonds_karp.html)
- [cp-algorithms: Minimum-cost flow](https://cp-algorithms.com/graph/min_cost_flow.html)
- [Python documentation: heapq, dataclasses, enum, argparse](https://docs.python.org/3/library/)
- [pygame-ce documentation](https://pyga.me/docs/)
- [mypy documentation](https://mypy.readthedocs.io/)

### Use of AI

An AI assistant (Claude) was used as a tutor and reviewer throughout the
project:

- **Learning**: translating and summarising the subject, and explaining
  the new concepts (time-expanded networks, max flow, min-cost flow,
  galloping search) with examples from other domains.
- **Design**: discussing the architecture and splitting the work into
  phases.
- **Review**: finding bugs in the code I wrote, and fixing flake8 and
  mypy issues.
- **Documentation**: writing the docstrings and this README.
- **Tooling and tests**: writing the Makefile, the project configuration
  (`pyproject.toml`, `.flake8`), the test suite and the extra maps.
- **Graphical viewer**: the code in `fly_in/render/pygame_viewer/` was
  generated with AI, then read, tested and integrated by me.

The core of the project was written by me, guided by those explanations
and reviews: the parser, the models, the graph and Dijkstra, the flow
algorithms, the time-expanded network, the planner, the validator and the
terminal output.