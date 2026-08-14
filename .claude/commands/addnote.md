Add a study note: $ARGUMENTS
1. Parse the arguments to extract: the subject name (or ID) and the note text.
   - Treat everything up to the first colon, or the first recognizable
     existing subject name, as the subject reference.
   - Treat the remainder as the note text.
2. If the subject name doesn't clearly match an existing subject, list the
   student's current subjects and ask them to confirm which one they mean.
3. If the note text is missing or empty, ask:
   "What would you like to note down for [subject]? (e.g. syllabus points,
   professor remarks, topics to remember for the exam)"
4. Resolve the subject name to its subject_id (via the existing subject
   list/query tool), then call add_note with subject_id and text.
5. Confirm: "📝 Note added to [subject]!"