#!/usr/bin/env python3
"""Transport the bundle installer over SSH; never install or apply UI patches."""

import argparse
from pathlib import Path
import shlex
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host")
    parser.add_argument("action", choices=("install", "uninstall"))
    args = parser.parse_args()
    if args.host.startswith("-"):
        parser.error("Invalid SSH host")
    ssh = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", args.host]
    remote = subprocess.check_output(ssh + ["mktemp -d /tmp/ui-synths.XXXXXXXX"], text=True).strip()
    if not remote.startswith("/tmp/ui-synths.") or "\n" in remote:
        raise SystemExit("Unexpected remote temporary path")
    try:
        with tempfile.TemporaryFile() as archive:
            with tarfile.open(fileobj=archive, mode="w") as tar:
                for name in ("ui-synths.zyngui.lv2", "tools/install_bundle.py"):
                    tar.add(ROOT / name, arcname=name, filter=lambda entry: None if "__pycache__" in entry.name or entry.name.endswith(".pyc") else entry)
            archive.seek(0)
            subprocess.run(ssh + [shlex.join(["tar", "-xf", "-", "-C", remote])], stdin=archive, check=True)
        subprocess.run(ssh + [shlex.join(["python3", remote + "/tools/install_bundle.py", args.action])], check=True)
    finally:
        subprocess.run(ssh + [shlex.join(["rm", "-rf", "--", remote])], check=False)


if __name__ == "__main__":
    main()
