#!/bin/sh
# Runs an app in a simulated iPhone and photographs it. usage: photograph.sh APP IDENTIFIER OUT_DIR
set -eu
app=$1 id=$2; mkdir -p "$3"
# The simulator opens the log files itself, from another folder.
out=$(cd "$3" && pwd)
runtime=$(xcrun simctl list runtimes ios | awk '/^iOS 26/ && !/unavailable/{id=$NF} END{print id}')
phone=$(xcrun simctl create Plasma "iPhone 17 Pro" "$runtime"); trap 'xcrun simctl delete "$phone"' EXIT
xcrun simctl boot "$phone"; xcrun simctl bootstatus "$phone" -b >/dev/null
xcrun simctl status_bar "$phone" override --time 9:41 --batteryState charged --batteryLevel 100 --wifiBars 3
xcrun simctl install "$phone" "$app"
# A simulator that has just started can refuse at first. If it keeps refusing, say why.
open_app() {
  name=$1; shift
  for _ in 1 2 3 4 5 6; do xcrun simctl launch --stderr="$out/$name.log" "$phone" "$id" "$@" && return 0; sleep 5; done
  xcrun simctl spawn "$phone" log show --last 1m --style compact --predicate "eventMessage CONTAINS '$id' OR process == 'Garden'" | grep -i 'error\|fail\|den\|invalid\|reason\|crash\|dyld' | tail -40
  find "$HOME/Library/Logs/DiagnosticReports" -name 'Garden*' -exec head -c 7000 {} \;
  exit 1
}
shot() { name=$1; shift; xcrun simctl terminate "$phone" "$id" 2>/dev/null || true; open_app "$name" "$@"; sleep 4; xcrun simctl io "$phone" screenshot "$out/$name.png"; }
if [ -z "${AUDIT_ONLY:-}" ]; then
shot garden-phone-tickets
shot garden-phone-ticket -PlasmaOpen tickets/first-version
shot garden-phone-places -PlasmaOpen tests
shot garden-phone-release -PlasmaOpen releases/vessel
shot garden-phone-app -PlasmaOpen vessel
shot garden-phone-scenario -PlasmaOpen vessel/isolate
shot garden-phone-case -PlasmaOpen vessel/isolate/mount
shot garden-phone-light -PlasmaOpen releases/sync
xcrun simctl ui "$phone" appearance dark; shot garden-phone-dark -PlasmaOpen releases/sync
xcrun simctl ui "$phone" appearance light; xcrun simctl ui "$phone" content_size accessibility-extra-large; shot garden-phone-large-text -PlasmaOpen releases/sync
fi
# The guidelines that depend on layout: every screen, at the smallest, usual and largest text.
bad=0
for size in extra-small large accessibility-extra-extra-extra-large; do
  xcrun simctl ui "$phone" content_size $size
  xcrun simctl terminate "$phone" "$id" 2>/dev/null || true
  open_app "audit-$size" -PlasmaAudit 1 | tee "$out/audit.pid"
  for _ in $(seq 180); do grep -q '^audit: finished' "$out/audit-$size.log" && break; sleep 1; done
  # Stuck: says where, and doesn't wait for the other sizes too.
  grep -q '^audit: finished' "$out/audit-$size.log" || { p=$(awk '{print $NF}' "$out/audit.pid"); ps -o pid,stat,time -p "$p" || echo 'the app has ended'; sample "$p" 2 2>/dev/null | sed -n '/Call graph/,/Total number/p' | cut -c1-200 | head -70; bad=1; break; }
  grep '^audit:' "$out/audit-$size.log" | grep -v ': at screen' | sed "s/^audit:/$size:/" | tail -25 || true
  grep -q '^audit: finished, .* 0 problems' "$out/audit-$size.log" || bad=1
done
find "$out" -name 'garden-phone-*.log' -empty -delete
for f in "$HOME"/Library/Logs/DiagnosticReports/Garden*; do [ -f "$f" ] && cp "$f" "$out/" && head -c 6000 "$f"; done
xcrun simctl spawn "$phone" launchctl list | grep "$id" >/dev/null || { echo "the app isn't running"; exit 1; }
[ $bad = 0 ] || { echo "the layout breaks a guideline"; exit 1; }
