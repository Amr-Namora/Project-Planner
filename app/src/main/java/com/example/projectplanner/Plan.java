package com.example.projectplanner;

import java.util.Date;

public class Plan {
     private String name;
     private int id;
     private Boolean active;
     private Date startDate;

    public Plan(String name,int id ){
        this.id=id;
        this.name=name;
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
}
