package com.uplift.tracker;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.os.Bundle;
import android.util.Log;
import android.view.View;
import android.widget.RemoteViews;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.text.NumberFormat;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONException;
import org.json.JSONObject;

/** Home-screen widget: calories left and macros eaten today. */
public class MacroWidget extends AppWidgetProvider {

    private static final String TAG = "MacroWidget";
    // Written by the web app (src/lib/widget.ts) through @capacitor/preferences.
    private static final String APP_PREFS = "CapacitorStorage";
    private static final String APP_KEY = "widget";
    private static final String WIDGET_PREFS = "macro_widget";
    private static final int TIMEOUT_MS = 8000;
    private static final int CORAL = 0xFFEF8C7D;

    private static final ExecutorService EXECUTOR = Executors.newSingleThreadExecutor();

    /** Ask every placed widget to load fresh numbers. */
    static void refresh(Context context) {
        int[] ids = AppWidgetManager.getInstance(context).getAppWidgetIds(new ComponentName(context, MacroWidget.class));
        if (ids.length == 0) return;
        context.sendBroadcast(
            new Intent(context, MacroWidget.class)
                .setAction(AppWidgetManager.ACTION_APPWIDGET_UPDATE)
                .putExtra(AppWidgetManager.EXTRA_APPWIDGET_IDS, ids)
        );
    }

    @Override
    public void onUpdate(Context context, AppWidgetManager manager, int[] ids) {
        PendingResult pending = goAsync();
        EXECUTOR.execute(() -> {
            try {
                RemoteViews views = load(context);
                for (int id : ids) {
                    fitHeight(context, views, manager.getAppWidgetOptions(id).getInt(AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT));
                    manager.updateAppWidget(id, views);
                }
            } finally {
                if (pending != null) pending.finish();
            }
        });
    }

    @Override
    public void onAppWidgetOptionsChanged(Context context, AppWidgetManager manager, int id, Bundle options) {
        onUpdate(context, manager, new int[] { id });
    }

    /** Short widget: one line of text in the rings. Tall widget: keep the content together in the middle. */
    static void fitHeight(Context context, RemoteViews views, int heightDp) {
        float density = context.getResources().getDisplayMetrics().density;
        int side = Math.round(13 * density);
        int top = Math.round(Math.max(9, (heightDp - 125) / 2f) * density);
        views.setViewPadding(android.R.id.background, side, top, side, top);

        int goals = heightDp > 0 && heightDp < 100 ? View.GONE : View.VISIBLE;
        views.setViewVisibility(R.id.protein_goal, goals);
        views.setViewVisibility(R.id.carbs_goal, goals);
        views.setViewVisibility(R.id.fat_goal, goals);
    }

    static RemoteViews load(Context context) {
        SharedPreferences cache = context.getSharedPreferences(WIDGET_PREFS, Context.MODE_PRIVATE);
        JSONObject settings = readSettings(context);
        String token = settings.optString("token");
        if (token.isEmpty()) {
            cache.edit().clear().apply();
            return message(context, context.getString(R.string.widget_login));
        }

        // A saved copy from another login must never be shown.
        String owner = Integer.toHexString(token.hashCode());
        if (!owner.equals(cache.getString("owner", null))) cache.edit().clear().putString("owner", owner).apply();

        String today = new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(new Date());
        try {
            String api = settings.getString("apiUrl");
            DayTotals day = DayTotals.fromApi(
                today,
                get(api + "/macros?entry_date=" + today, token),
                get(api + "/profile", token)
            );
            cache.edit().putString("day", day.toCache()).apply();
            return render(context, day, settings);
        } catch (LoggedOutException e) {
            return message(context, context.getString(R.string.widget_login));
        } catch (IOException | JSONException e) {
            Log.w(TAG, "Could not refresh, using the saved numbers", e);
        }

        try {
            String saved = cache.getString("day", null);
            if (saved != null) return render(context, DayTotals.fromCache(saved, today), settings);
        } catch (JSONException e) {
            Log.w(TAG, "Saved numbers are unreadable", e);
        }
        return message(context, context.getString(R.string.widget_offline));
    }

    private static JSONObject readSettings(Context context) {
        String raw = context.getSharedPreferences(APP_PREFS, Context.MODE_PRIVATE).getString(APP_KEY, null);
        try {
            return raw == null ? new JSONObject() : new JSONObject(raw);
        } catch (JSONException e) {
            return new JSONObject();
        }
    }

    private static class LoggedOutException extends IOException {}

    private static String get(String url, String token) throws IOException {
        HttpURLConnection conn = (HttpURLConnection) new URL(url).openConnection();
        try {
            conn.setConnectTimeout(TIMEOUT_MS);
            conn.setReadTimeout(TIMEOUT_MS);
            conn.setInstanceFollowRedirects(false);
            conn.setRequestProperty("Authorization", "Bearer " + token);
            int status = conn.getResponseCode();
            if (status == 401) throw new LoggedOutException();
            if (status != 200) throw new IOException("HTTP " + status);
            try (InputStream in = conn.getInputStream()) {
                ByteArrayOutputStream out = new ByteArrayOutputStream();
                byte[] buffer = new byte[8192];
                int n;
                while ((n = in.read(buffer)) > 0) out.write(buffer, 0, n);
                return out.toString("UTF-8");
            }
        } finally {
            conn.disconnect();
        }
    }

    static RemoteViews render(Context context, DayTotals day, JSONObject settings) {
        if (day.goalCalories <= 0) return message(context, context.getString(R.string.widget_no_goal));

        RemoteViews views = base(context);
        views.setViewVisibility(R.id.widget_content, View.VISIBLE);
        views.setViewVisibility(R.id.widget_message, View.GONE);

        NumberFormat number = NumberFormat.getIntegerInstance(Locale.forLanguageTag(settings.optString("lang", "en")));
        int left = day.caloriesLeft();
        boolean over = left < 0;
        views.setTextViewText(R.id.widget_calories, number.format(Math.abs(left)) + "cal");
        views.setTextViewText(R.id.widget_calories_label, over ? settings.optString("over", "Over") : settings.optString("left", "Left"));
        views.setTextColor(R.id.widget_calories, over ? CORAL : 0xFFFFFFFF);

        views.setProgressBar(R.id.widget_bar, 100, Math.min(100, day.percentEaten()), false);
        views.setTextViewText(R.id.widget_percent, day.percentEaten() + "%");

        macro(context, views, R.id.protein_ring, R.id.protein_value, R.id.protein_goal, day.protein, day.goalProtein, 0xFF80C3A2, 0xFF3F4F47);
        macro(context, views, R.id.carbs_ring, R.id.carbs_value, R.id.carbs_goal, day.carbs, day.goalCarbs, 0xFFD6B36F, 0xFF544B3A);
        macro(context, views, R.id.fat_ring, R.id.fat_value, R.id.fat_goal, day.fat, day.goalFat, 0xFFD39191, 0xFF534343);
        views.setTextViewText(R.id.protein_label, settings.optString("protein", "Protein"));
        views.setTextViewText(R.id.carbs_label, settings.optString("carbs", "Carbs"));
        views.setTextViewText(R.id.fat_label, settings.optString("fat", "Fat"));
        return views;
    }

    private static void macro(
        Context context, RemoteViews views, int ringId, int valueId, int goalId,
        double eaten, double goal, int color, int track
    ) {
        views.setImageViewBitmap(ringId, ring(context, goal > 0 ? (float) (eaten / goal) : 0, color, track));
        views.setTextViewText(valueId, Math.round(eaten) + "g");
        views.setTextViewText(goalId, "/ " + Math.round(goal) + "g");
    }

    /** Widgets can't draw arcs themselves, so the ring is sent as a picture. */
    private static Bitmap ring(Context context, float fraction, int color, int track) {
        float density = context.getResources().getDisplayMetrics().density;
        int size = Math.round(72 * density);
        float stroke = size * 4f / 56f;
        Bitmap bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888);
        Canvas canvas = new Canvas(bitmap);
        RectF box = new RectF(stroke / 2, stroke / 2, size - stroke / 2, size - stroke / 2);
        Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(stroke);
        paint.setStrokeCap(Paint.Cap.ROUND);
        paint.setColor(track);
        canvas.drawOval(box, paint);
        if (fraction > 0) {
            paint.setColor(color);
            canvas.drawArc(box, -90, 360 * Math.min(1, fraction), false, paint);
        }
        return bitmap;
    }

    static RemoteViews message(Context context, String text) {
        RemoteViews views = base(context);
        views.setViewVisibility(R.id.widget_content, View.GONE);
        views.setViewVisibility(R.id.widget_message, View.VISIBLE);
        views.setTextViewText(R.id.widget_message, text);
        return views;
    }

    private static RemoteViews base(Context context) {
        RemoteViews views = new RemoteViews(context.getPackageName(), R.layout.macro_widget);
        Intent open = new Intent(context, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        views.setOnClickPendingIntent(android.R.id.background, PendingIntent.getActivity(context, 0, open, PendingIntent.FLAG_IMMUTABLE));
        return views;
    }
}
