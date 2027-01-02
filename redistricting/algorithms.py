import heapq

import numpy as np
from scipy import sparse
from scipy.optimize import Bounds, LinearConstraint, milp

from redistricting.grid import GRID_SIZE, neighbours
from redistricting.metrics import IDEAL_SIZE, NUM_DISTRICTS, POPULATION_TOLERANCE

CELLS_PER_DISTRICT = GRID_SIZE * GRID_SIZE // NUM_DISTRICTS

def _bisect(region, num_parts, rng, attempts=3):
    """Recursively bisect a region into num_parts, picking the most compact split."""
    if num_parts == 1:
        return [region]
    left_parts = num_parts // 2
    right_parts = num_parts - left_parts
    left_size = round(len(region) * left_parts / num_parts)

    best_split = None
    best_score = -1

    for _ in range(attempts):
        axis = rng.choice([0, 1])
        noise = [(rc[axis] + rng.gauss(0, 0.5), rc[1 - axis], rc) for rc in region]
        noise.sort()
        ordered = [item[2] for item in noise]

        left = ordered[:left_size]
        right = ordered[left_size:]

        score = _bbox_compactness(left) + _bbox_compactness(right)
        if score > best_score:
            best_score = score
            best_split = (left, right)

    left, right = best_split
    return _bisect(left, left_parts, rng, attempts) + _bisect(right, right_parts, rng, attempts)


def _bbox_compactness(cells):
    """Quick compactness proxy: area / bounding-box area."""
    if not cells:
        return 0
    rs = [c[0] for c in cells]
    cs = [c[1] for c in cells]
    if not rs or not cs: return 0
    bbox_area = (max(rs) - min(rs) + 1) * (max(cs) - min(cs) + 1)
    return len(cells) / bbox_area

def _balanced_split(cells, rng):
    """Splits a connected region into two connected halves of near-equal size, or returns None.

    Draws a random spanning tree, then looks for a branch that holds about half of the cells.
    """
    root = rng.choice(sorted(cells))
    parent = {root: None}
    order = [root]
    # Prim's algorithm with random weights.
    frontier = [(rng.random(), n, root) for n in neighbours(*root) if n in cells]
    heapq.heapify(frontier)
    while frontier:
        _, cell, source = heapq.heappop(frontier)
        if cell in parent:
            continue
        parent[cell] = source
        order.append(cell)
        for n in neighbours(*cell):
            if n in cells and n not in parent:
                heapq.heappush(frontier, (rng.random(), n, cell))

    weights = dict.fromkeys(cells, 1)
    for cell in reversed(order[1:]):
        weights[parent[cell]] += weights[cell]
    slack = IDEAL_SIZE * POPULATION_TOLERANCE
    cuts = [
        cell for cell in order[1:]
        if all(abs(size - IDEAL_SIZE) <= slack for size in (weights[cell], len(cells) - weights[cell]))
    ]
    if not cuts:
        return None
    branch = {rng.choice(cuts)}
    for cell in order:
        if parent[cell] in branch:
            branch.add(cell)
    return branch


def algorithm_recombination(rng, iterations=100):
    """Recombination (ReCom): merge two districts that touch, then split them again along a random spanning tree."""
    from redistricting.legal import enforce_contiguity

    district_map = enforce_contiguity(algorithm_bisection(rng))
    for _ in range(iterations):
        r, c = rng.randrange(GRID_SIZE), rng.randrange(GRID_SIZE)
        d1 = district_map[r, c]
        others = sorted({int(district_map[n]) for n in neighbours(r, c)} - {int(d1)})
        if not others:
            continue
        d2 = rng.choice(others)
        cells = set(map(tuple, np.argwhere((district_map == d1) | (district_map == d2)).tolist()))
        half = _balanced_split(cells, rng)
        if half is None:
            continue
        for cell in cells:
            district_map[cell] = d1 if cell in half else d2
    return district_map

def algorithm_genetic(rng, population_size=10, generations=20):
    """Genetic Algorithm: evolve a population of maps."""
    from redistricting.metrics import all_polsby_popper
    from redistricting.legal import enforce_contiguity

    np_rng = np.random.default_rng(rng.randint(0, 2**31))

    population = [algorithm_bisection(rng) for _ in range(population_size)]
    for _ in range(generations):
        scores = [np.mean(all_polsby_popper(pop)) for pop in population]
        population = [x for _, x in sorted(zip(scores, population), key=lambda x: x[0], reverse=True)]

        next_gen = population[:2]
        while len(next_gen) < population_size:
            p1, p2 = rng.sample(population[:5], 2)
            child = p1.copy()
            mask = np_rng.random((GRID_SIZE, GRID_SIZE)) > 0.5
            child[mask] = p2[mask]
            child = enforce_contiguity(child)
            next_gen.append(child)
        population = next_gen
    return population[0]

def algorithm_integer_programming(rng, rounds=4, block=2):
    """Equal-population districts from an integer program (after Hess et al., 1965).

    Each block of cells is assigned to one district centre, minimizing total squared
    distance while keeping district populations within one block of each other. The
    centres then move to the middle of their districts and the program is solved again.
    """
    side = GRID_SIZE // block
    blocks = np.array([(r, c) for r in range(side) for c in range(side)], dtype=float)
    n = len(blocks)
    centres = blocks[rng.sample(range(n), NUM_DISTRICTS)]

    # x[b * NUM_DISTRICTS + d] is 1 when block b belongs to district d.
    one_district_each = sparse.kron(sparse.eye(n), np.ones((1, NUM_DISTRICTS)))
    population = sparse.kron(np.ones((1, n)), sparse.eye(NUM_DISTRICTS))
    constraints = [
        LinearConstraint(one_district_each, 1, 1),
        LinearConstraint(population, n // NUM_DISTRICTS, -(-n // NUM_DISTRICTS)),
    ]

    assignment = None
    for _ in range(rounds):
        cost = ((blocks[:, None, :] - centres[None, :, :]) ** 2).sum(axis=2)
        solution = milp(cost.ravel(), integrality=np.ones(cost.size),
                        bounds=Bounds(0, 1), constraints=constraints)
        if solution.x is None:
            raise RuntimeError(f"Integer program failed: {solution.message}")
        previous, assignment = assignment, solution.x.reshape(n, NUM_DISTRICTS).argmax(axis=1)
        if previous is not None and np.array_equal(previous, assignment):
            break
        centres = np.array([blocks[assignment == d].mean(axis=0) for d in range(NUM_DISTRICTS)])

    return np.kron(assignment.reshape(side, side), np.ones((block, block), dtype=int))

def algorithm_mcmc_flip(rng, steps=500):
    """Single-node flip MCMC proposal."""
    district_map = algorithm_bisection(rng)
    for _ in range(steps):
        r, c = rng.randint(0, GRID_SIZE-1), rng.randint(0, GRID_SIZE-1)
        # Try flipping to a neighbor's district
        d = district_map[r, c]
        neighbors = []
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r+dr, c+dc
            if 0 <= nr < GRID_SIZE and 0 <= nc < GRID_SIZE and district_map[nr, nc] != d:
                neighbors.append(district_map[nr, nc])
        if neighbors:
            district_map[r, c] = rng.choice(neighbors)
    return district_map


def algorithm_bisection(rng):
    """Generate a district map via compactness-constrained recursive bisection."""
    all_cells = [(r, c) for r in range(GRID_SIZE) for c in range(GRID_SIZE)]
    rng.shuffle(all_cells)
    districts = _bisect(all_cells, NUM_DISTRICTS, rng)
    district_map = np.full((GRID_SIZE, GRID_SIZE), -1, dtype=int)
    for idx, cells in enumerate(districts):
        for r, c in cells:
            district_map[r, c] = idx
    return district_map


def algorithm_flood_fill(rng):
    """Grow districts from random seeds via BFS with compactness bias."""
    district_map = np.full((GRID_SIZE, GRID_SIZE), -1, dtype=int)
    all_cells = [(r, c) for r in range(GRID_SIZE) for c in range(GRID_SIZE)]
    rng.shuffle(all_cells)
    seeds = all_cells[:NUM_DISTRICTS]

    centroids_r = [float(s[0]) for s in seeds]
    centroids_c = [float(s[1]) for s in seeds]

    queues = []
    sizes = [0] * NUM_DISTRICTS
    for idx, (r, c) in enumerate(seeds):
        district_map[r, c] = idx
        sizes[idx] = 1
        q = []
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < GRID_SIZE and 0 <= nc < GRID_SIZE:
                dist_to_centroid = abs(nr - centroids_r[idx]) + abs(nc - centroids_c[idx])
                q.append((dist_to_centroid, nr, nc))
        q.sort()
        queues.append(q)

    active = list(range(NUM_DISTRICTS))
    while active:
        next_active = []
        rng.shuffle(active)
        for idx in active:
            if sizes[idx] >= CELLS_PER_DISTRICT:
                continue
            expanded = False
            while queues[idx]:
                _, nr, nc = queues[idx].pop(0)
                if district_map[nr, nc] != -1:
                    continue
                district_map[nr, nc] = idx
                sizes[idx] += 1
                centroids_r[idx] = (centroids_r[idx] * (sizes[idx] - 1) + nr) / sizes[idx]
                centroids_c[idx] = (centroids_c[idx] * (sizes[idx] - 1) + nc) / sizes[idx]
                expanded = True
                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nnr, nnc = nr + dr, nc + dc
                    if 0 <= nnr < GRID_SIZE and 0 <= nnc < GRID_SIZE and district_map[nnr, nnc] == -1:
                        d2c = abs(nnr - centroids_r[idx]) + abs(nnc - centroids_c[idx])
                        queues[idx].append((d2c, nnr, nnc))
                queues[idx].sort()
                break
            if expanded and sizes[idx] < CELLS_PER_DISTRICT:
                next_active.append(idx)
        active = next_active

    # Growth can stop with pockets of unassigned cells left. Fill them from their edges
    # inward, giving each cell to the smallest district next to it.
    while (district_map == -1).any():
        for r, c in np.argwhere(district_map == -1):
            neighbors = [
                district_map[nr, nc]
                for nr, nc in [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]
                if 0 <= nr < GRID_SIZE and 0 <= nc < GRID_SIZE and district_map[nr, nc] != -1
            ]
            if neighbors:
                smallest = min(neighbors, key=lambda d: sizes[d])
                district_map[r, c] = smallest
                sizes[smallest] += 1

    return district_map

def algorithm_weighted_kmeans(rng, rounds=60):
    """k-means where each centre has a handicap, adjusted until every district attracts about as many cells."""
    from redistricting.legal import enforce_contiguity

    cells = np.array([(r, c) for r in range(GRID_SIZE) for c in range(GRID_SIZE)], dtype=float)
    centres = cells[rng.sample(range(len(cells)), NUM_DISTRICTS)]
    handicap = np.zeros(NUM_DISTRICTS)
    for _ in range(rounds):
        distance = ((cells[:, None, :] - centres[None, :, :]) ** 2).sum(axis=2)
        assignment = (distance + handicap).argmin(axis=1)
        sizes = np.bincount(assignment, minlength=NUM_DISTRICTS)
        handicap += 0.3 * (sizes - IDEAL_SIZE)
        for d in np.flatnonzero(sizes):
            centres[d] = cells[assignment == d].mean(axis=0)
    return enforce_contiguity(assignment.reshape(GRID_SIZE, GRID_SIZE))


ALGORITHMS = {
    "bisection": algorithm_bisection,
    "flood_fill": algorithm_flood_fill,
    "recombination": algorithm_recombination,
    "genetic": algorithm_genetic,
    "integer_programming": algorithm_integer_programming,
    "mcmc_flip": algorithm_mcmc_flip,
    "weighted_kmeans": algorithm_weighted_kmeans,
}
