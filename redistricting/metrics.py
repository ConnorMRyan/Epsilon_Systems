import numpy as np
import math

from scipy import ndimage

from redistricting.grid import GRID_SIZE

NUM_DISTRICTS = 18
IDEAL_SIZE = GRID_SIZE ** 2 / NUM_DISTRICTS
# How far a district may be from equal population, as a share of the average.
POPULATION_TOLERANCE = 0.05


def check_districts(district_map):
    """Whether every district is one connected piece, and how far the worst one is from equal population."""
    pieces = [ndimage.label(district_map == d)[1] for d in range(NUM_DISTRICTS)]
    sizes = np.bincount(district_map.ravel(), minlength=NUM_DISTRICTS)
    deviation = float(np.abs(sizes / IDEAL_SIZE - 1).max())
    return {
        "connected": all(n == 1 for n in pieces),
        "population_deviation": deviation,
        "equal_population": deviation <= POPULATION_TOLERANCE,
    }

def all_polsby_popper(district_map):
    """Polsby-Popper score (4*pi*area / perimeter^2) for each district.

    The perimeter counts every exposed cell side: borders with other districts
    and the edge of the grid.
    """
    padded = np.pad(district_map, 1, constant_values=-1)
    centre = padded[1:-1, 1:-1]
    exposed_sides = (
        (centre != padded[:-2, 1:-1]).astype(int)
        + (centre != padded[2:, 1:-1])
        + (centre != padded[1:-1, :-2])
        + (centre != padded[1:-1, 2:])
    )

    scores = []
    for d in range(NUM_DISTRICTS):
        mask = district_map == d
        area = int(np.sum(mask))
        if area == 0:
            scores.append(0.0)
            continue
        perimeter = int(np.sum(exposed_sides[mask]))
        scores.append(4 * math.pi * area / perimeter ** 2)
    return scores


def mean_compactness(district_map):
    """Return the mean Polsby-Popper score across all districts."""
    scores = all_polsby_popper(district_map)
    return float(np.mean(scores)), scores


def count_a_wins(voter_grid, district_map):
    """Return the number of districts won by Party A (value 0)."""
    wins = 0
    for d in range(NUM_DISTRICTS):
        mask = district_map == d
        a_count = int(np.sum(voter_grid[mask] == 0))
        b_count = int(np.sum(voter_grid[mask] == 1))
        if a_count > b_count:
            wins += 1
        elif a_count == b_count and a_count > 0:
            wins += 0.5
    return wins


def partisan_advantage(voter_grid, district_map):
    """Compute partisan advantage: fraction of districts won by A minus 0.5."""
    return count_a_wins(voter_grid, district_map) / NUM_DISTRICTS - 0.5


def composite_score(a_wins, compactness, target, beta=0.5):
    """Composite scoring metric balancing partisan advantage and compactness."""
    return abs(a_wins - target) - (beta * compactness)

def calculate_fairness_metrics(voter_grid, district_map):
    """
    Calculates the Efficiency Gap and Mean-Median Difference. Positive values favor Party A.
    Assumes Party A is represented by 0 and Party B by 1.
    """
    wasted_a = 0
    wasted_b = 0
    a_vote_shares = []

    for d in range(NUM_DISTRICTS):
        mask = district_map == d
        votes_a = int(np.sum(voter_grid[mask] == 0))
        votes_b = int(np.sum(voter_grid[mask] == 1))
        total_votes = votes_a + votes_b

        if total_votes == 0:
            continue

        a_vote_shares.append(votes_a / total_votes)

        # Threshold to win is 50% + 1 vote
        win_threshold = (total_votes // 2) + 1

        if votes_a > votes_b:
            wasted_a += (votes_a - win_threshold)
            wasted_b += votes_b
        elif votes_b > votes_a:
            wasted_b += (votes_b - win_threshold)
            wasted_a += votes_a

    total_votes_overall = voter_grid.size

    # Positive EG favors Party A (B wasted more votes), Negative favors Party B
    efficiency_gap = (wasted_b - wasted_a) / total_votes_overall if total_votes_overall > 0 else 0.0

    mean_share = float(np.mean(a_vote_shares))
    median_share = float(np.median(a_vote_shares))
    # A mean above the median means A's voters are packed into a few districts, which hurts A. Subtracting this
    # way round makes positive favor A, as it does for the efficiency gap.
    median_mean_diff = median_share - mean_share

    return {
        "efficiency_gap": efficiency_gap,
        "median_mean_diff": median_mean_diff,
        "mean_a_share": mean_share,
        "median_a_share": median_share
    }
