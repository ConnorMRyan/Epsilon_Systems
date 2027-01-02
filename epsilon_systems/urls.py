"""
URL configuration for epsilon_systems project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.decorators.clickjacking import xframe_options_exempt
from django.views.static import serve

# The Streamlit app shows finished maps in a frame, which Django refuses by default.
show_map = xframe_options_exempt(serve)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('simulations.urls')),
] + static(settings.MEDIA_URL, view=show_map, document_root=settings.MEDIA_ROOT)
