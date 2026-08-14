from django.db import models
from django.conf import settings


class Subject(models.Model):
    PRIORITY_CHOICES = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='subjects'
    )
    name = models.CharField(max_length=100)  # e.g. "Signals & Systems"
    exam_date = models.DateField(null=True, blank=True)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    created_at = models.DateTimeField(auto_now_add=True)

    def days_until_exam(self):
        if self.exam_date:
            from django.utils import timezone
            delta = self.exam_date - timezone.now().date()
            return delta.days
        return None

    def __str__(self):
        return f"{self.id}-{self.name}"

# models.py
class Task(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('done', 'Done'),
        ('skipped', 'Skipped'),
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='tasks'
    )
    title = models.CharField(max_length=200)
    order = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    estimated_minutes = models.PositiveIntegerField(default=45)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    embedding = models.JSONField(null=True, blank=True)  # NEW: stores the title's embedding vector

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.subject.name} → {self.title} : {self.estimated_minutes}"

class AgentMemory(models.Model):
    """Persistent memory for the agent — stores daily stats and progress"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='agent_memories'
    )
    date = models.DateField()
    tasks_completed = models.PositiveIntegerField(default=0)
    tasks_skipped = models.PositiveIntegerField(default=0)
    current_task = models.ForeignKey(
        Task,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='active_memory'
    )

    class Meta:
        unique_together = ['user', 'date']  # one memory entry per user per day

    def __str__(self):
        return f"Memory {self.user} - {self.date}"


class SubjectNote(models.Model):
    """Free-text notes about a subject — syllabus points, professor remarks,
    topics to remember. Used later for semantic retrieval (e.g. content-aware
    task splitting)."""
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='notes'
    )
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.subject.name} note ({self.created_at:%Y-%m-%d}): {self.text[:50]}"