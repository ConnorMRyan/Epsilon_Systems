import plotly.graph_objects as go
from redistricting.colors import PARTY_A_COLOR, PARTY_B_COLOR
import os

from redistricting.metrics import NUM_DISTRICTS

def visualize(voter_grid, best_map, best_wins, best_compact, output_dir="media", filename="redistricting_result.html"):
    os.makedirs(output_dir, exist_ok=True)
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
    
    # One trace holds every border, with gaps between the pieces. A shape for each piece takes about 100 times as long.
    x, y = [], []
    rows, cols = best_map.shape
    for r in range(rows):
        for c in range(cols):
            if c + 1 < cols and best_map[r, c] != best_map[r, c + 1]:
                x += [c + 0.5, c + 0.5, None]
                y += [r - 0.5, r + 0.5, None]
            if r + 1 < rows and best_map[r, c] != best_map[r + 1, c]:
                x += [c - 0.5, c + 0.5, None]
                y += [r + 0.5, r + 0.5, None]
    fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color="black", width=2), hoverinfo="skip"))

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
