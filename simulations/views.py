from kombu.exceptions import OperationalError
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import SimulationHistory
from .serializers import SimulationHistorySerializer
from .tasks import enqueue

class SimulationHistoryListView(APIView):
    def get(self, request):
        sims = SimulationHistory.objects.all().order_by('-created_at')[:20]
        serializer = SimulationHistorySerializer(sims, many=True)
        return Response(serializer.data)

class SimulationListCreateView(APIView):
    def post(self, request):
        serializer = SimulationHistorySerializer(data=request.data)
        if serializer.is_valid():
            sim = serializer.save()
            try:
                enqueue(sim.task_id)
            except OperationalError:
                sim.status = 'Failed'
                sim.error = 'The job queue was unavailable.'
                sim.save()
                return Response(
                    {'error': 'The job queue is unavailable. Please try again soon.', 'task_id': sim.task_id},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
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
