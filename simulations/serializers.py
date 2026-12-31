from rest_framework import serializers
from .models import SimulationHistory

class SimulationHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SimulationHistory
        fields = '__all__'
