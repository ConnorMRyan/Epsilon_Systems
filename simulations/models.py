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
    mode = models.CharField(max_length=50)
    party = models.CharField(max_length=10)
    algorithm = models.CharField(max_length=50, default="bisection")
    target_pct = models.FloatField()
    iterations = models.IntegerField()
    seed = models.IntegerField()
    legal = models.BooleanField(default=False)
    animate = models.BooleanField(default=False)
    comparison = models.BooleanField(default=False)
    
    # Outputs
    best_wins = models.IntegerField(null=True, blank=True)
    compactness = models.FloatField(null=True, blank=True)
    score = models.FloatField(null=True, blank=True)
    map_image_path = models.CharField(max_length=255, null=True, blank=True)
    fairness_metrics = models.JSONField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
