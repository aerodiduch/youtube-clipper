#!/bin/sh
# Registers the native messaging host for the Chromium browsers installed
# (Brave, Chrome, Chromium, Edge, Vivaldi) on macOS and Linux.
set -eu
HOST_NAME="com.ytclipper.host"
EXT_ID="cnkbfgkmgeiahmfncmnpkcpnpgbohdbh"   # fixed by "key" in extension/manifest.json
DIR="$(cd "$(dirname "$0")" && pwd)"
HOST="$DIR/clipper_host.py"
chmod +x "$HOST"

if [ "$(uname)" = "Darwin" ]; then
  S="$HOME/Library/Application Support"
  BROWSERS="$S/BraveSoftware/Brave-Browser
$S/Google/Chrome
$S/Chromium
$S/Microsoft Edge
$S/Vivaldi"
else
  C="${XDG_CONFIG_HOME:-$HOME/.config}"
  BROWSERS="$C/BraveSoftware/Brave-Browser
$C/google-chrome
$C/chromium
$C/microsoft-edge
$C/vivaldi"
fi

echo "$BROWSERS" | while IFS= read -r BASE; do
  [ -d "$BASE" ] || continue
  mkdir -p "$BASE/NativeMessagingHosts"
  cat > "$BASE/NativeMessagingHosts/$HOST_NAME.json" <<JSON
{
  "name": "$HOST_NAME",
  "description": "YouTube Clipper helper (yt-dlp + ffmpeg)",
  "path": "$HOST",
  "type": "stdio",
  "allowed_origins": ["chrome-extension://$EXT_ID/"]
}
JSON
  echo "OK: $BASE/NativeMessagingHosts/$HOST_NAME.json"
done
