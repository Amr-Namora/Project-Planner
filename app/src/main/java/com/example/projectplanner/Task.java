package com.example.projectplanner;

import java.util.Date;

public class Task {
    private String name;
    private int id;
    private String status;
    private Date expected_start_date;
    private Duration expected_duration;

    private Date real_start_date;
    private Duration real_duration;

    private Task previous_task;
    private Task next_task;

    public static class Duration {
        int months;
        int days;
        int hours;
        int minutes;

        public Duration() {}

        public Duration(int months, int days, int hours, int minutes) {
            this.months = months;
            this.days = days;
            this.hours = hours;
            this.minutes = minutes;
        }

        public int getMonths() { return months; }
        public void setMonths(int months) { this.months = months; }

        public int getDays() { return days; }
        public void setDays(int days) { this.days = days; }

        public int getHours() { return hours; }
        public void setHours(int hours) { this.hours = hours; }

        public int getMinutes() { return minutes; }
        public void setMinutes(int minutes) { this.minutes = minutes; }

        public long toMillis() {
            // Approximate conversions
            long totalMinutes = minutes;
            totalMinutes += hours * 60;
            totalMinutes += days * 24 * 60;
            totalMinutes += months * 30 * 24 * 60;
            return totalMinutes * 60 * 1000;
        }

        public long toMinutes() {
            // Approximate conversions
            long totalMinutes = minutes;
            totalMinutes += hours * 60;
            totalMinutes += days * 24 * 60;
            totalMinutes += months * 30 * 24 * 60;
            return totalMinutes ;
        }


        // Helper method to format as string
        public String toString() {
            StringBuilder sb = new StringBuilder();
            Boolean Continue=true;
            if (months > 0 && Continue)
            {
                sb.append(months).append(" months ");
                Continue=false;
            }
            if (days > 0 && Continue)
            {
                sb.append(days).append(" days ");
                Continue=false;

            }
            if (hours > 0 && Continue)
            {
                sb.append(hours).append(" hours ");
            }
            if (minutes > 0 && Continue)
            {
                sb.append(minutes).append(" minutes ");
            }
            return sb.toString().trim();
        }
    }

    public Task(String name, int id, Date expected_start_date, Duration expected_duration) {
        this.id = id;
        this.name = name;
        this.expected_start_date = expected_start_date;
        this.expected_duration = expected_duration;
        this.status = "Waiting";
    }
    public Task() {
        this.id = 0;
        this.name = null;
        this.expected_start_date = null;
        this.expected_duration = null;
        this.status = null;
    }



    public Duration getExpected_duration() {
        return expected_duration;
    }

    public Duration getReal_duration() {
        return real_duration;
    }

    public void setExpected_duration(Duration expected_duration) {
        this.expected_duration = expected_duration;
    }

    public void setReal_duration(Duration real_duration) {
        this.real_duration = real_duration;
    }

    public String getName() { return name; }
    public int getId() { return id; }
    public Date getExpected_start_date() { return expected_start_date; }
    public Date getReal_start_date() { return real_start_date; }
    public String getStatus() { return status; }
    public Task getPrevious_task() { return previous_task; }
    public Task getNext_task() { return next_task; }

    public void setId(int id) { this.id = id; }
    public void setName(String name) { this.name = name; }
    public void setExpected_start_date(Date expected_start_date) {
        this.expected_start_date = expected_start_date;
    }
    public void setReal_start_date(Date real_start_date) {
        this.real_start_date = real_start_date;
    }
    public void setStatus(String status) { this.status = status; }
    public void setPrevious_task(Task previous_task) { this.previous_task = previous_task; }
    public void setNext_task(Task next_task) { this.next_task = next_task; }
}