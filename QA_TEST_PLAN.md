## Context: Study Planner Agent — Full System Test

I have a Django-based Study Planner Agent connected to Claude Code via an MCP server.

### Test 1: retrieve_subject_material
Setup: ensure subject with id=24 (Math) has these notes:
  - "statics is split to 3 chapters"
  - "lecture 4 is about 2 linear and non linear algebra"
  - "lecture 3 is about statistics and probability"

Command to run: "what do my Math notes say about statics?"
Expected: Agent calls retrieve_subject_material and returns the statics note.

### Test 2: add_note + retrieve round-trip
Command to run: "/addnote for Math: Chapter 2 covers vector equilibrium and free body diagrams"
Then in a NEW session: "what do my Math notes say about free body diagrams?"
Expected: the newly added note surfaces as top result.

### Test 3: add_tasks duplicate detection
Command to run: 
- Review lecture 3 notes (45 min)
- Go over lecture 3 slides (30 min)
Expected: one task skipped as duplicate, one created.

### Test 4: delete_tasks removes from ChromaDB (real delete)
Command to run: "delete task id X from Signals and Systems"
Expected: ChromaDB actually has no entry for that id.

### Test 5: reorganize_tasks + Task Organizer sub-agent
Command to run: /addsubject Test Reorg 2026-08-08 high
Manually add tasks: Big task (90 min), Tiny task (15 min)
Command to run: /studyplan
Expected: Task Organizer sub-agent spawned, reorganize_tasks called.

### Test 6: split_task with RAG context
Command to run: "add task: revise statics for Math"
Expected: Agent detects big task, calls retrieve_subject_material, uses notes to propose breakdown, asks for confirmation.