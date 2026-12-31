from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import SimulationHistory
from .serializers import SimulationHistorySerializer
from .tasks import run_simulation_task

class SimulationHistoryListView(APIView):
    def get(self, request):
        sims = SimulationHistory.objects.all().order_by('-created_at')[:20]
        serializer = SimulationHistorySerializer(sims, many=True)
        return Response(serializer.data)

class SimulationListCreateView(APIView):
    def post(self, request):
        serializer = SimulationHistorySerializer(data=request.data)
        if serializer.is_valid():
            sim = serializer.save(status='Pending')
            run_simulation_task.delay(
                sim_id=sim.task_id,
                mode=sim.mode,
                party=sim.party,
                algorithm=request.data.get('algorithm', 'bisection'),
                target_pct=sim.target_pct,
                iterations=sim.iterations,
                seed=sim.seed,
                legal=request.data.get('legal', False),
                animate=request.data.get('animate', False),
                comparison=request.data.get('comparison', False)
            )
            return Response({'task_id': sim.task_id}, status=status.HTTP_202_ACCEPTED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class SimulationDetailView(APIView):
    def get(self, request, task_id):
        try:
            sim = SimulationHistory.objects.get(pk=task_id)
            serializer = SimulationHistorySerializer(sim)
            return Response(serializer.data)
        except SimulationHistory.DoesNotExist:
            return Response({'error': 'Task not found'}, status=status.HTTP_404_NOT_FOUND)
