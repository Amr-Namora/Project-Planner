# study_planner/apps.py
from django.apps import AppConfig
import threading

class StudyPlannerConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'study_planner'

    def ready(self):
        def warm_model():
            from .embeddings import _get_model
            _get_model()
        threading.Thread(target=warm_model, daemon=True).start()