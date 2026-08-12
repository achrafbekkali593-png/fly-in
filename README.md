# fly-in

A drone-traffic simulator: given a set of hubs (zones), the connections
between them, and a number of drones, `fly-in` finds paths from a
`start_hub` to an `end_hub` and simulates the flight turn by turn, printing
every drone's move until all of them have landed.

It follows the same spirit as the classic "lem-in" pathfinding exercise,
reworked around drones, hubs, and airspace rules (zone types, capacities,
link capacities) instead of ants and rooms.

## Requirements

- Python 3.10+
- `pip` (for `flake8` and `mypy`, used for linting/type-checking only —
  the program itself has no third-party dependencies)

## Setup

```bash
make install   # installs flake8 and mypy
```

## Usage

```bash
python3 main.py <config_file.txt>
# or
make run MAP=<config_file.txt>   # defaults to map.txt
```

Each line of output is one simulation turn, listing every drone move made
that turn as `D<id>-<destination>` (destination is either a hub name once
the drone lands, or a connection name while it's still in transit across a
2-turn/restricted link). The last line printed is the total number of
turns.

```bash
make debug MAP=<config_file.txt>   # run under pdb
make clean                         # remove caches (__pycache__, mypy/pytest caches, *.pyc)
```

## Config file format

```
nb_drones: <n>
start_hub: <name> <x> <y> [metadata]
end_hub:   <name> <x> <y> [metadata]
hub:       <name> <x> <y> [metadata]
connection: <zone1>-<zone2> [metadata]
```

- `nb_drones` must appear exactly once, before any `start_hub`/`end_hub`
  that relies on it as a default `max_drones`.
- Exactly one `start_hub` and one `end_hub` are required; any number of
  plain `hub` lines.
- Hub names are unique and may not contain `-`; each `(x, y)` coordinate
  pair must also be unique.
- `connection: a-b` links two already-declared hubs; a link may only be
  declared once (in either direction).
- Blank lines and lines starting with `#` are ignored.

### Hub metadata

`[zone=<type> color=<color> max_drones=<n>]`, all keys optional:

| key | values | default |
|---|---|---|
| `zone` | `normal`, `priority`, `restricted`, `blocked` | `normal` |
| `color` | any of the named ANSI colors in `metadata.py` | none |
| `max_drones` | positive integer (capacity of the hub) | `1` for `hub`, `nb_drones` for `start_hub`/`end_hub` |

Zone types affect the simulation:
- `normal` / `priority` — costs 1 turn to enter; `priority` zones are
  preferred by the pathfinder.
- `restricted` — costs 2 turns to enter.
- `blocked` — no drone may ever enter.

### Connection metadata

`[max_link_capacity=<n>]` — how many drones may cross the link in the
same turn (default `1`).

See [`map.txt`](map.txt) for a worked example, and [`maps/`](maps/) for a
graded set of sample maps from easy to challenger difficulty (see
[`maps/README.md`](maps/README.md)).

## Project layout

| file | role |
|---|---|
| [`main.py`](main.py) | CLI entry point: parses args, wires parser → graph → simulation |
| [`parser.py`](parser.py) | Reads and validates the config file into `Config` objects |
| [`graph.py`](graph.py) | Builds the `Zone`/`Connection` graph and computes candidate paths |
| [`simulation.py`](simulation.py) | Assigns drones to paths and runs the turn-by-turn simulation |
| [`metadata.py`](metadata.py) | `ZoneType` enum and terminal `Color` codes |

## Linting and type-checking

```bash
make lint          # flake8 + mypy (project ruleset)
make lint-strict    # flake8 + mypy --strict
```
