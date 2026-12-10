"""One real download through the host: 3 seconds of Big Buck Bunny (CC BY, Blender Foundation).

Needs yt-dlp, ffmpeg and node or deno. Run by CI, which may get blocked by YouTube.
"""
import json
import os
import struct
import subprocess
import sys

HOST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "host", "clipper_host.py")
os.makedirs(os.path.join(os.path.expanduser("~"), "Downloads"), exist_ok=True)
msg = json.dumps({"cmd": "clip", "videoId": "aqz-KE-bpKQ", "title": "ci", "start": 60, "end": 63}).encode()
proc = subprocess.Popen([sys.executable, HOST], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
proc.stdin.write(struct.pack("<I", len(msg)) + msg)
proc.stdin.flush()
last = None
while True:
    raw = proc.stdout.read(4)
    if len(raw) < 4:
        break
    last = json.loads(proc.stdout.read(struct.unpack("<I", raw)[0]))
    print(last, flush=True)
proc.stdin.close()
proc.wait()
if not last or last["type"] != "done":
    sys.exit("no file: " + json.dumps(last))
ffprobe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", last["path"]], capture_output=True, text=True)
duration = float(ffprobe.stdout.strip())
print("duration", duration)
if abs(duration - 3.0) > 0.15:
    sys.exit(f"expected 3.0 s, got {duration}")
