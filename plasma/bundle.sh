#!/bin/sh
# Wraps a Mac program in an app bundle. usage: bundle.sh PROGRAM NAME IDENTIFIER OUT_DIR
set -eu
app="$4/$2.app"; rm -rf "$app"; mkdir -p "$app/Contents/MacOS"
cp "$1" "$app/Contents/MacOS/$2"
cat > "$app/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>$2</string><key>CFBundleExecutable</key><string>$2</string>
<key>CFBundleIdentifier</key><string>$3</string><key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>0.1.0</string><key>LSMinimumSystemVersion</key><string>26.0</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
P
codesign -s - --force "$app" 2>/dev/null
