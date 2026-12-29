package io.aetherdesk.mobile;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.AlertDialog;
import android.app.DownloadManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.content.res.Configuration;
import android.database.Cursor;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.text.InputType;
import android.text.TextUtils;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.animation.DecelerateInterpolator;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.URLUtil;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.io.BufferedReader;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.zip.GZIPInputStream;

import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Native Android Companion App for 星屿 · Aether.
 * Zero browser chrome, full-screen WebView shell with persistent pairing cookies,
 * fast pre-connect liveness probe (zero black-screen hang when host remote access is OFF),
 * instant disconnect return-to-login when PC turns off remote access,
 * system-synced Light/Dark dual-tone native UI & bars, deep-link binding, and native notifications.
 */
public class MainActivity extends Activity {
    private static final String PREFS = "aether_mobile_prefs";
    private static final String KEY_PAIR_URL = "pair_url";
    private static final String KEY_BASE_URL = "base_url";
    private static final String KEY_THEME_LIGHT = "theme_light";
    private static final String KEY_HOST_DISCONNECTED = "host_disconnected";
    private static final String KEY_SAVED_HOSTS = "saved_hosts_json";
    private static final String KEY_ACTIVE_HOST_ID = "active_host_id";
    private static final String KEY_CLIENT_ID = "client_uid";
    private static final int REQ_FILE_CHOOSER = 1001;
    private static final int REQ_AUDIO_PERM = 1002;
    private static final int REQ_NOTIF_PERM = 1003;
    private static final int REQ_QR_SCAN = 1004;
    private static final int REQ_CAMERA_PERM = 1005;
    private static final String NOTIF_CHANNEL_ID = "aether_tasks";
    private static final int PROBE_TIMEOUT_LAN_MS = 2500;
    private static final int PROBE_TIMEOUT_PUBLIC_MS = 12000;
    private static final int PAGE_LOAD_WATCHDOG_LAN_MS = 7500;
    private static final int PAGE_LOAD_WATCHDOG_PUBLIC_MS = 35000;

    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final AtomicInteger probeSeq = new AtomicInteger(0);
    private final AtomicInteger hostsProbeSeq = new AtomicInteger(0);

    private FrameLayout rootLayout;
    private WebView webView;

    // Setup (Login & Multi-Host Switcher) overlay widgets
    private ScrollView setupOverlay;
    private LinearLayout setupCard;
    private TextView setupTitleText;
    private TextView setupStatusText;
    private LinearLayout savedHostsHeaderRow;
    private TextView savedHostsHeader;
    private Button btnRefreshHosts;
    private LinearLayout savedHostsContainer;
    private EditText urlInput;
    private Button btnScanQr;
    private Button btnConnect;
    private Button btnPaste;
    private Button btnCheckUpdate;
    private Button resumeBtn;

    // Connecting splash overlay widgets (eliminates black screen while probing/loading)
    private FrameLayout loadingOverlay;
    private LinearLayout loadingCard;
    private ProgressBar loadingSpinner;
    private TextView loadingTitleText;
    private TextView loadingSubText;
    private Button btnCancelLoading;

    private ValueCallback<Uri[]> fileUploadCallback;
    private PermissionRequest pendingWebPermission;
    private long lastBackPressMs = 0L;
    private boolean isForeground = true;
    private boolean isSessionActive = false;
    private boolean lastLoadFailed = false;
    private boolean retriedPairOn401 = false;
    private int notifSeq = 100;
    private Runnable pageLoadWatchdog = null;
    private Runnable pendingResumeProbe = null;
    private long pendingUpdateDownloadId = -1L;
    private Uri pendingInstallApkUri = null;
    private String lastPromptedUpdateVer = "";
    private String defaultWebViewUa = "";
    private BroadcastReceiver updateDownloadReceiver = null;

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        boolean isLight = isPreferredLightTheme();
        applySystemBars(isLight);
        ensureNotificationChannel();
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, REQ_NOTIF_PERM);
        }

        rootLayout = new FrameLayout(this);
        rootLayout.setFitsSystemWindows(true);

        webView = new WebView(this);
        webView.setVisibility(View.INVISIBLE);
        webView.setLayerType(View.LAYER_TYPE_HARDWARE, null);
        webView.setOverScrollMode(View.OVER_SCROLL_NEVER);
        webView.setVerticalScrollBarEnabled(false);
        webView.setHorizontalScrollBarEnabled(false);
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
        defaultWebViewUa = ws.getUserAgentString();
        ws.setUserAgentString(defaultWebViewUa + " AetherMobileApp/2.13");

        CookieManager cm = CookieManager.getInstance();
        cm.setAcceptCookie(true);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            cm.setAcceptThirdPartyCookies(webView, true);
        }

        webView.addJavascriptInterface(new NativeBridge(), "AetherNative");

        webView.setDownloadListener((url, userAgent, contentDisposition, mimetype, contentLength) ->
                startNativeDownload(url, null, contentDisposition, mimetype, null));

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                try {
                    if (request == null || !"GET".equalsIgnoreCase(request.getMethod())) return null;
                    Uri u = request.getUrl();
                    if (u == null) return null;
                    String path = u.getPath();
                    String ver = u.getQueryParameter("v");
                    if (path == null || ver == null || ver.isEmpty()) return null;
                    String safeVer = ver.replaceAll("[^0-9A-Za-z._-]", "");
                    if (safeVer.isEmpty()) return null;
                    String fname = null;
                    String mime = null;
                    String enc = "utf-8";
                    if ("/static/app.js".equals(path)) {
                        fname = "app.js"; mime = "application/javascript";
                    } else if ("/static/styles.css".equals(path)) {
                        fname = "styles.css"; mime = "text/css";
                    } else if ("/static/favicon.svg".equals(path)) {
                        fname = "favicon.svg"; mime = "image/svg+xml";
                    } else if ("/static/icon-192.png".equals(path)) {
                        fname = "icon-192.png"; mime = "image/png"; enc = null;
                    } else if ("/static/manifest.json".equals(path)) {
                        fname = "manifest.json"; mime = "application/manifest+json";
                    }
                    if (fname == null) return null;

                    File dir = new File(getCacheDir(), "aether_static_" + safeVer);
                    File cached = new File(dir, fname);
                    if (cached.isFile() && cached.length() > 64) {
                        return new WebResourceResponse(mime, enc, new FileInputStream(cached));
                    }

                    // Cache miss: fetch once with gzip + skip headers, persist across ALL random public tunnel domains!
                    HttpURLConnection c = null;
                    try {
                        c = (HttpURLConnection) new URL(u.toString()).openConnection();
                        c.setConnectTimeout(10000);
                        c.setReadTimeout(15000);
                        c.setInstanceFollowRedirects(true);
                        c.setRequestProperty("Accept-Encoding", "gzip");
                        c.setRequestProperty("serveo-skip-browser-warning", "true");
                        c.setRequestProperty("tunnl-skip-browser-warning", "true");
                        c.setRequestProperty("ngrok-skip-browser-warning", "true");
                        c.setRequestProperty("Bypass-Tunnel-Reminder", "true");
                        String cookies = CookieManager.getInstance().getCookie(u.toString());
                        if (cookies != null && !cookies.isEmpty()) c.setRequestProperty("Cookie", cookies);
                        if (c.getResponseCode() != 200) return null;
                        InputStream rawIn = c.getInputStream();
                        String ce = c.getContentEncoding();
                        InputStream in = (ce != null && ce.toLowerCase().contains("gzip"))
                                ? new GZIPInputStream(rawIn) : rawIn;
                        ByteArrayOutputStream bos = new ByteArrayOutputStream();
                        byte[] buf = new byte[16384];
                        int n;
                        while ((n = in.read(buf)) > 0) bos.write(buf, 0, n);
                        in.close();
                        byte[] data = bos.toByteArray();
                        if (data.length > 64) {
                            if (!dir.exists()) dir.mkdirs();
                            File tmp = new File(dir, fname + ".tmp");
                            try (FileOutputStream fos = new FileOutputStream(tmp)) {
                                fos.write(data);
                            }
                            tmp.renameTo(cached);
                            // Prune older cached version dirs cleanly
                            File[] siblings = getCacheDir().listFiles();
                            if (siblings != null) {
                                String keep = dir.getName();
                                for (File f : siblings) {
                                    if (f.isDirectory() && f.getName().startsWith("aether_static_") && !f.getName().equals(keep)) {
                                        File[] sub = f.listFiles();
                                        if (sub != null) for (File sf : sub) sf.delete();
                                        f.delete();
                                    }
                                }
                            }
                            return new WebResourceResponse(mime, enc, new ByteArrayInputStream(data));
                        }
                    } catch (Exception ignored) {
                    } finally {
                        if (c != null) try { c.disconnect(); } catch (Exception ignored) {}
                    }
                } catch (Exception ignored) {}
                return null;
            }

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
                if (url == null || "about:blank".equals(url)) {
                    return;
                }
                try {
                    CookieManager.getInstance().flush();
                } catch (Exception ignored) {}
                if (lastLoadFailed || isSessionActive) {
                    return;
                }
                // Verify DOM rendered: reveal Aether workspace as active session, OR reveal legitimate
                // interstitial pages (e.g. Serveo warning / manual pairing screen) cleanly without hanging at 20%!
                view.evaluateJavascript(
                        "(function(){if(document.getElementById('app'))return 'app';if(document.getElementById('tok'))return 'pair';var t=(document.body&&document.body.innerText||'').trim();return t.length>20?'page':'empty';})()",
                        val -> {
                            if ("\"app\"".equals(val)) {
                                revealWebViewIfReady();
                            } else if ("\"pair\"".equals(val) || "\"page\"".equals(val)) {
                                revealInterstitialPage();
                            }
                        }
                );
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                super.onReceivedError(view, request, error);
                if (request != null && request.isForMainFrame()) {
                    lastLoadFailed = true;
                    cancelPageLoadWatchdog();
                    CharSequence desc = (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && error != null)
                            ? error.getDescription() : "网络连接失败";
                    runOnUiThread(() -> handleDisconnectedOnUi(
                            "无法连接到电脑主机（" + desc + "）。\n请确认电脑端「星屿」已开启 📱 远程连入，且手机与电脑处于同一 Wi-Fi / 局域网。"
                    ));
                }
            }

            @Override
            public void onReceivedHttpError(
                    WebView view,
                    WebResourceRequest request,
                    WebResourceResponse errorResponse
            ) {
                super.onReceivedHttpError(view, request, errorResponse);
                if (request == null || !request.isForMainFrame() || errorResponse == null) {
                    return;
                }
                int code = errorResponse.getStatusCode();
                if (code == 403) {
                    lastLoadFailed = true;
                    cancelPageLoadWatchdog();
                    runOnUiThread(() -> handleDisconnectedOnUi("电脑端已关闭远程连接，已自动断开。"));
                } else if (code == 401) {
                    String savedPair = getPrefs().getString(KEY_PAIR_URL, "");
                    String reqUrl = request.getUrl() != null ? request.getUrl().toString() : "";
                    if (!retriedPairOn401 && !savedPair.isEmpty() && !isPairUrl(reqUrl)) {
                        retriedPairOn401 = true;
                        runOnUiThread(() -> loadUrlWithWatchdog(savedPair));
                    } else {
                        lastLoadFailed = true;
                        cancelPageLoadWatchdog();
                        runOnUiThread(() -> handleDisconnectedOnUi(
                                "远程配对已失效或电脑端已重置令牌。\n请重新扫码或粘贴电脑端「📱 远程连入」的最新配对链接。"
                        ));
                    }
                } else if (code >= 400) {
                    // Catch Serveo/tunnel closed 502/503/504/404 cleanly instead of showing net::ERR_HTTP_RESPONSE_CODE_FAILURE!
                    lastLoadFailed = true;
                    cancelPageLoadWatchdog();
                    final int errCode = code;
                    final boolean isDeadTun = (code == 404 || code == 502 || code == 503 || code == 504);
                    runOnUiThread(() -> handleDisconnectedOnUi(
                            "电脑端公网穿透已关闭或主机不可达（HTTP " + errCode + "），已自动断开。\n请在电脑端重新开启「📱 远程连入 / 公网穿透」后再扫码连接。",
                            isDeadTun
                    ));
                }
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onProgressChanged(WebView view, int newProgress) {
                super.onProgressChanged(view, newProgress);
                if (!isSessionActive && loadingOverlay != null && loadingOverlay.getVisibility() == View.VISIBLE && newProgress > 0) {
                    if (loadingSubText != null) {
                        loadingSubText.setText(newProgress >= 100
                                ? "正在渲染工作台界面…"
                                : ("正在加载工作台界面 " + newProgress + "%…"));
                        loadingSubText.setVisibility(View.VISIBLE);
                    }
                }
            }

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

        loadingOverlay = buildLoadingOverlay();
        loadingOverlay.setVisibility(View.GONE);
        rootLayout.addView(loadingOverlay, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        ));

        setupOverlay = buildSetupOverlay();
        setupOverlay.setVisibility(View.GONE);
        rootLayout.addView(setupOverlay, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        ));

        applyNativeTheme(isLight);
        setContentView(rootLayout);
        registerAppUpdateReceiver();

        // Route initial launch: deep link -> respect host-disconnected stationary login -> seamless persistent session
        if (!handleIntent(getIntent())) {
            String savedBase = getPrefs().getString(KEY_BASE_URL, "");
            String savedPair = getPrefs().getString(KEY_PAIR_URL, "");
            boolean wasHostDisconnected = getPrefs().getBoolean(KEY_HOST_DISCONNECTED, false);
            if (wasHostDisconnected) {
                // Stay calmly on the login screen when PC previously closed remote/public access (zero unwanted auto-retry!)
                showSetupOverlay("主电脑此前已关闭远程接入或公网穿透。\n重新开启主电脑「📱 远程连入」后，点下方「🚀 连接上方配对链接」或「📷 扫码直连」即可重新进入。");
            } else if (!savedBase.isEmpty() || !savedPair.isEmpty()) {
                String base = !savedBase.isEmpty() ? savedBase : extractBaseUrl(savedPair);
                String cookies = base.isEmpty() ? "" : CookieManager.getInstance().getCookie(base);
                String target;
                if (!base.isEmpty() && cookies != null && cookies.contains("aether_remote_session=")) {
                    target = base;
                } else if (!savedPair.isEmpty()) {
                    target = savedPair;
                } else {
                    target = base;
                }
                probeAndConnect(target, base, savedPair, false);
            } else {
                showSetupOverlay("首次使用请点击「📷 扫码直连」扫描电脑端「📱 远程连入」二维码，或粘贴配对链接。");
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
        // If user just returned from granting "Install Unknown Apps" permission, resume APK installer automatically!
        if (pendingInstallApkUri != null) {
            Uri u = pendingInstallApkUri;
            if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O || getPackageManager().canRequestPackageInstalls()) {
                pendingInstallApkUri = null;
                launchApkInstallerUri(u);
            }
        }
        if (setupOverlay != null && setupOverlay.getVisibility() == View.VISIBLE) {
            applyNativeTheme(isPreferredLightTheme());
            tryPrefillFromClipboard(false);
        } else if (isSessionActive) {
            // CRITICAL SCREEN-LOCK FIX: Wait 750ms after screen unlock so Wi-Fi/5G radio finishes waking from Doze!
            cancelPendingResumeProbe();
            final String savedBase = getPrefs().getString(KEY_BASE_URL, "");
            final String savedPair = getPrefs().getString(KEY_PAIR_URL, "");
            if (!savedBase.isEmpty()) {
                pendingResumeProbe = () -> {
                    pendingResumeProbe = null;
                    if (isForeground && isSessionActive && !isFinishing()) {
                        probeAndConnect(savedBase, savedBase, savedPair, true);
                    }
                };
                mainHandler.postDelayed(pendingResumeProbe, 750);
            }
        }
    }

    private void cancelPendingResumeProbe() {
        if (pendingResumeProbe != null) {
            mainHandler.removeCallbacks(pendingResumeProbe);
            pendingResumeProbe = null;
        }
    }

    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
        applyNativeTheme(isPreferredLightTheme());
    }

    @Override
    protected void onDestroy() {
        cancelPageLoadWatchdog();
        cancelPendingResumeProbe();
        probeSeq.incrementAndGet();
        if (updateDownloadReceiver != null) {
            try { unregisterReceiver(updateDownloadReceiver); } catch (Exception ignored) {}
            updateDownloadReceiver = null;
        }
        super.onDestroy();
    }

    private boolean isPreferredLightTheme() {
        // Default to crisp Paper Light across all screens; user can toggle Dark anytime in-app
        return getPrefs().getBoolean(KEY_THEME_LIGHT, true);
    }

    private String getOrCreateClientId() {
        String cid = getPrefs().getString(KEY_CLIENT_ID, "");
        if (cid == null || cid.trim().isEmpty()) {
            cid = "and_" + UUID.randomUUID().toString().replace("-", "").substring(0, 12);
            getPrefs().edit().putString(KEY_CLIENT_ID, cid).apply();
        }
        return cid;
    }

    private boolean isEphemeralTunnelUrl(String url) {
        if (url == null || url.isEmpty()) return false;
        try {
            Uri u = Uri.parse(url);
            String h = u.getHost() == null ? "" : u.getHost().toLowerCase();
            // ONLY random ephemeral free domains (NEVER delete fixed *.ngrok-free.app or registered *.serveo.net!)
            return h.endsWith(".serveousercontent.com")
                    || h.endsWith(".tunnl.gg")
                    || h.endsWith(".trycloudflare.com")
                    || h.endsWith(".lhr.life")
                    || h.endsWith(".pinggy.link");
        } catch (Exception ignored) {
            return false;
        }
    }

    private String transportBadgeLabel(String url) {
        if (url != null && !url.isEmpty()) {
            try {
                String h = Uri.parse(url).getHost();
                if (h != null) {
                    String hl = h.toLowerCase();
                    if (hl.endsWith(".serveousercontent.com")) return "🌐 Serveo 临时";
                    if (hl.endsWith(".tunnl.gg")) return "🌐 Tunnl.gg";
                    if (hl.endsWith(".serveo.net")) return "🌐 Serveo 固定";
                    if (hl.endsWith(".ngrok-free.app") || hl.endsWith(".ngrok-free.dev") || hl.endsWith(".ngrok.app") || hl.endsWith(".ngrok.io")) return "🌐 ngrok 固定";
                    if (hl.endsWith(".trycloudflare.com")) return "🌐 CF 临时";
                    if (hl.endsWith(".ts.net") || hl.startsWith("100.")) return "🔗 Tailscale";
                    if (hl.startsWith("10.144.144.") || hl.startsWith("10.126.126.")) return "🔗 EasyTier";
                    if (hl.startsWith("10.147.")) return "🔗 ZeroTier";
                    if (hl.startsWith("192.168.") || hl.startsWith("10.") || hl.startsWith("172.") || hl.equals("localhost")) {
                        return "🏠 局域网";
                    }
                }
            } catch (Exception ignored) {}
        }
        return "🌐 固定公网";
    }

    private String extractPairToken(String rawUrl) {
        if (rawUrl == null || rawUrl.isEmpty()) return "";
        try {
            Uri u = Uri.parse(rawUrl);
            String path = u.getPath();
            if (path != null && path.startsWith("/p/")) {
                String rest = path.substring(3).replaceAll("^/+|/+$", "");
                int slash = rest.indexOf('/');
                return slash >= 0 ? rest.substring(0, slash) : rest;
            }
            String q = u.getQueryParameter("pair");
            if (q != null && !q.isEmpty()) return q;
            String t = u.getQueryParameter("token");
            return t != null ? t : "";
        } catch (Exception ignored) {
            return "";
        }
    }

    private boolean isLocalLanUrl(String url) {
        if (url == null || url.isEmpty()) return true;
        try {
            Uri u = Uri.parse(url);
            String host = u.getHost();
            if (host == null) return true;
            String h = host.toLowerCase();
            return h.equals("localhost")
                    || h.startsWith("127.")
                    || h.startsWith("192.168.")
                    || h.startsWith("10.")
                    || h.startsWith("172.");
        } catch (Exception ignored) {
            return true;
        }
    }

    private boolean isPairUrl(String url) {
        if (url == null || url.isEmpty()) return false;
        return url.contains("/p/") || url.contains("pair=");
    }

    private String extractBaseUrl(String raw) {
        if (raw == null || raw.trim().isEmpty()) return "";
        try {
            Uri u = Uri.parse(raw.trim());
            if (u.getScheme() != null && u.getAuthority() != null) {
                return u.getScheme() + "://" + u.getAuthority();
            }
        } catch (Exception ignored) {}
        return "";
    }

    /**
     * Probe `<baseUrl>/api/remote/ping` with a short 2.5s timeout before committing WebView.
     * Eliminates the 30-60s black screen when the PC has closed remote access or is offline.
     */
    private void probeAndConnect(
            final String targetUrl,
            final String baseUrl,
            final String fallbackPairUrl,
            final boolean isSilentResumeCheck
    ) {
        final int seq = probeSeq.incrementAndGet();
        if (!isSilentResumeCheck) {
            cancelPageLoadWatchdog();
            hideSetupOverlay();
            showLoadingOverlay("正在连接电脑主机…", baseUrl != null ? baseUrl : "");
        }

        final String cookieHeader = (baseUrl != null && !baseUrl.isEmpty())
                ? CookieManager.getInstance().getCookie(baseUrl)
                : null;

        new Thread(() -> {
            int httpCode = -1;
            String body = "";
            String errMsg = null;
            // On silent resume after screen lock, retry up to 3 times with backoff so Doze network wakeup NEVER kicks user to login!
            int maxAttempts = isSilentResumeCheck ? 3 : 1;
            int[] retryDelaysMs = new int[]{0, 1200, 2200};
            for (int attempt = 0; attempt < maxAttempts; attempt++) {
                if (attempt > 0) {
                    try { Thread.sleep(retryDelaysMs[Math.min(attempt, retryDelaysMs.length - 1)]); } catch (InterruptedException ignored) {}
                }
                if (seq != probeSeq.get() || isFinishing()) return;
                httpCode = -1;
                body = "";
                errMsg = null;
                HttpURLConnection conn = null;
                try {
                    String pingUrl = (baseUrl != null && !baseUrl.isEmpty() ? baseUrl : extractBaseUrl(targetUrl))
                            + "/api/remote/ping?t=" + System.currentTimeMillis();
                    int probeTimeout = isLocalLanUrl(pingUrl) ? PROBE_TIMEOUT_LAN_MS : PROBE_TIMEOUT_PUBLIC_MS;
                    conn = (HttpURLConnection) new URL(pingUrl).openConnection();
                    conn.setRequestMethod("GET");
                    conn.setConnectTimeout(probeTimeout);
                    conn.setReadTimeout(probeTimeout);
                    conn.setUseCaches(false);
                    conn.setInstanceFollowRedirects(true);
                    conn.setRequestProperty("Accept", "application/json");
                    conn.setRequestProperty("serveo-skip-browser-warning", "true");
                    conn.setRequestProperty("tunnl-skip-browser-warning", "true");
                    conn.setRequestProperty("ngrok-skip-browser-warning", "true");
                    conn.setRequestProperty("Bypass-Tunnel-Reminder", "true");
                    conn.setRequestProperty("X-Aether-Client-Id", getOrCreateClientId());
                    if (cookieHeader != null && !cookieHeader.isEmpty()) {
                        conn.setRequestProperty("Cookie", cookieHeader);
                    }
                    httpCode = conn.getResponseCode();
                    InputStream is = (httpCode >= 200 && httpCode < 400) ? conn.getInputStream() : conn.getErrorStream();
                    if (is != null) {
                        StringBuilder sb = new StringBuilder();
                        try (BufferedReader br = new BufferedReader(new InputStreamReader(is, StandardCharsets.UTF_8))) {
                            String line;
                            while ((line = br.readLine()) != null && sb.length() < 4096) {
                                sb.append(line);
                            }
                        }
                        body = sb.toString();
                    }
                } catch (Exception e) {
                    errMsg = e.getMessage();
                } finally {
                    if (conn != null) {
                        try { conn.disconnect(); } catch (Exception ignored) {}
                    }
                }
                // Stop retrying immediately on definitive host response (200 or explicit 403/401)
                if (httpCode == 200 || httpCode == 403 || httpCode == 401) {
                    break;
                }
            }

            final int finalCode = httpCode;
            final String finalBody = body;
            final String finalErr = errMsg;

            runOnUiThread(() -> {
                if (seq != probeSeq.get() || isFinishing()) {
                    return;
                }

                // 1. Network unreachable / timeout:
                //    - On silent resume (screen wake / Wi-Fi<->5G switch): NEVER kick user out to login screen!
                //      Keep workspace open & let WebView WebSocket reconnect smoothly!
                if (finalCode < 0) {
                    if (isSilentResumeCheck) {
                        Toast.makeText(MainActivity.this, "📶 网络正在恢复中，将自动重连主电脑…", Toast.LENGTH_SHORT).show();
                        return;
                    }
                    String reason = "电脑主机未开启远程连接或无法访问。\n请先在电脑端打开「📱 远程连入」，确认网络正常后重试。";
                    if (finalErr != null && finalErr.toLowerCase().contains("timed out")) {
                        reason = "连接电脑主机超时（可能网络拥堵或未开启远程连入），请稍后重试。";
                    }
                    handleDisconnectedOnUi(reason, false);
                    return;
                }

                // 2. Host explicitly disabled remote access (403 or {"enabled": false})
                boolean disabledByPayload = finalBody.contains("\"enabled\":false")
                        || finalBody.contains("\"enabled\": false");
                if (finalCode == 403 || disabledByPayload) {
                    handleDisconnectedOnUi("电脑端已关闭远程连接，已自动断开。\n如需继续使用，请在电脑端重新开启「📱 远程连入」。", true);
                    return;
                }

                // 3. Host reachable & enabled (200 JSON from Aether) — check authorization, endpoints & App updates!
                if (finalCode == 200 && finalBody.contains("\"ok\"")) {
                    try {
                        JSONObject j = new JSONObject(finalBody);
                        String rHostId = j.optString("host_id", "");
                        String rHostName = j.optString("host_name", "");
                        String effBase = (baseUrl != null && !baseUrl.isEmpty()) ? baseUrl : extractBaseUrl(targetUrl);
                        String effPair = (fallbackPairUrl != null && !fallbackPairUrl.isEmpty()) ? fallbackPairUrl : targetUrl;
                        if (!effBase.isEmpty()) {
                            upsertSavedHost(rHostId, rHostName, effPair, effBase, true);
                        }
                        // Auto-sync any updated endpoints (e.g. auto-healed public tunnel URL) while authorized!
                        JSONObject eps = j.optJSONObject("endpoints");
                        if (eps != null && !rHostId.isEmpty()) {
                            String pubP = eps.optString("public_pair_url", "");
                            String pubB = eps.optString("public_base_url", "");
                            if (!pubP.isEmpty() && !pubB.isEmpty() && isEphemeralTunnelUrl(effBase)) {
                                applyAutoHealedHostUrl(rHostId, pubP, pubB, eps.optString("lan_pair_url", ""), eps.optString("custom_pair_url", ""));
                            }
                        }
                        // Automatic in-app Android update check against connected Host PC's embedded APK!
                        String hostApkVer = j.optString("android_apk_version", "");
                        if (!hostApkVer.isEmpty() && compareSemver(hostApkVer, getInstalledVersionName()) > 0 && !effBase.isEmpty()) {
                            String dlUrl = effBase + "/api/remote/download/android?v=" + hostApkVer;
                            maybePromptAppUpdate(hostApkVer, dlUrl, false);
                        }
                    } catch (Exception ignored) {}

                    boolean isAuthed = finalBody.contains("\"authorized\":true")
                            || finalBody.contains("\"authorized\": true");
                    if (isSilentResumeCheck) {
                        if (isAuthed) {
                            return;
                        }
                        if (fallbackPairUrl != null && !fallbackPairUrl.isEmpty()) {
                            showLoadingOverlay("正在恢复远程连接…", baseUrl != null ? baseUrl : "");
                            loadUrlWithWatchdog(fallbackPairUrl);
                        } else {
                            handleDisconnectedOnUi("远程连接会话已过期，请重新扫码或粘贴配对链接。", false);
                        }
                        return;
                    }

                    // Initial / explicit connect
                    String urlToLoad = targetUrl;
                    if (!isAuthed && fallbackPairUrl != null && !fallbackPairUrl.isEmpty()
                            && !isPairUrl(targetUrl)) {
                        urlToLoad = fallbackPairUrl;
                    }
                    loadUrlWithWatchdog(urlToLoad);
                    return;
                }

                // 4. Public tunnel closed (Serveo/Cloudflare 502/503/504/404) -> confirmed tunnel dead!
                if (finalCode >= 400 || finalCode == 200) {
                    boolean confirmedDead = (finalCode == 502 || finalCode == 503 || finalCode == 504 || finalCode == 404);
                    String msg = confirmedDead
                            ? "电脑端公网穿透已关闭或通道已失效（HTTP " + finalCode + "），已自动返回登录界面。\n请在电脑端重新开启公网穿透后再扫码连接。"
                            : "无法验证电脑主机状态（HTTP " + finalCode + "），请确认电脑端已开启远程连入后重试。";
                    handleDisconnectedOnUi(msg, confirmedDead);
                    return;
                }

                if (!isSilentResumeCheck) {
                    loadUrlWithWatchdog(targetUrl);
                }
            });
        }, "aether-host-probe").start();
    }

    private void revealWebViewIfReady() {
        if (lastLoadFailed || isFinishing()) return;
        cancelPageLoadWatchdog();
        isSessionActive = true;
        getPrefs().edit().putBoolean(KEY_HOST_DISCONNECTED, false).apply();
        hideLoadingOverlay();
        hideSetupOverlay();
        if (webView != null) {
            if (webView.getVisibility() != View.VISIBLE) {
                webView.setAlpha(0f);
                webView.setVisibility(View.VISIBLE);
                webView.animate().alpha(1f).setDuration(200)
                        .setInterpolator(new DecelerateInterpolator()).start();
            } else {
                webView.setAlpha(1f);
            }
        }
    }

    private void revealInterstitialPage() {
        if (lastLoadFailed || isFinishing() || isSessionActive) return;
        cancelPageLoadWatchdog();
        hideLoadingOverlay();
        hideSetupOverlay();
        if (webView != null) {
            webView.setAlpha(1f);
            webView.setVisibility(View.VISIBLE);
        }
    }

    private boolean isTunnlHostUrl(String url) {
        if (url == null || url.isEmpty()) return false;
        try {
            Uri u = Uri.parse(url);
            String h = u.getHost() == null ? "" : u.getHost().toLowerCase();
            return h.equals("tunnl.gg") || h.endsWith(".tunnl.gg");
        } catch (Exception ignored) {
            return false;
        }
    }

    private void loadUrlWithWatchdog(final String url) {
        cancelPageLoadWatchdog();
        isSessionActive = false;
        lastLoadFailed = false;
        retriedPairOn401 = false;
        if (webView != null) {
            if (isTunnlHostUrl(url)) {
                // Tunnl.gg only returns 307 warning redirect to "Mozilla/..." User-Agents.
                // Using a clean non-Mozilla app UA bypasses 307 natively on BOTH fetch() AND new WebSocket()!
                webView.getSettings().setUserAgentString("AetherMobileApp/2.13 Android");
            } else if (defaultWebViewUa != null && !defaultWebViewUa.isEmpty()) {
                webView.getSettings().setUserAgentString(defaultWebViewUa + " AetherMobileApp/2.13");
            }
        }
        pageLoadWatchdog = () -> {
            if (!isSessionActive && !isFinishing()
                    && (setupOverlay == null || setupOverlay.getVisibility() != View.VISIBLE)) {
                handleDisconnectedOnUi("加载电脑工作台超时（公网节点可能拥堵）。\n请点击下方「连接」重试，或在电脑端切换穿透线路后重新扫码。", false);
            }
        };
        int watchdogMs = isLocalLanUrl(url) ? PAGE_LOAD_WATCHDOG_LAN_MS : PAGE_LOAD_WATCHDOG_PUBLIC_MS;
        mainHandler.postDelayed(pageLoadWatchdog, watchdogMs);
        Map<String, String> extraHeaders = new HashMap<>();
        extraHeaders.put("serveo-skip-browser-warning", "true");
        extraHeaders.put("tunnl-skip-browser-warning", "true");
        extraHeaders.put("ngrok-skip-browser-warning", "true");
        extraHeaders.put("Bypass-Tunnel-Reminder", "true");
        extraHeaders.put("X-Aether-Client-Id", getOrCreateClientId());
        webView.loadUrl(url, extraHeaders);
    }

    private void cancelPageLoadWatchdog() {
        if (pageLoadWatchdog != null) {
            mainHandler.removeCallbacks(pageLoadWatchdog);
            pageLoadWatchdog = null;
        }
    }

    private void handleDisconnectedOnUi(String message) {
        handleDisconnectedOnUi(message, false);
    }

    private void handleDisconnectedOnUi(String message, boolean confirmedTunnelDead) {
        cancelPageLoadWatchdog();
        cancelPendingResumeProbe();
        isSessionActive = false;
        String activeId = getPrefs().getString(KEY_ACTIVE_HOST_ID, "");
        String activeBase = getPrefs().getString(KEY_BASE_URL, "");
        String displayMsg = message != null ? message : "电脑端已关闭远程连接，已自动断开。";
        if (confirmedTunnelDead && !activeId.isEmpty() && isEphemeralTunnelUrl(activeBase)) {
            // ONLY auto-clean ephemeral public tunnel when CONFIRMED dead/closed (never on temporary screen-wake timeout!)
            deleteSavedHostById(activeId, false);
            if (!displayMsg.contains("已自动清理")) {
                displayMsg += "\n（免费公网穿透链接下次开启会变化，已自动清理该失效公网记录；若需固定保留，推荐使用局域网或 Tailscale/ZeroTier 组网地址。）";
            }
        } else {
            // Keep saved host intact (both fixed LAN/Mesh AND transient blips) so user never loses valid URL!
            markActiveHostDisconnected(true);
            if (!displayMsg.contains("已保留") && !activeBase.isEmpty()) {
                displayMsg += "\n（主机地址已保留在下方列表，点击即可重新连入。）";
            }
        }
        hideLoadingOverlay();
        if (webView != null) {
            try {
                webView.stopLoading();
                webView.loadUrl("about:blank");
            } catch (Exception ignored) {}
            webView.setVisibility(View.INVISIBLE);
        }
        applyNativeTheme(isPreferredLightTheme());
        showSetupOverlay(displayMsg);
    }

    private boolean handleIntent(Intent intent) {
        if (intent == null) return false;
        String jumpRoom = intent.getStringExtra("aether_room_id");
        if (jumpRoom != null && !jumpRoom.isEmpty() && webView != null && isSessionActive) {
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

    private String decodeHexUtf8(String hex) {
        if (hex == null) return null;
        String s = hex.trim();
        if (s.isEmpty() || (s.length() % 2) != 0) return null;
        try {
            byte[] out = new byte[s.length() / 2];
            for (int i = 0; i < out.length; i++) {
                int hi = Character.digit(s.charAt(i * 2), 16);
                int lo = Character.digit(s.charAt(i * 2 + 1), 16);
                if (hi < 0 || lo < 0) return null;
                out[i] = (byte) ((hi << 4) | lo);
            }
            return new String(out, StandardCharsets.UTF_8);
        } catch (Exception ignored) {
            return null;
        }
    }

    private boolean handleDeepLinkUri(Uri uri) {
        // 1. Prefer case-invariant lowercase hex payload `h=` (100% immune to browsers lowercasing custom-scheme URIs!)
        String hexParam = uri.getQueryParameter("h");
        String target = decodeHexUtf8(hexParam);
        // 2. Fallback to standard `url=` parameter (handles accidental double-encoding by third-party browsers)
        if (target == null || target.trim().isEmpty()) {
            target = uri.getQueryParameter("url");
        }
        if (target == null || target.trim().isEmpty()) return false;
        String cleaned = target.trim();
        if (cleaned.startsWith("http%3A") || cleaned.startsWith("https%3A")
                || cleaned.startsWith("http%3a") || cleaned.startsWith("https%3a")) {
            cleaned = Uri.decode(cleaned);
        }
        connectToPairUrl(cleaned);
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
        // Reset session active BEFORE probe so onResume() right after QrScannerActivity never cancels this connect!
        isSessionActive = false;
        if (webView != null) {
            webView.setVisibility(View.INVISIBLE);
        }
        upsertSavedHost("", "", cleaned, base, true);
        if (urlInput != null) {
            urlInput.setText(cleaned);
        }
        probeAndConnect(cleaned, base, cleaned, false);
    }

    private JSONArray loadSavedHosts() {
        String raw = getPrefs().getString(KEY_SAVED_HOSTS, "");
        JSONArray arr = null;
        if (raw != null && !raw.trim().isEmpty()) {
            try {
                arr = new JSONArray(raw);
            } catch (Exception ignored) {}
        }
        if (arr == null) arr = new JSONArray();
        // Seamless one-time migration from legacy single-host storage
        if (arr.length() == 0) {
            String oldPair = getPrefs().getString(KEY_PAIR_URL, "");
            String oldBase = getPrefs().getString(KEY_BASE_URL, "");
            if (!oldPair.isEmpty() || !oldBase.isEmpty()) {
                try {
                    String b = !oldBase.isEmpty() ? oldBase : extractBaseUrl(oldPair);
                    String id = UUID.randomUUID().toString().substring(0, 8);
                    JSONObject o = new JSONObject();
                    o.put("id", id);
                    o.put("host_id", "");
                    o.put("name", defaultHostLabel(b));
                    o.put("pair_url", !oldPair.isEmpty() ? oldPair : b);
                    o.put("base_url", b);
                    o.put("last_used_at", System.currentTimeMillis());
                    o.put("disconnected", getPrefs().getBoolean(KEY_HOST_DISCONNECTED, false));
                    arr.put(o);
                    persistSavedHosts(arr);
                    getPrefs().edit().putString(KEY_ACTIVE_HOST_ID, id).apply();
                } catch (Exception ignored) {}
            }
        }
        return arr;
    }

    private void persistSavedHosts(JSONArray arr) {
        getPrefs().edit().putString(KEY_SAVED_HOSTS, arr.toString()).apply();
    }

    private String defaultHostLabel(String baseUrl) {
        try {
            Uri u = Uri.parse(baseUrl);
            String h = u.getHost();
            if (h != null && !h.isEmpty()) {
                if (h.startsWith("192.168.") || h.startsWith("10.") || h.startsWith("172.")) {
                    return "局域网电脑 (" + h + ")";
                }
                if (h.startsWith("100.")) {
                    return "组网电脑 (" + h + ")";
                }
                if (h.contains("serveousercontent") || h.contains("trycloudflare") || h.contains("lhr.life")) {
                    return "公网穿透主机";
                }
                return h;
            }
        } catch (Exception ignored) {}
        return "星屿主电脑";
    }

    private String upsertSavedHost(
            String remoteHostId,
            String friendlyName,
            String pairUrl,
            String baseUrl,
            boolean makeActive
    ) {
        if (baseUrl == null || baseUrl.trim().isEmpty()) return "";
        String cleanBase = baseUrl.trim().replaceAll("/+$", "");
        String cleanPair = (pairUrl != null && !pairUrl.trim().isEmpty()) ? pairUrl.trim() : cleanBase;
        String cleanHid = remoteHostId != null ? remoteHostId.trim() : "";
        String cleanName = friendlyName != null ? friendlyName.trim() : "";

        JSONArray arr = loadSavedHosts();
        int matchIdx = -1;
        for (int i = 0; i < arr.length(); i++) {
            JSONObject o = arr.optJSONObject(i);
            if (o == null) continue;
            String ohid = o.optString("host_id", "");
            String obase = o.optString("base_url", "");
            if (!cleanHid.isEmpty() && cleanHid.equals(ohid)) {
                matchIdx = i;
                break;
            }
            if (cleanBase.equalsIgnoreCase(obase)) {
                matchIdx = i;
                break;
            }
        }
        String id;
        try {
            JSONObject rec;
            if (matchIdx >= 0) {
                rec = arr.getJSONObject(matchIdx);
                id = rec.optString("id", UUID.randomUUID().toString().substring(0, 8));
                rec.put("id", id);
                if (!cleanHid.isEmpty()) rec.put("host_id", cleanHid);
                String oldName = rec.optString("name", "");
                boolean oldWasAuto = oldName.isEmpty() || oldName.startsWith("局域网电脑 (")
                        || oldName.startsWith("组网电脑 (") || oldName.equals("公网穿透主机") || oldName.equals("星屿主电脑");
                if (!cleanName.isEmpty() && oldWasAuto) {
                    rec.put("name", cleanName);
                } else if (oldName.isEmpty()) {
                    rec.put("name", defaultHostLabel(cleanBase));
                }
                rec.put("pair_url", cleanPair);
                rec.put("base_url", cleanBase);
                if (makeActive) {
                    rec.put("last_used_at", System.currentTimeMillis());
                    rec.put("disconnected", false);
                }
            } else {
                id = UUID.randomUUID().toString().substring(0, 8);
                rec = new JSONObject();
                rec.put("id", id);
                rec.put("host_id", cleanHid);
                rec.put("name", !cleanName.isEmpty() ? cleanName : defaultHostLabel(cleanBase));
                rec.put("pair_url", cleanPair);
                rec.put("base_url", cleanBase);
                rec.put("last_used_at", System.currentTimeMillis());
                rec.put("disconnected", false);
                arr.put(rec);
            }
            persistSavedHosts(arr);
            if (makeActive) {
                getPrefs().edit()
                        .putString(KEY_ACTIVE_HOST_ID, id)
                        .putString(KEY_PAIR_URL, cleanPair)
                        .putString(KEY_BASE_URL, cleanBase)
                        .putBoolean(KEY_HOST_DISCONNECTED, false)
                        .apply();
            }
            return id;
        } catch (Exception ignored) {
            return "";
        }
    }

    private void markActiveHostDisconnected(boolean disconnected) {
        String activeId = getPrefs().getString(KEY_ACTIVE_HOST_ID, "");
        JSONArray arr = loadSavedHosts();
        for (int i = 0; i < arr.length(); i++) {
            JSONObject o = arr.optJSONObject(i);
            if (o != null && activeId.equals(o.optString("id", ""))) {
                try { o.put("disconnected", disconnected); } catch (Exception ignored) {}
                break;
            }
        }
        persistSavedHosts(arr);
        getPrefs().edit().putBoolean(KEY_HOST_DISCONNECTED, disconnected).apply();
    }

    private void switchToSavedHostById(String hostEntryId) {
        if (hostEntryId == null || hostEntryId.trim().isEmpty()) return;
        JSONArray arr = loadSavedHosts();
        for (int i = 0; i < arr.length(); i++) {
            JSONObject o = arr.optJSONObject(i);
            if (o == null || !hostEntryId.equals(o.optString("id", ""))) continue;
            String base = o.optString("base_url", "");
            String pair = o.optString("pair_url", base);
            if (base.isEmpty()) base = extractBaseUrl(pair);
            try {
                o.put("last_used_at", System.currentTimeMillis());
                o.put("disconnected", false);
            } catch (Exception ignored) {}
            persistSavedHosts(arr);
            getPrefs().edit()
                    .putString(KEY_ACTIVE_HOST_ID, hostEntryId)
                    .putString(KEY_BASE_URL, base)
                    .putString(KEY_PAIR_URL, pair)
                    .putBoolean(KEY_HOST_DISCONNECTED, false)
                    .apply();
            isSessionActive = false;
            if (webView != null) {
                webView.setVisibility(View.INVISIBLE);
            }
            if (urlInput != null) {
                urlInput.setText(pair);
            }
            String cookies = base.isEmpty() ? "" : CookieManager.getInstance().getCookie(base);
            String target = (!base.isEmpty() && cookies != null && cookies.contains("aether_remote_session="))
                    ? base : pair;
            probeAndConnect(target, base, pair, false);
            return;
        }
    }

    private void renameSavedHostById(String hostEntryId, String newName) {
        String clean = newName != null ? newName.trim() : "";
        if (hostEntryId == null || clean.isEmpty()) return;
        JSONArray arr = loadSavedHosts();
        for (int i = 0; i < arr.length(); i++) {
            JSONObject o = arr.optJSONObject(i);
            if (o != null && hostEntryId.equals(o.optString("id", ""))) {
                try { o.put("name", clean); } catch (Exception ignored) {}
                persistSavedHosts(arr);
                return;
            }
        }
    }

    private void updateSavedHostById(String hostEntryId, String newName, String newPairUrl) {
        if (hostEntryId == null || hostEntryId.isEmpty() || newPairUrl == null || newPairUrl.trim().isEmpty()) return;
        String cleanUrl = newPairUrl.trim();
        if (!cleanUrl.startsWith("http://") && !cleanUrl.startsWith("https://")) {
            cleanUrl = "http://" + cleanUrl;
        }
        String cleanBase = extractBaseUrl(cleanUrl);
        if (cleanBase.isEmpty()) return;
        JSONArray arr = loadSavedHosts();
        for (int i = 0; i < arr.length(); i++) {
            JSONObject o = arr.optJSONObject(i);
            if (o != null && hostEntryId.equals(o.optString("id", ""))) {
                try {
                    if (newName != null && !newName.trim().isEmpty()) o.put("name", newName.trim());
                    o.put("pair_url", cleanUrl);
                    o.put("base_url", cleanBase);
                    o.put("disconnected", false);
                } catch (Exception ignored) {}
                persistSavedHosts(arr);
                if (hostEntryId.equals(getPrefs().getString(KEY_ACTIVE_HOST_ID, ""))) {
                    getPrefs().edit()
                            .putString(KEY_PAIR_URL, cleanUrl)
                            .putString(KEY_BASE_URL, cleanBase)
                            .apply();
                }
                return;
            }
        }
    }

    private void notifyHostUnpairAsync(final String baseUrl, final String pairUrl) {
        if (baseUrl == null || baseUrl.trim().isEmpty()) return;
        final String cleanBase = baseUrl.trim().replaceAll("/+$", "");
        final String tok = extractPairToken(pairUrl);
        final String cid = getOrCreateClientId();
        final String cookies = CookieManager.getInstance().getCookie(cleanBase);
        new Thread(() -> {
            HttpURLConnection c = null;
            try {
                String u = cleanBase + "/api/remote/unpair-self";
                int to = isLocalLanUrl(u) ? 2000 : 4000;
                c = (HttpURLConnection) new URL(u).openConnection();
                c.setRequestMethod("POST");
                c.setDoOutput(true);
                c.setConnectTimeout(to);
                c.setReadTimeout(to);
                c.setRequestProperty("Content-Type", "application/json");
                c.setRequestProperty("serveo-skip-browser-warning", "true");
                c.setRequestProperty("ngrok-skip-browser-warning", "true");
                c.setRequestProperty("Bypass-Tunnel-Reminder", "true");
                c.setRequestProperty("X-Aether-Client-Id", cid);
                if (tok != null && !tok.isEmpty()) {
                    c.setRequestProperty("Authorization", "Bearer " + tok);
                }
                if (cookies != null && !cookies.isEmpty()) {
                    c.setRequestProperty("Cookie", cookies);
                }
                JSONObject body = new JSONObject();
                body.put("token", tok != null ? tok : "");
                body.put("client_id", cid);
                byte[] out = body.toString().getBytes(StandardCharsets.UTF_8);
                c.getOutputStream().write(out);
                c.getResponseCode();
            } catch (Exception ignored) {
            } finally {
                if (c != null) try { c.disconnect(); } catch (Exception ignored) {}
            }
        }, "aether-unpair-sync").start();
    }

    private void applyAutoHealedHostUrl(
            String remoteHostId,
            String newPairUrl,
            String newBaseUrl,
            String lanPairUrl,
            String customPairUrl
    ) {
        if (remoteHostId == null || remoteHostId.trim().isEmpty() || newPairUrl == null || newPairUrl.trim().isEmpty()) return;
        String cleanPair = newPairUrl.trim();
        String cleanBase = (newBaseUrl != null && !newBaseUrl.trim().isEmpty()) ? newBaseUrl.trim().replaceAll("/+$", "") : extractBaseUrl(cleanPair);
        if (cleanBase.isEmpty()) return;
        JSONArray arr = loadSavedHosts();
        String activeId = getPrefs().getString(KEY_ACTIVE_HOST_ID, "");
        boolean changed = false;
        for (int i = 0; i < arr.length(); i++) {
            JSONObject o = arr.optJSONObject(i);
            if (o == null) continue;
            if (remoteHostId.equals(o.optString("host_id", ""))) {
                try {
                    if (lanPairUrl != null && !lanPairUrl.isEmpty()) o.put("lan_url", lanPairUrl);
                    if (customPairUrl != null && !customPairUrl.isEmpty()) o.put("custom_url", customPairUrl);
                    o.put("tunnel_url", cleanPair);
                    // Only overwrite primary pair_url if this host is using public tunnel (don't clobber fixed LAN/Mesh!)
                    if (isEphemeralTunnelUrl(o.optString("base_url", "")) || isEphemeralTunnelUrl(o.optString("pair_url", ""))) {
                        o.put("pair_url", cleanPair);
                        o.put("base_url", cleanBase);
                        changed = true;
                        if (activeId.equals(o.optString("id", ""))) {
                            getPrefs().edit()
                                    .putString(KEY_PAIR_URL, cleanPair)
                                    .putString(KEY_BASE_URL, cleanBase)
                                    .apply();
                        }
                    }
                } catch (Exception ignored) {}
                break;
            }
        }
        if (changed) {
            persistSavedHosts(arr);
        }
    }

    // ---------- In-App Self-Updater (Host PC direct + GitHub Domestic Mirrors + Android Package Installer) ----------

    private String getInstalledVersionName() {
        try {
            PackageInfo pi = getPackageManager().getPackageInfo(getPackageName(), 0);
            if (pi != null && pi.versionName != null && !pi.versionName.trim().isEmpty()) {
                return pi.versionName.trim();
            }
        } catch (Exception ignored) {}
        return "2.10.0";
    }

    private int compareSemver(String remoteVer, String localVer) {
        String[] ra = (remoteVer == null ? "0" : remoteVer.replaceFirst("^[vV]", "")).split("[.-]");
        String[] la = (localVer == null ? "0" : localVer.replaceFirst("^[vV]", "")).split("[.-]");
        int n = Math.max(ra.length, la.length);
        for (int i = 0; i < n; i++) {
            int rv = 0, lv = 0;
            try { if (i < ra.length) rv = Integer.parseInt(ra[i].replaceAll("[^0-9]", "")); } catch (Exception ignored) {}
            try { if (i < la.length) lv = Integer.parseInt(la[i].replaceAll("[^0-9]", "")); } catch (Exception ignored) {}
            if (rv != lv) return rv > lv ? 1 : -1;
        }
        return 0;
    }

    private void registerAppUpdateReceiver() {
        if (updateDownloadReceiver != null) return;
        updateDownloadReceiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                if (!DownloadManager.ACTION_DOWNLOAD_COMPLETE.equals(intent.getAction())) return;
                long doneId = intent.getLongExtra(DownloadManager.EXTRA_DOWNLOAD_ID, -1L);
                if (doneId <= 0 || doneId != pendingUpdateDownloadId) return;
                pendingUpdateDownloadId = -1L;
                DownloadManager dm = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
                if (dm == null) return;
                try {
                    DownloadManager.Query q = new DownloadManager.Query().setFilterById(doneId);
                    try (Cursor cur = dm.query(q)) {
                        if (cur != null && cur.moveToFirst()) {
                            int status = cur.getInt(cur.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS));
                            if (status != DownloadManager.STATUS_SUCCESSFUL) {
                                Toast.makeText(MainActivity.this, "新版本安装包下载失败，请稍后重试", Toast.LENGTH_LONG).show();
                                return;
                            }
                        }
                    }
                    Uri apkUri = dm.getUriForDownloadedFile(doneId);
                    if (apkUri != null) {
                        launchApkInstallerUri(apkUri);
                    }
                } catch (Exception e) {
                    Toast.makeText(MainActivity.this, "唤起安装程序失败：" + e.getMessage(), Toast.LENGTH_LONG).show();
                }
            }
        };
        IntentFilter filter = new IntentFilter(DownloadManager.ACTION_DOWNLOAD_COMPLETE);
        if (Build.VERSION.SDK_INT >= 33) {
            registerReceiver(updateDownloadReceiver, filter, Context.RECEIVER_EXPORTED);
        } else {
            registerReceiver(updateDownloadReceiver, filter);
        }
    }

    private void launchApkInstallerUri(Uri apkContentUri) {
        if (apkContentUri == null) return;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && !getPackageManager().canRequestPackageInstalls()) {
            pendingInstallApkUri = apkContentUri;
            new AlertDialog.Builder(this)
                    .setTitle("需要允许应用内安装")
                    .setMessage("首次在「星屿」App 内自动更新，请在系统设置中开启「允许来自此来源的应用」，返回后将自动继续覆盖安装。")
                    .setPositiveButton("去开启", (d, w) -> {
                        try {
                            Intent perm = new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                                    Uri.parse("package:" + getPackageName()));
                            startActivity(perm);
                        } catch (Exception e) {
                            Toast.makeText(MainActivity.this, "请手动在系统设置中允许星屿安装应用", Toast.LENGTH_LONG).show();
                        }
                    })
                    .setNegativeButton("取消", (d, w) -> pendingInstallApkUri = null)
                    .show();
            return;
        }
        try {
            Intent install = new Intent(Intent.ACTION_VIEW);
            install.setDataAndType(apkContentUri, "application/vnd.android.package-archive");
            install.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(install);
        } catch (Exception e) {
            Toast.makeText(this, "无法直接唤起系统安装器，请到手机「下载」目录点击 APK 安装", Toast.LENGTH_LONG).show();
        }
    }

    private void startAppSelfUpdateDownload(final String apkUrl, final String targetVer) {
        runOnUiThread(() -> {
            try {
                DownloadManager dm = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
                if (dm == null) {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(apkUrl)));
                    return;
                }
                String fileName = "Aether-Android-v" + targetVer + ".apk";
                DownloadManager.Request req = new DownloadManager.Request(Uri.parse(apkUrl));
                req.setMimeType("application/vnd.android.package-archive");
                req.setTitle("星屿手机端 v" + targetVer);
                req.setDescription("正在下载新版安装包，完成后自动覆盖安装…");
                req.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                req.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, fileName);
                req.addRequestHeader("serveo-skip-browser-warning", "true");
                req.addRequestHeader("tunnl-skip-browser-warning", "true");
                req.addRequestHeader("ngrok-skip-browser-warning", "true");
                if (isTunnlHostUrl(apkUrl)) {
                    req.addRequestHeader("User-Agent", "AetherMobileApp/2.13 Android");
                }
                pendingUpdateDownloadId = dm.enqueue(req);
                Toast.makeText(MainActivity.this, "⬇️ 正在下载星屿 v" + targetVer + "（约 390 KB），下载完成后将自动弹出安装…", Toast.LENGTH_LONG).show();
            } catch (Exception e) {
                Toast.makeText(MainActivity.this, "更新下载启动失败：" + e.getMessage(), Toast.LENGTH_LONG).show();
            }
        });
    }

    private void maybePromptAppUpdate(final String remoteVer, final String downloadUrl, final boolean manual) {
        if (remoteVer == null || remoteVer.isEmpty() || downloadUrl == null || downloadUrl.isEmpty()) return;
        final String localVer = getInstalledVersionName();
        if (compareSemver(remoteVer, localVer) <= 0) {
            if (manual) {
                runOnUiThread(() -> Toast.makeText(MainActivity.this, "✅ 当前已是最新版（v" + localVer + "）", Toast.LENGTH_SHORT).show());
            }
            return;
        }
        if (!manual && remoteVer.equals(lastPromptedUpdateVer)) return;
        lastPromptedUpdateVer = remoteVer;
        runOnUiThread(() -> {
            if (isFinishing()) return;
            new AlertDialog.Builder(MainActivity.this)
                    .setTitle("🚀 发现星屿手机端新版本 v" + remoteVer)
                    .setMessage("当前版本：v" + localVer + "\n最新版本：v" + remoteVer + "\n\n约 390 KB，同签名直接覆盖安装，保留你已配对的全部主电脑与免密登录态。")
                    .setPositiveButton("立即下载并安装", (d, w) -> startAppSelfUpdateDownload(downloadUrl, remoteVer))
                    .setNegativeButton("稍后再说", null)
                    .show();
        });
    }

    private void checkAppUpdateInBackground(final boolean manual) {
        if (manual) {
            runOnUiThread(() -> Toast.makeText(MainActivity.this, "正在检查星屿手机端新版本…", Toast.LENGTH_SHORT).show());
        }
        new Thread(() -> {
            String localVer = getInstalledVersionName();
            // 1. Check active connected Host PC first (instant on LAN/5G without requiring GitHub!)
            String savedBase = getPrefs().getString(KEY_BASE_URL, "");
            if (!savedBase.isEmpty()) {
                HttpURLConnection c = null;
                try {
                    String u = savedBase + "/api/remote/ping?t=" + System.currentTimeMillis();
                    c = (HttpURLConnection) new URL(u).openConnection();
                    c.setConnectTimeout(3000);
                    c.setReadTimeout(3000);
                    c.setInstanceFollowRedirects(true);
                    c.setRequestProperty("Accept", "application/json");
                    c.setRequestProperty("serveo-skip-browser-warning", "true");
                    c.setRequestProperty("tunnl-skip-browser-warning", "true");
                    c.setRequestProperty("ngrok-skip-browser-warning", "true");
                    if (c.getResponseCode() == 200) {
                        try (BufferedReader br = new BufferedReader(new InputStreamReader(c.getInputStream(), StandardCharsets.UTF_8))) {
                            StringBuilder sb = new StringBuilder();
                            String ln;
                            while ((ln = br.readLine()) != null && sb.length() < 4096) sb.append(ln);
                            JSONObject j = new JSONObject(sb.toString());
                            String hv = j.optString("android_apk_version", "");
                            if (!hv.isEmpty() && compareSemver(hv, localVer) > 0) {
                                maybePromptAppUpdate(hv, savedBase + "/api/remote/download/android?v=" + hv, manual);
                                return;
                            }
                        }
                    }
                } catch (Exception ignored) {
                } finally {
                    if (c != null) try { c.disconnect(); } catch (Exception ignored) {}
                }
            }

            // 2. Fallback: Check GitHub Releases latest.json via fast domestic mirrors + direct GitHub!
            String rawLatest = "https://github.com/Lyrics-Kirito/aether-desk/releases/latest/download/latest.json";
            String[] prefixes = new String[]{
                    "https://edgeone.gh-proxy.org/",
                    "https://hk.gh-proxy.org/",
                    "https://ghfast.top/",
                    ""
            };
            for (String pfx : prefixes) {
                HttpURLConnection c = null;
                try {
                    c = (HttpURLConnection) new URL(pfx + rawLatest).openConnection();
                    c.setConnectTimeout(4500);
                    c.setReadTimeout(4500);
                    c.setInstanceFollowRedirects(true);
                    c.setRequestProperty("Accept", "application/json");
                    if (c.getResponseCode() == 200) {
                        try (BufferedReader br = new BufferedReader(new InputStreamReader(c.getInputStream(), StandardCharsets.UTF_8))) {
                            StringBuilder sb = new StringBuilder();
                            String ln;
                            while ((ln = br.readLine()) != null && sb.length() < 4096) sb.append(ln);
                            JSONObject j = new JSONObject(sb.toString());
                            String rv = j.optString("version", "");
                            if (!rv.isEmpty()) {
                                String apkDl = pfx + "https://github.com/Lyrics-Kirito/aether-desk/releases/download/v" + rv + "/Aether-Android-v" + rv + ".apk";
                                maybePromptAppUpdate(rv, apkDl, manual);
                                return;
                            }
                        }
                    }
                } catch (Exception ignored) {
                } finally {
                    if (c != null) try { c.disconnect(); } catch (Exception ignored) {}
                }
            }
            if (manual) {
                runOnUiThread(() -> Toast.makeText(MainActivity.this, "检查更新失败，请确认网络畅通后重试", Toast.LENGTH_SHORT).show());
            }
        }, "aether-app-updater").start();
    }

    private void deleteSavedHostById(String hostEntryId) {
        deleteSavedHostById(hostEntryId, true);
    }

    private void deleteSavedHostById(String hostEntryId, boolean notifyRemoteHost) {
        if (hostEntryId == null || hostEntryId.isEmpty()) return;
        JSONArray arr = loadSavedHosts();
        JSONArray next = new JSONArray();
        String removedBase = "";
        String removedPair = "";
        for (int i = 0; i < arr.length(); i++) {
            JSONObject o = arr.optJSONObject(i);
            if (o == null) continue;
            if (hostEntryId.equals(o.optString("id", ""))) {
                removedBase = o.optString("base_url", "");
                removedPair = o.optString("pair_url", "");
            } else {
                next.put(o);
            }
        }
        persistSavedHosts(next);
        if (notifyRemoteHost && !removedBase.isEmpty()) {
            notifyHostUnpairAsync(removedBase, removedPair);
        }
        String activeId = getPrefs().getString(KEY_ACTIVE_HOST_ID, "");
        if (hostEntryId.equals(activeId)) {
            if (next.length() > 0) {
                JSONObject first = next.optJSONObject(0);
                if (first != null) {
                    getPrefs().edit()
                            .putString(KEY_ACTIVE_HOST_ID, first.optString("id", ""))
                            .putString(KEY_BASE_URL, first.optString("base_url", ""))
                            .putString(KEY_PAIR_URL, first.optString("pair_url", ""))
                            .apply();
                }
            } else {
                getPrefs().edit()
                        .remove(KEY_ACTIVE_HOST_ID)
                        .remove(KEY_BASE_URL)
                        .remove(KEY_PAIR_URL)
                        .putBoolean(KEY_HOST_DISCONNECTED, false)
                        .apply();
            }
        }
    }

    private String resolveDownloadFilename(String absUrl, String suggestedName, String contentDisposition, String mimeType) {
        String name = suggestedName != null ? suggestedName.trim() : "";
        if (name.isEmpty() && contentDisposition != null) {
            int idxStar = contentDisposition.toLowerCase().indexOf("filename*=");
            if (idxStar >= 0) {
                String part = contentDisposition.substring(idxStar + 10).trim();
                int semi = part.indexOf(';');
                if (semi >= 0) part = part.substring(0, semi).trim();
                if (part.toLowerCase().startsWith("utf-8''")) {
                    part = part.substring(7);
                }
                try {
                    name = URLDecoder.decode(part.replace("\"", ""), "UTF-8").trim();
                } catch (Exception ignored) {}
            }
        }
        if (name.isEmpty()) {
            try {
                name = URLUtil.guessFileName(absUrl, contentDisposition, mimeType);
            } catch (Exception ignored) {}
        }
        if (name == null || name.trim().isEmpty()) {
            name = "aether_download_" + System.currentTimeMillis();
        }
        return name.replaceAll("[\\\\/:*?\"<>|]", "_");
    }

    private void startNativeDownload(
            final String rawUrl,
            final String suggestedName,
            final String contentDisposition,
            final String mimeType,
            final String sessionSid
    ) {
        if (rawUrl == null || rawUrl.trim().isEmpty()) return;
        String absUrl = rawUrl.trim();
        if (absUrl.startsWith("/")) {
            String base = getPrefs().getString(KEY_BASE_URL, "");
            if (!base.isEmpty()) absUrl = base + absUrl;
        }
        final String finalUrl = absUrl;
        final String finalName = resolveDownloadFilename(finalUrl, suggestedName, contentDisposition, mimeType);
        runOnUiThread(() -> {
            try {
                DownloadManager dm = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
                if (dm == null) {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(finalUrl)));
                    return;
                }
                DownloadManager.Request req = new DownloadManager.Request(Uri.parse(finalUrl));
                String cookies = CookieManager.getInstance().getCookie(finalUrl);
                if (cookies != null && !cookies.isEmpty()) {
                    req.addRequestHeader("Cookie", cookies);
                }
                if (sessionSid != null && !sessionSid.trim().isEmpty()) {
                    req.addRequestHeader("X-Aether-Session", sessionSid.trim());
                }
                req.addRequestHeader("serveo-skip-browser-warning", "true");
                req.addRequestHeader("tunnl-skip-browser-warning", "true");
                req.addRequestHeader("ngrok-skip-browser-warning", "true");
                if (isTunnlHostUrl(finalUrl)) {
                    req.addRequestHeader("User-Agent", "AetherMobileApp/2.13 Android");
                } else if (webView != null) {
                    req.addRequestHeader("User-Agent", webView.getSettings().getUserAgentString());
                }
                if (mimeType != null && !mimeType.isEmpty()) {
                    req.setMimeType(mimeType);
                }
                req.setTitle(finalName);
                req.setDescription("星屿 · 正在从主电脑下载");
                req.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                req.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, finalName);
                dm.enqueue(req);
                Toast.makeText(MainActivity.this, "开始下载：" + finalName + "（保存在手机「下载」目录）", Toast.LENGTH_LONG).show();
            } catch (Exception e) {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(finalUrl)));
                } catch (Exception ignored) {
                    Toast.makeText(MainActivity.this, "下载失败：" + e.getMessage(), Toast.LENGTH_LONG).show();
                }
            }
        });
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

    private android.graphics.drawable.Drawable roundRipple(int fillColor, int strokeColor, int radiusDp, boolean isLight) {
        GradientDrawable content = roundRect(fillColor, strokeColor, radiusDp);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            int rippleClr = isLight ? Color.parseColor("#18000000") : Color.parseColor("#24FFFFFF");
            GradientDrawable mask = roundRect(Color.WHITE, 0, radiusDp);
            return new RippleDrawable(ColorStateList.valueOf(rippleClr), content, mask);
        }
        return content;
    }

    private FrameLayout buildLoadingOverlay() {
        FrameLayout wrap = new FrameLayout(this);
        wrap.setPadding(dp(24), dp(24), dp(24), dp(24));

        loadingCard = new LinearLayout(this);
        loadingCard.setOrientation(LinearLayout.VERTICAL);
        loadingCard.setGravity(Gravity.CENTER_HORIZONTAL);
        loadingCard.setPadding(dp(24), dp(26), dp(24), dp(22));

        loadingSpinner = new ProgressBar(this);
        loadingSpinner.setIndeterminate(true);
        LinearLayout.LayoutParams spLp = new LinearLayout.LayoutParams(dp(36), dp(36));
        loadingCard.addView(loadingSpinner, spLp);

        loadingTitleText = new TextView(this);
        loadingTitleText.setText("正在连接电脑主机…");
        loadingTitleText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        loadingTitleText.setTypeface(Typeface.DEFAULT_BOLD);
        loadingTitleText.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams tLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        tLp.topMargin = dp(14);
        loadingCard.addView(loadingTitleText, tLp);

        loadingSubText = new TextView(this);
        loadingSubText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f);
        loadingSubText.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams sLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        sLp.topMargin = dp(6);
        loadingCard.addView(loadingSubText, sLp);

        btnCancelLoading = new Button(this);
        btnCancelLoading.setText("取消并返回登录界面");
        btnCancelLoading.setAllCaps(false);
        btnCancelLoading.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        LinearLayout.LayoutParams cLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(40));
        cLp.topMargin = dp(18);
        btnCancelLoading.setOnClickListener(v -> {
            probeSeq.incrementAndGet();
            handleDisconnectedOnUi("已取消自动连接。你可以检查电脑端「📱 远程连入」或更换配对链接。");
        });
        loadingCard.addView(btnCancelLoading, cLp);

        FrameLayout.LayoutParams cardLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        cardLp.gravity = Gravity.CENTER;
        wrap.addView(loadingCard, cardLp);
        return wrap;
    }

    private ScrollView buildSetupOverlay() {
        ScrollView sv = new ScrollView(this);
        sv.setFillViewport(true);

        LinearLayout outer = new LinearLayout(this);
        outer.setOrientation(LinearLayout.VERTICAL);
        outer.setGravity(Gravity.CENTER);
        outer.setPadding(dp(22), dp(36), dp(22), dp(36));

        setupCard = new LinearLayout(this);
        setupCard.setOrientation(LinearLayout.VERTICAL);
        setupCard.setPadding(dp(20), dp(24), dp(20), dp(22));

        setupTitleText = new TextView(this);
        setupTitleText.setText("星屿 · Aether 手机端");
        setupTitleText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 20);
        setupTitleText.setTypeface(Typeface.DEFAULT_BOLD);
        setupCard.addView(setupTitleText);

        setupStatusText = new TextView(this);
        setupStatusText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        setupStatusText.setLineSpacing(dp(3), 1f);
        LinearLayout.LayoutParams stLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        stLp.topMargin = dp(8);
        stLp.bottomMargin = dp(16);
        setupCard.addView(setupStatusText, stLp);

        // Prominent 1-tap built-in QR Scanner button right at top of login card!
        btnScanQr = new Button(this);
        btnScanQr.setText("📷 扫码添加 / 直连主电脑");
        btnScanQr.setAllCaps(false);
        btnScanQr.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15f);
        btnScanQr.setTypeface(Typeface.DEFAULT_BOLD);
        LinearLayout.LayoutParams scanLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(46));
        scanLp.bottomMargin = dp(14);
        btnScanQr.setOnClickListener(v -> launchQrScanner());
        setupCard.addView(btnScanQr, scanLp);

        // Multi-Host Directory section header + explicit ↻ Refresh Status button
        savedHostsHeaderRow = new LinearLayout(this);
        savedHostsHeaderRow.setOrientation(LinearLayout.HORIZONTAL);
        savedHostsHeaderRow.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout.LayoutParams hhLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        hhLp.topMargin = dp(2);
        hhLp.bottomMargin = dp(8);

        savedHostsHeader = new TextView(this);
        savedHostsHeader.setText("已配对的主电脑（多台同时登录）");
        savedHostsHeader.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f);
        savedHostsHeader.setTypeface(Typeface.DEFAULT_BOLD);
        savedHostsHeaderRow.addView(savedHostsHeader, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));

        btnRefreshHosts = new Button(this);
        btnRefreshHosts.setText("↻ 刷新状态");
        btnRefreshHosts.setAllCaps(false);
        btnRefreshHosts.setSingleLine(true);
        btnRefreshHosts.setMinWidth(0);
        btnRefreshHosts.setMinimumWidth(0);
        btnRefreshHosts.setMinHeight(0);
        btnRefreshHosts.setMinimumHeight(0);
        btnRefreshHosts.setIncludeFontPadding(false);
        btnRefreshHosts.setGravity(Gravity.CENTER);
        btnRefreshHosts.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f);
        btnRefreshHosts.setPadding(dp(10), 0, dp(10), 0);
        btnRefreshHosts.setOnClickListener(v -> {
            renderSavedHostsListUi();
            Toast.makeText(MainActivity.this, "正在重新检测全部主电脑在线状态…", Toast.LENGTH_SHORT).show();
        });
        savedHostsHeaderRow.addView(btnRefreshHosts, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, dp(32)));
        setupCard.addView(savedHostsHeaderRow, hhLp);

        savedHostsContainer = new LinearLayout(this);
        savedHostsContainer.setOrientation(LinearLayout.VERTICAL);
        LinearLayout.LayoutParams hcLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        hcLp.bottomMargin = dp(14);
        setupCard.addView(savedHostsContainer, hcLp);

        urlInput = new EditText(this);
        urlInput.setHint("或手动粘贴新主电脑的配对链接（http://... 或 https://...）");
        urlInput.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        urlInput.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        urlInput.setSingleLine(false);
        urlInput.setMaxLines(3);
        urlInput.setPadding(dp(12), dp(12), dp(12), dp(12));
        String existing = getPrefs().getString(KEY_PAIR_URL, "");
        if (!existing.isEmpty()) urlInput.setText(existing);
        setupCard.addView(urlInput, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        btnConnect = new Button(this);
        btnConnect.setText("🚀 连接上方配对链接");
        btnConnect.setAllCaps(false);
        btnConnect.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14f);
        btnConnect.setTypeface(Typeface.DEFAULT_BOLD);
        LinearLayout.LayoutParams b1Lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(42));
        b1Lp.topMargin = dp(12);
        btnConnect.setOnClickListener(v -> connectToPairUrl(urlInput.getText().toString()));
        setupCard.addView(btnConnect, b1Lp);

        btnPaste = new Button(this);
        btnPaste.setText("📋 从剪贴板粘贴配对链接");
        btnPaste.setAllCaps(false);
        btnPaste.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        LinearLayout.LayoutParams b2Lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(42));
        b2Lp.topMargin = dp(10);
        btnPaste.setOnClickListener(v -> {
            if (!tryPrefillFromClipboard(true)) {
                Toast.makeText(this, "剪贴板里未检测到星屿配对链接", Toast.LENGTH_SHORT).show();
            }
        });
        setupCard.addView(btnPaste, b2Lp);

        btnCheckUpdate = new Button(this);
        btnCheckUpdate.setText("⬇️ 检查 App 自动更新（当前 v" + getInstalledVersionName() + "）");
        btnCheckUpdate.setAllCaps(false);
        btnCheckUpdate.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.8f);
        LinearLayout.LayoutParams buLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(38));
        buLp.topMargin = dp(10);
        btnCheckUpdate.setOnClickListener(v -> checkAppUpdateInBackground(true));
        setupCard.addView(btnCheckUpdate, buLp);

        resumeBtn = new Button(this);
        resumeBtn.setText("返回当前已连接会话");
        resumeBtn.setAllCaps(false);
        resumeBtn.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        LinearLayout.LayoutParams b3Lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(40));
        b3Lp.topMargin = dp(10);
        resumeBtn.setOnClickListener(v -> {
            if (isSessionActive) {
                hideSetupOverlay();
                webView.setVisibility(View.VISIBLE);
            } else {
                String saved = getPrefs().getString(KEY_PAIR_URL, "");
                if (!saved.isEmpty()) {
                    connectToPairUrl(saved);
                }
            }
        });
        setupCard.addView(resumeBtn, b3Lp);

        outer.addView(setupCard, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        sv.addView(outer, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        return sv;
    }

    /**
     * Synchronizes all native screens (login card, connecting splash, root/WebView backdrop,
     * and Android status/navigation bars) with Aether's exact Light or Dark palette.
     */
    private void applyNativeTheme(boolean isLight) {
        int pageBg = Color.parseColor(isLight ? "#f7f7f5" : "#111214");
        int canvasBg = Color.parseColor(isLight ? "#ffffff" : "#16171a");
        int cardBg = Color.parseColor(isLight ? "#ffffff" : "#1c1e22");
        int cardBorder = Color.parseColor(isLight ? "#e5e6ea" : "#2d313a");
        int textPrimary = Color.parseColor(isLight ? "#14161a" : "#eceef2");
        int textSecondary = Color.parseColor(isLight ? "#5b616e" : "#a1a7b3");
        int textMuted = Color.parseColor(isLight ? "#8c92a0" : "#6c727f");
        int inputBg = Color.parseColor(isLight ? "#f3f4f6" : "#14161a");
        int inputBorder = Color.parseColor(isLight ? "#d8dce3" : "#343946");
        int primaryBtnBg = Color.parseColor(isLight ? "#14161a" : "#f2ede4");
        int primaryBtnFg = Color.parseColor(isLight ? "#ffffff" : "#121316");
        int secondaryBtnBg = Color.parseColor(isLight ? "#eef2ff" : "#222634");
        int secondaryBtnBorder = Color.parseColor(isLight ? "#c7d5ff" : "#3a4668");
        int secondaryBtnFg = Color.parseColor(isLight ? "#3f5bd9" : "#8ea8ff");
        int ghostBorder = Color.parseColor(isLight ? "#d8dce3" : "#2d313a");
        int spinnerTint = Color.parseColor(isLight ? "#4560e4" : "#8ea8ff");

        applySystemBars(isLight);
        if (rootLayout != null) rootLayout.setBackgroundColor(pageBg);
        if (webView != null) webView.setBackgroundColor(canvasBg);

        if (setupOverlay != null) setupOverlay.setBackgroundColor(pageBg);
        if (setupCard != null) setupCard.setBackground(roundRect(cardBg, cardBorder, 20));
        if (setupTitleText != null) setupTitleText.setTextColor(textPrimary);
        if (setupStatusText != null) setupStatusText.setTextColor(textSecondary);
        if (savedHostsHeader != null) savedHostsHeader.setTextColor(textSecondary);
        if (btnRefreshHosts != null) {
            btnRefreshHosts.setTextColor(textSecondary);
            btnRefreshHosts.setBackground(roundRipple(Color.TRANSPARENT, ghostBorder, 8, isLight));
        }
        if (urlInput != null) {
            urlInput.setTextColor(textPrimary);
            urlInput.setHintTextColor(textMuted);
            urlInput.setBackground(roundRect(inputBg, inputBorder, 12));
        }
        if (btnScanQr != null) {
            btnScanQr.setTextColor(primaryBtnFg);
            btnScanQr.setBackground(roundRipple(primaryBtnBg, 0, 12, !isLight));
        }
        if (btnConnect != null) {
            btnConnect.setTextColor(secondaryBtnFg);
            btnConnect.setBackground(roundRipple(secondaryBtnBg, secondaryBtnBorder, 12, isLight));
        }
        if (btnPaste != null) {
            btnPaste.setTextColor(textSecondary);
            btnPaste.setBackground(roundRipple(Color.TRANSPARENT, ghostBorder, 12, isLight));
        }
        if (btnCheckUpdate != null) {
            btnCheckUpdate.setTextColor(textSecondary);
            btnCheckUpdate.setBackground(roundRipple(Color.TRANSPARENT, ghostBorder, 12, isLight));
        }
        if (resumeBtn != null) {
            resumeBtn.setTextColor(textSecondary);
            resumeBtn.setBackground(roundRipple(Color.TRANSPARENT, ghostBorder, 12, isLight));
        }

        if (loadingOverlay != null) loadingOverlay.setBackgroundColor(pageBg);
        if (loadingCard != null) loadingCard.setBackground(roundRect(cardBg, cardBorder, 20));
        if (loadingTitleText != null) loadingTitleText.setTextColor(textPrimary);
        if (loadingSubText != null) loadingSubText.setTextColor(textSecondary);
        if (btnCancelLoading != null) {
            btnCancelLoading.setTextColor(textSecondary);
            btnCancelLoading.setBackground(roundRipple(Color.TRANSPARENT, ghostBorder, 12, isLight));
        }
        if (loadingSpinner != null && Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            loadingSpinner.setIndeterminateTintList(ColorStateList.valueOf(spinnerTint));
        }
    }

    private boolean tryPrefillFromClipboard(boolean autoConnect) {
        try {
            // CRITICAL URL-MUTATION FIX: When NOT explicitly clicked by user (autoConnect==false),
            // NEVER overwrite an existing pairing link in urlInput with an older stale link from clipboard!
            if (!autoConnect && urlInput != null && !urlInput.getText().toString().trim().isEmpty()) {
                return false;
            }
            ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            if (cm == null || !cm.hasPrimaryClip()) return false;
            ClipData clip = cm.getPrimaryClip();
            if (clip == null || clip.getItemCount() == 0) return false;
            CharSequence cs = clip.getItemAt(0).coerceToText(this);
            if (cs == null) return false;
            String txt = cs.toString().trim();
            if ((txt.startsWith("http://") || txt.startsWith("https://")) && isPairUrl(txt)) {
                urlInput.setText(txt);
                if (autoConnect) {
                    connectToPairUrl(txt);
                }
                return true;
            }
        } catch (Exception ignored) {}
        return false;
    }

    private void showLoadingOverlay(String title, String subtitle) {
        applyNativeTheme(isPreferredLightTheme());
        if (loadingTitleText != null && title != null) loadingTitleText.setText(title);
        if (loadingSubText != null) {
            loadingSubText.setText(subtitle != null ? subtitle : "");
            loadingSubText.setVisibility(subtitle != null && !subtitle.isEmpty() ? View.VISIBLE : View.GONE);
        }
        if (loadingOverlay != null && loadingOverlay.getVisibility() != View.VISIBLE) {
            loadingOverlay.setAlpha(0f);
            loadingOverlay.setVisibility(View.VISIBLE);
            loadingOverlay.animate().alpha(1f).setDuration(180)
                    .setInterpolator(new DecelerateInterpolator()).start();
        }
    }

    private void hideLoadingOverlay() {
        if (loadingOverlay != null && loadingOverlay.getVisibility() == View.VISIBLE) {
            loadingOverlay.animate().cancel();
            loadingOverlay.setVisibility(View.GONE);
            loadingOverlay.setAlpha(1f);
        }
    }

    private void renderSavedHostsListUi() {
        if (savedHostsContainer == null || savedHostsHeader == null) return;
        savedHostsContainer.removeAllViews();
        JSONArray arr = loadSavedHosts();
        if (arr.length() == 0) {
            if (savedHostsHeaderRow != null) savedHostsHeaderRow.setVisibility(View.GONE);
            savedHostsContainer.setVisibility(View.GONE);
            return;
        }
        if (savedHostsHeaderRow != null) savedHostsHeaderRow.setVisibility(View.VISIBLE);
        savedHostsContainer.setVisibility(View.VISIBLE);

        boolean isLight = isPreferredLightTheme();
        int rowBg = Color.parseColor(isLight ? "#f7f8fa" : "#16181d");
        int rowActiveBg = Color.parseColor(isLight ? "#eef2ff" : "#1f2538");
        int rowBorder = Color.parseColor(isLight ? "#e4e6ec" : "#2d3240");
        int rowActiveBorder = Color.parseColor(isLight ? "#b7c8ff" : "#3d528c");
        int titleClr = Color.parseColor(isLight ? "#14161a" : "#eceef2");
        int subClr = Color.parseColor(isLight ? "#646b78" : "#9aa1af");
        int accentBg = Color.parseColor(isLight ? "#4560e4" : "#6c86ff");
        int ghostBorder = Color.parseColor(isLight ? "#d4d8e1" : "#343946");

        String activeId = getPrefs().getString(KEY_ACTIVE_HOST_ID, "");
        final int pSeq = hostsProbeSeq.incrementAndGet();

        for (int i = 0; i < arr.length(); i++) {
            JSONObject o = arr.optJSONObject(i);
            if (o == null) continue;
            final String hid = o.optString("id", "");
            final String hName = o.optString("name", "星屿主电脑");
            final String hBase = o.optString("base_url", "");
            final boolean isCurrentLive = isSessionActive && hid.equals(activeId);

            LinearLayout card = new LinearLayout(this);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setPadding(dp(12), dp(10), dp(12), dp(10));
            card.setBackground(roundRect(isCurrentLive ? rowActiveBg : rowBg,
                    isCurrentLive ? rowActiveBorder : rowBorder, 12));
            LinearLayout.LayoutParams cLp = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            cLp.bottomMargin = dp(8);

            LinearLayout topRow = new LinearLayout(this);
            topRow.setOrientation(LinearLayout.HORIZONTAL);
            topRow.setGravity(Gravity.CENTER_VERTICAL);

            TextView tvName = new TextView(this);
            tvName.setText("💻 " + hName + (isCurrentLive ? "（当前）" : ""));
            tvName.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14f);
            tvName.setTypeface(Typeface.DEFAULT_BOLD);
            tvName.setTextColor(titleClr);
            topRow.addView(tvName, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));

            final TextView tvStatus = new TextView(this);
            tvStatus.setText("检测中…");
            tvStatus.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f);
            tvStatus.setTextColor(subClr);
            topRow.addView(tvStatus);
            card.addView(topRow);

            TextView tvAddr = new TextView(this);
            tvAddr.setText(transportBadgeLabel(hBase) + " · " + hBase);
            tvAddr.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f);
            tvAddr.setTextColor(subClr);
            LinearLayout.LayoutParams aLp = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            aLp.topMargin = dp(3);
            aLp.bottomMargin = dp(8);
            card.addView(tvAddr, aLp);

            LinearLayout btnRow = new LinearLayout(this);
            btnRow.setOrientation(LinearLayout.HORIZONTAL);
            btnRow.setGravity(Gravity.CENTER_VERTICAL);

            Button bOpen = new Button(this);
            bOpen.setText(isCurrentLive ? "返回工作台" : "🚀 切换进入");
            bOpen.setAllCaps(false);
            bOpen.setSingleLine(true);
            bOpen.setEllipsize(TextUtils.TruncateAt.END);
            bOpen.setMinWidth(0);
            bOpen.setMinimumWidth(0);
            bOpen.setMinHeight(0);
            bOpen.setMinimumHeight(0);
            bOpen.setIncludeFontPadding(false);
            bOpen.setGravity(Gravity.CENTER);
            bOpen.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f);
            bOpen.setTypeface(Typeface.DEFAULT_BOLD);
            bOpen.setTextColor(Color.WHITE);
            bOpen.setBackground(roundRipple(accentBg, 0, 10, false));
            bOpen.setPadding(dp(12), 0, dp(12), 0);
            bOpen.setOnClickListener(v -> {
                if (isCurrentLive) {
                    hideSetupOverlay();
                    webView.setVisibility(View.VISIBLE);
                } else {
                    switchToSavedHostById(hid);
                }
            });
            LinearLayout.LayoutParams boLp = new LinearLayout.LayoutParams(0, dp(38), 1f);
            boLp.rightMargin = dp(8);
            btnRow.addView(bOpen, boLp);

            Button bRename = new Button(this);
            bRename.setText("改名");
            bRename.setAllCaps(false);
            bRename.setSingleLine(true);
            bRename.setMinWidth(0);
            bRename.setMinimumWidth(0);
            bRename.setMinHeight(0);
            bRename.setMinimumHeight(0);
            bRename.setIncludeFontPadding(false);
            bRename.setGravity(Gravity.CENTER);
            bRename.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.2f);
            bRename.setTextColor(titleClr);
            bRename.setBackground(roundRect(Color.TRANSPARENT, ghostBorder, 10));
            bRename.setPadding(dp(12), 0, dp(12), 0);
            bRename.setOnClickListener(v -> {
                EditText et = new EditText(MainActivity.this);
                et.setText(hName);
                et.setSingleLine(true);
                new AlertDialog.Builder(MainActivity.this)
                        .setTitle("修改主电脑名称")
                        .setView(et)
                        .setPositiveButton("保存", (d, w) -> {
                            renameSavedHostById(hid, et.getText().toString());
                            renderSavedHostsListUi();
                        })
                        .setNegativeButton("取消", null)
                        .show();
            });
            LinearLayout.LayoutParams brLp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, dp(38));
            brLp.rightMargin = dp(6);
            btnRow.addView(bRename, brLp);

            Button bDel = new Button(this);
            bDel.setText("删除");
            bDel.setAllCaps(false);
            bDel.setSingleLine(true);
            bDel.setMinWidth(0);
            bDel.setMinimumWidth(0);
            bDel.setMinHeight(0);
            bDel.setMinimumHeight(0);
            bDel.setIncludeFontPadding(false);
            bDel.setGravity(Gravity.CENTER);
            bDel.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.2f);
            bDel.setTextColor(Color.parseColor("#d64c4c"));
            bDel.setBackground(roundRect(Color.TRANSPARENT, ghostBorder, 10));
            bDel.setPadding(dp(12), 0, dp(12), 0);
            bDel.setOnClickListener(v -> new AlertDialog.Builder(MainActivity.this)
                    .setTitle("移除主电脑配对")
                    .setMessage("确认删除「" + hName + "」的配对信息吗？删除后将同步通知该主电脑清除本设备的已配对状态。")
                    .setPositiveButton("确认删除", (d, w) -> {
                        deleteSavedHostById(hid, true);
                        renderSavedHostsListUi();
                        Toast.makeText(MainActivity.this, "已删除「" + hName + "」并同步通知主电脑清除配对", Toast.LENGTH_SHORT).show();
                    })
                    .setNegativeButton("取消", null)
                    .show());
            btnRow.addView(bDel, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, dp(38)));

            card.addView(btnRow);
            savedHostsContainer.addView(card, cLp);

            // Live parallel status probe for each saved host card (bypasses Serveo browser warning!)
            if (!hBase.isEmpty()) {
                new Thread(() -> {
                    long t0 = System.currentTimeMillis();
                    int code = -1;
                    String body = "";
                    HttpURLConnection c = null;
                    try {
                        String u = hBase + "/api/remote/ping?t=" + System.currentTimeMillis();
                        int to = isLocalLanUrl(u) ? 2000 : 5000;
                        c = (HttpURLConnection) new URL(u).openConnection();
                        c.setConnectTimeout(to);
                        c.setReadTimeout(to);
                        c.setInstanceFollowRedirects(true);
                        c.setRequestProperty("Accept", "application/json");
                        c.setRequestProperty("serveo-skip-browser-warning", "true");
                        c.setRequestProperty("tunnl-skip-browser-warning", "true");
                        c.setRequestProperty("ngrok-skip-browser-warning", "true");
                        c.setRequestProperty("Bypass-Tunnel-Reminder", "true");
                        c.setRequestProperty("X-Aether-Client-Id", getOrCreateClientId());
                        code = c.getResponseCode();
                        if (code == 200) {
                            try (BufferedReader br = new BufferedReader(new InputStreamReader(c.getInputStream(), StandardCharsets.UTF_8))) {
                                StringBuilder sb = new StringBuilder();
                                String ln;
                                while ((ln = br.readLine()) != null && sb.length() < 1024) sb.append(ln);
                                body = sb.toString();
                            }
                        }
                    } catch (Exception ignored) {
                    } finally {
                        if (c != null) try { c.disconnect(); } catch (Exception ignored) {}
                    }
                    final long ms = System.currentTimeMillis() - t0;
                    final boolean ok = code == 200 && body.contains("\"ok\"") && !body.contains("\"enabled\":false");
                    final boolean deadTunnel = !ok && isEphemeralTunnelUrl(hBase) && (code == 403 || code == 404 || code == 502 || code == 503 || code == 504);
                    runOnUiThread(() -> {
                        if (pSeq != hostsProbeSeq.get() || isFinishing()) return;
                        if (ok) {
                            tvStatus.setText("● 在线 " + ms + "ms");
                            tvStatus.setTextColor(Color.parseColor("#1d9a64"));
                        } else if (deadTunnel) {
                            tvStatus.setText("⚠ 临时公网已失效");
                            tvStatus.setTextColor(Color.parseColor("#d64c4c"));
                        } else {
                            tvStatus.setText("○ 未开启 / 离线");
                            tvStatus.setTextColor(Color.parseColor("#8c92a0"));
                        }
                    });
                }, "aether-host-card-probe").start();
            }
        }
    }

    private void showSetupOverlay(String msg) {
        applyNativeTheme(isPreferredLightTheme());
        if (setupStatusText != null && msg != null) {
            setupStatusText.setText(msg);
        }
        // Keep urlInput faithfully synced to active host's saved pair_url (never replaced by stale clipboard!)
        if (urlInput != null) {
            String curSaved = getPrefs().getString(KEY_PAIR_URL, "");
            if (!curSaved.isEmpty()) {
                urlInput.setText(curSaved);
            }
        }
        if (resumeBtn != null) {
            resumeBtn.setVisibility(isSessionActive ? View.VISIBLE : View.GONE);
        }
        renderSavedHostsListUi();
        if (setupOverlay != null && setupOverlay.getVisibility() != View.VISIBLE) {
            setupOverlay.setAlpha(0f);
            setupOverlay.setTranslationY(dp(14));
            setupOverlay.setVisibility(View.VISIBLE);
            setupOverlay.animate().alpha(1f).translationY(0f).setDuration(220)
                    .setInterpolator(new DecelerateInterpolator()).start();
        }
        tryPrefillFromClipboard(false);
    }

    private void hideSetupOverlay() {
        if (setupOverlay != null && setupOverlay.getVisibility() == View.VISIBLE) {
            setupOverlay.animate().cancel();
            setupOverlay.setVisibility(View.GONE);
            setupOverlay.setAlpha(1f);
            setupOverlay.setTranslationY(0f);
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

    private void launchQrScanner() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M
                && checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.CAMERA}, REQ_CAMERA_PERM);
            return;
        }
        try {
            startActivityForResult(new Intent(this, QrScannerActivity.class), REQ_QR_SCAN);
        } catch (Exception e) {
            Toast.makeText(this, "无法启动扫码器：" + e.getMessage(), Toast.LENGTH_SHORT).show();
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQ_QR_SCAN && resultCode == RESULT_OK && data != null) {
            String qr = data.getStringExtra(QrScannerActivity.EXTRA_QR_RESULT);
            if (qr != null && !qr.trim().isEmpty()) {
                String cleaned = qr.trim();
                if (cleaned.startsWith("aether://")) {
                    handleDeepLinkUri(Uri.parse(cleaned));
                } else {
                    connectToPairUrl(cleaned);
                }
            }
            return;
        }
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
        if (requestCode == REQ_CAMERA_PERM) {
            if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                launchQrScanner();
            } else {
                Toast.makeText(this, "未授予相机权限，可改为手动粘贴配对链接", Toast.LENGTH_SHORT).show();
            }
            return;
        }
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
        if (loadingOverlay != null && loadingOverlay.getVisibility() == View.VISIBLE) {
            probeSeq.incrementAndGet();
            handleDisconnectedOnUi("已取消自动连接。你可以检查电脑端「📱 远程连入」或更换配对链接。");
            return;
        }
        if (setupOverlay != null && setupOverlay.getVisibility() == View.VISIBLE) {
            if (isSessionActive) {
                hideSetupOverlay();
                webView.setVisibility(View.VISIBLE);
                return;
            }
            super.onBackPressed();
            return;
        }
        if (!isSessionActive) {
            handleDisconnectedOnUi("已返回登录界面，可重新扫码或粘贴配对链接。");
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
        public boolean isSystemLight() {
            return isPreferredLightTheme();
        }

        @JavascriptInterface
        public String getHostUrl() {
            return getPrefs().getString(KEY_BASE_URL, "");
        }

        @JavascriptInterface
        public void openHostSetup() {
            runOnUiThread(() -> showSetupOverlay("更换电脑主机或重新配对：可直接扫码或粘贴新主机的配对链接。"));
        }

        @JavascriptInterface
        public void openQrScanner() {
            runOnUiThread(() -> launchQrScanner());
        }

        @JavascriptInterface
        public void notifyAppReady() {
            runOnUiThread(() -> revealWebViewIfReady());
        }

        @JavascriptInterface
        public void onHostDisconnected(final String reason) {
            runOnUiThread(() -> handleDisconnectedOnUi(
                    reason != null && !reason.isEmpty() ? reason : "电脑端已关闭远程连接，已自动断开。",
                    reason != null && (reason.contains("关闭公网穿透") || reason.contains("关闭远程连接") || reason.contains("通道已失效"))
            ));
        }

        @JavascriptInterface
        public void onHostUrlUpdated(
                final String remoteHostId,
                final String newPairUrl,
                final String newBaseUrl,
                final String lanPairUrl,
                final String customPairUrl
        ) {
            applyAutoHealedHostUrl(remoteHostId, newPairUrl, newBaseUrl, lanPairUrl, customPairUrl);
        }

        @JavascriptInterface
        public void checkAppUpdate() {
            checkAppUpdateInBackground(true);
        }

        @JavascriptInterface
        public void setTheme(final boolean isLight) {
            getPrefs().edit().putBoolean(KEY_THEME_LIGHT, isLight).apply();
            runOnUiThread(() -> applyNativeTheme(isLight));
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

        @JavascriptInterface
        public void downloadFile(final String url, final String filename, final String sid) {
            startNativeDownload(url, filename, null, null, sid);
        }

        @JavascriptInterface
        public String getClientId() {
            return getOrCreateClientId();
        }

        @JavascriptInterface
        public String getSavedHostsJson() {
            return loadSavedHosts().toString();
        }

        @JavascriptInterface
        public String getActiveHostId() {
            return getPrefs().getString(KEY_ACTIVE_HOST_ID, "");
        }

        @JavascriptInterface
        public void switchToHost(final String hostEntryId) {
            runOnUiThread(() -> switchToSavedHostById(hostEntryId));
        }

        @JavascriptInterface
        public String saveOrUpdateHost(final String name, final String pairUrl) {
            String cleaned = pairUrl == null ? "" : pairUrl.trim();
            if (!cleaned.startsWith("http://") && !cleaned.startsWith("https://")) {
                cleaned = "http://" + cleaned;
            }
            String base = extractBaseUrl(cleaned);
            return upsertSavedHost("", name, cleaned, base, false);
        }

        @JavascriptInterface
        public void renameHost(final String hostEntryId, final String newName) {
            renameSavedHostById(hostEntryId, newName);
        }

        @JavascriptInterface
        public void updateHost(final String hostEntryId, final String newName, final String newPairUrl) {
            updateSavedHostById(hostEntryId, newName, newPairUrl);
        }

        @JavascriptInterface
        public void deleteHost(final String hostEntryId) {
            deleteSavedHostById(hostEntryId, true);
        }
    }
}
