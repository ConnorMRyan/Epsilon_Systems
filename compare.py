"""Writes algorithm_comparison.md: how each algorithm does on the same voters and targets."""
import time

from redistricting.algorithms import ALGORITHMS
from redistricting.metrics import NUM_DISTRICTS
from redistricting.pipeline import run_redistricting_pipeline

MAPS = 20
SEED = 42
TARGETS = [4, 9, 12]

if __name__ == "__main__":
    lines = [
        "# Algorithm comparison",
        "",
        f"Each algorithm drew {MAPS} maps per target, over the same 2,500 voters (seed {SEED}). Every map was then refined "
        "by simulated annealing, so the table compares starting points, not finished methods.",
        "",
        "Run `uv run python compare.py` to rebuild this file.",
        "",
        "| Algorithm | " + " | ".join(f"Hit {t} of {NUM_DISTRICTS} wins" for t in TARGETS)
        + f" | Compactness of best map at {TARGETS[1]} wins | Seconds for {MAPS * len(TARGETS)} maps |",
        "|:---|" + "---:|" * (len(TARGETS) + 2),
    ]
    for name in ALGORITHMS:
        start = time.perf_counter()
        rows = [
            run_redistricting_pipeline("gerrymander", "A", name, 100 * t / NUM_DISTRICTS, MAPS, SEED)[0].by_algorithm[0]
            for t in TARGETS
        ]
        seconds = time.perf_counter() - start
        hits = " | ".join(f"{row['hit_target']}/{MAPS}" for row in rows)
        lines.append(f"| {name} | {hits} | {rows[1]['compactness']:.2f} | {seconds:.1f} |")
    lines += ["", "Compactness is the mean Polsby-Popper score, where a circle scores 1 and a square 0.785."]
    with open("algorithm_comparison.md", "w") as f:
        f.write("\n".join(lines) + "\n")
