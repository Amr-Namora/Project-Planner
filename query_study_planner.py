import os
import django
from datetime import date, timedelta

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'project.settings')
django.setup()

from study_planner.models import Subject, Task, AgentMemory
from django.utils import timezone

def get_morning_data():
    today = timezone.now().date()
    # Assuming first user is the student
    try:
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user = User.objects.first()
    except Exception:
        return "Error getting user."

    if not user:
        return "No user found."

    # 1. Memory for today
    memory = AgentMemory.objects.filter(user=user, date=today).first()

    # 2. Next pending task
    subjects = Subject.objects.filter(user=user).order_by('exam_date')
    next_task = None
    next_subject = None
    for subject in subjects:
        in_progress = subject.tasks.filter(status='in_progress').first()
        if in_progress:
            next_task = in_progress
            next_subject = subject
            break
        pending = subject.tasks.filter(status='pending').first()
        if pending:
            next_task = pending
            next_subject = subject
            break

    # 3. Calculate Urgency
    urgent_subjects = []
    for s in Subject.objects.filter(user=user):
        days = s.days_until_exam()
        if days is None:
            urgency = "LOW"
        elif days <= 1:
            urgency = "CRITICAL"
        elif days <= 3:
            urgency = "HIGH"
        elif days <= 7:
            urgency = "MEDIUM"
        else:
            urgency = "LOW"
        urgent_subjects.append({
            "name": s.name,
            "days": days,
            "urgency": urgency,
            "tasks_pending": s.tasks.filter(status__in=['pending', 'in_progress']).count()
        })

    urgency_map = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    urgent_subjects.sort(key=lambda x: urgency_map[x['urgency']])

    return {
        "today_memory": {
            "tasks_completed": memory.tasks_completed if memory else 0,
            "tasks_skipped": memory.tasks_skipped if memory else 0,
        },
        "top_subjects": urgent_subjects[:3],
        "next_task": {
            "title": next_task.title if next_task else None,
            "subject": next_subject.name if next_subject else None,
            "minutes": next_task.estimated_minutes if next_task else None,
        } if next_task else None,
        "any_exam_within_3_days": any(s['days'] is not None and s['days'] <= 3 for s in urgent_subjects)
    }

if __name__ == "__main__":
    import json
    print(json.dumps(get_morning_data()))
