package com.example.projectplanner;

import java.util.Date;
import java.util.List;

public class Plan {
     private String name;
     private int id;
     private Boolean active;
     private Date startDate;

     private List<Task> startingTasks;
    public Plan(String name,int id ){
        this.id=id;
        this.name=name;
        active=false;

    }
    public Plan( ){
        this.id=0;
        this.name=null;
        active=false;

    }

    public String getName() {
        return name;
    }

    public int getId() {
        return id;
    }

    public Boolean getActive() {
        return active;
    }

    public Date getStartDate() {
        return startDate;
    }

    public List<Task> getStartingTasks() {
        return startingTasks;
    }

    public void setId(int id) {
        this.id = id;
    }

    public void setActive(Boolean active) {
        this.active = active;
    }

    public void setName(String name) {
        this.name = name;
    }

    public void setStartDate(Date startDate) {
        this.startDate = startDate;
    }

    public void setStartingTasks(List<Task> startingTasks) {
        this.startingTasks = startingTasks;
    }
    public void addStartingTasks(Task startingTask) {
        this.startingTasks.add(startingTask) ;
    }

}
