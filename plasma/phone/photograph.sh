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
shot garden-phone-places
shot garden-phone-light -PlasmaOpen 2
xcrun simctl ui "$phone" appearance dark; shot garden-phone-dark -PlasmaOpen 2
xcrun simctl ui "$phone" appearance light; xcrun simctl ui "$phone" content_size accessibility-extra-large; shot garden-phone-large-text -PlasmaOpen 2
# The guidelines that depend on layout, at the smallest, usual and largest text, on every screen.
bad=0
for size in extra-small large accessibility-extra-extra-extra-large; do
  xcrun simctl ui "$phone" content_size $size
  for place in places 0 1 2 3; do
    set -- -PlasmaAudit 1; [ $place = places ] || set -- "$@" -PlasmaOpen $place
    xcrun simctl terminate "$phone" "$id" 2>/dev/null || true
    open_app "audit-$size-$place" "$@"
    for _ in 1 2 3 4 5 6 7 8 9 10; do grep -q '^audit:' "$out/audit-$size-$place.log" && break; sleep 2; done
    grep -q '^audit:' "$out/audit-$size-$place.log" || echo "$size, $place: the audit said nothing"
    grep '^audit:' "$out/audit-$size-$place.log" | sed "s/^/$size, $place: /" || true
    grep -q '^audit: .* 0 problems' "$out/audit-$size-$place.log" || bad=1
  done
done
find "$out" -name 'garden-phone-*.log' -empty -delete
for f in "$HOME"/Library/Logs/DiagnosticReports/Garden*; do [ -f "$f" ] && cp "$f" "$out/" && head -c 6000 "$f"; done
xcrun simctl spawn "$phone" launchctl list | grep -q "$id" || { echo "the app isn't running"; exit 1; }
[ $bad = 0 ] || { echo "the layout breaks a guideline"; exit 1; }
