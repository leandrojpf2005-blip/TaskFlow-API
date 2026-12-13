#!/bin/bash
# Builds the signed Android app into ~/uplift.apk.
# Needs npm and podman. The Android tools run in a container.
#
# The signing key and settings live in ~/.uplift-android, outside the repo.
# Back that folder up: without the key, phones refuse updates of the app.

set -euo pipefail

IMAGE=docker.io/cimg/android:2026.11.4
KEYS="$HOME/.uplift-android"
FRONTEND="$(cd "$(dirname "$0")/../taskflow-frontend" && pwd)"

if [ ! -f "$KEYS/build.env" ]; then
    echo "Missing $KEYS/build.env with:"
    echo "  UPLIFT_APP_URL=https://<server address>"
    echo "  UPLIFT_KEYSTORE_PASSWORD=<a long random password>"
    exit 1
fi
set -a
source "$KEYS/build.env"
set +a
export UPLIFT_KEYSTORE_PASSWORD

in_container() {
    podman run --rm --userns=keep-id:uid=1001,gid=1002 --security-opt label=disable \
        -v "$FRONTEND:/work" -v "$KEYS:/keys" -v uplift-gradle:/home/circleci/.gradle:U \
        -e UPLIFT_KEYSTORE_PASSWORD -e UPLIFT_KEYSTORE=/keys/uplift.jks \
        -w /work/android "$IMAGE" bash -c "$1"
}

if [ ! -f "$KEYS/uplift.jks" ]; then
    in_container 'keytool -genkeypair -keystore /keys/uplift.jks -alias uplift -keyalg RSA -keysize 3072 \
        -validity 10000 -dname CN=Uplift -storepass:env UPLIFT_KEYSTORE_PASSWORD'
fi

cd "$FRONTEND"
npm run build
npx cap sync android
in_container './gradlew --no-daemon testReleaseUnitTest assembleRelease'
cp android/app/build/outputs/apk/release/app-release.apk "$HOME/uplift.apk"
echo "Done: $HOME/uplift.apk"
