from django.contrib import admin
from django.urls import path
from . import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('saludar/', views.saludar),
    path('status_device/', views.status_device),
]
