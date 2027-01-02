import numpy as np
import math

GRID_SIZE = 50


def neighbours(r, c):
    """The cells above, below, left and right that are on the grid."""
    around = ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
    return [(nr, nc) for nr, nc in around if 0 <= nr < GRID_SIZE and 0 <= nc < GRID_SIZE]


def create_voter_grid(seed=42):
    """Create a 50x50 voter grid with clustered population densities."""
    rng = np.random.RandomState(seed)

    prob_a = np.full((GRID_SIZE, GRID_SIZE), 0.35)

    # Urban clusters (high Party A density)
    urban_centres = [(12, 12), (38, 35), (25, 25)]
    for cy, cx in urban_centres:
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                dist = math.sqrt((r - cy) ** 2 + (c - cx) ** 2)
                prob_a[r, c] += 0.50 * math.exp(-dist ** 2 / 50)

    # Suburban rings
    suburban_centres = [(12, 38), (40, 10), (8, 30), (35, 20)]
    for cy, cx in suburban_centres:
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                dist = math.sqrt((r - cy) ** 2 + (c - cx) ** 2)
                prob_a[r, c] += 0.20 * math.exp(-dist ** 2 / 80)

    prob_a = np.clip(prob_a, 0.05, 0.95)

    raw = (rng.rand(GRID_SIZE, GRID_SIZE) < prob_a).astype(int)
    voter_grid = 1 - raw

    total = GRID_SIZE * GRID_SIZE
    target_a = total // 2
    a_count = np.sum(voter_grid == 0)
    coords = list(zip(*np.where(voter_grid == (0 if a_count > target_a else 1))))
    rng.shuffle(coords)
    flips_needed = abs(a_count - target_a)
    for i in range(flips_needed):
        r, c = coords[i]
        voter_grid[r, c] = 1 - voter_grid[r, c]

    return voter_grid, prob_a
