"""Runs the real host with yt-dlp replaced by fake_tool.py and the output in a temp folder.

The test drives it over stdin/stdout exactly like the browser does.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "host"))
import clipper_host as host  # noqa: E402

host.OUT_DIR = os.environ["YTC_TEST_OUT"]
host.LOG_PATH = os.path.join(host.OUT_DIR, "host.log")
host.TOOLS = {"yt-dlp": "yt-dlp", "ffmpeg": "ffmpeg", "deno or node": "node"}
real_popen = subprocess.Popen


def fake_popen(cmd, **kwargs):
    if isinstance(cmd, list) and cmd[0] == "yt-dlp":
        cmd = [sys.executable, os.path.join(HERE, "fake_tool.py")] + cmd[1:]
    return real_popen(cmd, **kwargs)


host.subprocess.Popen = fake_popen
host.main()
