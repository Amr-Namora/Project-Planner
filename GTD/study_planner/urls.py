from django.urls import path
from .mcp import (
    GetNextTaskView,
    MarkTaskDoneView,
    # AddTasksView,
    GetMemoryView,
)
from .chat import chat_view , chat_ui 
from .views import AddSubjectView,read

urlpatterns = [
    path('study/next-task/', GetNextTaskView.as_view(), name='next_task'),
    path('study/mark-done/', MarkTaskDoneView.as_view(), name='mark_done'),
    # path('study/add-tasks/', AddTasksView.as_view(), name='add_tasks'),
    path('study/memory/', GetMemoryView.as_view(), name='memory'),
    path('study/add-subject/', AddSubjectView.as_view(), name='add_subject'),
    path('read/', read, name='read'),
     path('chat/', chat_view, name='chat'),
    path('', chat_ui, name='chat_ui'),
]