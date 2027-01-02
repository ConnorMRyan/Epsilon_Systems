from scipy import ndimage
import numpy as np
from collections import deque

from redistricting.grid import GRID_SIZE
from redistricting.metrics import NUM_DISTRICTS

def enforce_contiguity(district_map):
    """Ensure every district forms a single connected component."""
    dm = district_map.copy()
    struct = ndimage.generate_binary_structure(2, 1)  # 4-connectivity

    for d in range(NUM_DISTRICTS):
        mask = (dm == d)
        labeled, num_features = ndimage.label(mask, structure=struct)
        if num_features <= 1:
            continue
        # Keep the largest component, reassign others
        component_sizes = ndimage.sum(mask, labeled, range(1, num_features + 1))
        largest = np.argmax(component_sizes) + 1
        for comp in range(1, num_features + 1):
            if comp == largest:
                continue
            fragment_cells = list(zip(*np.where(labeled == comp)))
            for r, c in fragment_cells:
                # Find a neighbouring district to assign to
                assigned = False
                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < GRID_SIZE and 0 <= nc < GRID_SIZE and dm[nr, nc] != d:
                        dm[r, c] = dm[nr, nc]
                        assigned = True
                        break
                if not assigned:
                    # Fallback: assign to nearest non-d cell via BFS
                    q = deque([(r, c)])
                    visited = {(r, c)}
                    while q:
                        cr, cc = q.popleft()
                        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                            nr, nc = cr + dr, cc + dc
                            if (nr, nc) in visited:
                                continue
                            if 0 <= nr < GRID_SIZE and 0 <= nc < GRID_SIZE:
                                if dm[nr, nc] != d:
                                    dm[r, c] = dm[nr, nc]
                                    assigned = True
                                    break
                                visited.add((nr, nc))
                                q.append((nr, nc))
                        if assigned:
                            break
    return dm
