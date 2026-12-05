#!/usr/bin/env bash
set -euo pipefail

mkdir -p "$HOME/android-sdk/build-tools" "$HOME/android-sdk/platforms"
cd /tmp

if [ -f build-tools_r34-linux.zip ]; then
    unzip -q -o build-tools_r34-linux.zip -d "$HOME/android-sdk/build-tools/"
    rm -rf "$HOME/android-sdk/build-tools/34.0.0"
    mv "$HOME/android-sdk/build-tools/android-14" "$HOME/android-sdk/build-tools/34.0.0"
    rm -f build-tools_r34-linux.zip
fi

PLAT_ZIP=$(curl -4 -s https://dl.google.com/android/repository/repository2-1.xml | grep -oE 'platform-34[^"]*\.zip' | head -n 1)
echo "Downloading $PLAT_ZIP..."
wget -4 -q "https://dl.google.com/android/repository/$PLAT_ZIP" -O plat34.zip
unzip -q -o plat34.zip -d "$HOME/android-sdk/platforms/"
rm -rf "$HOME/android-sdk/platforms/android-34"
mv "$HOME/android-sdk/platforms/android-14" "$HOME/android-sdk/platforms/android-34"
rm -f plat34.zip

ls -lh "$HOME/android-sdk/build-tools/34.0.0/aapt2" "$HOME/android-sdk/platforms/android-34/android.jar"
