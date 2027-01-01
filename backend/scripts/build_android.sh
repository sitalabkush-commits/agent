#!/usr/bin/env bash
# Local Android release build. Requires android/android/key.properties to exist.
set -euo pipefail

cd "$(dirname "$0")/../android"

if [[ ! -f android/key.properties ]]; then
  echo "ERROR: android/android/key.properties not found."
  echo "See README §5 for how to generate a keystore and create this file."
  exit 1
fi

echo "==> flutter pub get"
flutter pub get

echo "==> Building AAB"
flutter build appbundle --release --dart-define=ENV=prod

echo "==> Building APK"
flutter build apk --release --dart-define=ENV=prod

echo "==> Outputs:"
echo "  android/build/app/outputs/bundle/release/app-release.aab"
echo "  android/build/app/outputs/flutter-apk/app-release.apk"
