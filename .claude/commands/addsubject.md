Add a new subject: $ARGUMENTS
1. Parse the arguments to extract: subject name, exam date, priority
2. If arguments are vague or missing details, ask the user for:
   - Subject name
   - Exam date (YYYY-MM-DD format)
   - Priority (low/medium/high)
3. Call mcp__django-reve__add_subject with the details
4. Immediately ask: "Now let's break it down into micro-tasks!
   Please list the small steps, each should take 30-60 minutes maximum.
   Example:
   - Review lecture 1 notes (45 min)
   - Solve tutorial sheet 1 (30 min)"
5. When user provides the steps, call mcp__django-reve__add_tasks with
   all micro-tasks. Each task MUST be shaped as:
   {"title": "...", "estimated_minutes": X}
6. Confirm: "✓ Added [N] micro-tasks to [subject]!"
   If any tasks were skipped as duplicates, add:
   "⚠️ Skipped [X] task(s) that looked like duplicates of existing
   ones: [list]"