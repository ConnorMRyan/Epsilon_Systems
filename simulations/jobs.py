"""Keeps jobs from getting lost. The database row is the record of a job, and a queue message is only a nudge to look at it."""
import logging
import threading
from contextlib import contextmanager
from datetime import timedelta

from django.db import close_old_connections
from django.db.models import F, Q
from django.utils import timezone

from .models import SimulationHistory

log = logging.getLogger(__name__)

HEARTBEAT_SECONDS = 5
LOST_AFTER_SECONDS = 30
CHECK_EVERY_SECONDS = 10
MAX_ATTEMPTS = 3
# A waiting job gets a fresh message this often, in case Redis lost the first one. Extra messages are harmless.
REMIND_AFTER_SECONDS = 600


def claim(sim_id):
    """Takes a waiting job. Returns None if it's already taken or done, so a repeated message does nothing."""
    taken = SimulationHistory.objects.filter(pk=sim_id, status='Pending').update(
        status='Running', attempts=F('attempts') + 1, heartbeat_at=timezone.now(), updated_at=timezone.now()
    )
    return SimulationHistory.objects.get(pk=sim_id) if taken else None


def finish(sim, **values):
    """Saves a job's outcome, unless the job was given to another worker in the meantime."""
    return SimulationHistory.objects.filter(pk=sim.pk, status='Running', attempts=sim.attempts).update(
        updated_at=timezone.now(), **values
    )


@contextmanager
def heartbeat(sim):
    done = threading.Event()

    def beat():
        while not done.wait(HEARTBEAT_SECONDS):
            try:
                finish(sim, heartbeat_at=timezone.now())
            except Exception:
                log.exception('Could not record a heartbeat for %s', sim.pk)
        close_old_connections()

    thread = threading.Thread(target=beat, daemon=True)
    thread.start()
    try:
        yield
    finally:
        done.set()
        thread.join()


def recover_lost_jobs(enqueue):
    """Puts jobs whose worker died back in the queue, and gives up on a job that has been lost too many times."""
    cutoff = timezone.now() - timedelta(seconds=LOST_AFTER_SECONDS)
    recovered = 0
    # Jobs from before heartbeats existed have none.
    for sim in SimulationHistory.objects.filter(Q(heartbeat_at__lt=cutoff) | Q(heartbeat_at=None), status='Running'):
        # Matching on the attempt and heartbeat means that only one worker can win this update.
        same = SimulationHistory.objects.filter(
            pk=sim.pk, status='Running', attempts=sim.attempts, heartbeat_at=sim.heartbeat_at
        )
        if sim.attempts >= MAX_ATTEMPTS:
            same.update(status='Failed', error=f'The worker stopped during all {sim.attempts} attempts.')
        elif same.update(status='Pending', heartbeat_at=None, updated_at=timezone.now()):
            try:
                enqueue(sim.pk)
            except Exception:
                # Hand it back, so that the next check tries again.
                SimulationHistory.objects.filter(pk=sim.pk, status='Pending').update(
                    status='Running', heartbeat_at=sim.heartbeat_at
                )
                raise
            recovered += 1

    overdue = timezone.now() - timedelta(seconds=REMIND_AFTER_SECONDS)
    for sim in SimulationHistory.objects.filter(status='Pending', updated_at__lt=overdue):
        enqueue(sim.pk)
        SimulationHistory.objects.filter(pk=sim.pk, status='Pending').update(updated_at=timezone.now())
    return recovered


def watch_for_lost_jobs(enqueue):
    """Runs the check in the background for as long as the worker is up."""
    def watch():
        wait = threading.Event()
        while True:
            try:
                count = recover_lost_jobs(enqueue)
                if count:
                    log.warning('Put %s lost job(s) back in the queue', count)
            except Exception:
                log.exception('Could not check for lost jobs')
            wait.wait(CHECK_EVERY_SECONDS)

    threading.Thread(target=watch, daemon=True).start()
