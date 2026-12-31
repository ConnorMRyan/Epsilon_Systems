from django.urls import path
from .views import SimulationListCreateView, SimulationDetailView, SimulationHistoryListView

urlpatterns = [
    path('api/simulations/', SimulationListCreateView.as_view(), name='simulation-list-create'),
    path('api/simulations/history/', SimulationHistoryListView.as_view(), name='simulation-history'),
    path('api/simulations/<uuid:task_id>/', SimulationDetailView.as_view(), name='simulation-detail'),
]
