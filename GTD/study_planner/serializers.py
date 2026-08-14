from rest_framework import serializers  
from .models import Subject, Task, AgentMemory  
  
  
class SubjectSerializer(serializers.ModelSerializer):  
    days_until_exam = serializers.SerializerMethodField()  
    total_tasks = serializers.SerializerMethodField()  
    completed_tasks = serializers.SerializerMethodField()  
  
    class Meta:  
        model = Subject  
        fields = [  
            'id', 'name', 'exam_date', 'priority',  
            'days_until_exam', 'total_tasks', 'completed_tasks'  
        ]  
  
    def get_days_until_exam(self, obj):  
        return obj.days_until_exam()  
  
    def get_total_tasks(self, obj):  
        return obj.tasks.count()  
  
    def get_completed_tasks(self, obj):  
        return obj.tasks.filter(status='done').count()  
  
  
class TaskSerializer(serializers.ModelSerializer):  
    subject_name = serializers.CharField(source='subject.name', read_only=True)  
  
    class Meta:  
        model = Task  
        fields = [  
            'id', 'subject', 'subject_name', 'title',  
            'order', 'status', 'estimated_minutes',  
            'completed_at', 'created_at'  
        ]  
  
  
class AddTasksSerializer(serializers.Serializer):  
    """Used when agent adds multiple micro-tasks at once"""  
    subject_id = serializers.IntegerField()  
    tasks = serializers.ListField(  
        child=serializers.DictField()  
    )  
  
  
class AddSubjectSerializer(serializers.ModelSerializer):  
    class Meta:  
        model = Subject  
        fields = ['name', 'exam_date', 'priority']  
  
  
class MemorySerializer(serializers.ModelSerializer):  
    class Meta:  
        model = AgentMemory  
        fields = '__all__'

from .models import SubjectNote

class SubjectNoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubjectNote
        fields = ['id', 'subject', 'text', 'created_at']