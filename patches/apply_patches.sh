#!/usr/bin/env bash
set -euo pipefail
# Archived UI Synths patches: inspection and rollback only. Applying is disabled.
MODE=check
HOST="${ZYNTHIAN_HOST:-}"
FORCE_LOCAL=0
for arg in "$@"; do
    case "$arg" in
        --check) MODE=check ;;
        --revert|-R) MODE=revert ;;
        --apply|--with-patches|-p) echo 'Applying UI Synths patches is disabled; patch files are retained.' >&2; exit 2 ;;
        --local) FORCE_LOCAL=1 ;;
        -h|--help) echo 'Usage: apply_patches.sh [--check (default)|--revert] [--local | user@host]'; exit 0 ;;
        -*) echo "Unknown option: $arg" >&2; exit 2 ;;
        *) HOST="$arg" ;;
    esac
done
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ZYNTHIAN_REPO="${ZYNTHIAN_UI_DIR:-${ZYNTHIAN_DIR:-/zynthian}/zynthian-ui}"
IS_LOCAL=0
if [[ "$FORCE_LOCAL" == 1 || ( -z "$HOST" && -d "$ZYNTHIAN_REPO/.git" ) ]]; then IS_LOCAL=1; fi
HOST="${HOST:-root@zynthian.local}"
if [[ "$IS_LOCAL" == 1 ]]; then
    git -C "$ZYNTHIAN_REPO" rev-parse --git-dir >/dev/null
else
    ssh -o BatchMode=yes -o ConnectTimeout=8 "$HOST" 'test -d /zynthian/zynthian-ui/.git'
fi
for p in "$SCRIPT_DIR"/*.patch; do
    name="$(basename "$p")"
    if [[ "$IS_LOCAL" == 1 ]]; then
        if git -C "$ZYNTHIAN_REPO" apply --reverse --check "$p" 2>/dev/null; then
            if [[ "$MODE" == revert ]]; then
                git -C "$ZYNTHIAN_REPO" apply --reverse "$p"
                echo "[reverted] $name"
            else echo "[applied] $name"; fi
        else echo "[inactive / incompatible] $name"; fi
    else
        # Fixed path: a remote checkout uses the standard Zynthian directory.
        if ssh -o BatchMode=yes -o ConnectTimeout=8 "$HOST" 'cd /zynthian/zynthian-ui && git apply --reverse --check' < "$p" 2>/dev/null; then
            if [[ "$MODE" == revert ]]; then
                ssh -o BatchMode=yes -o ConnectTimeout=8 "$HOST" 'cd /zynthian/zynthian-ui && git apply --reverse' < "$p"
                echo "[reverted] $name"
            else echo "[applied] $name"; fi
        else echo "[inactive / incompatible] $name"; fi
    fi
done
