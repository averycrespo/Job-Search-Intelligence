from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path("skills/<int:skill_id>/", views.skill_detail, name="skill_detail"),
    path("jobs/<int:job_id>/saved/", views.update_saved_job, name="update_saved_job"),
    path("saved-jobs/", views.saved_jobs, name="saved_jobs"),
    path("skill-trends/", views.skill_trends, name="skill_trends"),
    path("imports/", views.import_history, name="import_history"),
    path("imports/<int:run_id>/", views.import_run_detail, name="import_run_detail"),
]