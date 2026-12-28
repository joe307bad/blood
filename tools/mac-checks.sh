#!/bin/sh
# Garden and Plasma on a real Mac: every use case, the layout of every iPhone screen, and with `team`
# also the apps in a team with a real Sync. Run it on your own Mac before a merge that touches the
# apps: GitHub's Macs are too seldom free to wait for. It closes Garden, and opens windows.
# usage: mac-checks.sh [team]   (team also needs brew, Java 21, and leave to type: System Settings,
# Privacy & Security, Accessibility, for the terminal). Pictures are left in target/shots.
set -eu
cd "$(dirname "$0")/.."; . garden/names.sh; mkdir -p target/bin target/shots target/phone
blood pkg fetch; sh garden/plasma.sh >/dev/null
blood build garden.mac.main -o target/garden-mac
blood build garden.cli.main -o target/bin/garden
blood build checks.main -o target/bin/checks
blood build garden.icon.main -o target/icon && target/icon target/icon.png
sh target/plasma/mac/bundle.sh target/garden-mac "$APP_NAME" "$APP_ID" "$APP_VERSION" 1 .garden target target/icon.png $APP_FILES
sh target/plasma/phone/bundle.sh garden.phone garden_main "$APP_NAME" "$APP_ID" "$APP_VERSION" 1 sim target/phone target/icon.png $APP_FILES
export PATH="$PWD/target/bin:$PATH"; rm -f target/shots/garden-phone-*.png
pkill -x "$APP_NAME" || true; sleep 1 # one that is open already would be taken for the one under test
failed=
for x in update locked; do sh garden/e2e/check.sh $x || failed="$failed $x"; done
if [ "${1:-}" = team ]; then
  blood build sync.service.main -o target/bin/sync-service
  sh garden/e2e/devices.sh "target/$APP_NAME.app" "target/phone/$APP_NAME.app" "$APP_ID" target/shots || failed="$failed team"
fi
# Not the benchmarks: they force other apps to quit, TextEdit among them. On a Mac nobody is using:
# checks plasma --only "launch to window"
checks plasma --list checks.toml --no-benchmarks --candidate "$(git rev-parse --short HEAD)" --json target/shots/plasma.json | tee target/shots/plasma.txt
! grep -q '^  FAIL ' target/shots/plasma.txt || failed="$failed plasma"
[ -z "$failed" ] || { echo "mac-checks: failed:$failed" >&2; exit 1; }
echo "mac-checks: ok"
