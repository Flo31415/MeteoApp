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
import android.view.HapticFeedbackConstants;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

public class MainActivity extends Activity {
    private static final long FRESH_MS = 3 * 60 * 1000;
    // Reserved by Google for in-app content: pages are read from the APK, never from the network.
    private static final String HOST = "appassets.androidplatform.net", HOME = "https://" + HOST + "/index.html";
    private WebView web;
    private String old = "";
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
                if (!"https".equals(r.getUrl().getScheme()) || HOST.equals(r.getUrl().getHost())) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, r.getUrl())); } catch (Exception ignored) { }
                return true;
            }

            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                if (!HOST.equals(r.getUrl().getHost())) return null;
                String path = r.getUrl().getPath() == null ? "" : r.getUrl().getPath().substring(1);
                if (path.matches("e2/\\d{4}/FR_E2_\\d{4}-\\d\\d-\\d\\d\\.csv")) return measures(path.substring(3), r.getUrl().getQueryParameter("b"));
                try {
                    return new WebResourceResponse(mime(path), "utf-8", 200, "OK", Collections.singletonMap("Cache-Control", "no-cache"), getAssets().open(path));
                } catch (IOException e) {
                    return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", Collections.emptyMap(), new ByteArrayInputStream(new byte[0]));
                }
            }
        });
        web.addJavascriptInterface(new Bridge(), "AndroidApp");
        setContentView(web);
        // Versions up to 1.2 stored favourites under file://. They are carried over once.
        if (getPreferences(MODE_PRIVATE).getBoolean("migrated", false)) web.loadUrl(HOME);
        else web.loadUrl("file:///android_asset/migrate.html");
    }

    // The public station file has no CORS header, so the page reads slices of it through the app.
    // The slice is in the URL because WebView handles Range headers itself on intercepted requests.
    private static WebResourceResponse measures(String file, String range) {
        try {
            HttpURLConnection c = (HttpURLConnection) new URL("https://files.data.gouv.fr/ineris/lcsqa/concentrations-de-polluants-atmospheriques-reglementes/temps-reel/" + file).openConnection();
            c.setConnectTimeout(8000);
            c.setReadTimeout(10000);
            if (range == null || !range.matches("\\d+-\\d+")) throw new IOException("range");
            c.setRequestProperty("Range", "bytes=" + range);
            c.setRequestProperty("Accept-Encoding", "identity");
            if (c.getResponseCode() != 206) { c.disconnect(); throw new IOException("status"); }
            Map<String, String> h = new HashMap<>();
            String cr = String.valueOf(c.getHeaderField("Content-Range"));
            h.put("X-Total", cr.substring(cr.indexOf('/') + 1));
            h.put("Cache-Control", "no-store");
            return new WebResourceResponse("text/csv", "utf-8", 200, "OK", h, c.getInputStream());
        } catch (IOException e) {
            return new WebResourceResponse("text/plain", "utf-8", 502, "Bad Gateway", Collections.emptyMap(), new ByteArrayInputStream(new byte[0]));
        }
    }

    private static String mime(String p) {
        if (p.endsWith(".html")) return "text/html";
        if (p.endsWith(".js") || p.endsWith(".mjs")) return "text/javascript";
        if (p.endsWith(".css")) return "text/css";
        if (p.endsWith(".wasm")) return "application/wasm";
        return "application/octet-stream";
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
    protected void onPause() {
        super.onPause();
        js("window.onAppPause&&onAppPause()");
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
            for (String p : new String[]{"fused", LocationManager.NETWORK_PROVIDER, LocationManager.GPS_PROVIDER}) {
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
            }, asked ? 15000 : 0);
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
        public void migrate(String json) {
            runOnUiThread(() -> { old = json; web.loadUrl(HOME); });
        }

        @JavascriptInterface
        public String takeOld() {
            String s = old;
            old = "";
            getPreferences(MODE_PRIVATE).edit().putBoolean("migrated", true).apply();
            return s;
        }

        @JavascriptInterface
        public void buzz() { runOnUiThread(() -> web.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS)); }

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
