import plotly.graph_objects as go
import numpy as np
from redistricting.colors import PARTY_A_COLOR, PARTY_B_COLOR
import os

GRID_SIZE = 50
NUM_DISTRICTS = 18

def visualize(voter_grid, prob_a, best_map, best_wins, best_compact, best_scores, best_cscore, target_wins, output_dir="media"):
    os.makedirs(output_dir, exist_ok=True)
    filename = "redistricting_result.html"
    filepath = os.path.join(output_dir, filename)
    
    # Plotly heatmap for voters
    fig = go.Figure()
    
    # Party A (0) is Blue, Party B (1) is Red
    colorscale = [[0, PARTY_A_COLOR], [1, PARTY_B_COLOR]]
    
    fig.add_trace(go.Heatmap(
        z=voter_grid,
        colorscale=colorscale,
        showscale=False
    ))
    
    # Add district lines
    for r in range(GRID_SIZE):
        for c in range(GRID_SIZE):
            # Vertical border
            if c + 1 < GRID_SIZE and best_map[r, c] != best_map[r, c+1]:
                fig.add_shape(type="line", x0=c+0.5, y0=r-0.5, x1=c+0.5, y1=r+0.5, line=dict(color="black", width=2))
            # Horizontal border
            if r + 1 < GRID_SIZE and best_map[r, c] != best_map[r+1, c]:
                fig.add_shape(type="line", x0=c-0.5, y0=r+0.5, x1=c+0.5, y1=r+0.5, line=dict(color="black", width=2))
    
    fig.update_layout(
        title=f"Selected Map – Party A wins {best_wins}/{NUM_DISTRICTS} (Compact: {best_compact:.3f})",
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        plot_bgcolor='white',
        width=600,
        height=600
    )
    
    fig.write_html(filepath)
    return filepath
