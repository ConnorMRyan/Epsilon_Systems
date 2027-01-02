import tempfile
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from django.middleware.clickjacking import XFrameOptionsMiddleware
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.utils import timezone
from kombu.exceptions import OperationalError

from epsilon_systems.urls import show_map

from . import jobs, tasks
from .models import SimulationHistory

JOB = {'mode': 'fair', 'party': 'A', 'algorithm': 'bisection', 'target_pct': 50, 'iterations': 1, 'seed': 1}
RESULT = SimpleNamespace(
    best_map=None, best_wins=8.5, best_algorithm='bisection', best_compactness=0.25, best_score=0.1, target_wins=9,
    checks={}, by_algorithm=[],
)


def make_job(**values):
    return SimulationHistory.objects.create(**{**JOB, **values})


def lost(**values):
    stale = timezone.now() - timedelta(seconds=jobs.LOST_AFTER_SECONDS + 1)
    return make_job(**{'status': 'Running', 'attempts': 1, 'heartbeat_at': stale, **values})


class ApiTest(TestCase):
    def post(self, **values):
        return self.client.post('/api/simulations/', {**JOB, **values}, content_type='application/json')

    @patch('simulations.views.enqueue')
    def test_a_job_is_saved_and_queued(self, enqueue):
        response = self.post()
        self.assertEqual(response.status_code, 202)
        sim = SimulationHistory.objects.get()
        self.assertEqual(sim.status, 'Pending')
        enqueue.assert_called_once_with(sim.pk)

    @patch('simulations.views.enqueue')
    def test_unusable_input_is_refused(self, enqueue):
        for bad in ({'algorithm': 'nonsense'}, {'iterations': 0}, {'target_pct': 101}, {'mode': 'nonsense'}, {'party': 'Z'}, {'seed': -5}):
            self.assertEqual(self.post(**bad).status_code, 400, bad)
        enqueue.assert_not_called()

    @patch('simulations.views.enqueue')
    def test_callers_cannot_set_results(self, enqueue):
        self.post(status='Completed', best_wins=18)
        sim = SimulationHistory.objects.get()
        self.assertEqual((sim.status, sim.best_wins), ('Pending', None))

    @patch('simulations.views.enqueue', side_effect=OperationalError)
    def test_a_missing_queue_is_reported(self, enqueue):
        self.assertEqual(self.post().status_code, 503)
        sim = SimulationHistory.objects.get()
        self.assertEqual((sim.status, sim.error), ('Failed', 'The job queue was unavailable.'))


class MapTest(SimpleTestCase):
    def test_the_streamlit_app_can_show_a_map_in_a_frame(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'map.html').write_text('a map')
            respond = XFrameOptionsMiddleware(lambda request: show_map(request, 'map.html', document_root=folder))
            response = respond(RequestFactory().get('/media/map.html'))
            self.assertEqual(b''.join(response.streaming_content), b'a map')
        self.assertNotIn('X-Frame-Options', response.headers)


@patch('simulations.tasks.calculate_fairness_metrics', return_value={})
@patch('simulations.tasks.visualize', side_effect=lambda *args, filename: f'media/{filename}')
@patch('simulations.tasks.run_redistricting_pipeline', return_value=(RESULT, None, None))
class TaskTest(TestCase):
    def test_each_job_gets_its_own_map(self, *_):
        sims = [make_job(), make_job()]
        for sim in sims:
            tasks.run_simulation_task(sim.pk)
            sim.refresh_from_db()
            self.assertEqual((sim.status, sim.best_wins, sim.map_image_path), ('Completed', 8.5, f'{sim.pk}.html'))

    def test_a_repeated_message_does_not_run_the_job_again(self, pipeline, *_):
        sim = make_job()
        tasks.run_simulation_task(sim.pk)
        tasks.run_simulation_task(sim.pk)
        self.assertEqual(pipeline.call_count, 1)

    def test_a_failure_says_why(self, pipeline, *_):
        pipeline.side_effect = ValueError('no such map')
        sim = make_job()
        with self.assertRaises(ValueError):
            tasks.run_simulation_task(sim.pk)
        sim.refresh_from_db()
        self.assertEqual((sim.status, sim.error), ('Failed', 'ValueError: no such map'))

    def test_a_worker_that_lost_its_job_cannot_save_over_the_new_one(self, pipeline, *_):
        sim = make_job()

        def reassign(*args):
            SimulationHistory.objects.filter(pk=sim.pk).update(attempts=2)
            return RESULT, None, None

        pipeline.side_effect = reassign
        tasks.run_simulation_task(sim.pk)
        sim.refresh_from_db()
        self.assertEqual((sim.status, sim.best_wins), ('Running', None))


class RecoveryTest(TestCase):
    def recover(self):
        queued = []
        jobs.recover_lost_jobs(queued.append)
        return queued

    def test_a_lost_job_goes_back_in_the_queue_once(self):
        sim = lost()
        self.assertEqual(self.recover(), [sim.pk])
        sim.refresh_from_db()
        self.assertEqual(sim.status, 'Pending')
        self.assertEqual(self.recover(), [])

    def test_a_job_with_a_recent_heartbeat_is_left_alone(self):
        lost(heartbeat_at=timezone.now())
        self.assertEqual(self.recover(), [])

    def test_a_job_lost_too_often_is_given_up(self):
        sim = lost(attempts=jobs.MAX_ATTEMPTS)
        self.assertEqual(self.recover(), [])
        sim.refresh_from_db()
        self.assertEqual(sim.status, 'Failed')
        self.assertIn('3 attempts', sim.error)

    def test_a_job_is_kept_for_the_next_check_if_it_cannot_be_queued(self):
        sim = lost()

        def unavailable(_):
            raise OperationalError

        with self.assertRaises(OperationalError):
            jobs.recover_lost_jobs(unavailable)
        self.assertEqual(self.recover(), [sim.pk])

    def test_a_job_stuck_since_before_heartbeats_is_recovered(self):
        sim = lost(attempts=0, heartbeat_at=None)
        self.assertEqual(self.recover(), [sim.pk])

    def test_a_job_that_waits_too_long_gets_another_message(self):
        sim = make_job()
        self.assertEqual(self.recover(), [])
        overdue = timezone.now() - timedelta(seconds=jobs.REMIND_AFTER_SECONDS + 1)
        SimulationHistory.objects.filter(pk=sim.pk).update(updated_at=overdue)
        self.assertEqual(self.recover(), [sim.pk])
        self.assertEqual(self.recover(), [])
