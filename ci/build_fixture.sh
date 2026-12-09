#!/usr/bin/env bash
set -euo pipefail
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
sdk="$ANDROID_HOME"
platform="$sdk/platforms/android-35/android.jar"
tools="$sdk/build-tools/35.0.0"
if [[ ! -f "$platform" || ! -x "$tools/d8" ]]; then
  sdkmanager 'platforms;android-35' 'build-tools;35.0.0'
fi
mkdir -p "$work/classes" "$work/dex"
javac --release 8 -cp "$platform" -d "$work/classes" ci/fixture/SeedMedia.java
"$tools/d8" --lib "$platform" --min-api 30 --output "$work/dex" "$work/classes/com/sbgaleri/fixture/SeedMedia.class"
"$tools/aapt" package -f -M ci/fixture/AndroidManifest.xml -A ci/fixture/assets -I "$platform" -F "$work/unsigned.apk"
(cd "$work/dex" && zip -q "$work/unsigned.apk" classes.dex)
"$tools/zipalign" -f 4 "$work/unsigned.apk" "$work/aligned.apk"
keytool -genkeypair -keystore "$work/key.p12" -storetype PKCS12 -storepass android -keypass android -alias fixture -keyalg RSA -keysize 2048 -validity 1 -dname 'CN=SB CI Test Fixture'
"$tools/apksigner" sign --ks "$work/key.p12" --ks-pass pass:android --key-pass pass:android --out fixture.apk "$work/aligned.apk"
"$tools/apksigner" verify fixture.apk
