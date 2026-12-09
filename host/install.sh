#!/bin/sh
# Registers the native messaging host for Brave (and Chrome, if installed).
set -eu
HOST_NAME="com.ytclipper.host"
EXT_ID="cnkbfgkmgeiahmfncmnpkcpnpgbohdbh"   # fixed by "key" in extension/manifest.json
DIR="$(cd "$(dirname "$0")" && pwd)"
HOST="$DIR/clipper_host.py"
chmod +x "$HOST"

for BASE in \
  "$HOME/Library/Application Support/BraveSoftware/Brave-Browser" \
  "$HOME/Library/Application Support/Google/Chrome"; do
  [ -d "$BASE" ] || continue
  mkdir -p "$BASE/NativeMessagingHosts"
  cat > "$BASE/NativeMessagingHosts/$HOST_NAME.json" <<EOF
{
  "name": "$HOST_NAME",
  "description": "YouTube Clipper helper (yt-dlp + ffmpeg)",
  "path": "$HOST",
  "type": "stdio",
  "allowed_origins": ["chrome-extension://$EXT_ID/"]
}
EOF
  echo "OK: $BASE/NativeMessagingHosts/$HOST_NAME.json"
done
