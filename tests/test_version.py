import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

import service
import version_info
import install_assets
import page_fetch


ROOT = Path(__file__).resolve().parents[1]


class VersionTests(unittest.TestCase):
    def test_cli_and_lock_match_authoritative_project_version(self):
        expected = version_info.project_version()
        with tempfile.TemporaryDirectory() as folder:
            run = subprocess.run(
                [sys.executable, str(ROOT / "main.py"), "--version"],
                cwd=ROOT, capture_output=True, text=True, timeout=15,
                env={**os.environ, "KUZCO_HOME": folder})
        self.assertEqual(run.returncode, 0)
        self.assertEqual(run.stdout.strip(), f"Kuzco {expected}")
        lock = tomllib.loads((ROOT / "uv.lock").read_text())
        package = next(row for row in lock["package"] if row["name"] == "kuzco-local")
        self.assertEqual(package["version"], expected)

    def test_version_query_does_not_create_user_state(self):
        with tempfile.TemporaryDirectory() as folder:
            run = subprocess.run(
                [sys.executable, str(ROOT / "main.py"), "--version"],
                cwd=ROOT, capture_output=True, text=True, timeout=15,
                env={**os.environ, "KUZCO_HOME": folder})
            self.assertEqual(run.returncode, 0)
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_dependents_follow_changed_authoritative_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            metadata = Path(folder) / "pyproject.toml"
            metadata.write_text('[project]\nname="fixture"\nversion="9.8.7.dev6"\n')
            with patch.object(version_info, "PROJECT_METADATA", metadata):
                self.assertEqual(version_info.cli_version(), "Kuzco 9.8.7.dev6")
                self.assertEqual(version_info.native_bundle_versions(), {
                    "KuzcoVersion": "9.8.7.dev6",
                    "CFBundleShortVersionString": "9.8.7",
                    "CFBundleVersion": "9.8.7"})
                self.assertEqual(install_assets.user_agent(), "Kuzco-Setup/9.8.7.dev6")
                self.assertEqual(page_fetch.user_agent(),
                                 "Kuzco/9.8.7.dev6 (read-only page reader)")

    def test_outbound_product_identity_matches_authoritative_version(self):
        expected = version_info.project_version()
        self.assertEqual(install_assets.user_agent(), f"Kuzco-Setup/{expected}")
        self.assertEqual(page_fetch.user_agent(),
                         f"Kuzco/{expected} (read-only page reader)")

    def test_background_bundle_uses_authoritative_version(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); app = root / "Kuzco Background.app"; data = root / "data"
            (root / "native").mkdir()
            (root / "native/BackgroundLauncher.swift").write_text("// source")
            (root / "native/Indicator.swift").write_text("// indicator")
            (root / "assets").mkdir()
            (root / "assets/kuzco-menu-icon-statusbar.png").write_bytes(b"png")
            with patch.object(service, "ROOT", root), patch.object(service, "APP", app), \
                 patch("service.home", return_value=data), \
                 patch("service.asset", return_value=data / "assets/indicator"), \
                 patch("configuration.load", return_value={"port": 1234, "model": "model-id"}), \
                 patch("service.subprocess.run"):
                service.build()
            info = plistlib.loads((app / "Contents/Info.plist").read_bytes())
            expected = version_info.project_version()
            self.assertEqual(info["KuzcoVersion"], expected)
            self.assertEqual(info["CFBundleShortVersionString"], expected.split(".dev", 1)[0])

    def test_all_generated_native_bundles_use_version_source(self):
        for name in ("service.py", "maps_places.py", "calendar_read.py",
                     "reminders.py", "weather_location.py"):
            with self.subTest(name=name):
                source = (ROOT / name).read_text()
                self.assertIn("native_bundle_versions()", source)
                self.assertNotIn("'CFBundleVersion': '1'", source)

    def test_active_cli_has_no_obsolete_version_literal(self):
        self.assertNotIn("1.0.0rc1", (ROOT / "main.py").read_text())


if __name__ == "__main__":
    unittest.main()
