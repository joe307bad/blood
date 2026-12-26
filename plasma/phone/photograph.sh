#!/bin/sh
# Runs an app in a simulated iPhone and photographs it. usage: photograph.sh APP IDENTIFIER OUT_DIR
set -eu
app=$1 id=$2 out=$3; mkdir -p "$out"
runtime=$(xcrun simctl list runtimes ios | awk '/^iOS 26/ && !/unavailable/{id=$NF} END{print id}')
phone=$(xcrun simctl create Plasma "iPhone 17 Pro" "$runtime"); trap 'xcrun simctl delete "$phone"' EXIT
xcrun simctl boot "$phone"; xcrun simctl bootstatus "$phone" -b >/dev/null
xcrun simctl status_bar "$phone" override --time 9:41 --batteryState charged --batteryLevel 100 --wifiBars 3
xcrun simctl install "$phone" "$app"
shot() { name=$1; shift; xcrun simctl terminate "$phone" "$id" 2>/dev/null || true; xcrun simctl launch --stderr="$out/$name.log" "$phone" "$id" "$@"; sleep 4; xcrun simctl io "$phone" screenshot "$out/$name.png"; }
shot garden-phone-places
shot garden-phone-light -PlasmaOpen 1
xcrun simctl ui "$phone" appearance dark; shot garden-phone-dark -PlasmaOpen 1
xcrun simctl ui "$phone" appearance light; xcrun simctl ui "$phone" content_size accessibility-extra-large; shot garden-phone-large-text -PlasmaOpen 1
find "$out" -name 'garden-phone-*.log' -empty -delete
for f in "$HOME"/Library/Logs/DiagnosticReports/Garden*; do [ -f "$f" ] && cp "$f" "$out/" && head -c 6000 "$f"; done
xcrun simctl spawn "$phone" launchctl list | grep -q "$id" || { echo "the app isn't running"; exit 1; }
