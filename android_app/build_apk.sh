#!/usr/bin/env bash
set -euo pipefail

SDK="$HOME/android-sdk"
BUILD_TOOLS="$SDK/build-tools/34.0.0"
PLATFORM="$SDK/platforms/android-34/android.jar"

PROJ_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(cd "$PROJ_DIR/.." && pwd)"
BUILD="$PROJ_DIR/build"

rm -rf "$BUILD"
mkdir -p "$BUILD/classes" "$BUILD/dex" "$BUILD/apk_root"

echo "[1/5] Linking AndroidManifest.xml with aapt2..."
"$BUILD_TOOLS/aapt2" link \
    -I "$PLATFORM" \
    --manifest "$PROJ_DIR/AndroidManifest.xml" \
    -o "$BUILD/unaligned.apk"

echo "[2/5] Compiling Java sources..."
javac --release 8 -cp "$PLATFORM" -d "$BUILD/classes" \
    "$PROJ_DIR/src/com/osproject/canaryapp/MainActivity.java"

echo "[3/5] Converting .class to classes.dex with d8..."
(cd "$BUILD/classes" && "$BUILD_TOOLS/d8" --min-api 24 --lib "$PLATFORM" --output "$BUILD/dex" com/osproject/canaryapp/*.class)

echo "[4/5] Packaging classes.dex into APK..."
cp "$BUILD/dex/classes.dex" "$BUILD/apk_root/classes.dex"
(cd "$BUILD/apk_root" && zip -q -r "$BUILD/unaligned.apk" classes.dex)

"$BUILD_TOOLS/zipalign" -f 4 "$BUILD/unaligned.apk" "$BUILD/aligned.apk"

echo "[5/5] Signing CanaryApp.apk with debug keystore..."
KEYSTORE="$HOME/.android/debug.keystore"
if [ ! -f "$KEYSTORE" ]; then
    mkdir -p "$HOME/.android"
    keytool -genkeypair -v -keystore "$KEYSTORE" -storepass android \
        -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 \
        -validity 10000 -dname "CN=Android Debug,O=Android,C=US" >/dev/null 2>&1
fi

"$BUILD_TOOLS/apksigner" sign --ks "$KEYSTORE" --ks-pass pass:android \
    --key-pass pass:android --out "$ROOT_DIR/CanaryApp.apk" "$BUILD/aligned.apk"

echo "[SUCCESS] Built $ROOT_DIR/CanaryApp.apk"
ls -lh "$ROOT_DIR/CanaryApp.apk"
