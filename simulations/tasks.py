from celery import shared_task
from redistricting.pipeline import run_redistricting_pipeline
from redistricting.metrics import calculate_fairness_metrics
from redistricting.visualization import visualize
from .models import SimulationHistory
import os

@shared_task
def run_simulation_task(sim_id, mode, party, algorithm, target_pct, iterations, seed, legal, animate, comparison):
    sim = SimulationHistory.objects.get(pk=sim_id)
    sim.status = 'Running'
    sim.save()

    try:
        # Run the simulation pipeline
        result, voter_grid, prob_a, best_scores = run_redistricting_pipeline(
            mode, party, algorithm, target_pct, iterations, seed, legal, animate, comparison
        )

        # Calculate the new fairness metrics
        fairness = calculate_fairness_metrics(voter_grid, result.best_map)
        
        # Visualize
        viz_path = visualize(voter_grid, prob_a, result.best_map, result.best_wins, result.best_compactness, [], result.best_score, target_pct * 18 // 100)

        # Update the simulation record
        sim.best_wins = result.best_wins
        sim.compactness = result.best_compactness
        sim.score = result.best_score
        sim.map_image_path = os.path.basename(viz_path) # Save just filename or relative path
        sim.fairness_metrics = fairness
        sim.status = 'Completed'
        sim.save()

    except Exception as e:
        sim.status = 'Failed'
        sim.save()
        raise e