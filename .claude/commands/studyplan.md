
1. Call GetMemoryView_ListTool to check today's memory and detect urgent subjects
2. Call GetNextTaskView_ListTool to fetch the next pending task
3. For each subject calculate urgency:
   - CRITICAL: exam in 1 day or less
   - HIGH: exam in 3 days or less  
   - MEDIUM: exam in 7 days or less
   - LOW: everything else
4. Build a morning summary showing top 3 urgent subjects
5. Send the first pending task to the user
6. If any subject has exam within 3 days → spawn the revision planner sub-agent
