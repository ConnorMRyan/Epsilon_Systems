from dataclasses import dataclass
import numpy as np
import random
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing

from redistricting.grid import create_voter_grid
from redistricting.algorithms import (
    algorithm_bisection, 
    algorithm_flood_fill,
    algorithm_recombination,
    algorithm_genetic,
    algorithm_integer_programming,
    algorithm_mcmc_flip,
    algorithm_weighted_kmeans
)
from redistricting.legal import enforce_contiguity
from redistricting.annealing import simulated_annealing
from redistricting.metrics import count_a_wins, mean_compactness, composite_score

GRID_SIZE = 50
NUM_DISTRICTS = 18

@dataclass
class RedistrictingResult:
    best_map: np.ndarray
    best_algorithm: str
    best_wins: float
    best_compactness: float
    best_score: float
    png_path: str = "redistricting_result.png"

def _run_single_iteration(args):
    i, voter_grid_bytes, voter_grid_shape, seed, target_wins, algorithm = args
    voter_grid = np.frombuffer(voter_grid_bytes, dtype=int).reshape(voter_grid_shape)
    rng = random.Random(seed)

    algos = {
        "bisection": algorithm_bisection,
        "flood_fill": algorithm_flood_fill,
        "recombination": algorithm_recombination,
        "genetic": algorithm_genetic,
        "integer_programming": algorithm_integer_programming,
        "mcmc_flip": algorithm_mcmc_flip,
        "weighted_kmeans": lambda rng: algorithm_weighted_kmeans(voter_grid, rng)
    }
    
    if algorithm == "All":
        algo_names = list(algos.keys())
        algo_name = algo_names[i % len(algo_names)]
        algo_func = algos[algo_name]
    else:
        algo_name = algorithm
        algo_func = algos.get(algorithm, algorithm_bisection)

    dmap = algo_func(rng)

    dmap = enforce_contiguity(dmap)
    dmap = simulated_annealing(voter_grid, dmap, target=target_wins, rng=rng)
    dmap = enforce_contiguity(dmap)

    a_wins = count_a_wins(voter_grid, dmap)
    mc, scores = mean_compactness(dmap)
    cscore = composite_score(a_wins, mc, target=target_wins)
    return (a_wins, dmap, algo_name, mc, scores, cscore)

def run_redistricting_pipeline(
    mode: str,
    party: str,
    algorithm: str,
    target_pct: float,
    iterations: int,
    seed: int,
    legal: bool,
    animate: bool,
    comparison: bool,
):
    voter_grid, prob_a = create_voter_grid(seed=seed)
    target_wins = NUM_DISTRICTS * target_pct // 100

    voter_bytes = voter_grid.tobytes()
    voter_shape = voter_grid.shape
    
    args_list = [(i, voter_bytes, voter_shape, seed + i, target_wins, algorithm) for i in range(iterations)]

    results = []
    with ProcessPoolExecutor(
        max_workers=min(multiprocessing.cpu_count(), 8),
        # Forking after the solver has started threads can deadlock, so always spawn.
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        futures = {executor.submit(_run_single_iteration, args): args[0] for args in args_list}
        for future in as_completed(futures):
            results.append(future.result())

    best = min(results, key=lambda r: r[5])
    best_wins, best_map, best_algo, best_compact, best_scores, best_cscore = best
    
    return RedistrictingResult(
        best_map=best_map,
        best_algorithm=best_algo,
        best_wins=best_wins,
        best_compactness=best_compact,
        best_score=best_cscore
    ), voter_grid, prob_a, best_scores
