package fr.flo.meteo;

import android.Manifest;
import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.Color;
import android.location.Address;
import android.location.Geocoder;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONObject;

import java.util.List;
import java.util.Locale;

public class MainActivity extends Activity {
    private static final long FRESH_MS = 20 * 60 * 1000;
    private WebView web;
    private final Handler main = new Handler(Looper.getMainLooper());

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor(isNight() ? "#10151D" : "#DCE9F6"));
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                if (!"https".equals(r.getUrl().getScheme())) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, r.getUrl())); } catch (Exception ignored) { }
                return true;
            }
        });
        web.addJavascriptInterface(new Bridge(), "AndroidApp");
        setContentView(web);
        web.loadUrl("file:///android_asset/index.html");
    }

    private boolean isNight() {
        return (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
    }

    private void js(String code) {
        runOnUiThread(() -> web.evaluateJavascript(code, null));
    }

    @Override
    public void onConfigurationChanged(Configuration c) {
        super.onConfigurationChanged(c);
        js("window.applyTheme&&applyTheme()");
    }

    @Override
    protected void onResume() {
        super.onResume();
        js("window.onAppResume&&onAppResume()");
    }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("!!(window.goBack&&goBack())", v -> {
            if (!"true".equals(v)) MainActivity.super.onBackPressed();
        });
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        super.onRequestPermissionsResult(code, perms, res);
        if (res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED) findLocation();
        else js("onLocationError('permission')");
    }

    private void findLocation() {
        LocationManager lm = (LocationManager) getSystemService(Context.LOCATION_SERVICE);
        if (lm == null) { js("onLocationError('off')"); return; }
        Location last = null;
        boolean[] done = {false};
        LocationListener listener = new LocationListener() {
            @Override public void onLocationChanged(Location l) {
                if (done[0]) return;
                done[0] = true;
                lm.removeUpdates(this);
                send(l);
            }
            // Empty overrides are required before Android 11.
            @Override public void onStatusChanged(String p, int st, Bundle b) { }
            @Override public void onProviderEnabled(String p) { }
            @Override public void onProviderDisabled(String p) { }
        };
        try {
            for (String p : lm.getProviders(true)) {
                Location l = lm.getLastKnownLocation(p);
                if (l != null && (last == null || l.getTime() > last.getTime())) last = l;
            }
            if (last != null && System.currentTimeMillis() - last.getTime() < FRESH_MS) { send(last); return; }
            boolean asked = false;
            for (String p : new String[]{"fused", LocationManager.NETWORK_PROVIDER}) {
                try {
                    if (lm.isProviderEnabled(p)) {
                        lm.requestLocationUpdates(p, 0, 0, listener, Looper.getMainLooper());
                        asked = true;
                    }
                } catch (IllegalArgumentException | SecurityException ignored) { }
            }
            final Location old = last;
            main.postDelayed(() -> {
                if (done[0]) return;
                done[0] = true;
                lm.removeUpdates(listener);
                if (old != null) send(old); else js("onLocationError('off')");
            }, asked ? 10000 : 0);
        } catch (SecurityException e) {
            js("onLocationError('permission')");
        }
    }

    private void send(Location l) {
        new Thread(() -> {
            String name = "", cc = "";
            try {
                List<Address> a = new Geocoder(this, Locale.FRENCH).getFromLocation(l.getLatitude(), l.getLongitude(), 1);
                if (a != null && !a.isEmpty()) {
                    Address x = a.get(0);
                    if (x.getLocality() != null) name = x.getLocality();
                    else if (x.getSubAdminArea() != null) name = x.getSubAdminArea();
                    if (x.getCountryCode() != null) cc = x.getCountryCode();
                }
            } catch (Exception ignored) { }
            js("onLocation(" + l.getLatitude() + "," + l.getLongitude() + "," + JSONObject.quote(name) + "," + JSONObject.quote(cc) + ")");
        }).start();
    }

    private class Bridge {
        @JavascriptInterface
        public boolean isDark() { return isNight(); }

        @JavascriptInterface
        public void setBars(String top, String bottom, boolean dark) {
            runOnUiThread(() -> {
                try {
                    getWindow().setStatusBarColor(Color.parseColor(top));
                    getWindow().setNavigationBarColor(Color.parseColor(bottom));
                    web.setBackgroundColor(Color.parseColor(bottom));
                } catch (IllegalArgumentException e) { return; }
                int light = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
                int f = web.getSystemUiVisibility();
                web.setSystemUiVisibility(dark ? f & ~light : f | light);
            });
        }

        @JavascriptInterface
        public void locate() {
            runOnUiThread(() -> {
                if (checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED) findLocation();
                else requestPermissions(new String[]{Manifest.permission.ACCESS_COARSE_LOCATION}, 1);
            });
        }
    }
}
