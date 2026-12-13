package com.uplift.tracker;

import android.os.Bundle;
import android.webkit.WebView;
import androidx.activity.OnBackPressedCallback;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        // Back (button or swipe) closes the top screen of the web app first.
        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                WebView web = bridge.getWebView();
                if (web.canGoBack() && !onOfflinePage()) web.goBack();
                else moveTaskToBack(true);
            }
        });
    }

    @Override
    public void onResume() {
        super.onResume();
        // Coming back after turning the connection on: try the real app again.
        if (bridge != null && onOfflinePage()) bridge.getWebView().loadUrl(bridge.getAppUrl());
    }

    @Override
    public void onPause() {
        super.onPause();
        MacroWidget.refresh(this);
    }

    private boolean onOfflinePage() {
        String url = bridge.getWebView().getUrl();
        return url != null && url.equals(bridge.getErrorUrl());
    }
}
