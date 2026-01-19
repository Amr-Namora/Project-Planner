package com.example.projectplanner;


import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;



//import model.StudentInfo;
/**
 * Created by user on 5/4/2023.
 */

public class DBHelper extends SQLiteOpenHelper {
    // Database Name
    static final String DATABASE = "Project Planner.db";
    // Database Version
    static final int DB_VERSION = 1;
    // Table Name
    static final String TABLE_PLAN = "Plan";
    static final String TABLE_TASK = "Task";

    // Table Field Name
    static final String P_ID = "id";
    static final String P_NAME = "name";
    static final String P_ACTIVE = "active";
    static final String P_START_DATE ="startDate";
    static final String P_STARTING_TASKS="startingTasks";
    private static final String DATE_FORMAT = "yyyy-MM-dd HH:mm:ss";
    private SimpleDateFormat dateFormat = new SimpleDateFormat(DATE_FORMAT, Locale.getDefault());

    Context context ;
    // Override constructor
    public DBHelper(Context context) {
        super(context, DATABASE, null, DB_VERSION);
        this.context = context;
        //   Toast.makeText(context, " here constructor dbhelper"   , Toast.LENGTH_LONG).show();
    }


    @Override
    public void onCreate(SQLiteDatabase db) {
        // CORRECT CREATE TABLE STATEMENT
        String CREATE_PLANS_TABLE = "CREATE TABLE " + TABLE_PLAN + "("
                + P_ID + " INTEGER PRIMARY KEY,"
                + P_NAME + " TEXT,"
                + P_ACTIVE + " INTEGER DEFAULT 0,"  // Default to 0 (false)
                + P_START_DATE + " TEXT,"
                + P_STARTING_TASKS  + "TEXT"
                + ")";

        System.out.println("Creating table with query: " + CREATE_PLANS_TABLE);
        db.execSQL(CREATE_PLANS_TABLE);
    }
    @Override
    public void onUpgrade(SQLiteDatabase db, int oldVersion, int newVersion) {
        System.out.println(" ----- upgrade query : " );
        db.execSQL("DROP TABLE IF EXISTS " + TABLE_PLAN);
        onCreate(db);
    }



    public void addPlan(Plan plan) {
        SQLiteDatabase db = this.getWritableDatabase();

        ContentValues values = new ContentValues();
        values.put(P_ID, plan.getId());
        values.put(P_NAME, plan.getName());
        values.put(P_ACTIVE, plan.getActive() ? 1 : 0); // Convert Boolean to Integer

        // Convert Date to String for storage
        Date startDate = plan.getStartDate();
        if (startDate != null) {
            values.put(P_START_DATE, dateFormat.format(startDate));
        } else {
            values.putNull(P_START_DATE);
        }

        if (plan.getStartingTasks() != null && !plan.getStartingTasks().isEmpty()) {
            String tasksJson = tasksToJson(plan.getStartingTasks());
            values.put(P_STARTING_TASKS, tasksJson);
        } else {
            values.putNull(P_STARTING_TASKS);
        }

        db.insert(TABLE_PLAN, null, values);
        db.close();
    }
    public int setPlanStartDate(int planid) {
        SQLiteDatabase db = this.getWritableDatabase();
        ContentValues values = new ContentValues();
        String currentDateTime = dateFormat.format(new Date());
        values.put(P_START_DATE, currentDateTime);
// Inserting Row
        int result  = db.update(TABLE_PLAN, values, P_ID + " = ?",
                new String[]{String.valueOf(planid)});

        db.close();
        return result;// Returns number of rows affected
    }


    public int activatePlan(int planId) {
        SQLiteDatabase db = this.getWritableDatabase();

        ContentValues values = new ContentValues();
        values.put(P_ACTIVE, 1);

        // Update the row
        int result = db.update(TABLE_PLAN, values,
                P_ID + " = ?",
                new String[]{String.valueOf(planId)});

        db.close();
        return result;
    }
    public int addStartingTask(int planId, Task task) {
        // First, get the existing plan
        Plan plan = getPlanById(planId);
        if (plan == null) {
            return 0; // Plan not found
        }

        // Get existing starting tasks or create new list
        List<Task> startingTasks = plan.getStartingTasks();
        if (startingTasks == null) {
            startingTasks = new ArrayList<>();
        }

        // Add the new task
        startingTasks.add(task);
        plan.setStartingTasks(startingTasks);

        // Update the plan in database
        SQLiteDatabase db = this.getWritableDatabase();
        ContentValues values = new ContentValues();

        // Convert tasks list to JSON string
        String tasksJson = tasksToJson(startingTasks);
        values.put(P_STARTING_TASKS, tasksJson);

        // Update the plan
        int result = db.update(TABLE_PLAN, values,
                P_ID + " = ?",
                new String[]{String.valueOf(planId)});

        db.close();
        return result;
    }
    // Helper method to convert List<Task> to JSON string
// In your tasksToJson method in DBHelper:
    private String tasksToJson(List<Task> tasks) {
        try {
            JSONArray jsonArray = new JSONArray();

            for (Task task : tasks) {
                JSONObject jsonTask = new JSONObject();
                jsonTask.put("id", task.getId());
                jsonTask.put("name", task.getName());
                jsonTask.put("status", task.getStatus());

                if (task.getExpected_start_date() != null) {
                    jsonTask.put("expected_start_date", dateFormat.format(task.getExpected_start_date()));
                }

                // CHANGED: Store Duration as JSON object
                Task.Duration expectedDuration = task.getExpected_duration();
                if (expectedDuration != null) {
                    JSONObject durationJson = new JSONObject();
                    durationJson.put("months", expectedDuration.getMonths());
                    durationJson.put("days", expectedDuration.getDays());
                    durationJson.put("hours", expectedDuration.getHours());
                    durationJson.put("minutes", expectedDuration.getMinutes());
                    jsonTask.put("expected_duration", durationJson);
                }

                if (task.getReal_start_date() != null) {
                    jsonTask.put("real_start_date", dateFormat.format(task.getReal_start_date()));
                }

                // CHANGED: Store Duration as JSON object
                Task.Duration realDuration = task.getReal_duration();
                if (realDuration != null) {
                    JSONObject durationJson = new JSONObject();
                    durationJson.put("months", realDuration.getMonths());
                    durationJson.put("days", realDuration.getDays());
                    durationJson.put("hours", realDuration.getHours());
                    durationJson.put("minutes", realDuration.getMinutes());
                    jsonTask.put("real_duration", durationJson);
                }

                // Note: Not storing Task objects (previous_task, next_task)
                // as they would create circular references in JSON

                jsonArray.put(jsonTask);
            }

            return jsonArray.toString();

        } catch (JSONException e) {
            e.printStackTrace();
            return "[]";
        }
    }

    // In your jsonToTasks method in DBHelper:
    private List<Task> jsonToTasks(String jsonString) {
        List<Task> tasks = new ArrayList<>();

        if (jsonString == null || jsonString.trim().isEmpty()) {
            return tasks;
        }

        try {
            JSONArray jsonArray = new JSONArray(jsonString);

            for (int i = 0; i < jsonArray.length(); i++) {
                JSONObject jsonTask = jsonArray.getJSONObject(i);
                Task task = new Task();

                task.setId(jsonTask.getInt("id"));
                task.setName(jsonTask.getString("name"));

                if (jsonTask.has("status")) {
                    task.setStatus(jsonTask.getString("status"));
                } else {
                    task.setStatus("Waiting");
                }

                if (jsonTask.has("expected_start_date") && !jsonTask.isNull("expected_start_date")) {
                    String dateStr = jsonTask.getString("expected_start_date");
                    task.setExpected_start_date(dateFormat.parse(dateStr));
                }

                // CHANGED: Parse Duration from JSON object
                if (jsonTask.has("expected_duration") && !jsonTask.isNull("expected_duration")) {
                    JSONObject durationJson = jsonTask.getJSONObject("expected_duration");
                    Task.Duration duration = new Task.Duration();

                    if (durationJson.has("months")) {
                        duration.setMonths(durationJson.getInt("months"));
                    }
                    if (durationJson.has("days")) {
                        duration.setDays(durationJson.getInt("days"));
                    }
                    if (durationJson.has("hours")) {
                        duration.setHours(durationJson.getInt("hours"));
                    }
                    if (durationJson.has("minutes")) {
                        duration.setMinutes(durationJson.getInt("minutes"));
                    }

                    task.setExpected_duration(duration);
                }

                if (jsonTask.has("real_start_date") && !jsonTask.isNull("real_start_date")) {
                    String dateStr = jsonTask.getString("real_start_date");
                    task.setReal_start_date(dateFormat.parse(dateStr));
                }

                // CHANGED: Parse Duration from JSON object
                if (jsonTask.has("real_duration") && !jsonTask.isNull("real_duration")) {
                    JSONObject durationJson = jsonTask.getJSONObject("real_duration");
                    Task.Duration duration = new Task.Duration();

                    if (durationJson.has("months")) {
                        duration.setMonths(durationJson.getInt("months"));
                    }
                    if (durationJson.has("days")) {
                        duration.setDays(durationJson.getInt("days"));
                    }
                    if (durationJson.has("hours")) {
                        duration.setHours(durationJson.getInt("hours"));
                    }
                    if (durationJson.has("minutes")) {
                        duration.setMinutes(durationJson.getInt("minutes"));
                    }

                    task.setReal_duration(duration);
                }

                tasks.add(task);
            }

        } catch (Exception e) {
            e.printStackTrace();
        }

        return tasks;
    }

     private Plan getPlanById(int planId) {
        SQLiteDatabase db = this.getReadableDatabase();
        Cursor cursor = db.query(TABLE_PLAN,
                new String[]{P_ID, P_NAME, P_ACTIVE, P_START_DATE, P_STARTING_TASKS},
                P_ID + "=?",
                new String[]{String.valueOf(planId)},
                null, null, null, null);

        if (cursor != null && cursor.moveToFirst()) {
            Plan plan = cursorToPlan(cursor);
            cursor.close();
            db.close();
            return plan;
        }

        if (cursor != null) cursor.close();
        db.close();
        return null;
    }

    //    public List<StudentInfo> getStudentDetails() {
//        List<StudentInfo> StudentList = new ArrayList<>();
//// Select All Query
//        String selectQuery = "SELECT * FROM " + TABLE;
//        SQLiteDatabase db = this.getWritableDatabase();
//        Cursor cursor = db.rawQuery(selectQuery, null);
//// looping through all rows and adding to list
//        if (cursor.moveToFirst()) {
//            do {
//                StudentInfo studentInfo = new StudentInfo();
//                studentInfo.setStudentId(cursor.getInt(0));
//                studentInfo.setStudentName(cursor.getString(1));
//                studentInfo.setStudentResult(cursor.getString(2));
//                studentInfo.setStudentGrade(cursor.getString(3));
//// Adding student information to list
//                StudentList.add(studentInfo);
//            } while (cursor.moveToNext());
//        }
//        cursor.close();
//        db.close();
//        return StudentList;
//    }

public List<Plan> getPlansDetails() {
    List<Plan> planList = new ArrayList<>();
    String selectQuery = "SELECT * FROM " + TABLE_PLAN;
    SQLiteDatabase db = this.getWritableDatabase();
    Cursor cursor = db.rawQuery(selectQuery, null);

    if (cursor.moveToFirst()) {
        do {
            Plan plan = cursorToPlan(cursor);
            planList.add(plan);
        } while (cursor.moveToNext());
    }

    cursor.close();
    db.close();
    return planList;
}

    // Helper method to convert Cursor to Plan object
    private Plan cursorToPlan(Cursor cursor) {
        Plan plan = new Plan();
        plan.setId(cursor.getInt(0)); // id
        plan.setName(cursor.getString(1)); // name

        int active = cursor.getInt(2); // active
        plan.setActive(active == 1);

        // FIXED: Date parsing
        if (!cursor.isNull(3)) { // startDate
            String dateString = cursor.getString(3);
            try {
                Date date = dateFormat.parse(dateString);
                plan.setStartDate(date);
            } catch (Exception e) {
                e.printStackTrace();
                plan.setStartDate(null);
            }
        } else {
            plan.setStartDate(null);
        }

        // FIXED: Parse starting tasks from JSON
        if (!cursor.isNull(4)) { // startingTasks
            String tasksJson = cursor.getString(4);
            List<Task> tasks = jsonToTasks(tasksJson);
            plan.setStartingTasks(tasks);
        } else {
            plan.setStartingTasks(new ArrayList<>());
        }

        return plan;
    }





}
