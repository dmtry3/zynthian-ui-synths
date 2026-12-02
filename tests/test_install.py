import importlib.util
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("installer", ROOT / "tools/install_bundle.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class InstallTests(unittest.TestCase):
    def migration_fixture(self, directory):
        source = directory / "source"
        shutil.copytree(ROOT / installer.BUNDLE, source)
        parent = directory / "widgets"
        old = parent / "aether-zyngui.lv2"
        old.mkdir(parents=True)
        manifest, widget = b"old manifest", b"old widget"
        (old / "manifest.ttl").write_bytes(manifest)
        (old / "zynthian_widget_aether.py").write_bytes(widget)
        record = {"bundle": old.name, "file": "zynthian_widget_aether.py",
                  "sha256": hashlib.sha256(widget).hexdigest(),
                  "manifest_sha256": hashlib.sha256(manifest).hexdigest()}
        (source / "legacy-widgets.json").write_text(json.dumps([record]))
        return source, old, parent / installer.BUNDLE, directory / "backups"

    def test_exact_legacy_widgets_are_preserved_outside_lv2_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, old, destination, backups = self.migration_fixture(Path(tmp))
            installer.install(source, destination, backups)
            self.assertFalse(old.exists())
            self.assertEqual(list(backups.glob("*/aether-zyngui.lv2/zynthian_widget_aether.py"))[0].read_bytes(), b"old widget")
            self.assertTrue((destination / "manifest.ttl").is_file())

    def test_modified_legacy_widget_stops_install_without_replacement(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, old, destination, backups = self.migration_fixture(Path(tmp))
            (old / "zynthian_widget_aether.py").write_text("user changes")
            with self.assertRaisesRegex(ValueError, "modified"):
                installer.install(source, destination, backups)
            self.assertEqual((old / "zynthian_widget_aether.py").read_text(), "user changes")
            self.assertFalse(destination.exists())
            self.assertFalse(backups.exists())

    def test_failed_legacy_move_restores_previous_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, old, destination, backups = self.migration_fixture(Path(tmp))
            destination.mkdir()
            (destination / "previous.txt").write_text("previous")
            original_rename = Path.rename
            def failing_rename(path, target):
                if path == old:
                    raise OSError("simulated legacy migration failure")
                return original_rename(path, target)
            with patch.object(Path, "rename", failing_rename), self.assertRaises(OSError):
                installer.install(source, destination, backups)
            self.assertEqual((destination / "previous.txt").read_text(), "previous")
            self.assertEqual((old / "zynthian_widget_aether.py").read_bytes(), b"old widget")

    def test_complete_install_update_stamp_and_scoped_uninstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            prefix = Path(tmp)
            host = prefix / "zynthian-ui/zyngine/zynthian_lv2.py"
            host.parent.mkdir(parents=True)
            host.write_text("def get_plugin_zyngui_widget(uri): pass\n")
            foreign = prefix / "zynthian-plugins/lv2-widgets/other.lv2/keep.txt"
            foreign.parent.mkdir(parents=True)
            foreign.write_text("keep")
            args = ["--zynthian-dir", tmp, "--config-dir", str(prefix / "config")]
            installer.main(["install"] + args)
            dest = prefix / "zynthian-plugins/lv2-widgets" / installer.BUNDLE
            self.assertTrue((dest / "manifest.ttl").is_file())
            self.assertEqual(len(list(dest.glob("zynthian_widget_*.py"))), 32)
            self.assertTrue((prefix / "config/lv2.stamp").is_file())
            (dest / "obsolete.py").write_text("old")
            installer.main(["install"] + args)
            self.assertFalse((dest / "obsolete.py").exists())
            installer.main(["uninstall"] + args)
            self.assertFalse(dest.exists())
            self.assertEqual(foreign.read_text(), "keep")

    def test_shared_runtime_update_invalidates_cached_widget_modules(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source"
            shutil.copytree(ROOT / installer.BUNDLE, source)
            widget = source / "zynthian_widget_surge_xt.py"
            os.utime(widget, (1000, 1000))
            destination = Path(tmp) / "widgets" / installer.BUNDLE
            installer.install(source, destination)
            self.assertNotEqual((destination / widget.name).stat().st_mtime_ns, widget.stat().st_mtime_ns)

    def test_failed_replacement_restores_previous_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / installer.BUNDLE
            dest.mkdir()
            (dest / "old.txt").write_text("previous")
            original_rename = Path.rename
            def failing_rename(path, target):
                if path.name == installer.BUNDLE and path.parent.name.startswith(".ui-synths-"):
                    raise OSError("simulated replacement failure")
                return original_rename(path, target)
            with patch.object(Path, "rename", failing_rename):
                with self.assertRaises(OSError):
                    installer.install(ROOT / installer.BUNDLE, dest)
            self.assertEqual((dest / "old.txt").read_text(), "previous")

    def test_old_host_is_rejected_without_writing_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                installer.main(["install", "--zynthian-dir", tmp])
            self.assertFalse((Path(tmp) / "zynthian-plugins").exists())

    def test_patch_application_is_disabled_at_both_entrypoints(self):
        for script, option in [("install.sh", "--with-patches"), ("patches/apply_patches.sh", "--apply")]:
            result = subprocess.run(["bash", str(ROOT / script), option], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("disabled", result.stderr)
        self.assertEqual(len(list((ROOT / "patches").glob("*.patch"))), 1)

    def test_patch_helper_is_read_only_by_default_and_can_revert(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            subprocess.run(["git", "init", "-q", tmp], check=True)
            target = directory / "zyngine/zynthian_engine_zynaddsubfx.py"
            target.parent.mkdir()
            # Use a pristine source excerpt matching archived patch #3.
            checkout = os.environ.get("TOMITA_UI_DIR")
            if not checkout:
                self.skipTest("TOMITA_UI_DIR not set for archived-patch rollback check")
            source = Path(checkout) / "zyngine/zynthian_engine_zynaddsubfx.py"
            target.write_bytes(source.read_bytes())
            archived = ROOT / "patches/03-zynaddsubfx-custom-widget.patch"
            subprocess.run(["git", "-C", tmp, "apply", str(archived)], check=True)
            applied = target.read_bytes()
            env = dict(os.environ, ZYNTHIAN_UI_DIR=tmp)
            helper = ["bash", str(ROOT / "patches/apply_patches.sh"), "--local"]
            subprocess.run(helper, env=env, check=True, capture_output=True)
            self.assertEqual(target.read_bytes(), applied)
            subprocess.run(helper + ["--revert"], env=env, check=True, capture_output=True)
            self.assertEqual(target.read_bytes(), source.read_bytes())
            self.assertTrue(archived.is_file())


if __name__ == "__main__":
    unittest.main()
