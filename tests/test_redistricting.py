import math
import random
import unittest

import numpy as np

from redistricting.algorithms import algorithm_flood_fill, algorithm_integer_programming
from redistricting.metrics import all_polsby_popper
from redistricting.pipeline import run_redistricting_pipeline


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


class PipelineTests(unittest.TestCase):
    def test_all_runs_every_algorithm(self):
        # With "All", iteration i uses algorithm i, so 7 iterations cover all 7.
        result, *_ = run_redistricting_pipeline("fair", "A", "All", 50, 7, 42, False, False, False)
        self.assertEqual(result.best_map.shape, (50, 50))
        self.assertLessEqual(result.best_compactness, 1)


if __name__ == "__main__":
    unittest.main()
