from django.contrib import admin

from study_planner.models import AgentMemory, Subject, Task 
from study_planner.models import SubjectNote

# Register your models here.

admin.site.register(Subject)
admin.site.register(Task)
admin.site.register(SubjectNote)

admin.site.register(AgentMemory)
#sad