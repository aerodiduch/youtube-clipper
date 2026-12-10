"""Stands in for yt-dlp in the tests: prints ffmpeg-style progress and writes the file.

FAKE_SLEEP (seconds between progress lines) makes it slow enough to cancel.
FAKE_FAIL=1 makes it fail after writing a partial file.
FAKE_PID_FILE, if set, gets this process's pid.
"""
import os
import sys
import time

args = sys.argv[1:]
out = args[args.index("-o") + 1].replace("%(ext)s", "mp4").replace("%%", "%")
section = args[args.index("--download-sections") + 1]  # "*start-end"
start, end = (float(x) for x in section.lstrip("*").split("-"))
if os.environ.get("FAKE_PID_FILE"):
    with open(os.environ["FAKE_PID_FILE"], "w") as f:
        f.write(str(os.getpid()))
partial = out[:-4] + ".f137.mp4.part"
with open(partial, "w") as f:
    f.write("partial")
if os.environ.get("FAKE_FAIL"):
    print("ERROR: [youtube] fake failure", flush=True)
    sys.exit(1)
steps = 5
for i in range(1, steps + 1):
    time.sleep(float(os.environ.get("FAKE_SLEEP", "0.05")))
    done = (end - start) * i / steps
    print(f"frame=1 time=00:00:{done:05.2f} bitrate=1kbits/s", flush=True)
os.remove(partial)
with open(out, "w") as f:
    f.write("mp4")
