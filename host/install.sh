#!/bin/sh
# Registers the native messaging host for the Chromium browsers installed
# (Brave, Chrome, Chromium, Edge, Vivaldi) on macOS and Linux.
#
# A manifest that already exists and differs (for example from another copy of this
# repo) is not replaced silently: the installer says so and keeps a copy next to it,
# named com.ytclipper.host.json.bak-<date>. Running it again with nothing to change
# touches nothing.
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

MANIFEST="$(cat <<JSON
{
  "name": "$HOST_NAME",
  "description": "YouTube Clipper helper (yt-dlp + ffmpeg)",
  "path": "$HOST",
  "type": "stdio",
  "allowed_origins": ["chrome-extension://$EXT_ID/"]
}
JSON
)"
STAMP="$(date +%Y%m%d-%H%M%S)"

echo "$BROWSERS" | while IFS= read -r BASE; do
  [ -d "$BASE" ] || continue
  FILE="$BASE/NativeMessagingHosts/$HOST_NAME.json"
  mkdir -p "$BASE/NativeMessagingHosts"
  if [ -e "$FILE" ]; then
    if printf '%s\n' "$MANIFEST" | cmp -s - "$FILE"; then
      echo "OK: $FILE (already up to date)"
      continue
    fi
    BACKUP="$FILE.bak-$STAMP"
    OLD_PATH="$(grep -o '"path": *"[^"]*"' "$FILE" | head -n 1 | sed 's/^"path": *"//; s/"$//' || true)"
    echo "WARNING: $FILE already exists and differs (path: ${OLD_PATH:-unknown}). Saving a copy to $BACKUP before replacing it." >&2
    cp -p "$FILE" "$BACKUP"
  fi
  printf '%s\n' "$MANIFEST" > "$FILE"
  echo "OK: $FILE"
done
