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
import java.util.ArrayList;
import java.util.Date;
import java.util.List;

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
    // Table Field Name
    static final String P_ID = "id";
    static final String P_NAME = "name";
    static final String P_ACTIVE = "active";
    static final String P_START_DATE ="startDate";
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
                + P_START_DATE + " TEXT"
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

}
