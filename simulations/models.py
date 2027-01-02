from django.db import models
import uuid

class SimulationHistory(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Running', 'Running'),
        ('Completed', 'Completed'),
        ('Failed', 'Failed'),
    ]

    ALGORITHMS = [
        'All', 'bisection', 'flood_fill', 'recombination', 'genetic', 'integer_programming', 'mcmc_flip', 'weighted_kmeans',
    ]

    task_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    error = models.TextField(blank=True, default='')
    attempts = models.PositiveIntegerField(default=0)
    # Updated every few seconds while a worker has the job, so a job whose worker died can be told apart.
    heartbeat_at = models.DateTimeField(null=True, blank=True)
    
    # Inputs
    mode = models.CharField(max_length=50, choices=[('gerrymander', 'gerrymander'), ('fair', 'fair')])
    party = models.CharField(max_length=10, choices=[('A', 'A'), ('B', 'B')], default='A')
    algorithm = models.CharField(max_length=50, default="bisection")
    target_pct = models.FloatField()
    iterations = models.IntegerField()
    seed = models.IntegerField()
    
    # Outputs
    # Party A's districts. A tied district counts as half a win.
    best_wins = models.FloatField(null=True, blank=True)
    target_wins = models.IntegerField(null=True, blank=True)
    best_algorithm = models.CharField(max_length=50, blank=True, default='')
    compactness = models.FloatField(null=True, blank=True)
    score = models.FloatField(null=True, blank=True)
    map_image_path = models.CharField(max_length=255, null=True, blank=True)
    fairness_metrics = models.JSONField(null=True, blank=True)
    checks = models.JSONField(null=True, blank=True)
    by_algorithm = models.JSONField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
