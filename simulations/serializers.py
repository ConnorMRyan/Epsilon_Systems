from rest_framework import serializers
from .models import SimulationHistory

class SimulationHistorySerializer(serializers.ModelSerializer):
    algorithm = serializers.ChoiceField(choices=SimulationHistory.ALGORITHMS, default='bisection')
    target_pct = serializers.FloatField(min_value=0, max_value=100)
    iterations = serializers.IntegerField(min_value=1, max_value=5000)

    class Meta:
        model = SimulationHistory
        fields = '__all__'
        # Only the worker writes these.
        read_only_fields = [
            'status', 'error', 'attempts', 'heartbeat_at',
            'best_wins', 'compactness', 'score', 'map_image_path', 'fairness_metrics',
        ]
