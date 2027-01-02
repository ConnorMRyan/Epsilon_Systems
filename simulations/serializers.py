from rest_framework import serializers
from .models import SimulationHistory

class SimulationHistorySerializer(serializers.ModelSerializer):
    algorithm = serializers.ChoiceField(choices=SimulationHistory.ALGORITHMS, default='bisection')
    # A fair map doesn't use the target.
    target_pct = serializers.FloatField(min_value=0, max_value=100, default=50)
    iterations = serializers.IntegerField(min_value=1, max_value=5000)
    # The pipeline adds the iteration number to the seed, and numpy takes seeds up to 2**32 - 1.
    seed = serializers.IntegerField(min_value=0, max_value=2**31 - 1)

    class Meta:
        model = SimulationHistory
        fields = '__all__'
        # Only the worker writes these.
        read_only_fields = [
            'status', 'error', 'attempts', 'heartbeat_at',
            'best_wins', 'target_wins', 'best_algorithm', 'compactness', 'score', 'map_image_path',
            'fairness_metrics', 'checks', 'by_algorithm',
        ]
