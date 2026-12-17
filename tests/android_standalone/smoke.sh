#!/usr/bin/env bash
set -euo pipefail
APP=com.hsa.hsaai.preview
APK="$RUNNER_TEMP/hsaai-preview-evidence/HSAAI-alpha77.1-x86_64-preview.apk"
E="$RUNNER_TEMP/hsaai-preview-evidence"
D="$RUNNER_TEMP/hsaai-smoke-diagnostics"
mkdir -p "$D"
cleanup() {
  local rc=$?
  if (( rc != 0 )); then
    adb logcat -b crash -d > "$D/crash.txt" || true
    adb shell dumpsys activity activities > "$D/activities.txt" || true
  fi
  adb shell am force-stop "$APP" >/dev/null 2>&1 || true
}
trap cleanup EXIT
test "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1
adb reverse --remove-all
test -z "$(adb reverse --list)"
# No host Metro process and no credentials; cold-start offline where supported.
if ss -ltnH '( sport = :8081 )' | grep -q .; then
  echo "Unexpected Metro listener"; exit 1
fi
adb shell svc wifi disable
adb shell svc data disable
adb install "$APK"
adb shell pm clear "$APP" | grep -Fx Success
adb logcat -b crash -c
for attempt in 1 2; do
  adb shell am force-stop "$APP"
  adb shell am start -W -n "$APP/com.hsa.hsaai.MainActivity" > "$D/start-$attempt.txt"
  grep -F 'Status: ok' "$D/start-$attempt.txt"
  found=0
  for _ in $(seq 1 15); do
    adb shell rm -f /sdcard/hsaai-smoke.xml
    rm -f "$D/ui-$attempt.xml"
    adb shell uiautomator dump /sdcard/hsaai-smoke.xml >/dev/null 2>&1 || true
    if adb pull /sdcard/hsaai-smoke.xml "$D/ui-$attempt.xml" >/dev/null 2>&1 &&
       python - "$D/ui-$attempt.xml" "$APP" <<'PYUI'
import sys, xml.etree.ElementTree as ET
try:
    nodes = ET.parse(sys.argv[1]).iter("node")
    labels = " ".join((n.get("text", "") + " " + n.get("content-desc", ""))
                      for n in nodes if n.get("package") == sys.argv[2])
    assert "HSAAI" in labels and "اسم المستخدم" in labels and "كلمة المرور" in labels
except (OSError, ET.ParseError, AssertionError):
    sys.exit(1)
PYUI
    then found=1; break; fi
    sleep 2
  done
  test "$found" = 1
  adb shell dumpsys activity activities | grep -E 'mResumedActivity|topResumedActivity' | grep -F "$APP"
  adb shell pidof "$APP"
  if adb logcat -b crash -d | grep -F "$APP"; then
    echo "Application crash detected"; exit 1
  fi
  adb shell rm -f /sdcard/hsaai-smoke.xml
  printf 'PASS: cold launch %s rendered actual unauthenticated login form without Metro\n' "$attempt" | tee -a "$E/emulator-results.txt"
done
printf 'RESULT: cold_launch_checks=2 failures=0\n' | tee -a "$E/emulator-results.txt"
