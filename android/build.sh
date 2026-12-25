#!/bin/sh
# SDK = папка с android-15 (build-tools 35) и android-35 (platform 35); KEY = папка с key.jks и pass.txt (в репозиторий не добавлять!)
set -e
cd "$(dirname "$0")"; B="$SDK/android-15"; J="$SDK/android-35/android.jar"; O=$(mktemp -d)
"$B/aapt2" compile --dir res -o "$O/res.zip"
"$B/aapt2" link -o "$O/a.apk" -I "$J" --manifest AndroidManifest.xml --java "$O/gen" "$O/res.zip"
javac -source 8 -target 8 -bootclasspath "$J" -classpath "$B/core-lambda-stubs.jar" -d "$O/c" $(find src "$O/gen" -name '*.java')
"$B/d8" --release --min-api 21 --lib "$J" --output "$O" $(find "$O/c" -name '*.class')
(cd "$O" && zip -qj a.apk classes.dex)
"$B/zipalign" -f -p 4 "$O/a.apk" "$O/b.apk"
"$B/apksigner" sign --ks "$KEY/key.jks" --ks-pass "file:$KEY/pass.txt" --out "${OUT:-../merkez-horror.apk}" "$O/b.apk"
"$B/apksigner" verify --min-sdk-version 21 --print-certs "${OUT:-../merkez-horror.apk}" | head -3
rm -f "${OUT:-../merkez-horror.apk}.idsig"
