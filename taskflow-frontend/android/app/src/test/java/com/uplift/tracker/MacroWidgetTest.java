package com.uplift.tracker;

import static org.junit.Assert.assertEquals;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.RemoteViews;
import android.widget.TextView;
import java.io.File;
import java.io.FileOutputStream;
import okhttp3.mockwebserver.Dispatcher;
import okhttp3.mockwebserver.MockResponse;
import okhttp3.mockwebserver.MockWebServer;
import okhttp3.mockwebserver.RecordedRequest;
import org.json.JSONObject;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.GraphicsMode;

@RunWith(RobolectricTestRunner.class)
@Config(sdk = 35, qualifiers = "w411dp-h915dp-xxhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
public class MacroWidgetTest {

    private static final String PROFILE =
        "{\"target_calories\":2000,\"target_protein_g\":170.0,\"target_carbs_g\":200.0,\"target_fat_g\":60.0}";
    private static final String ENTRIES =
        "[{\"calories\":198,\"protein\":20.0,\"carbs\":17.0,\"fat\":6.6},{\"calories\":482,\"protein\":34.0,\"carbs\":null,\"fat\":20.0}]";

    private final Context context = RuntimeEnvironment.getApplication();

    @Test
    public void addsUpTheDay() throws Exception {
        DayTotals day = DayTotals.fromApi("2026-12-13", ENTRIES, PROFILE);
        assertEquals(1320, day.caloriesLeft());
        assertEquals(34, day.percentEaten());
        assertEquals(54, day.protein, 0.01);
        assertEquals(17, day.carbs, 0.01);
    }

    @Test
    public void savedNumbersResetOnANewDay() throws Exception {
        String saved = DayTotals.fromApi("2026-12-13", ENTRIES, PROFILE).toCache();
        assertEquals(1320, DayTotals.fromCache(saved, "2026-12-13").caloriesLeft());
        assertEquals(2000, DayTotals.fromCache(saved, "2026-12-14").caloriesLeft());
    }

    @Test
    public void showsCaloriesLeftAndOver() throws Exception {
        View left = draw("left", MacroWidget.render(context, DayTotals.fromApi("2026-12-13", ENTRIES, PROFILE), new JSONObject()), 340, 108);
        assertEquals("1,320cal", text(left, R.id.widget_calories));
        assertEquals("Left", text(left, R.id.widget_calories_label));

        String big = "[{\"calories\":2150,\"protein\":180,\"carbs\":240,\"fat\":65}]";
        JSONObject pt = new JSONObject("{\"lang\":\"pt\",\"over\":\"Excedido\",\"protein\":\"Proteína\",\"carbs\":\"Hidratos\",\"fat\":\"Gordura\"}");
        RemoteViews small = MacroWidget.render(context, DayTotals.fromApi("2026-12-13", big, PROFILE), pt);
        MacroWidget.fitHeight(context, small, 85);
        View over = draw("over", small, 340, 85);
        assertEquals("150cal", text(over, R.id.widget_calories));
        assertEquals("Excedido", text(over, R.id.widget_calories_label));
    }

    @Test
    public void drawsOtherSizesAndTheMessage() throws Exception {
        RemoteViews views = MacroWidget.render(context, DayTotals.fromApi("2026-12-13", ENTRIES, PROFILE), new JSONObject());
        draw("narrow", views, 260, 100);
        MacroWidget.fitHeight(context, views, 200);
        draw("tall", views, 380, 200);
        draw("login", MacroWidget.message(context, context.getString(R.string.widget_login)), 340, 108);
    }

    @Test
    public void loadsFromTheApiAndKeepsACopy() throws Exception {
        int[] status = { 200 };
        MockWebServer server = new MockWebServer();
        server.setDispatcher(new Dispatcher() {
            @Override
            public MockResponse dispatch(RecordedRequest request) {
                if (!"Bearer abc".equals(request.getHeader("Authorization"))) return new MockResponse().setResponseCode(401);
                String body = request.getPath().equals("/api/profile") ? PROFILE : ENTRIES;
                return new MockResponse().setResponseCode(status[0]).setBody(body);
            }
        });
        server.start();
        String login = context.getString(R.string.widget_login);
        try {
            assertEquals(login, text(apply(MacroWidget.load(context)), R.id.widget_message));

            String api = "http://127.0.0.1:" + server.getPort() + "/api";
            saveLogin(api, "abc");
            assertEquals("1,320cal", text(apply(MacroWidget.load(context)), R.id.widget_calories));

            status[0] = 502;
            assertEquals("1,320cal", text(apply(MacroWidget.load(context)), R.id.widget_calories));

            saveLogin(api, "expired");
            assertEquals(login, text(apply(MacroWidget.load(context)), R.id.widget_message));
        } finally {
            server.shutdown();
        }
    }

    private void saveLogin(String api, String token) throws Exception {
        String value = new JSONObject().put("apiUrl", api).put("token", token).toString();
        context.getSharedPreferences("CapacitorStorage", Context.MODE_PRIVATE).edit().putString("widget", value).commit();
    }

    private View apply(RemoteViews views) {
        return views.apply(context, new FrameLayout(context));
    }

    private static String text(View root, int id) {
        return ((TextView) root.findViewById(id)).getText().toString();
    }

    /** Also saves a picture in app/build/widget, to check the look without a phone. */
    private View draw(String name, RemoteViews views, int widthDp, int heightDp) throws Exception {
        float density = context.getResources().getDisplayMetrics().density;
        int w = Math.round(widthDp * density);
        int h = Math.round(heightDp * density);
        View view = views.apply(context, new FrameLayout(context));
        view.measure(View.MeasureSpec.makeMeasureSpec(w, View.MeasureSpec.EXACTLY), View.MeasureSpec.makeMeasureSpec(h, View.MeasureSpec.EXACTLY));
        view.layout(0, 0, w, h);
        Bitmap bitmap = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        view.draw(new Canvas(bitmap));
        File dir = new File("build/widget");
        dir.mkdirs();
        try (FileOutputStream out = new FileOutputStream(new File(dir, name + ".png"))) {
            bitmap.compress(Bitmap.CompressFormat.PNG, 100, out);
        }
        return view;
    }
}
