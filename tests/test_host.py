"""Drives the native messaging host over stdin/stdout, like the browser does."""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
HOST = os.path.join(HERE, "..", "host", "clipper_host.py")
WITH_FAKES = os.path.join(HERE, "host_with_fakes.py")


def frame(obj):
    data = json.dumps(obj).encode("utf-8")
    return struct.pack("<I", len(data)) + data


def read_frames(stream):
    frames = []
    while True:
        raw = stream.read(4)
        if len(raw) < 4:
            return frames
        (n,) = struct.unpack("<I", raw)
        frames.append(json.loads(stream.read(n).decode("utf-8")))


def alive(pid):
    if os.name == "nt":
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"],
                             capture_output=True, text=True).stdout
        return str(pid) in out
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


class HostTest(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()
        self.env = dict(os.environ, YTC_TEST_OUT=self.out)

    def tearDown(self):
        shutil.rmtree(self.out, ignore_errors=True)

    def run_host(self, msg, script=WITH_FAKES, close_after=None, **env):
        proc = subprocess.Popen([sys.executable, script], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, env=dict(self.env, **env))
        proc.stdin.write(frame(msg))
        proc.stdin.flush()
        if close_after is None:
            frames = read_frames(proc.stdout)
            proc.stdin.close()
        else:
            time.sleep(close_after)
            proc.stdin.close()  # what the browser does when the panel closes
            frames = read_frames(proc.stdout)
        proc.stdout.close()
        proc.wait(timeout=30)
        return proc.returncode, frames

    def clip(self, title="Big Buck Bunny", start=120, end=135):
        return {"cmd": "clip", "videoId": "aqz-KE-bpKQ", "title": title, "start": start, "end": end}

    def test_ping_real_host(self):
        code, frames = self.run_host({"cmd": "ping"}, script=HOST)
        self.assertEqual(code, 0)
        self.assertEqual(frames[0]["type"], "pong")
        self.assertIsInstance(frames[0]["missing"], list)

    def test_clip_writes_file_with_range_name(self):
        code, frames = self.run_host(self.clip())
        self.assertEqual(code, 0)
        done = frames[-1]
        self.assertEqual(done["type"], "done", frames)
        self.assertEqual(os.path.basename(done["path"]), "Big Buck Bunny (2m00s a 2m15s).mp4")
        self.assertTrue(os.path.exists(done["path"]))
        pcts = [f["pct"] for f in frames if f["type"] == "progress"]
        self.assertEqual(pcts, sorted(pcts))
        self.assertGreater(pcts[-1], 50)
        self.assertEqual([n for n in os.listdir(self.out) if n.endswith(".part")], [])

    def test_title_with_percent_and_bad_chars(self):
        code, frames = self.run_host(self.clip(title='100% real: a/b?"c"', start=0, end=4))
        self.assertEqual(frames[-1]["type"], "done", frames)
        self.assertEqual(os.path.basename(frames[-1]["path"]), "100% real a b c (0m00s a 0m04s).mp4")

    def test_second_clip_gets_new_name(self):
        self.run_host(self.clip())
        _, frames = self.run_host(self.clip())
        self.assertTrue(frames[-1]["path"].endswith("(2m00s a 2m15s) (2).mp4"))

    def test_cancel_stops_download_and_leaves_nothing(self):
        pid_file = os.path.join(self.out, "fake.pid")
        code, frames = self.run_host(self.clip(), close_after=1.5,
                                     FAKE_SLEEP="2", FAKE_PID_FILE=pid_file)
        self.assertNotIn("done", [f["type"] for f in frames])
        with open(pid_file) as f:
            pid = int(f.read())
        time.sleep(0.5)
        self.assertFalse(alive(pid), "yt-dlp kept running after the panel closed")
        leftovers = [n for n in os.listdir(self.out) if n not in ("fake.pid", "host.log")]
        self.assertEqual(leftovers, [])

    def test_failure_reports_error_and_removes_partials(self):
        _, frames = self.run_host(self.clip(), FAKE_FAIL="1")
        self.assertEqual(frames[-1]["type"], "error")
        self.assertIn("fake failure", frames[-1]["message"])
        self.assertEqual([n for n in os.listdir(self.out) if n != "host.log"], [])

    def test_rejects_bad_requests(self):
        for bad in ({"videoId": "aqz-KE-bpKQ\n"}, {"start": 10, "end": 5}, {"start": 0, "end": 4000}):
            msg = dict(self.clip(), **bad)
            _, frames = self.run_host(msg)
            self.assertEqual(frames, [{"type": "error", "message": "Pedido inválido"}], bad)

    def test_reveal_ignores_paths_outside_downloads(self):
        _, frames = self.run_host({"cmd": "reveal", "path": HOST})
        self.assertEqual(frames, [{"type": "ok"}])


if __name__ == "__main__":
    unittest.main()
