import math
import random
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from redistricting.algorithms import (
    algorithm_flood_fill, algorithm_integer_programming, algorithm_recombination, algorithm_weighted_kmeans,
)
from redistricting.annealing import simulated_annealing
from redistricting.grid import create_voter_grid
from redistricting.legal import enforce_contiguity
from redistricting.metrics import (
    all_polsby_popper, calculate_fairness_metrics, check_districts, count_a_wins, mean_compactness,
)
from redistricting.pipeline import choose_target, run_redistricting_pipeline
from redistricting.visualization import visualize


class PolsbyPopperTests(unittest.TestCase):
    def test_square_inside_the_grid(self):
        grid = np.zeros((50, 50), dtype=int)
        grid[10:20, 10:20] = 1
        self.assertAlmostEqual(all_polsby_popper(grid)[1], math.pi / 4)

    def test_square_in_the_corner(self):
        grid = np.zeros((50, 50), dtype=int)
        grid[:10, :10] = 1
        self.assertAlmostEqual(all_polsby_popper(grid)[1], math.pi / 4)

    def test_rectangle(self):
        grid = np.zeros((50, 50), dtype=int)
        grid[5:7, 5:15] = 1
        self.assertAlmostEqual(all_polsby_popper(grid)[1], 4 * math.pi * 20 / 24 ** 2)


class FloodFillTests(unittest.TestCase):
    def test_every_cell_gets_a_district(self):
        for seed in range(20):
            with self.subTest(seed=seed):
                district_map = algorithm_flood_fill(random.Random(seed))
                self.assertEqual(set(np.unique(district_map)), set(range(18)))


class IntegerProgrammingTests(unittest.TestCase):
    def test_assigns_every_cell_with_near_equal_populations(self):
        district_map = algorithm_integer_programming(random.Random(1))
        sizes = np.bincount(district_map.ravel(), minlength=18)
        self.assertEqual(district_map.shape, (50, 50))
        self.assertEqual(len(sizes), 18)
        self.assertLessEqual(sizes.max() - sizes.min(), 4)


class EqualDistrictTests(unittest.TestCase):
    def test_recombination_and_kmeans_keep_districts_connected_and_near_equal(self):
        for algorithm in (algorithm_recombination, algorithm_weighted_kmeans):
            for seed in range(5):
                with self.subTest(algorithm=algorithm.__name__, seed=seed):
                    checks = check_districts(algorithm(random.Random(seed)))
                    self.assertTrue(checks["connected"])
                    self.assertLess(checks["population_deviation"], 0.15)


class AnnealingTests(unittest.TestCase):
    def test_reaches_the_target_without_making_the_map_messier(self):
        voters, _ = create_voter_grid(42)
        start = enforce_contiguity(algorithm_integer_programming(random.Random(0), rounds=1))
        refined = simulated_annealing(voters, start, 9, rng=random.Random(0))
        self.assertEqual(count_a_wins(voters, refined), 9)
        self.assertGreaterEqual(mean_compactness(refined)[0], mean_compactness(start)[0])
        checks = check_districts(refined)
        self.assertTrue(checks["connected"] and checks["equal_population"], checks)


class FairnessTests(unittest.TestCase):
    def setUp(self):
        self.districts = np.minimum(np.arange(2500) // 139, 17).reshape(50, 50)

    def packed(self, party):
        """Packs a party's voters into 4 of 18 districts, leaving it just short of half in the rest."""
        voters = np.full(2500, 1 - party)
        for d in range(18):
            cells = np.flatnonzero(self.districts.ravel() == d)
            voters[cells[:int(len(cells) * (0.95 if d < 4 else 0.37))]] = party
        return voters.reshape(50, 50)

    def test_both_measures_say_that_packing_hurts_the_packed_party(self):
        for party, sign in ((0, -1), (1, 1)):
            metrics = calculate_fairness_metrics(self.packed(party), self.districts)
            self.assertGreater(metrics["efficiency_gap"] * sign, 0)
            self.assertGreater(metrics["median_mean_diff"] * sign, 0)

    def test_an_empty_district_is_not_half_a_win(self):
        voters = np.ones((50, 50), dtype=int)
        self.assertEqual(count_a_wins(voters, np.zeros((50, 50), dtype=int)), 0)


class PipelineTests(unittest.TestCase):
    def test_mode_and_party_change_the_target(self):
        voters, _ = create_voter_grid(42)
        self.assertEqual(choose_target("gerrymander", "A", 65, voters), 12)
        self.assertEqual(choose_target("gerrymander", "B", 65, voters), 6)
        self.assertEqual(choose_target("fair", "B", 65, voters), 9)

    def test_all_runs_every_algorithm(self):
        # With "All", iteration i uses algorithm i, so 7 iterations cover all 7.
        result, *_ = run_redistricting_pipeline("fair", "A", "All", 50, 7, 42)
        self.assertEqual(len(result.by_algorithm), 7)
        self.assertEqual(result.best_wins, 9)
        self.assertTrue(result.checks["connected"] and result.checks["equal_population"])


class VisualizationTests(unittest.TestCase):
    def test_all_borders_are_one_trace(self):
        districts = np.zeros((50, 50), dtype=int)
        districts[:, 25:] = 1
        with tempfile.TemporaryDirectory() as folder, patch("plotly.graph_objects.Figure.write_html", autospec=True) as write:
            visualize(np.zeros((50, 50)), districts, 9, 0.5, output_dir=folder)
        figure = write.call_args.args[0]
        self.assertEqual(len(figure.layout.shapes), 0)
        self.assertEqual(figure.data[1].x[:3], (24.5, 24.5, None))
        self.assertEqual(len(figure.data[1].x), 50 * 3)


if __name__ == "__main__":
    unittest.main()
