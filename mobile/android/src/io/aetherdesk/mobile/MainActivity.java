package io.aetherdesk.mobile;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.text.InputType;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

/**
 * Native Android Companion App for 星屿 · Aether.
 * Zero browser chrome, full-screen WebView shell with persistent pairing cookies,
 * `aether://connect?url=...` one-tap deep-link binding, clipboard auto-detect,
 * native file picker, microphone permission support, and theme-synced system bars.
 */
public class MainActivity extends Activity {
    private static final String PREFS = "aether_mobile_prefs";
    private static final String KEY_PAIR_URL = "pair_url";
    private static final String KEY_BASE_URL = "base_url";
    private static final int REQ_FILE_CHOOSER = 1001;
    private static final int REQ_AUDIO_PERM = 1002;
    private static final int REQ_NOTIF_PERM = 1003;
    private static final String NOTIF_CHANNEL_ID = "aether_tasks";

    private FrameLayout rootLayout;
    private WebView webView;
    private ScrollView setupOverlay;
    private EditText urlInput;
    private TextView setupStatusText;
    private Button resumeBtn;

    private ValueCallback<Uri[]> fileUploadCallback;
    private PermissionRequest pendingWebPermission;
    private long lastBackPressMs = 0L;
    private boolean isForeground = true;
    private int notifSeq = 100;

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        applySystemBars(false);
        ensureNotificationChannel();
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, REQ_NOTIF_PERM);
        }

        rootLayout = new FrameLayout(this);
        rootLayout.setBackgroundColor(Color.parseColor("#111214"));
        rootLayout.setFitsSystemWindows(true);

        webView = new WebView(this);
        webView.setBackgroundColor(Color.parseColor("#16171a"));
        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setDatabaseEnabled(true);
        ws.setAllowFileAccess(true);
        ws.setAllowContentAccess(true);
        ws.setMediaPlaybackRequiresUserGesture(false);
        ws.setUseWideViewPort(true);
        ws.setLoadWithOverviewMode(true);
        ws.setSupportZoom(false);
        ws.setBuiltInZoomControls(false);
        ws.setCacheMode(WebSettings.LOAD_DEFAULT);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            ws.setMixedContentMode(WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE);
        }
        String defaultUa = ws.getUserAgentString();
        ws.setUserAgentString(defaultUa + " AetherMobileApp/2.0");

        CookieManager cm = CookieManager.getInstance();
        cm.setAcceptCookie(true);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            cm.setAcceptThirdPartyCookies(webView, true);
        }

        webView.addJavascriptInterface(new NativeBridge(), "AetherNative");

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                if (u == null) return false;
                String scheme = u.getScheme() == null ? "" : u.getScheme().toLowerCase();
                if ("aether".equals(scheme)) {
                    handleDeepLinkUri(u);
                    return true;
                }
                if ("http".equals(scheme) || "https".equals(scheme)) {
                    String savedBase = getPrefs().getString(KEY_BASE_URL, "");
                    String host = u.getHost() == null ? "" : u.getHost();
                    if (!savedBase.isEmpty() && savedBase.contains(host)) {
                        return false;
                    }
                    // Open external links in system browser
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, u));
                        return true;
                    } catch (Exception ignored) {}
                }
                return false;
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                super.onPageFinished(view, url);
                try {
                    CookieManager.getInstance().flush();
                } catch (Exception ignored) {}
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                super.onReceivedError(view, request, error);
                if (request != null && request.isForMainFrame()) {
                    CharSequence desc = (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && error != null)
                            ? error.getDescription() : "网络连接失败";
                    runOnUiThread(() -> showSetupOverlay(
                            "无法连接到电脑主机（" + desc + "）。\n请确认电脑端「星屿」已开启 📱 远程连入，且手机与电脑处于同一 Wi-Fi / 局域网。"
                    ));
                }
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(
                    WebView view,
                    ValueCallback<Uri[]> filePathCallback,
                    FileChooserParams fileChooserParams
            ) {
                if (fileUploadCallback != null) {
                    fileUploadCallback.onReceiveValue(null);
                }
                fileUploadCallback = filePathCallback;
                try {
                    Intent intent = fileChooserParams.createIntent();
                    startActivityForResult(intent, REQ_FILE_CHOOSER);
                    return true;
                } catch (Exception e) {
                    fileUploadCallback = null;
                    Toast.makeText(MainActivity.this, "无法打开系统文件选择器", Toast.LENGTH_SHORT).show();
                    return false;
                }
            }

            @Override
            public void onPermissionRequest(final PermissionRequest request) {
                runOnUiThread(() -> {
                    String[] resources = request.getResources();
                    boolean needsAudio = false;
                    for (String r : resources) {
                        if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(r)) {
                            needsAudio = true;
                            break;
                        }
                    }
                    if (needsAudio && Build.VERSION.SDK_INT >= Build.VERSION_CODES.M
                            && checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
                        pendingWebPermission = request;
                        requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, REQ_AUDIO_PERM);
                    } else {
                        request.grant(resources);
                    }
                });
            }
        });

        rootLayout.addView(webView, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        ));

        setupOverlay = buildSetupOverlay();
        rootLayout.addView(setupOverlay, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        ));

        setContentView(rootLayout);

        // Route initial launch: deep link / notification room -> saved host (reuse cookie!) -> setup screen
        if (!handleIntent(getIntent())) {
            String savedBase = getPrefs().getString(KEY_BASE_URL, "");
            String savedPair = getPrefs().getString(KEY_PAIR_URL, "");
            String cookies = savedBase.isEmpty() ? "" : CookieManager.getInstance().getCookie(savedBase);
            if (!savedBase.isEmpty() && cookies != null && cookies.contains("aether_remote_session=")) {
                hideSetupOverlay();
                webView.loadUrl(savedBase);
            } else if (!savedPair.isEmpty()) {
                hideSetupOverlay();
                webView.loadUrl(savedPair);
            } else if (!savedBase.isEmpty()) {
                hideSetupOverlay();
                webView.loadUrl(savedBase);
            } else {
                showSetupOverlay("首次使用请将电脑端「📱 远程连入」中的配对链接粘贴下方，或在扫码页面点击「一键在星屿 App 中打开」。");
            }
        }
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleIntent(intent);
    }

    @Override
    protected void onPause() {
        super.onPause();
        isForeground = false;
    }

    @Override
    protected void onResume() {
        super.onResume();
        isForeground = true;
        if (setupOverlay != null && setupOverlay.getVisibility() == View.VISIBLE) {
            tryPrefillFromClipboard(false);
        }
    }

    private boolean handleIntent(Intent intent) {
        if (intent == null) return false;
        String jumpRoom = intent.getStringExtra("aether_room_id");
        if (jumpRoom != null && !jumpRoom.isEmpty() && webView != null) {
            final String safeRid = jumpRoom.replace("'", "");
            webView.post(() -> webView.evaluateJavascript(
                    "window.__aetherJumpRoom && window.__aetherJumpRoom('" + safeRid + "');",
                    null
            ));
            return false;
        }
        Uri data = intent.getData();
        if (data != null && "aether".equalsIgnoreCase(data.getScheme())) {
            return handleDeepLinkUri(data);
        }
        return false;
    }

    private void ensureNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;
            NotificationChannel ch = new NotificationChannel(
                    NOTIF_CHANNEL_ID,
                    "星屿任务与审批提醒",
                    NotificationManager.IMPORTANCE_HIGH
            );
            ch.setDescription("智能体完成长任务、请求权限审批或自动切号时即时通知");
            ch.enableVibration(true);
            nm.createNotificationChannel(ch);
        }
    }

    @SuppressWarnings("deprecation")
    private void postAndroidNotification(String title, String body, String roomId, boolean urgent) {
        try {
            if (Build.VERSION.SDK_INT >= 33
                    && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != PackageManager.PERMISSION_GRANTED) {
                return;
            }
            NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;
            Intent tap = new Intent(this, MainActivity.class);
            tap.setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            if (roomId != null && !roomId.isEmpty()) {
                tap.putExtra("aether_room_id", roomId);
            }
            int pFlags = PendingIntent.FLAG_UPDATE_CURRENT
                    | (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M ? PendingIntent.FLAG_IMMUTABLE : 0);
            PendingIntent pi = PendingIntent.getActivity(this, ++notifSeq, tap, pFlags);

            Notification.Builder b = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                    ? new Notification.Builder(this, NOTIF_CHANNEL_ID)
                    : new Notification.Builder(this);
            b.setSmallIcon(R.mipmap.ic_launcher)
                    .setContentTitle(title != null && !title.isEmpty() ? title : "星屿 · Aether")
                    .setContentText(body != null ? body : "")
                    .setStyle(new Notification.BigTextStyle().bigText(body != null ? body : ""))
                    .setAutoCancel(true)
                    .setContentIntent(pi);
            if (urgent) {
                b.setPriority(Notification.PRIORITY_HIGH);
            }
            nm.notify(notifSeq, b.build());
        } catch (Exception ignored) {}
    }

    private boolean handleDeepLinkUri(Uri uri) {
        String target = uri.getQueryParameter("url");
        if (target == null || target.trim().isEmpty()) return false;
        connectToPairUrl(target.trim());
        return true;
    }

    private void connectToPairUrl(String raw) {
        String cleaned = raw == null ? "" : raw.trim();
        if (cleaned.isEmpty()) {
            Toast.makeText(this, "请先输入或粘贴电脑端配对链接", Toast.LENGTH_SHORT).show();
            return;
        }
        if (!cleaned.startsWith("http://") && !cleaned.startsWith("https://")) {
            cleaned = "http://" + cleaned;
        }
        Uri parsed = Uri.parse(cleaned);
        if (parsed.getHost() == null || parsed.getHost().isEmpty()) {
            Toast.makeText(this, "链接格式无效，请粘贴完整 http://... 配对链接", Toast.LENGTH_SHORT).show();
            return;
        }
        String base = parsed.getScheme() + "://" + parsed.getAuthority();
        getPrefs().edit()
                .putString(KEY_PAIR_URL, cleaned)
                .putString(KEY_BASE_URL, base)
                .apply();
        if (urlInput != null) {
            urlInput.setText(cleaned);
        }
        hideSetupOverlay();
        webView.loadUrl(cleaned);
    }

    private SharedPreferences getPrefs() {
        return getSharedPreferences(PREFS, MODE_PRIVATE);
    }

    private int dp(int v) {
        return Math.round(TypedValue.applyDimension(
                TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()));
    }

    private GradientDrawable roundRect(int fillColor, int strokeColor, int radiusDp) {
        GradientDrawable gd = new GradientDrawable();
        gd.setColor(fillColor);
        gd.setCornerRadius(dp(radiusDp));
        if (strokeColor != 0) {
            gd.setStroke(dp(1), strokeColor);
        }
        return gd;
    }

    private ScrollView buildSetupOverlay() {
        ScrollView sv = new ScrollView(this);
        sv.setBackgroundColor(Color.parseColor("#111214"));
        sv.setFillViewport(true);

        LinearLayout outer = new LinearLayout(this);
        outer.setOrientation(LinearLayout.VERTICAL);
        outer.setGravity(Gravity.CENTER);
        outer.setPadding(dp(22), dp(36), dp(22), dp(36));

        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(20), dp(24), dp(20), dp(22));
        card.setBackground(roundRect(Color.parseColor("#1c1e22"), Color.parseColor("#2d313a"), 16));

        TextView title = new TextView(this);
        title.setText("星屿 · Aether 手机端");
        title.setTextColor(Color.parseColor("#eceef2"));
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 20);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        card.addView(title);

        setupStatusText = new TextView(this);
        setupStatusText.setTextColor(Color.parseColor("#a1a7b3"));
        setupStatusText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        setupStatusText.setLineSpacing(dp(3), 1f);
        LinearLayout.LayoutParams stLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        stLp.topMargin = dp(8);
        stLp.bottomMargin = dp(16);
        card.addView(setupStatusText, stLp);

        urlInput = new EditText(this);
        urlInput.setHint("粘贴配对链接，如 http://192.168.x.x:18766/?pair=...");
        urlInput.setHintTextColor(Color.parseColor("#6c727f"));
        urlInput.setTextColor(Color.parseColor("#eceef2"));
        urlInput.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        urlInput.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        urlInput.setSingleLine(false);
        urlInput.setMaxLines(3);
        urlInput.setPadding(dp(12), dp(12), dp(12), dp(12));
        urlInput.setBackground(roundRect(Color.parseColor("#14161a"), Color.parseColor("#343946"), 10));
        String existing = getPrefs().getString(KEY_PAIR_URL, "");
        if (!existing.isEmpty()) urlInput.setText(existing);
        card.addView(urlInput, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        Button btnConnect = new Button(this);
        btnConnect.setText("🚀 立即连接电脑工作台");
        btnConnect.setAllCaps(false);
        btnConnect.setTextColor(Color.parseColor("#121316"));
        btnConnect.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14.5f);
        btnConnect.setTypeface(Typeface.DEFAULT_BOLD);
        btnConnect.setBackground(roundRect(Color.parseColor("#eceef2"), 0, 10));
        LinearLayout.LayoutParams b1Lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(44));
        b1Lp.topMargin = dp(14);
        btnConnect.setOnClickListener(v -> connectToPairUrl(urlInput.getText().toString()));
        card.addView(btnConnect, b1Lp);

        Button btnPaste = new Button(this);
        btnPaste.setText("📋 从剪贴板粘贴配对链接");
        btnPaste.setAllCaps(false);
        btnPaste.setTextColor(Color.parseColor("#8ea8ff"));
        btnPaste.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        btnPaste.setBackground(roundRect(Color.parseColor("#222634"), Color.parseColor("#3a4668"), 10));
        LinearLayout.LayoutParams b2Lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(42));
        b2Lp.topMargin = dp(10);
        btnPaste.setOnClickListener(v -> {
            if (!tryPrefillFromClipboard(true)) {
                Toast.makeText(this, "剪贴板里未检测到星屿配对链接", Toast.LENGTH_SHORT).show();
            }
        });
        card.addView(btnPaste, b2Lp);

        resumeBtn = new Button(this);
        resumeBtn.setText("返回当前已连接会话");
        resumeBtn.setAllCaps(false);
        resumeBtn.setTextColor(Color.parseColor("#a1a7b3"));
        resumeBtn.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        resumeBtn.setBackground(roundRect(Color.TRANSPARENT, Color.parseColor("#2d313a"), 10));
        LinearLayout.LayoutParams b3Lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(40));
        b3Lp.topMargin = dp(10);
        resumeBtn.setOnClickListener(v -> {
            hideSetupOverlay();
            String saved = getPrefs().getString(KEY_PAIR_URL, "");
            if (!saved.isEmpty()) webView.loadUrl(saved);
        });
        card.addView(resumeBtn, b3Lp);

        outer.addView(card, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        sv.addView(outer, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        return sv;
    }

    private boolean tryPrefillFromClipboard(boolean autoConnect) {
        try {
            ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            if (cm == null || !cm.hasPrimaryClip()) return false;
            ClipData clip = cm.getPrimaryClip();
            if (clip == null || clip.getItemCount() == 0) return false;
            CharSequence cs = clip.getItemAt(0).coerceToText(this);
            if (cs == null) return false;
            String txt = cs.toString().trim();
            if ((txt.startsWith("http://") || txt.startsWith("https://")) && txt.contains("pair=")) {
                urlInput.setText(txt);
                if (autoConnect) {
                    connectToPairUrl(txt);
                }
                return true;
            }
        } catch (Exception ignored) {}
        return false;
    }

    private void showSetupOverlay(String msg) {
        if (setupStatusText != null && msg != null) {
            setupStatusText.setText(msg);
        }
        String saved = getPrefs().getString(KEY_PAIR_URL, "");
        if (resumeBtn != null) {
            resumeBtn.setVisibility(saved.isEmpty() ? View.GONE : View.VISIBLE);
        }
        if (setupOverlay != null) {
            setupOverlay.setVisibility(View.VISIBLE);
        }
        tryPrefillFromClipboard(false);
    }

    private void hideSetupOverlay() {
        if (setupOverlay != null) {
            setupOverlay.setVisibility(View.GONE);
        }
    }

    @SuppressWarnings("deprecation")
    private void applySystemBars(boolean isLight) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            Window w = getWindow();
            int bg = Color.parseColor(isLight ? "#f6f6f4" : "#111214");
            w.setStatusBarColor(bg);
            w.setNavigationBarColor(bg);
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                View decor = w.getDecorView();
                int flags = decor.getSystemUiVisibility();
                if (isLight) {
                    flags |= View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                        flags |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
                    }
                } else {
                    flags &= ~View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                        flags &= ~View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
                    }
                }
                decor.setSystemUiVisibility(flags);
            }
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQ_FILE_CHOOSER && fileUploadCallback != null) {
            Uri[] results = null;
            if (resultCode == RESULT_OK && data != null) {
                if (data.getClipData() != null) {
                    int n = data.getClipData().getItemCount();
                    results = new Uri[n];
                    for (int i = 0; i < n; i++) {
                        results[i] = data.getClipData().getItemAt(i).getUri();
                    }
                } else if (data.getData() != null) {
                    results = new Uri[]{data.getData()};
                }
            }
            fileUploadCallback.onReceiveValue(results);
            fileUploadCallback = null;
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQ_AUDIO_PERM && pendingWebPermission != null) {
            if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                pendingWebPermission.grant(pendingWebPermission.getResources());
            } else {
                pendingWebPermission.deny();
            }
            pendingWebPermission = null;
        }
    }

    @Override
    public void onBackPressed() {
        if (setupOverlay != null && setupOverlay.getVisibility() == View.VISIBLE) {
            String saved = getPrefs().getString(KEY_PAIR_URL, "");
            if (!saved.isEmpty()) {
                hideSetupOverlay();
                return;
            }
            super.onBackPressed();
            return;
        }
        webView.evaluateJavascript(
                "(function(){ return window.__aetherHandleBack ? String(Boolean(window.__aetherHandleBack())) : 'false'; })()",
                val -> {
                    if ("\"true\"".equals(val) || "true".equals(val)) {
                        return;
                    }
                    long now = System.currentTimeMillis();
                    if (now - lastBackPressMs < 1800) {
                        finish();
                    } else {
                        lastBackPressMs = now;
                        Toast.makeText(MainActivity.this, "再按一次返回退出星屿", Toast.LENGTH_SHORT).show();
                    }
                }
        );
    }

    private class NativeBridge {
        @JavascriptInterface
        public boolean isNativeApp() {
            return true;
        }

        @JavascriptInterface
        public String getHostUrl() {
            return getPrefs().getString(KEY_BASE_URL, "");
        }

        @JavascriptInterface
        public void openHostSetup() {
            runOnUiThread(() -> showSetupOverlay("更换电脑主机或重新配对：请粘贴新主机的配对链接。"));
        }

        @JavascriptInterface
        public void setTheme(final boolean isLight) {
            runOnUiThread(() -> applySystemBars(isLight));
        }

        @JavascriptInterface
        public void notifyTask(final String title, final String body, final String roomId, final boolean urgent) {
            runOnUiThread(() -> {
                if (!isForeground || urgent) {
                    postAndroidNotification(title, body, roomId, urgent);
                }
            });
        }

        @JavascriptInterface
        public void connectUrl(final String pairUrl) {
            runOnUiThread(() -> connectToPairUrl(pairUrl));
        }
    }
}
