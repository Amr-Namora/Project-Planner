# study_planner/chat.py
import json
import requests
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render
from pathlib import Path

import logging
import os

# Silence all the noisy libraries before importing them
os.environ["TOKENIZERS_PARALLELISM"] = "false"  # suppresses tokenizer warning
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)  # kills "Loading weights" bar

logger = logging.getLogger(__name__)

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "gemma4:31b-cloud"
CLAUDE_MD = Path("/home/amr/Desktop/study_planner/CLAUDE.md").read_text()
DJANGO_BASE = "http://127.0.0.1:8000"

# ── Tool definitions ────────────────────────────────────────────────────────
# These point to your EXISTING Django REST endpoints — no duplication.
TOOLS = [
    {  
    "type": "function",  
    "function": {  
        "name": "login",  
        "description": "Log in to the study planner. Must be called before using any other tool.",  
        "parameters": {  
            "type": "object",  
            "properties": {  
                "username": {"type": "string"},  
                "password": {"type": "string"},  
            },  
            "required": ["username", "password"],  
        },  
    },  
},  
{  
    "type": "function",  
    "function": {  
        "name": "signup",  
        "description": "Create a new account. After signing up, call login to start your session.",  
        "parameters": {  
            "type": "object",  
            "properties": {  
                "username": {"type": "string"},  
                "password": {"type": "string"},  
            },  
            "required": ["username", "password"],  
        },  
    },  
}, 

    {  
    "type": "function",  
    "function": {  
        "name": "logout",  
        "description": "Log out of the study planner. Clears the local session.",  
        "parameters": {"type": "object", "properties": {}, "required": []},  
    },  
    },
    {
        "type": "function",
        "function": {
            "name": "get_subjects",
            "description": "List all subjects for the current user.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_next_task",
            "description": "Get the next pending task.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mark_task_done",
            "description": "Mark the current in-progress task as done.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "integer",
                        "description": "Optional task ID. If not provided, marks the current in-progress task."
                    }
                },
                "required": [],
            },
        },
    },
   {  
    "type": "function",  
    "function": {  
        "name": "add_subject",  
        "description": "Add a new subject.",  
        "parameters": {  
            "type": "object",  
            "properties": {  
                "name": {"type": "string"},  
                "exam_date": {"type": "string", "description": "YYYY-MM-DD format"},  
                "priority": {"type": "string", "enum": ["low", "medium", "high"]},  
            },  
            "required": ["name"],  
        },  
    },  
},
    {
        "type": "function",
        "function": {
            "name": "add_tasks",
            "description": "Add micro-tasks to a subject. Each task must be 30-60 minutes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subject_id": {"type": "integer"},
                    "tasks": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "estimated_minutes": {"type": "integer"},
                            },
                            "required": ["title", "estimated_minutes"],
                        },
                    },
                },
                "required": ["subject_id", "tasks"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_memory",
            "description": "Get today's memory, weekly stats, and urgent subjects.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_note",
            "description": "Add a study note to a subject.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subject_id": {"type": "integer"},
                    "text": {"type": "string"},
                },
                "required": ["subject_id", "text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "retrieve_subject_material",
            "description": "Retrieve relevant notes for a subject using semantic search.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subject_id": {"type": "integer"},
                    "query": {"type": "string"},
                    "num_results": {"type": "integer", "default": 5},
                },
                "required": ["subject_id", "query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_pending_tasks",
            "description": "Get pending tasks for a subject.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subject_id": {"type": "integer"},
                    "limit": {"type": "integer", "default": 5},
                },
                "required": ["subject_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "reorganize_tasks",
            "description": "Atomically replace tasks with reorganized versions. "
                           "All new tasks must be 30-60 minutes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subject_id": {"type": "integer"},
                    "task_ids_to_remove": {
                        "type": "array",
                        "items": {"type": "integer"},
                    },
                    "new_tasks": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "estimated_minutes": {"type": "integer"},
                            },
                            "required": ["title", "estimated_minutes"],
                        },
                    },
                },
                "required": ["subject_id", "task_ids_to_remove", "new_tasks"],
            },
        },
    },
]

# ── Tool execution — calls your existing endpoints ──────────────────────────

def _get_session_cookie():
    """Get auth session from file to pass as cookie."""
    from study_planner.session import load_session
    session = load_session()
    return session  # we'll pass user_id as a header for simplicity

def call_tool(name: str, args: dict) -> str:
    """Call existing MCP tool functions directly — no HTTP, no duplication."""
    from study_planner import mcp as mcp_module
    public_tools = {"login", "logout", "signup"}
    
    if name not in public_tools:
        from study_planner.session import load_session
        session = load_session()
        if not session:
            return json.dumps({
                "status": "error",
                "message": "Not logged in. Please log in first."
            })
    # Map tool names to the actual async functions in mcp.py
    import asyncio

    tool_map = {
        "get_subjects":              mcp_module.get_subjects,
        "get_next_task":             None,  # DRF view — handled below
        "mark_task_done":            None,  # DRF view — handled below
        "add_subject":              (lambda **kw: mcp_module.SubjectToolset().add_subject(**kw))  
                if hasattr(mcp_module, 'SubjectToolset') else None,  
        "add_tasks":                 mcp_module.add_tasks,
        "get_memory":                None,  # DRF view — handled below
        "add_note":                  mcp_module.add_note,
        "retrieve_subject_material": mcp_module.retrieve_subject_material,
        "get_pending_tasks":         mcp_module.get_pending_tasks,
        "reorganize_tasks":          mcp_module.reorganize_tasks,
        "delete_tasks":              mcp_module.delete_tasks,
        "logout":                    mcp_module.logout,   # ← add this  
        "login":                     mcp_module.login,     # ← add this  
        "signup":                    mcp_module.signup,    # ← add this  

    }

    try:
        fn = tool_map.get(name)  
        if fn is not None:  
            from asgiref.sync import async_to_sync, sync_to_async  
            import asyncio  
            if asyncio.iscoroutinefunction(fn):  
                result = async_to_sync(fn)(**args)  
            else:  
                # sync function (e.g. SubjectToolset.add_subject) — lift into async safely  
                result = async_to_sync(sync_to_async(fn, thread_sensitive=True))(**args)  
            return json.dumps(result)

        # For DRF-based views — call the underlying logic directly
        if name == "get_next_task":
            from study_planner.mcp import GetNextTaskView
            from django.test import RequestFactory
            from rest_framework.test import APIRequestFactory
            rf = APIRequestFactory()
            request = rf.get('/')
            view = GetNextTaskView.as_view()
            response = view(request)
            return json.dumps(response.data)
        
        if name == "mark_task_done":
            from study_planner.mcp import MarkTaskDoneView
            from rest_framework.test import APIRequestFactory
            rf = APIRequestFactory()
            request = rf.post('/', data=args, format='json')
            view = MarkTaskDoneView.as_view()
            response = view(request)
            return json.dumps(response.data)
        
        if name == "get_memory":
            from study_planner.mcp import GetMemoryView
            from rest_framework.test import APIRequestFactory
            rf = APIRequestFactory()
            request = rf.get('/')
            view = GetMemoryView.as_view()
            response = view(request)
            return json.dumps(response.data)
        return json.dumps({"error": f"Unknown tool: {name}"})

    except Exception as e:
        logger.exception("Tool call failed: %s", name)
        return json.dumps({"error": str(e)})

# ── Ollama tool-calling loop ────────────────────────────────────────────────

def run_agent(user_message: str, history: list) -> str:
    """
    Send message to Ollama with tool definitions.
    Loop: if Ollama wants a tool → call it → feed result back → repeat.
    Return final text response.
    """
    messages = [
        {"role": "system", "content": CLAUDE_MD},
        *history,
        {"role": "user", "content": user_message},
    ]

    for _ in range(15):  # max 10 tool calls per message — safety limit
        response = requests.post(OLLAMA_URL, json={
            "model": MODEL,
            "messages": messages,
            "tools": TOOLS,
            "stream": False,
        })
        response.raise_for_status()
        data = response.json()
        msg = data.get("message", {})

        # No tool call — Ollama gave a final text response
        tool_calls = msg.get("tool_calls", [])
        if not tool_calls:
            return msg.get("content", "")

        # Ollama wants to call one or more tools
        messages.append({"role": "assistant", "content": None,
                         "tool_calls": tool_calls})

        for tc in tool_calls:
            fn = tc.get("function", {})
            tool_name = fn.get("name", "")
            tool_args = fn.get("arguments", {})
            if isinstance(tool_args, str):
                tool_args = json.loads(tool_args)

            result = call_tool(tool_name, tool_args)

            messages.append({
                "role": "tool",
                "content": result,
            })

    return "I reached the maximum number of steps. Please try again."


# ── Django views ────────────────────────────────────────────────────────────

@csrf_exempt
def chat_view(request):
    """POST {"message": "...", "history": [...]} → {"reply": "..."}"""
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)

    try:
        body = json.loads(request.body)
        message = body.get("message", "").strip()
        history = body.get("history", [])
        if not message:
            return JsonResponse({"error": "Empty message"}, status=400)

        reply = run_agent(message, history)
        return JsonResponse({"reply": reply})

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


def chat_ui(request):
    """Serve the chat HTML page."""
    return render(request, "chat.html")