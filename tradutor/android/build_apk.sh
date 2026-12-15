#!/usr/bin/env bash
# Gera out/Saiyuki-PTBR-Tradutor.apk sem Gradle (só Java, sem código nativo).
# Ferramentas: Android SDK (build-tools 35.0.1, platform 35) e JDK 17 em $ANDROID_TOOLS.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
AND="${ANDROID_TOOLS:-/d/Sayuki/Android}"
BT=$AND/sdk/build-tools/35.0.1
JAR=$AND/sdk/platforms/android-35/android.jar
export JAVA_HOME=$AND/jdk-17
export PATH="$JAVA_HOME/bin:$PATH"
PPF="${PPF:-$ROOT/dist/patch/Saiyuki - Journey West (PT-BR).ppf}"
OUT=$HERE/out
W=$OUT/work
rm -rf "$W"; mkdir -p "$W/classes" "$W/dex" "$W/assets"
cp "$PPF" "$W/assets/ptbr.ppf"

find "$HERE/java" -name "*.java" | cygpath -m -f - > "$W/sources.txt"
javac -encoding UTF-8 --release 8 -Xlint:-options -classpath "$JAR" -d "$W/classes" @"$W/sources.txt"
find "$W/classes" -name "*.class" | cygpath -m -f - > "$W/classes.txt"
"$BT/d8.bat" --release --min-api 21 --lib "$JAR" --output "$W/dex" @"$W/classes.txt"

# ícone: o mesmo do remaster (tools/saiyuki_icon.py)
"$BT/aapt2.exe" compile --dir "$(cygpath -m "$ROOT/SaiyukiRecomp/android/res")" -o "$(cygpath -m "$W/res.zip")"
"$BT/aapt2.exe" link -o "$W/base.apk" -I "$JAR" --manifest "$HERE/AndroidManifest.xml" \
    -R "$W/res.zip" --auto-add-overlay -A "$W/assets" -0 ppf
cd "$W/dex" && "$JAVA_HOME/bin/jar" uf "$W/base.apk" classes.dex && cd "$HERE"
"$BT/zipalign.exe" -f -p 4 "$W/base.apk" "$W/aligned.apk"

KS="${KEYSTORE:-$HERE/tradutor.keystore}"
if [ ! -f "$KS" ]; then
    keytool -genkeypair -keystore "$KS" -storepass android -keypass android -alias tradutor \
        -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Saiyuki PT-BR Tradutor" >/dev/null 2>&1
fi
"$BT/apksigner.bat" sign --ks "$KS" --ks-pass "pass:${KS_PASS:-android}" --key-pass "pass:${KS_PASS:-android}" \
    --out "$OUT/Saiyuki-PTBR-Tradutor.apk" "$W/aligned.apk"
"$BT/apksigner.bat" verify "$OUT/Saiyuki-PTBR-Tradutor.apk"
ls -l "$OUT/Saiyuki-PTBR-Tradutor.apk"
