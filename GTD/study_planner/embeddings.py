# study_planner/embeddings.py
"""
Embedding and vector search utilities using ChromaDB as the persistent store.
Uses all-MiniLM-L6-v2 (English) for both task duplicate detection and
subject note retrieval — one model instance, two separate ChromaDB collections.
"""
import logging
import numpy as np
from functools import lru_cache
from django.conf import settings
logger = logging.getLogger(__name__)

import logging
import os

# Silence all the noisy libraries before importing them
os.environ["TOKENIZERS_PARALLELISM"] = "false"  # suppresses tokenizer warning
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)  # kills "Loading weights" bar

import numpy as np
from functools import lru_cache
from django.conf import settings

DUPLICATE_THRESHOLD = 0.5  # calibrated empirically for all-MiniLM-L6-v2


# ─── Model ────────────────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def _get_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer('all-MiniLM-L6-v2')

def embed_text(text: str) -> list[float]:
    return _get_model().encode(
        text,
        normalize_embeddings=True,
        show_progress_bar=False,  # ← this kills the Batches: 100% output
    ).tolist()

def cosine_similarity(a: list[float], b: list[float]) -> float:
    va, vb = np.array(a), np.array(b)
    denom = (np.linalg.norm(va) * np.linalg.norm(vb)) + 1e-8
    return float(np.dot(va, vb) / denom)


# ─── ChromaDB client ──────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def _get_chroma_client():
    import chromadb
    persist_dir = str(settings.BASE_DIR / "chroma_db")
    return chromadb.PersistentClient(path=persist_dir)


def _get_task_collection():
    """ChromaDB collection for task embeddings (duplicate detection)."""
    return _get_chroma_client().get_or_create_collection(
        name="tasks",
        metadata={"hnsw:space": "cosine"},
    )


def _get_note_collection():
    """ChromaDB collection for subject note embeddings (RAG retrieval)."""
    return _get_chroma_client().get_or_create_collection(
        name="notes",
        metadata={"hnsw:space": "cosine"},
    )


# ─── Task indexing ────────────────────────────────────────────────────────────

def index_task(task, force_status=None) -> None:
    """Add or update a task's embedding in ChromaDB.
    Uses upsert so calling this on an already-indexed task safely updates it.
    Called on task creation and status change (e.g. when marked done).
    """
    status = force_status or task.status
    try:
        vector = embed_text(task.title)
        collection = _get_task_collection()
        collection.upsert(
            ids=[str(task.id)],
            embeddings=[vector],
            metadatas=[{
                "task_id": task.id,
                "subject_id": task.subject_id,
                "active": "yes" if status in ("pending", "in_progress") else "no",
                "title": task.title,
            }],
        )
    except Exception:
        logger.exception(
            "Failed to index task %s — vector store skipped, DB write unaffected",
            getattr(task, "id", "?")
        )


def deactivate_task_in_index(task) -> None:
    """Hard delete a task's embedding from ChromaDB.
    ChromaDB supports real delete-by-id, so no soft-delete workaround needed.
    Called by delete_tasks() before removing the DB row.
    """
    try:
        _get_task_collection().delete(ids=[str(task.id)])
    except Exception:
        logger.exception("Failed to delete task %s from vector store", getattr(task, "id", "?"))


def find_similar_task(subject, title: str, threshold: float = DUPLICATE_THRESHOLD):
    """Check whether a proposed task title is semantically similar to an
    existing active (pending/in_progress) task in the same subject.
    Returns (matching_task, score) or (None, best_score_seen).
    """
    from .models import Task

    query_vector = embed_text(title)
    collection = _get_task_collection()

    try:
        results = collection.query(
            query_embeddings=[query_vector],
            n_results=5,
            where={"$and": [
                {"subject_id": {"$eq": subject.id}},
                {"active": {"$eq": "yes"}},
            ]},
            include=["metadatas", "distances"],
        )
    except Exception:
        logger.exception("Vector search failed for task duplicate check")
        return None, 0.0

    if not results["ids"][0]:
        return None, 0.0

    # ChromaDB with cosine space returns distances (lower = more similar).
    # Convert distance to similarity: similarity = 1 - distance
    best_score = 0.0
    best_id = None
    for doc_id, distance in zip(results["ids"][0], results["distances"][0]):
        score = 1.0 - distance
        if score > best_score:
            best_score = score
            best_id = doc_id

    if best_id and best_score >= threshold:
        try:
            return Task.objects.get(id=int(best_id)), best_score
        except Task.DoesNotExist:
            pass

    return None, best_score


# ─── Note indexing ────────────────────────────────────────────────────────────

def index_note(note) -> None:
    """Add or update a subject note's embedding in ChromaDB."""
    try:
        vector = embed_text(note.text)
        _get_note_collection().upsert(
            ids=[str(note.id)],
            embeddings=[vector],
            metadatas=[{
                "note_id": note.id,
                "subject_id": note.subject_id,
                "text": note.text,
            }],
        )
    except Exception:
        logger.exception("Failed to index note %s", getattr(note, "id", "?"))


def retrieve_notes(subject_id: int, query: str, num_results: int = 5,
                   min_similarity: float = 0.15) -> list[dict]:
    """Retrieve semantically relevant notes for a subject given a query.
    Returns a list of {"text": ..., "score": ...} dicts, sorted by score desc.
    Returns [] if no notes meet the min_similarity threshold.
    """
    query_vector = embed_text(query)
    collection = _get_note_collection()

    try:
        results = collection.query(
            query_embeddings=[query_vector],
            n_results=num_results * 2,
            where={"subject_id": {"$eq": subject_id}},
            include=["metadatas", "distances"],
        )
    except Exception:
        logger.exception("Vector search failed for note retrieval")
        return []

    if not results["ids"][0]:
        return []

    scored = []
    for metadata, distance in zip(results["metadatas"][0], results["distances"][0]):
        score = 1.0 - distance
        logger.debug("Note '%s' -> similarity %.3f", metadata.get("text", ""), score)
        if score >= min_similarity:
            scored.append({"text": metadata["text"], "score": round(score, 3)})

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:num_results]
    