from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path("skills/<int:skill_id>/", views.skill_detail, name="skill_detail"),
]