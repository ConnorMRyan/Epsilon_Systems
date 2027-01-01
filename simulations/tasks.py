import os

from celery import shared_task
from celery.signals import worker_ready

from redistricting.metrics import calculate_fairness_metrics
from redistricting.pipeline import run_redistricting_pipeline
from redistricting.visualization import visualize

from .jobs import claim, finish, heartbeat, watch_for_lost_jobs


@shared_task(ignore_result=True)
def run_simulation_task(sim_id):
    sim = claim(sim_id)
    if sim is None:
        return

    try:
        with heartbeat(sim):
            result, voter_grid, prob_a, _ = run_redistricting_pipeline(
                sim.mode, sim.party, sim.algorithm, sim.target_pct, sim.iterations, sim.seed,
                sim.legal, sim.animate, sim.comparison
            )
            fairness = calculate_fairness_metrics(voter_grid, result.best_map)
            viz_path = visualize(
                voter_grid, prob_a, result.best_map, result.best_wins, result.best_compactness, [], result.best_score,
                sim.target_pct * 18 // 100, filename=f'{sim.pk}.html'
            )
    except Exception as e:
        finish(sim, status='Failed', error=f'{type(e).__name__}: {e}')
        raise

    finish(
        sim,
        status='Completed',
        best_wins=result.best_wins,
        compactness=result.best_compactness,
        score=result.best_score,
        map_image_path=os.path.basename(viz_path),
        fairness_metrics=fairness,
    )


def enqueue(sim_id):
    # The job is already saved, so fail straight away if Redis is down instead of retrying while the user waits.
    run_simulation_task.apply_async(args=[str(sim_id)], retry=False)


@worker_ready.connect
def start_watching(**_):
    watch_for_lost_jobs(enqueue)
