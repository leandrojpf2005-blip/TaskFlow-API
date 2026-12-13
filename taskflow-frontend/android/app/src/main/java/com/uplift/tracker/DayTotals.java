package com.uplift.tracker;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** What was eaten on one day, next to the daily targets. */
class DayTotals {

    final String date;
    final int calories;
    final double protein, carbs, fat;
    final int goalCalories;
    final double goalProtein, goalCarbs, goalFat;

    private DayTotals(String date, double[] eaten, double[] goal) {
        this.date = date;
        calories = (int) Math.round(eaten[0]);
        protein = eaten[1];
        carbs = eaten[2];
        fat = eaten[3];
        goalCalories = (int) Math.round(goal[0]);
        goalProtein = goal[1];
        goalCarbs = goal[2];
        goalFat = goal[3];
    }

    /** From GET /macros (list of entries) and GET /profile (targets). */
    static DayTotals fromApi(String date, String entriesJson, String profileJson) throws JSONException {
        JSONArray entries = new JSONArray(entriesJson);
        double[] eaten = new double[4];
        for (int i = 0; i < entries.length(); i++) {
            JSONObject e = entries.getJSONObject(i);
            // Empty macros are null in the API, so every value needs a fallback.
            eaten[0] += e.optDouble("calories", 0);
            eaten[1] += e.optDouble("protein", 0);
            eaten[2] += e.optDouble("carbs", 0);
            eaten[3] += e.optDouble("fat", 0);
        }
        JSONObject p = new JSONObject(profileJson);
        double[] goal = {
            p.optDouble("target_calories", 0),
            p.optDouble("target_protein_g", 0),
            p.optDouble("target_carbs_g", 0),
            p.optDouble("target_fat_g", 0),
        };
        return new DayTotals(date, eaten, goal);
    }

    /** The saved copy, shown while offline. On a new day only the targets still count. */
    static DayTotals fromCache(String json, String today) throws JSONException {
        JSONObject o = new JSONObject(json);
        boolean sameDay = today.equals(o.getString("date"));
        double[] eaten = new double[4];
        double[] goal = new double[4];
        for (int i = 0; i < 4; i++) {
            eaten[i] = sameDay ? o.getJSONArray("eaten").getDouble(i) : 0;
            goal[i] = o.getJSONArray("goal").getDouble(i);
        }
        return new DayTotals(today, eaten, goal);
    }

    String toCache() throws JSONException {
        return new JSONObject()
            .put("date", date)
            .put("eaten", new JSONArray().put(calories).put(protein).put(carbs).put(fat))
            .put("goal", new JSONArray().put(goalCalories).put(goalProtein).put(goalCarbs).put(goalFat))
            .toString();
    }

    /** Negative when over the target. */
    int caloriesLeft() {
        return goalCalories - calories;
    }

    int percentEaten() {
        return goalCalories > 0 ? Math.round(calories * 100f / goalCalories) : 0;
    }
}
