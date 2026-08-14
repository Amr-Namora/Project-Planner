Mark the current task as done:
1. Call MarkTaskDoneView_CreateTool (no task_id needed — it finds the
   current in-progress task automatically)
2. Show the result: "✓ Done! [X/Y] tasks completed for [subject]"
3. Call GetMemoryView_ListTool to check if the current subject appears
   in urgent_subjects with needs_reorganization == true
4. If needs_reorganization == true → spawn the Task Organizer sub-agent
   for that subject
5. If needs_reorganization == false → call GetNextTaskView_ListTool and
   show the next task
6. If all tasks are done → congratulate the student 🎉