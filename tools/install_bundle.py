#!/usr/bin/env python3
"""Install the complete UI Synths widget extension bundle, without UI patches."""

import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

BUNDLE = "ui-synths.zyngui.lv2"
ROOT = Path(__file__).resolve().parents[1]


def validate(bundle):
    manifest = bundle / "manifest.ttl"
    if not manifest.is_file() or "zyngui:widget" not in manifest.read_text():
        raise ValueError(f"Not a widget extension bundle: {bundle}")
    for path in bundle.glob("*.py"):
        ast.parse(path.read_text(), filename=str(path))
    if not (bundle / "ui_synths_common.py").is_file():
        raise ValueError("Missing shared widget runtime")
    for path in bundle.glob("zynthian_widget_*.py"):
        if not path.with_suffix(".html").is_file():
            raise ValueError(f"Missing help for {path.name}")


def legacy_bundles(source, parent):
    """Recognize only the exact old UI Synths wrappers, never unrelated widgets."""
    records = json.loads((source / "legacy-widgets.json").read_text())
    found = []
    for record in records:
        candidate = parent / record["bundle"]
        if not candidate.exists() and not candidate.is_symlink():
            continue
        expected = {"manifest.ttl": record["manifest_sha256"], record["file"]: record["sha256"]}
        valid = not candidate.is_symlink() and candidate.is_dir()
        if valid:
            valid = all(path.name in {*expected, "__pycache__"} for path in candidate.iterdir())
        if valid:
            valid = all(not (candidate / name).is_symlink() and (candidate / name).is_file()
                        and hashlib.sha256((candidate / name).read_bytes()).hexdigest() == digest
                        for name, digest in expected.items())
        if not valid:
            raise ValueError(f"Legacy widget was modified; preserved without changes: {candidate}. "
                             "Move it outside LV2_PATH before installing UI Synths.")
        found.append(candidate)
    return found


def install(source, destination, backup_root=None):
    validate(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    old_widgets = legacy_bundles(source, destination.parent)
    if old_widgets and backup_root is None:
        raise ValueError("A backup directory is required to migrate legacy widgets")
    migration_backup = None
    if old_widgets:
        backup_root.mkdir(parents=True, exist_ok=True)
        migration_backup = Path(tempfile.mkdtemp(prefix="ui-synths-legacy-", dir=backup_root))
    with tempfile.TemporaryDirectory(prefix=".ui-synths-", dir=destination.parent) as tmp:
        staging = Path(tmp) / BUNDLE
        # Tomita caches each widget by its own mtime/size. Refresh those mtimes
        # even when only the shared runtime changed, so existing modules reload.
        shutil.copytree(source, staging, copy_function=shutil.copy,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        validate(staging)
        backup = Path(tmp) / "previous"
        if destination.is_symlink():
            raise ValueError(f"Refusing to replace a symlink: {destination}")
        if destination.exists():
            destination.rename(backup)
        migrated = []
        try:
            staging.rename(destination)
            for old_widget in old_widgets:
                old_widget.rename(migration_backup / old_widget.name)
                migrated.append(old_widget)
        except BaseException:
            for old_widget in reversed(migrated):
                (migration_backup / old_widget.name).rename(old_widget)
            if destination.exists():
                shutil.rmtree(destination)
            if backup.exists():
                backup.rename(destination)
            raise
    if migration_backup:
        print(f"Preserved {len(old_widgets)} legacy widget bundles in {migration_backup}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "uninstall", "check"))
    parser.add_argument("--zynthian-dir", type=Path, default=Path(os.environ.get("ZYNTHIAN_DIR", "/zynthian")))
    parser.add_argument("--ui-dir", type=Path)
    parser.add_argument("--config-dir", type=Path)
    args = parser.parse_args(argv)
    ui = args.ui_dir or args.zynthian_dir / "zynthian-ui"
    config = args.config_dir or Path(os.environ.get("ZYNTHIAN_CONFIG_DIR", str(args.zynthian_dir / "config")))
    destination = args.zynthian_dir / "zynthian-plugins" / "lv2-widgets" / BUNDLE
    if args.action == "check":
        validate(ROOT / BUNDLE)
        print(f"Validated {BUNDLE}; target: {destination}")
        return
    if args.action == "install":
        host_api = ui / "zyngine" / "zynthian_lv2.py"
        if not host_api.is_file() or "def get_plugin_zyngui_widget(" not in host_api.read_text():
            raise ValueError("Tomita with zyngui:widget support is required; update Zynthian first")
        install(ROOT / BUNDLE, destination, config / "ui-synths-backups")
        print(f"Installed {destination}")
    elif destination.is_symlink():
        raise ValueError(f"Refusing to remove a symlink: {destination}")
    elif destination.exists():
        shutil.rmtree(destination)
        print(f"Removed {destination}")
    config.mkdir(parents=True, exist_ok=True)
    (config / "lv2.stamp").touch()
    print("Show the widget again to reload. No UI restart or engine database rebuild is needed.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
