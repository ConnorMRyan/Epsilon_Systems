"""Simulated annealing over district maps, one border cell at a time."""
import math
import random

import numpy as np

from redistricting.grid import GRID_SIZE, neighbours
from redistricting.metrics import IDEAL_SIZE, NUM_DISTRICTS, POPULATION_TOLERANCE

SAFE_LEAD = 5  # The lead, in voters, that counts as a safe win.
BORDER_WEIGHT = 0.9
SEAT_WEIGHT = 0.9
START_TEMP = 2.5
END_TEMP = 0.12

NEIGHBOURS = [[r * GRID_SIZE + c for r, c in neighbours(i // GRID_SIZE, i % GRID_SIZE)] for i in range(GRID_SIZE ** 2)]


def _seat_cost(leads, target):
    """How many voters the map is short of `target` safe wins for Party A and safe wins for B everywhere else.

    Most single moves don't change who wins, so counting wins gives the search nothing to follow. This does.
    """
    first_win = len(leads) - target
    return sum(max(0, SAFE_LEAD - (lead if k >= first_win else -lead)) for k, lead in enumerate(sorted(leads)))


def _population_cost(size):
    over = abs(size - IDEAL_SIZE) - IDEAL_SIZE * POPULATION_TOLERANCE
    return 4 + 4 * over if over > 0 else 0


def _stays_connected(cells, cell, district):
    """Whether a district is still one piece after giving up a cell."""
    own = [j for j in NEIGHBOURS[cell] if cells[j] == district]
    if len(own) < 2:
        return bool(own)  # A district can't be emptied.
    missing = set(own[1:])
    seen = {cell, own[0]}
    stack = [own[0]]
    while stack:
        for j in NEIGHBOURS[stack.pop()]:
            if j not in seen and cells[j] == district:
                missing.discard(j)
                if not missing:
                    return True
                seen.add(j)
                stack.append(j)
    return False


def simulated_annealing(voter_grid, district_map, target, steps=200_000, rng=None):
    """Move borders toward the target number of wins, equal populations and short borders.

    Expects connected districts, and keeps them connected.
    """
    rng = rng or random.Random()
    swing = [1 if voter == 0 else -1 for voter in voter_grid.ravel().tolist()]
    cells = district_map.ravel().tolist()
    sizes = [0] * NUM_DISTRICTS
    leads = [0] * NUM_DISTRICTS
    for i, d in enumerate(cells):
        sizes[d] += 1
        leads[d] += swing[i]

    seats = _seat_cost(leads, target)
    temp = START_TEMP
    cooling = (END_TEMP / START_TEMP) ** (1 / steps)
    for _ in range(steps):
        temp *= cooling
        i = int(rng.random() * len(cells))
        around = NEIGHBOURS[i]
        old = cells[i]
        new = cells[around[int(rng.random() * len(around))]]
        if new == old:
            continue

        border = 0
        for j in around:
            border += (cells[j] == old) - (cells[j] == new)
        population = (
            _population_cost(sizes[old] - 1) + _population_cost(sizes[new] + 1)
            - _population_cost(sizes[old]) - _population_cost(sizes[new])
        )
        leads[old] -= swing[i]
        leads[new] += swing[i]
        new_seats = _seat_cost(leads, target)
        delta = border * BORDER_WEIGHT + population + (new_seats - seats) * SEAT_WEIGHT

        # The connection check is the slowest step, so it only runs on moves that pass the others.
        if (delta <= 0 or rng.random() < math.exp(-delta / temp)) and _stays_connected(cells, i, old):
            cells[i] = new
            sizes[old] -= 1
            sizes[new] += 1
            seats = new_seats
        else:
            leads[old] += swing[i]
            leads[new] -= swing[i]

    return np.array(cells).reshape(district_map.shape)
