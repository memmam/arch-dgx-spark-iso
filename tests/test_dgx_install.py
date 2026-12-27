import contextlib
import io
import json
from pathlib import Path
import runpy
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "airootfs"
LIVE = ROOT / "root"
DGX = runpy.run_path(str(ROOT / "usr/local/bin/dgx-install"))
FOUR, LARGE = DGX["BASE"], DGX["LARGE"]


class TestInstaller(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)

    def bundle(self, names):
        with tarfile.open(self.repo / "dgx-spark.db.tar.gz", "w:gz") as db:
            for name, version in names.items():
                filename = f"{name}-{version}-aarch64.pkg.tar.xz"
                (self.repo / filename).touch()
                data = f"%NAME%\n{name}\n\n%VERSION%\n{version}\n\n%FILENAME%\n{filename}\n".encode()
                item = tarfile.TarInfo(f"{name}-{version}/desc")
                item.size = len(data)
                db.addfile(item, io.BytesIO(data))

    def launch(self, *options, answer=None):
        self.config = None
        def fake_installer(cmd):
            self.assertEqual(cmd[:2], ["archinstall", "--config"])
            self.assertEqual(cmd[3:], ["--plugin", str(LIVE / "dgx-hooks.py")])
            self.config = json.loads(Path(cmd[2]).read_text())
            return 7

        main = DGX["main"]
        with (
            patch.dict(main.__globals__, LIVE=LIVE, REPO=self.repo),
            patch.object(sys, "argv", ["dgx-install", *options]),
            patch("builtins.input", side_effect=[] if answer is None else [answer]),
            patch("subprocess.call", side_effect=fake_installer),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            return main()

    def test_default_and_flags(self):
        self.bundle({k + s: "1-1" for k in (FOUR, LARGE) for s in ("", "-headers")})
        for flag, answer, kernels in [
            ([], "", [FOUR]), ([], "y", [FOUR, LARGE]),
            (["--4k"], None, [FOUR]), (["--64k"], None, [FOUR, LARGE])
        ]:
            with self.subTest(flag=flag, answer=answer):
                self.assertEqual(self.launch(*flag, answer=answer), 7)
                self.assertEqual(self.config["kernels"], kernels)
                self.assertEqual([p for p in self.config["packages"] if p.endswith("-headers")],
                                 [k + "-headers" for k in kernels])
                self.assertIn("nvidia-open-dkms", self.config["packages"])
        self.assertEqual(self.launch("--check", "--64k"), 0)
        self.assertIsNone(self.config)

    def test_missing_or_mismatched_packages_stop_before_archinstall(self):
        entries = {FOUR: "1", FOUR + "-headers": "1"}
        self.bundle(entries)
        self.assertEqual(self.launch("--4k", "--check"), 0)
        with self.assertRaisesRegex(SystemExit, LARGE):
            self.launch("--64k")
        self.assertIsNone(self.config)
        entries.update({LARGE: "1", LARGE + "-headers": "2"})
        self.bundle(entries)
        with self.assertRaisesRegex(SystemExit, "mismatch"):
            self.launch("--64k")
        entries[LARGE + "-headers"] = "1"
        self.bundle(entries)
        (self.repo / f"{LARGE}-1-aarch64.pkg.tar.xz").unlink()
        with self.assertRaisesRegex(SystemExit, LARGE):
            self.launch("--64k")
        self.assertIsNone(self.config)

    def test_plugin_copies_helpers_into_target(self):
        plugin = runpy.run_path(str(LIVE / "dgx-hooks.py"))["Plugin"]()
        plugin.on_install(SimpleNamespace(target=self.repo))
        for name in ("install-limine.sh", "limine-mkconfig", "90-limine.hook"):
            self.assertEqual((self.repo / "root/limine-hooks" / name).read_bytes(),
                             (LIVE / "limine-hooks" / name).read_bytes())
