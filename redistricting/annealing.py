import random
import math
import numpy as np
from redistricting.metrics import count_a_wins, mean_compactness, composite_score

GRID_SIZE = 50
NUM_DISTRICTS = 18

def _find_boundary_cells(district_map):
    """Find cells on district boundaries (adjacent to a different district)."""
    rows, cols = district_map.shape
    boundary = []
    for r in range(rows):
        for c in range(cols):
            d = district_map[r, c]
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and district_map[nr, nc] != d:
                    boundary.append((r, c))
                    break
    return boundary


def _check_still_connected(district_map, r, c, old_d):
    """Quick check: would removing (r,c) from district old_d disconnect it?"""
    mask = (district_map == old_d)
    mask[r, c] = False
    total = int(np.sum(mask))
    if total == 0:
        return False  # can't empty a district

    # Find a starting cell
    start = None
    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        nr, nc = r + dr, c + dc
        if 0 <= nr < GRID_SIZE and 0 <= nc < GRID_SIZE and mask[nr, nc]:
            start = (nr, nc)
            break
    if start is None:
        coords = np.argwhere(mask)
        if len(coords) == 0:
            return False
        start = (int(coords[0, 0]), int(coords[0, 1]))

    # BFS
    visited = set()
    queue = [start]
    visited.add(start)
    while queue:
        cr, cc = queue.pop()
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = cr + dr, cc + dc
            if (nr, nc) not in visited and 0 <= nr < GRID_SIZE and 0 <= nc < GRID_SIZE and mask[nr, nc]:
                visited.add((nr, nc))
                queue.append((nr, nc))

    return len(visited) == total


def simulated_annealing(voter_grid, district_map, target, temp=2.0, cooling=0.995, steps=300, rng=None):
    """Improve a district map via simulated annealing toward the target wins."""
    if rng is None:
        rng = random.Random()

    dm = district_map.copy()
    current_wins = count_a_wins(voter_grid, dm)
    current_compact, _ = mean_compactness(dm)
    current_score = composite_score(current_wins, current_compact, target)

    for step in range(steps):
        boundary = _find_boundary_cells(dm)
        if not boundary:
            break

        r, c = boundary[rng.randint(0, len(boundary) - 1)]
        old_d = dm[r, c]

        neighbours = set()
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < GRID_SIZE and 0 <= nc < GRID_SIZE and dm[nr, nc] != old_d:
                neighbours.add(dm[nr, nc])

        if not neighbours:
            continue

        new_d = rng.choice(list(neighbours))

        # Check connectivity before swapping
        if not _check_still_connected(dm, r, c, old_d):
            continue

        # Perform swap
        dm[r, c] = new_d
        new_wins = count_a_wins(voter_grid, dm)
        new_compact, _ = mean_compactness(dm)
        new_score = composite_score(new_wins, new_compact, target)

        delta = new_score - current_score
        # Accept if better (lower score) or probabilistically if worse
        if delta < 0 or rng.random() < math.exp(-delta / max(temp, 1e-10)):
            current_wins = new_wins
            current_compact = new_compact
            current_score = new_score
        else:
            dm[r, c] = old_d  # revert

        temp *= cooling

    return dm
