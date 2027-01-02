from dataclasses import dataclass
import numpy as np
import random
from concurrent.futures import ProcessPoolExecutor
import multiprocessing

from redistricting.grid import create_voter_grid
from redistricting.algorithms import ALGORITHMS
from redistricting.legal import enforce_contiguity
from redistricting.annealing import simulated_annealing
from redistricting.metrics import NUM_DISTRICTS, check_districts, composite_score, count_a_wins, mean_compactness

@dataclass
class RedistrictingResult:
    best_map: np.ndarray
    best_algorithm: str
    best_wins: float
    best_compactness: float
    best_score: float
    target_wins: int
    checks: dict
    by_algorithm: list

def _run_single_iteration(args):
    i, voter_grid_bytes, voter_grid_shape, seed, target_wins, algorithm = args
    voter_grid = np.frombuffer(voter_grid_bytes, dtype=int).reshape(voter_grid_shape)
    rng = random.Random(seed)

    # "All" takes the algorithms in turn.
    algo_name = list(ALGORITHMS)[i % len(ALGORITHMS)] if algorithm == "All" else algorithm
    dmap = ALGORITHMS[algo_name](rng)

    dmap = enforce_contiguity(dmap)
    dmap = simulated_annealing(voter_grid, dmap, target=target_wins, rng=rng)

    a_wins = count_a_wins(voter_grid, dmap)
    compactness, _ = mean_compactness(dmap)
    return {
        "map": dmap,
        "algorithm": algo_name,
        "wins": a_wins,
        "hit": a_wins == target_wins,
        "compactness": compactness,
        "score": composite_score(a_wins, compactness, target=target_wins),
        "checks": check_districts(dmap),
    }

def choose_target(mode, party, target_pct, voter_grid):
    """How many districts Party A should win.

    A fair map gives each party seats in proportion to its votes, so only a gerrymander uses `party` and `target_pct`.
    """
    if mode == "fair":
        return round(NUM_DISTRICTS * float(np.mean(voter_grid == 0)))
    wins = round(NUM_DISTRICTS * target_pct / 100)
    return wins if party == "A" else NUM_DISTRICTS - wins


def compare_algorithms(results):
    """One row per algorithm, with its best map and how often its maps hit the target."""
    rows = []
    for name in dict.fromkeys(r["algorithm"] for r in results):
        mine = [r for r in results if r["algorithm"] == name]
        best = min(mine, key=_rank)
        rows.append({
            "algorithm": name,
            "maps": len(mine),
            "hit_target": sum(r["hit"] for r in mine),
            "best_wins": best["wins"],
            "compactness": best["compactness"],
            "population_deviation": best["checks"]["population_deviation"],
        })
    return rows


def _rank(result):
    """Maps that break a rule come last, then the lowest score wins."""
    checks = result["checks"]
    return not (checks["connected"] and checks["equal_population"]), result["score"]


def run_redistricting_pipeline(mode, party, algorithm, target_pct, iterations, seed):
    voter_grid, prob_a = create_voter_grid(seed=seed)
    target_wins = choose_target(mode, party, target_pct, voter_grid)

    args_list = [
        (i, voter_grid.tobytes(), voter_grid.shape, seed + i, target_wins, algorithm) for i in range(iterations)
    ]
    with ProcessPoolExecutor(
        max_workers=min(multiprocessing.cpu_count(), 8),
        # Forking after the solver has started threads can deadlock, so always spawn.
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        # Results come back in order, so a tie always goes to the same map.
        results = list(executor.map(_run_single_iteration, args_list))

    best = min(results, key=_rank)
    return RedistrictingResult(
        best_map=best["map"],
        best_algorithm=best["algorithm"],
        best_wins=best["wins"],
        best_compactness=best["compactness"],
        best_score=best["score"],
        target_wins=target_wins,
        checks=best["checks"],
        by_algorithm=compare_algorithms(results),
    ), voter_grid, prob_a
