#!/usr/bin/python3
"""Native messaging host for the YouTube Clipper extension.

Runs on macOS, Windows and Linux. On macOS the browser starts this process
with a minimal PATH (no Homebrew), so the tools are also looked up in the usual
install folders (see TOOLS). stdout carries only protocol frames:
a 4-byte little-endian length followed by UTF-8 JSON. Everything else goes to
the log file.
"""
import glob
import json
import os
import re
import shutil
import signal
import struct
import subprocess
import sys
import threading
import time

WINDOWS = os.name == "nt"
MAC = sys.platform == "darwin"
HOME = os.path.expanduser("~")
SEARCH_DIRS = [
    os.path.join(HOME, ".local", "bin"),
    "/opt/homebrew/bin",
    "/usr/local/bin",
    os.path.join(HOME, ".deno", "bin"),
    # winget puts its command-line tools here.
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Links"),
]


def find_tool(*names):
    for name in names:
        found = shutil.which(name)
        if found:
            return found
        for folder in SEARCH_DIRS:
            for candidate in (name, name + ".exe"):
                path = os.path.join(folder, candidate)
                if os.path.isfile(path) and os.access(path, os.X_OK):
                    return path
    return None


TOOLS = {
    "yt-dlp": find_tool("yt-dlp"),
    "ffmpeg": find_tool("ffmpeg"),
    # yt-dlp needs a JavaScript runtime for YouTube; it prefers deno.
    "deno or node": find_tool("deno", "node"),
}
OUT_DIR = os.path.join(HOME, "Downloads")
if MAC:
    LOG_PATH = os.path.join(HOME, "Library", "Logs", "youtube-clipper.log")
elif WINDOWS:
    LOG_PATH = os.path.join(os.environ.get("LOCALAPPDATA", HOME), "youtube-clipper", "youtube-clipper.log")
else:
    LOG_PATH = os.path.join(HOME, ".local", "state", "youtube-clipper.log")
# H.264 + AAC up to 1080p: plays in QuickTime, iPhone and WhatsApp.
FORMAT = (
    "bv*[vcodec^=avc1][height<=1080]+ba[ext=m4a]"
    "/b[vcodec^=avc1][height<=1080]"
    "/bv*[height<=1080]+ba/b"
)
TIME_RE = re.compile(rb"time=(\d+):(\d+):(\d+(?:\.\d+)?)")
VIDEO_ID_RE = re.compile(r"[A-Za-z0-9_-]{11}")


def log(*parts):
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(p) for p in parts) + "\n")


def read_message():
    raw = sys.stdin.buffer.read(4)
    if len(raw) < 4:
        return None
    (length,) = struct.unpack("<I", raw)
    return json.loads(sys.stdin.buffer.read(length).decode("utf-8"))


def send(obj):
    data = json.dumps(obj).encode("utf-8")
    sys.stdout.buffer.write(struct.pack("<I", len(data)) + data)
    sys.stdout.buffer.flush()


def fmt_time(seconds):
    total = int(max(0.0, seconds))
    h, rest = divmod(total, 3600)
    m, s = divmod(rest, 60)
    return f"{h}h{m:02d}m{s:02d}s" if h else f"{m}m{s:02d}s"


def safe_name(title):
    title = re.sub(r'[\\/:*?"<>|\x00-\x1f]', " ", title or "clip")
    title = re.sub(r"\s+", " ", title).strip(" .")
    return title[:120] or "clip"


def unique_path(base):
    path = base + ".mp4"
    n = 2
    while os.path.exists(path):
        path = f"{base} ({n}).mp4"
        n += 1
    return path


def remove_partials(out_path):
    # unique_path() picked a name nothing used, so every "<name>.*" is from this run.
    for path in glob.glob(glob.escape(out_path[:-4]) + ".*"):
        try:
            os.remove(path)
        except OSError as exc:
            log("could not remove", path, repr(exc))


def stop_tree(proc):
    if WINDOWS:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass


def reveal(path):
    if MAC:
        cmd = ["/usr/bin/open", "-R", path]
    elif WINDOWS:
        # explorer only parses /select with the quoted path glued to the comma.
        cmd = f'explorer /select,"{path}"'
    else:
        cmd = ["xdg-open", os.path.dirname(path)]
    subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def clip(msg):
    video_id = msg.get("videoId", "")
    start = float(msg["start"])
    end = float(msg["end"])
    if not VIDEO_ID_RE.fullmatch(video_id) or not (0 <= start < end) or end - start > 3600:
        send({"type": "error", "message": "Pedido inválido"})
        return
    duration = end - start
    base = os.path.join(
        OUT_DIR, f"{safe_name(msg.get('title'))} ({fmt_time(start)} a {fmt_time(end)})"
    )
    # yt-dlp writes the final name itself: a process started by the browser
    # may not be allowed to rename files inside ~/Downloads.
    out_path = unique_path(base)
    js = TOOLS["deno or node"]
    cmd = [
        TOOLS["yt-dlp"],
        "--ignore-config",
        "--js-runtimes", f"{os.path.basename(js)}:{js}",
        "--ffmpeg-location", TOOLS["ffmpeg"],
        "--no-playlist", "--newline",
        "-f", FORMAT,
        "--merge-output-format", "mp4",
        "--download-sections", f"*{start:.3f}-{end:.3f}",
        "--force-keyframes-at-cuts",
        # "%" in a title would be read as a yt-dlp template field.
        "-o", out_path[:-4].replace("%", "%%") + ".%(ext)s",
        f"https://www.youtube.com/watch?v={video_id}",
    ]
    log("clip", video_id, start, end, "->", out_path)
    send({"type": "progress", "pct": 0})
    t0 = time.time()
    # A process group of its own, so a cancel stops ffmpeg too.
    group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WINDOWS else {"start_new_session": True}
    proc = subprocess.Popen(
        cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, **group,
    )
    cancelled = threading.Event()

    def cancel_on_eof():
        # The browser closes our stdin when the panel closes or the tab navigates:
        # stop yt-dlp and ffmpeg instead of finishing a file nobody wants.
        # os.read, not sys.stdin: Python 3.9 aborts at exit with a reader thread on sys.stdin.
        if not os.read(0, 1):
            cancelled.set()
            stop_tree(proc)

    threading.Thread(target=cancel_on_eof, daemon=True).start()
    assert proc.stdout is not None
    fd = proc.stdout.fileno()
    tail = []
    last_pct = -1
    buf = b""
    while True:
        chunk = os.read(fd, 4096)
        if not chunk:
            break
        buf += chunk
        parts = re.split(rb"[\r\n]", buf)
        buf = parts.pop()
        for line in parts:
            if not line.strip():
                continue
            tail = (tail + [line.decode("utf-8", "replace")])[-30:]
            m = TIME_RE.search(line)
            if m:
                done = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
                pct = int(min(99, done / duration * 100))
                if pct > last_pct:
                    last_pct = pct
                    send({"type": "progress", "pct": pct})
    code = proc.wait()
    if cancelled.is_set() or code != 0 or not os.path.exists(out_path):
        remove_partials(out_path)
        if cancelled.is_set():
            log("cancelled", out_path)
            return
        log("yt-dlp failed", code, "\n".join(tail))
        err = next((l for l in reversed(tail) if "ERROR" in l), tail[-1] if tail else "")
        send({"type": "error", "message": err.strip()[:300] or f"yt-dlp terminó con código {code}"})
        return
    log("done", out_path, f"{time.time() - t0:.1f}s", "\n" + "\n".join(tail[-8:]))
    send({"type": "done", "path": out_path, "seconds": round(time.time() - t0, 1)})


def main():
    msg = read_message()
    if msg is None:
        return
    try:
        cmd = msg.get("cmd")
        missing = [name for name, path in TOOLS.items() if not path]
        if cmd == "ping":
            send({"type": "pong", "missing": missing})
        elif cmd == "clip" and missing:
            send({"type": "error", "message": "Falta instalar: " + ", ".join(missing)})
        elif cmd == "clip":
            clip(msg)
        elif cmd == "reveal":
            path = os.path.realpath(msg.get("path", ""))
            inside = os.path.normcase(path).startswith(os.path.normcase(os.path.realpath(OUT_DIR)) + os.sep)
            if inside and os.path.exists(path):
                reveal(path)
            send({"type": "ok"})
        else:
            send({"type": "error", "message": "Comando desconocido"})
    except Exception as exc:  # report instead of dying silently
        log("exception", repr(exc))
        send({"type": "error", "message": str(exc)[:300]})


if __name__ == "__main__":
    main()
