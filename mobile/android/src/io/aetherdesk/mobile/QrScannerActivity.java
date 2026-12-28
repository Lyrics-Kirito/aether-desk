package io.aetherdesk.mobile;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.ImageFormat;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.PorterDuff;
import android.graphics.PorterDuffXfermode;
import android.graphics.RectF;
import android.graphics.SurfaceTexture;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.hardware.camera2.CameraCaptureSession;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraDevice;
import android.hardware.camera2.CameraManager;
import android.hardware.camera2.CaptureRequest;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.media.Image;
import android.media.ImageReader;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.util.Size;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.Surface;
import android.view.TextureView;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import com.google.zxing.BarcodeFormat;
import com.google.zxing.BinaryBitmap;
import com.google.zxing.DecodeHintType;
import com.google.zxing.PlanarYUVLuminanceSource;
import com.google.zxing.Result;
import com.google.zxing.common.HybridBinarizer;
import com.google.zxing.qrcode.QRCodeReader;

import java.nio.ByteBuffer;
import java.util.Arrays;
import java.util.Collections;
import java.util.EnumMap;
import java.util.Map;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * Lightweight, zero-GMS native Camera2 + ZXing QR Code scanner embedded directly inside
 * the Aether Android Companion App. Scans PC LAN & 4G/5G public tunnel QR codes in < 200ms.
 */
public class QrScannerActivity extends Activity {
    public static final String EXTRA_QR_RESULT = "aether_qr_result";
    private static final int REQ_CAMERA = 2001;

    private TextureView textureView;
    private Button btnTorch;
    private CameraDevice cameraDevice;
    private CameraCaptureSession captureSession;
    private CaptureRequest.Builder previewRequestBuilder;
    private ImageReader imageReader;
    private HandlerThread bgThread;
    private Handler bgHandler;

    private String cameraId;
    private Size previewSize = new Size(1280, 720);
    private Size analyzeSize = new Size(960, 540);
    private boolean hasFlash = false;
    private boolean torchOn = false;
    private final AtomicBoolean decoded = new AtomicBoolean(false);
    private long lastDecodeMs = 0L;
    private int frameCounter = 0;

    private QRCodeReader qrReader;
    private Map<DecodeHintType, Object> decodeHints;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            Window w = getWindow();
            w.setStatusBarColor(Color.BLACK);
            w.setNavigationBarColor(Color.BLACK);
        }

        qrReader = new QRCodeReader();
        decodeHints = new EnumMap<>(DecodeHintType.class);
        decodeHints.put(DecodeHintType.POSSIBLE_FORMATS, Collections.singletonList(BarcodeFormat.QR_CODE));
        decodeHints.put(DecodeHintType.TRY_HARDER, Boolean.TRUE);
        decodeHints.put(DecodeHintType.CHARACTER_SET, "UTF-8");

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        root.setFitsSystemWindows(true);

        textureView = new TextureView(this);
        root.addView(textureView, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        ));

        ScannerOverlayView overlay = new ScannerOverlayView(this);
        root.addView(overlay, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        ));

        // Top controls bar (Back + Flashlight)
        LinearLayout topBar = new LinearLayout(this);
        topBar.setOrientation(LinearLayout.HORIZONTAL);
        topBar.setGravity(Gravity.CENTER_VERTICAL);
        topBar.setPadding(dp(14), dp(14), dp(14), dp(14));

        Button btnBack = makePillButton("← 返回");
        btnBack.setOnClickListener(v -> finish());
        topBar.addView(btnBack);

        View spacer = new View(this);
        topBar.addView(spacer, new LinearLayout.LayoutParams(0, 1, 1f));

        btnTorch = makePillButton("🔦 手电筒");
        btnTorch.setOnClickListener(v -> toggleTorch());
        topBar.addView(btnTorch);

        FrameLayout.LayoutParams topLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        topLp.gravity = Gravity.TOP;
        root.addView(topBar, topLp);

        // Bottom caption
        TextView hint = new TextView(this);
        hint.setText("对准电脑端「星屿 · 📱 远程连入」二维码\n识别后自动直连（支持局域网与 4G/5G 公网）");
        hint.setTextColor(Color.parseColor("#e6e8ee"));
        hint.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        hint.setGravity(Gravity.CENTER);
        hint.setLineSpacing(dp(4), 1f);
        hint.setPadding(dp(24), dp(16), dp(24), dp(42));
        FrameLayout.LayoutParams hintLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        hintLp.gravity = Gravity.BOTTOM;
        root.addView(hint, hintLp);

        setContentView(root);

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M
                && checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.CAMERA}, REQ_CAMERA);
        }
    }

    private int dp(int v) {
        return Math.round(TypedValue.applyDimension(
                TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()));
    }

    private Button makePillButton(String text) {
        Button b = new Button(this);
        b.setText(text);
        b.setAllCaps(false);
        b.setTextColor(Color.WHITE);
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setPadding(dp(14), dp(6), dp(14), dp(6));
        b.setMinimumHeight(0);
        b.setMinHeight(dp(36));
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(Color.parseColor("#77000000"));
        bg.setCornerRadius(dp(18));
        bg.setStroke(dp(1), Color.parseColor("#44ffffff"));
        b.setBackground(bg);
        return b;
    }

    @Override
    protected void onResume() {
        super.onResume();
        startBgThread();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M
                && checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
            return;
        }
        if (textureView.isAvailable()) {
            openCamera(textureView.getWidth(), textureView.getHeight());
        } else {
            textureView.setSurfaceTextureListener(surfaceListener);
        }
    }

    @Override
    protected void onPause() {
        closeCamera();
        stopBgThread();
        super.onPause();
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQ_CAMERA) {
            if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                if (textureView.isAvailable()) {
                    openCamera(textureView.getWidth(), textureView.getHeight());
                } else {
                    textureView.setSurfaceTextureListener(surfaceListener);
                }
            } else {
                Toast.makeText(this, "未授予相机权限，也可以直接粘贴配对链接连接", Toast.LENGTH_SHORT).show();
                finish();
            }
        }
    }

    private final TextureView.SurfaceTextureListener surfaceListener = new TextureView.SurfaceTextureListener() {
        @Override
        public void onSurfaceTextureAvailable(SurfaceTexture surface, int width, int height) {
            openCamera(width, height);
        }

        @Override
        public void onSurfaceTextureSizeChanged(SurfaceTexture surface, int width, int height) {
            configureTransform(width, height);
        }

        @Override
        public boolean onSurfaceTextureDestroyed(SurfaceTexture surface) {
            return true;
        }

        @Override
        public void onSurfaceTextureUpdated(SurfaceTexture surface) {}
    };

    private void startBgThread() {
        if (bgThread != null) return;
        bgThread = new HandlerThread("aether-qr-camera");
        bgThread.start();
        bgHandler = new Handler(bgThread.getLooper());
    }

    private void stopBgThread() {
        if (bgThread == null) return;
        bgThread.quitSafely();
        try {
            bgThread.join(500);
        } catch (InterruptedException ignored) {}
        bgThread = null;
        bgHandler = null;
    }

    @SuppressLint("MissingPermission")
    private void openCamera(int viewWidth, int viewHeight) {
        if (cameraDevice != null) return;
        CameraManager mgr = (CameraManager) getSystemService(Context.CAMERA_SERVICE);
        if (mgr == null) {
            finish();
            return;
        }
        try {
            String chosen = null;
            for (String id : mgr.getCameraIdList()) {
                CameraCharacteristics cc = mgr.getCameraCharacteristics(id);
                Integer facing = cc.get(CameraCharacteristics.LENS_FACING);
                if (facing != null && facing == CameraCharacteristics.LENS_FACING_BACK) {
                    chosen = id;
                    Boolean flash = cc.get(CameraCharacteristics.FLASH_INFO_AVAILABLE);
                    hasFlash = flash != null && flash;
                    StreamConfigurationMap map = cc.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
                    if (map != null) {
                        previewSize = pickBestSize(map.getOutputSizes(SurfaceTexture.class), 1280, 720);
                        analyzeSize = pickBestSize(map.getOutputSizes(ImageFormat.YUV_420_888), 960, 720);
                    }
                    break;
                }
            }
            if (chosen == null && mgr.getCameraIdList().length > 0) {
                chosen = mgr.getCameraIdList()[0];
            }
            if (chosen == null) {
                Toast.makeText(this, "未检测到可用摄像头", Toast.LENGTH_SHORT).show();
                finish();
                return;
            }
            cameraId = chosen;
            runOnUiThread(() -> {
                if (btnTorch != null) btnTorch.setVisibility(hasFlash ? View.VISIBLE : View.GONE);
                configureTransform(viewWidth, viewHeight);
            });

            imageReader = ImageReader.newInstance(
                    analyzeSize.getWidth(), analyzeSize.getHeight(), ImageFormat.YUV_420_888, 2);
            imageReader.setOnImageAvailableListener(onImageAvailableListener, bgHandler);

            mgr.openCamera(cameraId, cameraStateCallback, bgHandler);
        } catch (Exception e) {
            Toast.makeText(this, "打开相机失败：" + e.getMessage(), Toast.LENGTH_SHORT).show();
            finish();
        }
    }

    private Size pickBestSize(Size[] choices, int maxW, int maxH) {
        if (choices == null || choices.length == 0) return new Size(maxW, maxH);
        Size best = choices[choices.length - 1];
        long bestArea = 0;
        for (Size s : choices) {
            int w = s.getWidth();
            int h = s.getHeight();
            if (w <= maxW && h <= maxH && w >= 480 && h >= 360) {
                long area = (long) w * h;
                if (area > bestArea) {
                    bestArea = area;
                    best = s;
                }
            }
        }
        return best;
    }

    private void configureTransform(int viewWidth, int viewHeight) {
        if (textureView == null || viewWidth <= 0 || viewHeight <= 0) return;
        // Portrait sensor is typically landscape (previewSize.width > previewSize.height)
        float bufW = previewSize.getHeight();
        float bufH = previewSize.getWidth();
        float scaleX = viewWidth / bufW;
        float scaleY = viewHeight / bufH;
        float scale = Math.max(scaleX, scaleY);
        float scaledW = bufW * scale;
        float scaledH = bufH * scale;
        Matrix m = new Matrix();
        m.setScale(scaledW / viewWidth, scaledH / viewHeight, viewWidth / 2f, viewHeight / 2f);
        textureView.setTransform(m);
    }

    private final CameraDevice.StateCallback cameraStateCallback = new CameraDevice.StateCallback() {
        @Override
        public void onOpened(CameraDevice camera) {
            cameraDevice = camera;
            createPreviewSession();
        }

        @Override
        public void onDisconnected(CameraDevice camera) {
            camera.close();
            cameraDevice = null;
        }

        @Override
        public void onError(CameraDevice camera, int error) {
            camera.close();
            cameraDevice = null;
            runOnUiThread(() -> {
                Toast.makeText(QrScannerActivity.this, "相机预览异常（错误码 " + error + "）", Toast.LENGTH_SHORT).show();
                finish();
            });
        }
    };

    private void createPreviewSession() {
        if (cameraDevice == null || !textureView.isAvailable() || imageReader == null) return;
        try {
            SurfaceTexture st = textureView.getSurfaceTexture();
            st.setDefaultBufferSize(previewSize.getWidth(), previewSize.getHeight());
            Surface previewSurface = new Surface(st);
            Surface readerSurface = imageReader.getSurface();

            previewRequestBuilder = cameraDevice.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);
            previewRequestBuilder.addTarget(previewSurface);
            previewRequestBuilder.addTarget(readerSurface);
            previewRequestBuilder.set(
                    CaptureRequest.CONTROL_AF_MODE,
                    CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE
            );
            previewRequestBuilder.set(
                    CaptureRequest.CONTROL_AE_MODE,
                    CaptureRequest.CONTROL_AE_MODE_ON
            );

            cameraDevice.createCaptureSession(
                    Arrays.asList(previewSurface, readerSurface),
                    new CameraCaptureSession.StateCallback() {
                        @Override
                        public void onConfigured(CameraCaptureSession session) {
                            if (cameraDevice == null) return;
                            captureSession = session;
                            try {
                                captureSession.setRepeatingRequest(previewRequestBuilder.build(), null, bgHandler);
                            } catch (Exception ignored) {}
                        }

                        @Override
                        public void onConfigureFailed(CameraCaptureSession session) {
                            runOnUiThread(() -> {
                                Toast.makeText(QrScannerActivity.this, "相机初始化失败", Toast.LENGTH_SHORT).show();
                                finish();
                            });
                        }
                    },
                    bgHandler
            );
        } catch (Exception ignored) {}
    }

    private void toggleTorch() {
        if (!hasFlash || captureSession == null || previewRequestBuilder == null) return;
        torchOn = !torchOn;
        try {
            previewRequestBuilder.set(
                    CaptureRequest.FLASH_MODE,
                    torchOn ? CaptureRequest.FLASH_MODE_TORCH : CaptureRequest.FLASH_MODE_OFF
            );
            captureSession.setRepeatingRequest(previewRequestBuilder.build(), null, bgHandler);
            if (btnTorch != null) {
                btnTorch.setText(torchOn ? "🔦 关手电筒" : "🔦 手电筒");
            }
        } catch (Exception ignored) {}
    }

    private final ImageReader.OnImageAvailableListener onImageAvailableListener = reader -> {
        Image image = null;
        try {
            image = reader.acquireLatestImage();
            if (image == null || decoded.get()) return;
            long now = System.currentTimeMillis();
            if (now - lastDecodeMs < 110) return;
            lastDecodeMs = now;

            int w = image.getWidth();
            int h = image.getHeight();
            Image.Plane yPlane = image.getPlanes()[0];
            ByteBuffer buf = yPlane.getBuffer();
            int rowStride = yPlane.getRowStride();
            byte[] yBytes = new byte[w * h];
            if (rowStride == w) {
                buf.get(yBytes, 0, w * h);
            } else {
                byte[] rowBuf = new byte[rowStride];
                for (int r = 0; r < h; r++) {
                    int rem = buf.remaining();
                    if (rem < w) break;
                    buf.get(rowBuf, 0, Math.min(rowStride, rem));
                    System.arraycopy(rowBuf, 0, yBytes, r * w, w);
                }
            }

            PlanarYUVLuminanceSource src = new PlanarYUVLuminanceSource(yBytes, w, h, 0, 0, w, h, false);
            frameCounter++;
            String text = tryDecodeSource(src);
            if (text == null && (frameCounter & 1) == 0) {
                text = tryDecodeSource(src.invert());
            }
            if (text != null && !text.trim().isEmpty()) {
                String clean = text.trim();
                if (decoded.compareAndSet(false, true)) {
                    vibrateOnce();
                    runOnUiThread(() -> {
                        Intent res = new Intent();
                        res.putExtra(EXTRA_QR_RESULT, clean);
                        setResult(RESULT_OK, res);
                        finish();
                    });
                }
            }
        } catch (Exception ignored) {
        } finally {
            if (image != null) {
                try { image.close(); } catch (Exception ignored) {}
            }
        }
    };

    private String tryDecodeSource(com.google.zxing.LuminanceSource src) {
        try {
            BinaryBitmap bmp = new BinaryBitmap(new HybridBinarizer(src));
            Result r = qrReader.decode(bmp, decodeHints);
            if (r != null) return r.getText();
        } catch (Exception ignored) {
        } finally {
            qrReader.reset();
        }
        return null;
    }

    @SuppressWarnings("deprecation")
    private void vibrateOnce() {
        try {
            Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
            if (v == null) return;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                v.vibrate(VibrationEffect.createOneShot(45, VibrationEffect.DEFAULT_AMPLITUDE));
            } else {
                v.vibrate(45);
            }
        } catch (Exception ignored) {}
    }

    private void closeCamera() {
        try {
            if (captureSession != null) {
                captureSession.close();
                captureSession = null;
            }
        } catch (Exception ignored) {}
        try {
            if (cameraDevice != null) {
                cameraDevice.close();
                cameraDevice = null;
            }
        } catch (Exception ignored) {}
        try {
            if (imageReader != null) {
                imageReader.close();
                imageReader = null;
            }
        } catch (Exception ignored) {}
    }

    /** Crisp translucent scrim with centered QR viewfinder cutout and corner brackets. */
    private class ScannerOverlayView extends View {
        private final Paint scrimPaint = new Paint();
        private final Paint clearPaint = new Paint();
        private final Paint cornerPaint = new Paint();
        private final Paint borderPaint = new Paint();

        ScannerOverlayView(Context ctx) {
            super(ctx);
            setLayerType(LAYER_TYPE_SOFTWARE, null);
            scrimPaint.setColor(Color.parseColor("#99000000"));
            clearPaint.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.CLEAR));
            borderPaint.setColor(Color.parseColor("#44ffffff"));
            borderPaint.setStyle(Paint.Style.STROKE);
            borderPaint.setStrokeWidth(dp(1));
            cornerPaint.setColor(Color.parseColor("#8ea8ff"));
            cornerPaint.setStyle(Paint.Style.STROKE);
            cornerPaint.setStrokeWidth(dp(3));
            cornerPaint.setStrokeCap(Paint.Cap.ROUND);
        }

        @Override
        protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            int w = getWidth();
            int h = getHeight();
            int box = Math.min(Math.round(w * 0.68f), dp(268));
            float left = (w - box) / 2f;
            float top = (h - box) / 2f - dp(24);
            float right = left + box;
            float bottom = top + box;
            RectF rect = new RectF(left, top, right, bottom);
            float rad = dp(16);

            canvas.drawRect(0, 0, w, h, scrimPaint);
            canvas.drawRoundRect(rect, rad, rad, clearPaint);
            canvas.drawRoundRect(rect, rad, rad, borderPaint);

            float c = dp(24);
            // Top-left
            canvas.drawLine(left, top + c, left, top, cornerPaint);
            canvas.drawLine(left, top, left + c, top, cornerPaint);
            // Top-right
            canvas.drawLine(right - c, top, right, top, cornerPaint);
            canvas.drawLine(right, top, right, top + c, cornerPaint);
            // Bottom-left
            canvas.drawLine(left, bottom - c, left, bottom, cornerPaint);
            canvas.drawLine(left, bottom, left + c, bottom, cornerPaint);
            // Bottom-right
            canvas.drawLine(right - c, bottom, right, bottom, cornerPaint);
            canvas.drawLine(right, bottom, right, bottom - c, cornerPaint);
        }
    }
}
