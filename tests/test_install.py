"""host/install.sh against a throwaway HOME: it never touches the real browser folders."""
import glob
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
INSTALL = os.path.join(HERE, "..", "host", "install.sh")
NAME = "com.ytclipper.host.json"


@unittest.skipIf(sys.platform == "win32", "install.sh is for macOS and Linux; Windows uses install.ps1")
class InstallScript(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = os.path.realpath(self.tmp.name)
        if sys.platform == "darwin":
            base = os.path.join(self.home, "Library", "Application Support")
            self.brave = os.path.join(base, "BraveSoftware", "Brave-Browser")
            self.chrome = os.path.join(base, "Google", "Chrome")
            self.edge = os.path.join(base, "Microsoft Edge")
        else:
            base = os.path.join(self.home, ".config")
            self.brave = os.path.join(base, "BraveSoftware", "Brave-Browser")
            self.chrome = os.path.join(base, "google-chrome")
            self.edge = os.path.join(base, "microsoft-edge")
        self.env = dict(os.environ, HOME=self.home, XDG_CONFIG_HOME=os.path.join(self.home, ".config"))

    def install(self):
        return subprocess.run(["sh", INSTALL], env=self.env, capture_output=True, text=True, check=True)

    def manifest(self, browser):
        return os.path.join(browser, "NativeMessagingHosts", NAME)

    def backups(self, browser):
        return sorted(glob.glob(self.manifest(browser) + ".bak-*"))

    def read(self, path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def test_writes_only_for_browsers_that_are_installed(self):
        os.makedirs(self.brave)
        os.makedirs(self.chrome)
        out = self.install()
        self.assertEqual(json.loads(self.read(self.manifest(self.brave)))["name"], "com.ytclipper.host")
        self.assertTrue(os.path.exists(self.manifest(self.chrome)))
        self.assertFalse(os.path.exists(self.edge), "a browser that is not installed gets no folder")
        self.assertEqual(self.backups(self.brave), [])
        self.assertEqual(out.stderr, "")

    def test_replacing_a_different_manifest_warns_and_keeps_a_copy(self):
        os.makedirs(os.path.join(self.brave, "NativeMessagingHosts"))
        old = '{"name": "com.ytclipper.host", "path": "/somewhere/else/clipper_host.py"}\n'
        with open(self.manifest(self.brave), "w", encoding="utf-8") as f:
            f.write(old)
        out = self.install()
        self.assertIn("WARNING", out.stderr)
        self.assertIn("/somewhere/else/clipper_host.py", out.stderr)
        backups = self.backups(self.brave)
        self.assertEqual(len(backups), 1)
        self.assertEqual(self.read(backups[0]), old)
        new = json.loads(self.read(self.manifest(self.brave)))
        self.assertTrue(new["path"].endswith("clipper_host.py"))
        self.assertNotEqual(new["path"], "/somewhere/else/clipper_host.py")

    def test_the_backup_is_not_picked_up_as_a_manifest(self):
        os.makedirs(os.path.join(self.brave, "NativeMessagingHosts"))
        with open(self.manifest(self.brave), "w", encoding="utf-8") as f:
            f.write("{}\n")
        self.install()
        self.assertFalse(self.backups(self.brave)[0].endswith(".json"))

    def test_running_it_again_changes_nothing_and_makes_no_backup(self):
        os.makedirs(self.brave)
        self.install()
        before = self.read(self.manifest(self.brave))
        mtime = os.stat(self.manifest(self.brave)).st_mtime_ns
        out = self.install()
        self.assertEqual(out.stderr, "")
        self.assertIn("already up to date", out.stdout)
        self.assertEqual(self.read(self.manifest(self.brave)), before)
        self.assertEqual(os.stat(self.manifest(self.brave)).st_mtime_ns, mtime)
        self.assertEqual(self.backups(self.brave), [])


if __name__ == "__main__":
    unittest.main()
