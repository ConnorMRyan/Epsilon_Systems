import numpy as np
import math
from scipy import ndimage

NUM_DISTRICTS = 18

def all_polsby_popper(district_map):
    """Compute Polsby-Popper scores using 2D convolution for boundary detection."""
    rows, cols = district_map.shape
    dm = district_map.astype(np.float64)

    # Horizontal kernel: detects left-right boundary
    k_h = np.array([[0, 0, 0],
                     [1, -1, 0],
                     [0, 0, 0]], dtype=np.float64)
    # Vertical kernel: detects up-down boundary
    k_v = np.array([[0, 1, 0],
                     [0, -1, 0],
                     [0, 0, 0]], dtype=np.float64)

    diff_h = ndimage.convolve(dm, k_h, mode='constant', cval=-999)
    diff_v = ndimage.convolve(dm, k_v, mode='constant', cval=-999)

    boundary = (diff_h != 0).astype(np.float64) + (diff_v != 0).astype(np.float64)

    # Also count grid edges as boundaries
    edge_mask = np.zeros((rows, cols), dtype=np.float64)
    edge_mask[0, :] += 1
    edge_mask[-1, :] += 1
    edge_mask[:, 0] += 1
    edge_mask[:, -1] += 1
    boundary += edge_mask

    scores = []
    for d in range(NUM_DISTRICTS):
        mask = district_map == d
        area = int(np.sum(mask))
        if area == 0:
            scores.append(0.0)
            continue
        perimeter = float(np.sum(boundary[mask]))
        if perimeter == 0:
            scores.append(1.0)
        else:
            scores.append((4 * math.pi * area) / (perimeter ** 2))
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
        elif a_count == b_count:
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
    Calculates the Efficiency Gap and Mean-Median Difference.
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
    mean_median_diff = mean_share - median_share

    return {
        "efficiency_gap": efficiency_gap,
        "mean_median_diff": mean_median_diff,
        "mean_a_share": mean_share,
        "median_a_share": median_share
    }