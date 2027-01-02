# Algorithm comparison

Each algorithm drew 20 maps per target, over the same 2,500 voters (seed 42). Every map was then refined by simulated annealing, so the table compares starting points, not finished methods.

Run `uv run python compare.py` to rebuild this file.

| Algorithm | Hit 4 of 18 wins | Hit 9 of 18 wins | Hit 12 of 18 wins | Compactness of best map at 9 wins | Seconds for 60 maps |
|:---|---:|---:|---:|---:|---:|
| bisection | 15/20 | 20/20 | 20/20 | 0.67 | 6.6 |
| flood_fill | 14/20 | 20/20 | 18/20 | 0.58 | 4.6 |
| recombination | 15/20 | 20/20 | 19/20 | 0.64 | 5.0 |
| genetic | 14/20 | 20/20 | 18/20 | 0.69 | 10.6 |
| integer_programming | 18/20 | 20/20 | 18/20 | 0.66 | 13.7 |
| mcmc_flip | 14/20 | 20/20 | 18/20 | 0.66 | 4.7 |
| weighted_kmeans | 15/20 | 20/20 | 16/20 | 0.69 | 5.7 |

Compactness is the mean Polsby-Popper score, where a circle scores 1 and a square 0.785.
