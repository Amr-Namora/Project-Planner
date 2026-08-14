from mcp_server import (
    MCPToolset,
    drf_publish_create_mcp_tool,
    drf_publish_list_mcp_tool,
    drf_publish_update_mcp_tool,
    ModelQueryToolset,
    djangomcp
)
from .embeddings import (
    embed_text, index_task, deactivate_task_in_index,
    find_similar_task, index_note, retrieve_notes
)
from datetime import timedelta

from .serializers import AddSubjectSerializer

from django.db.models import Min 
from rest_framework.generics import CreateAPIView, ListAPIView, UpdateAPIView
from rest_framework.response import Response
from django.utils import timezone
from django.contrib.auth import get_user_model

from mcp_server import mcp_server as mcp
import logging  
  
logger = logging.getLogger(__name__)  


from asgiref.sync import sync_to_async
from asgiref.sync import sync_to_async
from pydantic import BaseModel, Field
from typing import List

from .models import Subject, Task, AgentMemory
from .serializers import (    SubjectNoteSerializer,   # NEW

    SubjectSerializer, TaskSerializer,
    AddTasksSerializer, MemorySerializer
)
from rest_framework.views import APIView

User = get_user_model()  # ← define User once

from .session import get_current_user

def get_default_user():
    """Get the currently logged-in user from session file.
    Returns None if not logged in."""
    return get_current_user()

# Monkey-patch to fix AttributeError when calling endpoints directly via HTTP
from rest_framework.request import Request  
  
_original_patched_init = djangomcp.BaseAPIViewCallerTool._patched_initialize_request  
  
def _fixed_patched_initialize_request(self, request, *args, **kwargs):  
    if not hasattr(request, 'original_request'):  
        drf_request = Request(  
            request,  
            parsers=self.get_parsers(),  
            authenticators=self.get_authenticators(),  
            negotiator=self.get_content_negotiator(),  
            parser_context=self.get_parser_context(request),  
        )  
        drf_request.user = getattr(request, 'user', None)  
        return drf_request  
    return _original_patched_init(self, request, *args, **kwargs)  
  
# The critical fix: wrap in staticmethod so `self` binds to the *view instance*  
# when later accessed off view_class.initialize_request, not the caller-tool instance.  
djangomcp.BaseAPIViewCallerTool._patched_initialize_request = staticmethod(_fixed_patched_initialize_request)


from .session import save_session, clear_session, load_session


@mcp.tool()
async def login(username: str, password: str) -> dict:
    """Log in to the study planner. Must be called before using any
    other tool. Saves the session locally so you stay logged in across
    tool calls until you explicitly call logout.
    """
    from django.contrib.auth import authenticate, get_user_model

    def _auth():
        return authenticate(username=username, password=password)

    user = await sync_to_async(_auth)()

    if user is None:
        return {
            "status": "error",
            "message": "Invalid username or password.",
        }

    await sync_to_async(save_session)(user.id, user.username)

    return {
        "status": "ok",
        "message": f"Welcome back, {user.username}! You are now logged in.",
        "username": user.username,
    }


@mcp.tool()
async def logout() -> dict:
    """Log out of the study planner. Clears the local session."""
    session = await sync_to_async(load_session)()
    if not session:
        return {"status": "ok", "message": "You were not logged in."}

    username = session.get("username", "")
    await sync_to_async(clear_session)()
    return {
        "status": "ok",
        "message": f"Goodbye, {username}! You have been logged out.",
    }


@mcp.tool()
async def signup(username: str, password: str) -> dict:
    """Create a new account. After signing up, call login to start
    your session.
    """
    from django.contrib.auth import get_user_model
    User = get_user_model()

    def _create():
        if User.objects.filter(username=username).exists():
            return None, "Username already taken. Please choose another."
        if len(password) < 6:
            return None, "Password must be at least 6 characters."
        user = User.objects.create_user(
            username=username,
            password=password,
        )
        return user, None

    user, error = await sync_to_async(_create)()

    if error:
        return {"status": "error", "message": error}

    return {
        "status": "ok",
        "message": f"Account created for {username}. Now call login to start your session.",
        "username": username,
    }

# ─────────────────────────────────────────
# TOOL 1: Query subjects (GET)
# ─────────────────────────────────────────

class SubjectToolset(MCPToolset):  
  
    def add_subject(self, name: str, exam_date: str = None, priority: str = "medium") -> dict:  
        """Add a new subject with its exam date and priority"""  
        user = get_default_user() 
        serializer = AddSubjectSerializer(data={  
            "name": name,  
            "exam_date": exam_date,  
            "priority": priority,  
        })  
        serializer.is_valid(raise_exception=True)  
        subject = serializer.save(user=user)  
        return SubjectSerializer(subject).data


# ─────────────────────────────────────────
# TOOL 2: get_next_task (GET → ListAPIView)
# ─────────────────────────────────────────
@drf_publish_list_mcp_tool() 
class GetNextTaskView(ListAPIView):
    """Returns the next pending task for the user"""
    serializer_class = TaskSerializer
    permission_classes = []

    def get_queryset(self):
        return Task.objects.none()

    def list(self, request, *args, **kwargs):
        user = get_default_user()
        subjects = Subject.objects.filter(user=user).order_by('exam_date')

        for subject in subjects:
            # First: check if there is already an in_progress task
            in_progress = subject.tasks.filter(status='in_progress').first()
            if in_progress:
                return Response({
                    "status": "ok",
                    "task": TaskSerializer(in_progress).data,
                    "subject": SubjectSerializer(subject).data,
                    "message": f"Current task: {in_progress.title} ({in_progress.estimated_minutes} mins)"
                })

            # No in_progress task — get next pending
            next_task = subject.tasks.filter(status='pending').first()
            if next_task:
                next_task.status = 'in_progress'
                next_task.save()

                today = timezone.now().date()
                memory, _ = AgentMemory.objects.get_or_create(
                    user=user,
                    date=today,
                    defaults={'tasks_completed': 0}
                )
                memory.current_task = next_task
                memory.save()

                return Response({
                    "status": "ok",
                    "task": TaskSerializer(next_task).data,
                    "subject": SubjectSerializer(subject).data,
                    "message": f"Next task: {next_task.title} ({next_task.estimated_minutes} mins)"
                })

        return Response({
            "status": "all_done",
            "message": "All tasks completed! Great work today."
        })

# ─────────────────────────────────────────
# TOOL 3: mark_task_done (POST)
# ─────────────────────────────────────────


@drf_publish_create_mcp_tool() 
class MarkTaskDoneView(CreateAPIView):
    """Mark current task as done when user says done or checked"""
    serializer_class = TaskSerializer
    permission_classes = []

    def perform_create(self, serializer):
        pass

    def create(self, request, *args, **kwargs):
        user = get_default_user()
        task_id = request.data.get('task_id')

        if not task_id:
            today = timezone.now().date()
            memory = AgentMemory.objects.filter(user=user, date=today).first()
            if memory and memory.current_task:
                task_id = memory.current_task.id
            else:
                return Response({
                    "status": "error",
                    "message": "No task currently in progress."
                })

        try:
            task = Task.objects.get(id=task_id)
        except Task.DoesNotExist:
            return Response({"status": "error", "message": "Task not found."})

        task.status = 'done'
        task.completed_at = timezone.now()
        task.save()
        index_task(task)  # NEW — removes it from future duplicate checks
        
        today = timezone.now().date()
        memory, _ = AgentMemory.objects.get_or_create(
            user=user,
            date=today,
            defaults={'tasks_completed': 0}
        )
        memory.tasks_completed += 1
        memory.current_task = None
        memory.save()

        subject = task.subject
        total = subject.tasks.count()
        completed = subject.tasks.filter(status='done').count()

        return Response({
            "status": "ok",
            "message": f"✓ Done! {completed}/{total} tasks completed for {subject.name}",
            "tasks_completed_today": memory.tasks_completed,
            "subject_progress": f"{completed}/{total}"
        })


# ─────────────────────────────────────────
# TOOL 4: add_tasks — using low-level mcp tool
# ─────────────────────────────────────────


class TaskItem(BaseModel):
    title: str = Field(..., description="The task description, e.g. 'Review lecture 3 notes'")
    estimated_minutes: int = Field(45, description="Estimated time in minutes (default 45)")


@mcp.tool()
async def add_tasks(subject_id: int, tasks: List[TaskItem]) -> dict:
    """Add multiple micro-tasks to a subject, skipping semantic duplicates.
    Duplicate detection uses cosine similarity (threshold 0.5) against
    existing pending/in_progress tasks for the same subject.
    Skipped duplicates are reported in the response, not silently dropped.
    """
    try:
        subject = await Subject.objects.aget(id=subject_id)
    except Subject.DoesNotExist:
        return {"status": "error", "message": f"Subject {subject_id} not found."}
    tasks = [TaskItem(**t) if isinstance(t, dict) else t for t in tasks]  

    last_order_task = await subject.tasks.order_by('-order').afirst()
    start_order = (last_order_task.order + 1) if last_order_task else 1

    created = []
    skipped_duplicates = []
    next_order = start_order  # separate counter that only increments on creation
    
    for task_item in tasks:
        title = task_item.title.strip()
        if not title:
            continue
    
        matching_task, score = await sync_to_async(find_similar_task)(subject, title)
        if matching_task:
            skipped_duplicates.append({
                "proposed_title": title,
                "matched_existing_task": matching_task.title,
                "similarity": round(score, 3),
            })
            continue
    
        task = await Task.objects.acreate(
            subject=subject,
            title=title,
            estimated_minutes=task_item.estimated_minutes,
            order=next_order,  # only increments when a task is actually created
            status='pending',
        )
        next_order += 1
        await sync_to_async(index_task)(task)
        created.append({"id": task.id, "title": task.title})


    message = f"{len(created)} tasks added to {subject.name}"
    if skipped_duplicates:
        message += f", {len(skipped_duplicates)} skipped as duplicates"

    return {
        "status": "ok",
        "message": message,
        "tasks": created,
        "skipped_duplicates": skipped_duplicates,
    }






def needs_reorganization(subject):
    """True if any of the next 3 pending/in_progress tasks for this subject
    falls outside the 30-60 minute range."""
    next_tasks = list(
        subject.tasks
        .filter(status__in=['pending', 'in_progress'])
        .order_by('order')[:3]
    )
    return any(
        not (30 <= t.estimated_minutes <= 60)
        for t in next_tasks
    )


@drf_publish_list_mcp_tool()
class GetMemoryView(ListAPIView):
    """Returns agent memory for today and last 7 days plus urgent subjects"""
    serializer_class = MemorySerializer
    permission_classes = []

    def get_queryset(self):
        return AgentMemory.objects.none()

    def list(self, request, *args, **kwargs):
        user = get_default_user()
        today = timezone.now().date()
        today_memory = AgentMemory.objects.filter(user=user, date=today).first()

        week_ago = today - timedelta(days=7)
        weekly = AgentMemory.objects.filter(user=user, date__gte=week_ago)

        urgent_subjects = []
        for s in Subject.objects.filter(user=user):
            days = s.days_until_exam()
            if days is not None and days <= 3:
                data = SubjectSerializer(s).data
                data['needs_reorganization'] = needs_reorganization(s)
                urgent_subjects.append(data)

        return Response({
            "today": MemorySerializer(today_memory).data if today_memory else {},
            "weekly_stats": {
                "tasks_completed": sum(m.tasks_completed for m in weekly),
                "tasks_skipped": sum(m.tasks_skipped for m in weekly),
            },
            "urgent_subjects": urgent_subjects,
        })


# ─────────────────────────────────────────
# TOOL 7: add_note
# ─────────────────────────────────────────


from .models import SubjectNote

@mcp.tool()
async def add_note(subject_id: int, text: str) -> dict:
    """Add a free-text study note to a subject. The note is embedded and
    stored in ChromaDB so it can be retrieved semantically via
    retrieve_subject_material when splitting tasks or answering topic queries.
    """
    try:
        subject = await Subject.objects.aget(id=subject_id)
    except Subject.DoesNotExist:
        return {"status": "error", "message": f"Subject {subject_id} not found."}

    text = text.strip()
    if not text:
        return {"status": "error", "message": "Note text cannot be empty."}

    note = await SubjectNote.objects.acreate(subject=subject, text=text)
    await sync_to_async(index_note)(note)

    return {
        "status": "ok",
        "message": f"Note added to {subject.name}",
        "note": {"id": note.id, "text": note.text},
    }



import sys
import logging
logger = logging.getLogger(__name__)

@mcp.tool()
async def retrieve_subject_material(subject_id: int, query: str, num_results: int = 5) -> dict:
    """Retrieve the student's own notes for a subject that are semantically
    relevant to a specific query or topic. Returns notes ranked by relevance,
    filtered to those above a minimum similarity threshold (0.15).

    Use this when there is a specific topic to search for — e.g. a task title
    being split, or a question about a particular concept.
    Use get_subject_notes instead for plain listing requests
    ("show me all my notes") where no relevance ranking is needed.
    """
    try:
        subject = await Subject.objects.aget(id=subject_id)
    except Subject.DoesNotExist:
        return {"status": "error", "message": f"Subject {subject_id} not found."}

    query = query.strip()
    if not query:
        return {"status": "error", "message": "Query cannot be empty."}

    valid_notes = await sync_to_async(retrieve_notes)(subject_id, query, num_results)

    return {
        "status": "ok",
        "subject": subject.name,
        "query": query,
        "notes_found": len(valid_notes),
        "notes": valid_notes,
    }

@mcp.tool()
async def get_subject_notes(subject_id: int) -> dict:
    """Return all notes for a subject, most recent first — a plain list,
    with no relevance ranking. Use this for 'show me my notes' style
    requests. Use retrieve_subject_material instead when there's a
    specific topic/query to find relevant notes for.
    """
    try:
        subject = await Subject.objects.aget(id=subject_id)
    except Subject.DoesNotExist:
        return {"status": "error", "message": f"Subject {subject_id} not found."}

    notes = [n async for n in subject.notes.all()]
    return {
        "status": "ok",
        "subject": subject.name,
        "notes": [{"id": n.id, "text": n.text} for n in notes],
    }



@mcp.tool()  
async def delete_tasks(task_ids: List[int]) -> dict:  
    """Delete a specific set of Task rows by ID. Reports which IDs were
    actually deleted vs. not found — never silently ignores missing IDs.

    Each deleted task's embedding is also permanently removed from the
    ChromaDB vector store via deactivate_task_in_index(), so deleted tasks
    will never surface as false duplicate matches in future add_tasks calls.
    """  
    if not task_ids:  
        return {"status": "error", "message": "task_ids cannot be empty."}  
  
    def _delete():
        tasks = list(Task.objects.filter(id__in=task_ids))
        existing_ids = [t.id for t in tasks]
        for task in tasks:
            deactivate_task_in_index(task)
        Task.objects.filter(id__in=existing_ids).delete()
        return existing_ids
  
    deleted_ids = await sync_to_async(_delete)()  
    not_found_ids = [tid for tid in task_ids if tid not in deleted_ids]  
  
    return {  
        "status": "ok",  
        "message": f"Deleted {len(deleted_ids)} task(s)"  
                    + (f", {len(not_found_ids)} not found" if not_found_ids else ""),  
        "deleted_ids": deleted_ids,  
        "not_found_ids": not_found_ids,  
    }

@mcp.tool()  
async def get_pending_tasks(subject_id: int, limit: int = 5) -> dict:  
    """Return the next N pending/in_progress tasks for a subject, ordered by  
    their `order` field. Use this before reorganizing/splitting tasks so the  
    Task Organizer sub-agent can inspect what currently exists.  
    """  
    try:  
        subject = await Subject.objects.aget(id=subject_id)  
    except Subject.DoesNotExist:  
        return {"status": "error", "message": f"Subject {subject_id} not found."}  
  
    def _fetch():  
        qs = subject.tasks.filter(  
            status__in=['pending', 'in_progress']  
        ).order_by('order')[:limit]  
        return list(qs)  
  
    tasks = await sync_to_async(_fetch)()  
  
    return {  
        "status": "ok",  
        "subject": subject.name,  
        "count": len(tasks),  
        "tasks": [  
            {  
                "id": t.id,  
                "title": t.title,  
                "estimated_minutes": t.estimated_minutes,  
                "status": t.status,  
                "order": t.order,  
            }  
            for t in tasks  
        ],  
    }


from django.db import transaction  
  
@mcp.tool()  
async def reorganize_tasks(  
    subject_id: int,  
    task_ids_to_remove: List[int],  
    new_tasks: List[TaskItem],  
) -> dict:  
    """Atomically replace a set of existing tasks with a reorganized set,
    inside a single DB transaction — fully succeeds or fully rolls back.
    Server-side rule: every task in new_tasks must have estimated_minutes
    in [30, 60] inclusive. The entire call is rejected if any task violates
    this — nothing is created or deleted on a validation failure.
    Duplicate detection is intentionally skipped for new_tasks.
    """
    if not new_tasks:  
        return {"status": "error", "message": "new_tasks cannot be empty."}  
    new_tasks = [TaskItem(**t) if isinstance(t, dict) else t for t in new_tasks]

    bad = [t.title for t in new_tasks if not (30 <= t.estimated_minutes <= 60)]  
    if bad:  
        return {  
            "status": "error",  
            "message": f"estimated_minutes must be between 30 and 60 inclusive; "  
                        f"violating task(s): {bad}",  
        }  
  
    def _reorganize():  
        try:  
            subject = Subject.objects.get(id=subject_id)  
        except Subject.DoesNotExist:  
            return None, None, None  
  
        with transaction.atomic():

            removed_qs = Task.objects.filter(id__in=task_ids_to_remove, subject=subject)  
            removed_ids = list(removed_qs.values_list('id', flat=True))  

            # anchor new tasks' order at the minimum order among removed tasks  
            # (or after the last task, if nothing/none matched) so they slot  
            # into where the deleted tasks were rather than being appended.  
            min_removed_order = removed_qs.aggregate(Min('order'))['order__min']  
            if min_removed_order is None:  
                last = subject.tasks.order_by('-order').first()  
                start_order = (last.order + 1) if last else 1  
            else:  
                start_order = min_removed_order  
  
            removed_qs.delete()  
  
            created = []  
            for i, item in enumerate(new_tasks):  
                task = Task.objects.create(  
                    subject=subject,  
                    title=item.title.strip(),  
                    estimated_minutes=item.estimated_minutes,  
                    order=start_order + i,  
                    status='pending',  
                )  
                created.append(task)  
  
            return subject, removed_ids, created  
  
    subject, removed_ids, created_tasks = await sync_to_async(_reorganize)()  
  
    if subject is None:  
        return {"status": "error", "message": f"Subject {subject_id} not found."}  
  
    for task in created_tasks:  
        await sync_to_async(index_task)(task)  
  
    return {  
        "status": "ok",  
        "message": f"Reorganized {subject.name}: removed {len(removed_ids)} task(s), "  
                    f"added {len(created_tasks)} new task(s)",  
        "removed_ids": removed_ids,  
        "tasks": [  
            {"id": t.id, "title": t.title, "estimated_minutes": t.estimated_minutes, "order": t.order}  
            for t in created_tasks  
        ],  
    }


@mcp.tool()  
async def get_subjects() -> dict:  
    """Return all subjects belonging to the user, with basic info  
    (name, exam date, priority, days until exam). Use this to see  
    what subjects exist before acting on a specific subject_id.  
    """  
    def _fetch():  
        return list(Subject.objects.all())  
  
    subjects = await sync_to_async(_fetch)()  
  
    return {  
        "status": "ok",  
        "count": len(subjects),  
        "subjects": [  
            {  
                "id": s.id,  
                "name": s.name,  
                "exam_date": s.exam_date.isoformat() if s.exam_date else None,  
                "priority": s.priority,  
                "days_until_exam": s.days_until_exam(),  
            }  
            for s in subjects  
        ],  
    }
