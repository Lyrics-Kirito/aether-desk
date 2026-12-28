#!/usr/bin/env bash
# Zero-Gradle ultra-fast builder for native Aether-Android.apk (~90 KB)
# Uses preinstalled Android SDK (aapt2, d8, zipalign, apksigner) + JDK on Ubuntu CI.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
APP_DIR="$ROOT_DIR/mobile/android"
OUT_DIR="${1:-$ROOT_DIR/release}"
VERSION="${2:-2.5.0}"
# Compute monotonically increasing integer versionCode from X.Y.Z (e.g. 2.4.1 -> 20401)
IFS='.' read -r V_MAJ V_MIN V_PAT <<< "${VERSION%%-*}"
V_MAJ="${V_MAJ:-2}"; V_MIN="${V_MIN:-0}"; V_PAT="${V_PAT:-0}"
VERSION_CODE=$(( V_MAJ * 10000 + V_MIN * 100 + V_PAT ))
echo "Target APK version: $VERSION (versionCode=$VERSION_CODE)"

SDK="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-/usr/local/lib/android/sdk}}"
if [ ! -d "$SDK" ]; then
  echo "Android SDK not found at $SDK" >&2
  exit 1
fi

BUILD_TOOLS="$(ls -d "$SDK"/build-tools/* 2>/dev/null | sort -V | tail -n 1)"
PLATFORM_DIR="$(ls -d "$SDK"/platforms/android-* 2>/dev/null | sort -V | tail -n 1)"
ANDROID_JAR="$PLATFORM_DIR/android.jar"

echo "Using build-tools: $BUILD_TOOLS"
echo "Using platform   : $ANDROID_JAR"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

# Prepare resources + embedded assets/version.txt so server/UI/installer versions match 100%
mkdir -p "$WORK/res/mipmap-xxhdpi" "$WORK/res/mipmap-xxxhdpi" "$WORK/res/values" "$WORK/res/values-night" "$WORK/assets"
cp "$ROOT_DIR/frontend/icon-192.png" "$WORK/res/mipmap-xxhdpi/ic_launcher.png"
cp "$ROOT_DIR/frontend/icon-512.png" "$WORK/res/mipmap-xxxhdpi/ic_launcher.png"
cp "$APP_DIR/res/values/styles.xml" "$WORK/res/values/styles.xml"
cp "$APP_DIR/res/values-night/styles.xml" "$WORK/res/values-night/styles.xml"
printf '%s\n' "$VERSION" > "$WORK/assets/version.txt"

# Patch BOTH versionName AND versionCode in temporary manifest copy
sed -e "s/android:versionName=\"[^\"]*\"/android:versionName=\"$VERSION\"/" \
    -e "s/android:versionCode=\"[^\"]*\"/android:versionCode=\"$VERSION_CODE\"/" \
  "$APP_DIR/AndroidManifest.xml" > "$WORK/AndroidManifest.xml"

# 1. Compile resources with aapt2
"$BUILD_TOOLS/aapt2" compile --dir "$WORK/res" -o "$WORK/res.zip"
"$BUILD_TOOLS/aapt2" link \
  -o "$WORK/unsigned.apk" \
  -I "$ANDROID_JAR" \
  -A "$WORK/assets" \
  --manifest "$WORK/AndroidManifest.xml" \
  --java "$WORK/gen" \
  "$WORK/res.zip"

# Download pure-Java Apache-2.0 ZXing Core (~550 KB) for built-in native QR code scanning
ZXING_JAR="$WORK/zxing-core-3.5.3.jar"
curl -fsSL "https://repo1.maven.org/maven2/com/google/zxing/core/3.5.3/core-3.5.3.jar" -o "$ZXING_JAR"
echo "Bundled ZXing Core: $(ls -lh "$ZXING_JAR" | awk '{print $5}')"

# 2. Compile MainActivity.java + QrScannerActivity.java (+ generated R.java) to JVM bytecode
mkdir -p "$WORK/classes"
javac -source 11 -target 11 \
  -classpath "$ANDROID_JAR:$ZXING_JAR" \
  -d "$WORK/classes" \
  "$WORK/gen/io/aetherdesk/mobile/R.java" \
  "$APP_DIR/src/io/aetherdesk/mobile/MainActivity.java" \
  "$APP_DIR/src/io/aetherdesk/mobile/QrScannerActivity.java"

# 3. Convert bytecode (+ ZXing Core) to classes.dex with d8
mkdir -p "$WORK/dex"
"$BUILD_TOOLS/d8" \
  --lib "$ANDROID_JAR" \
  --min-api 24 \
  --output "$WORK/dex" \
  "$ZXING_JAR" \
  $(find "$WORK/classes" -name '*.class')

# 4. Pack classes.dex into APK
(cd "$WORK/dex" && zip -q "$WORK/unsigned.apk" classes.dex)

# 5. Zipalign
"$BUILD_TOOLS/zipalign" -f 4 "$WORK/unsigned.apk" "$WORK/aligned.apk"

# 6. Sign APK with persistent Release Keystore (from GitHub Secret) so future updates overwrite cleanly!
KEYSTORE="$WORK/aether.keystore"
KS_PASS="${AETHER_KEYSTORE_PASS:-aetherdesk2026}"
KS_ALIAS="${AETHER_KEYSTORE_ALIAS:-aether}"
if [ -n "${AETHER_ANDROID_KEYSTORE_B64:-}" ]; then
  echo "Using persistent Aether Android release keystore..."
  printf '%s' "$AETHER_ANDROID_KEYSTORE_B64" | base64 -d > "$KEYSTORE"
else
  echo "WARNING: AETHER_ANDROID_KEYSTORE_B64 not set; generating ephemeral keystore."
  keytool -genkeypair -v \
    -keystore "$KEYSTORE" \
    -storepass "$KS_PASS" \
    -keypass "$KS_PASS" \
    -alias "$KS_ALIAS" \
    -keyalg RSA \
    -keysize 2048 \
    -validity 10000 \
    -dname "CN=Aether Desk, OU=Mobile, O=Aether, C=CN" >/dev/null 2>&1
fi

mkdir -p "$OUT_DIR"
OUT_APK="$OUT_DIR/Aether-Android.apk"
"$BUILD_TOOLS/apksigner" sign \
  --ks "$KEYSTORE" \
  --ks-pass "pass:$KS_PASS" \
  --key-pass "pass:$KS_PASS" \
  --ks-key-alias "$KS_ALIAS" \
  --out "$OUT_APK" \
  "$WORK/aligned.apk"

"$BUILD_TOOLS/apksigner" verify --verbose "$OUT_APK" | head -n 6
ls -lh "$OUT_APK"
echo "ANDROID_APK_BUILD_SUCCESS: $OUT_APK"
