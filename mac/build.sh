#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
test -x .venv-voice/bin/python || { echo 'Set up .venv-voice first.'; exit 1; }
dest="${1:-$HOME/Applications}/EDITH.app"
if [ -e "$dest" ] && [ "$(/usr/libexec/PlistBuddy -c 'Print CFBundleIdentifier' "$dest/Contents/Info.plist")" != 'local.edith.desktop' ]; then
 echo 'Another EDITH app exists here.'; exit 1
fi
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
mkdir -p "$build/EDITH.app/Contents/MacOS"
swiftc -parse-as-library mac/Main.swift mac/Learning.swift mac/Control.swift -o "$build/EDITH.app/Contents/MacOS/EDITH"
.venv-voice/bin/python - "$build" <<'PY'
import plistlib,sys,pathlib
p=pathlib.Path(sys.argv[1])/'EDITH.app/Contents/Info.plist'
p.write_bytes(plistlib.dumps(dict(CFBundleExecutable="EDITH", CFBundleName="EDITH",
 CFBundleIdentifier="local.edith.desktop", CFBundleVersion="11",CFBundleShortVersionString="0.9.1",
 CFBundlePackageType="APPL", NSPrincipalClass="NSApplication", NSHighResolutionCapable=True,
 NSMicrophoneUsageDescription="EDITH uses local speech recognition when you start dictation or Hey EDITH.",
 EdithRoot=str(pathlib.Path.cwd()))))
PY
codesign --force --sign - "$build/EDITH.app"
ditto "$build/EDITH.app" "$dest"
codesign --verify --strict "$dest"
echo "$dest"
