#!/usr/bin/env bash
set -euo pipefail

# UI Synths / Tomita: install the complete 32-widget zyngui:widget LV2 bundle.
REPO_SLUG="${ZYNTHIAN_UI_SYNTHS_REPO:-dmtry3/zynthian-ui-synths}"
REPO_BRANCH="${ZYNTHIAN_UI_SYNTHS_BRANCH:-main}"
ZYNTHIAN_ROOT="${ZYNTHIAN_DIR:-/zynthian}"
HOST="${ZYNTHIAN_HOST:-}"
ACTION=install
FORCE_LOCAL=0
RESTART_UI=0
TMP_DIR=""
cleanup() {
    if [[ -n "$TMP_DIR" && -d "$TMP_DIR" ]]; then rm -rf -- "$TMP_DIR"; fi
}
trap cleanup EXIT
usage() {
    cat <<EOF
UI Synths / Tomita installer (32 LV2 widgets, no UI patches)
Usage: install.sh [--local | user@host] [OPTIONS]
  --uninstall       Remove only ui-synths.zyngui.lv2
  --check           Validate the source bundle locally; do not install
  --restart         Explicitly restart zynthian after install/uninstall
  --host HOST       Remote SSH target (default: root@zynthian.local)
  --local           Install on this machine
  --branch REF      GitHub branch or tag when downloading (default: $REPO_BRANCH)
  -h, --help        Show help
Default target: $ZYNTHIAN_ROOT/zynthian-plugins/lv2-widgets/ui-synths.zyngui.lv2
Widget updates are hot-reloaded when shown again. No restart is required.
EOF
}
while [[ $# -gt 0 ]]; do
    case "$1" in
        --uninstall|-u) ACTION=uninstall ;;
        --check) ACTION=check ;;
        --restart|-r) RESTART_UI=1 ;;
        --local) FORCE_LOCAL=1 ;;
        --host|--branch)
            option="$1"; shift
            [[ $# -gt 0 ]] || { echo "$option requires a value" >&2; exit 2; }
            if [[ "$option" == --host ]]; then HOST="$1"; else REPO_BRANCH="$1"; fi ;;
        -h|--help) usage; exit 0 ;;
        -*) echo "Unknown option: $1" >&2; exit 2 ;;
        *) HOST="$1" ;;
    esac
    shift
done
SRC_DIR=""
if [[ -n "${BASH_SOURCE[0]:-}" && -f "${BASH_SOURCE[0]}" ]]; then
    candidate="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    if [[ -d "$candidate/ui-synths.zyngui.lv2" ]]; then SRC_DIR="$candidate"; fi
fi
if [[ -z "$SRC_DIR" ]]; then
    TMP_DIR="$(mktemp -d)"
    url="https://github.com/${REPO_SLUG}/archive/${REPO_BRANCH}.tar.gz"
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$url" | tar -xz -C "$TMP_DIR" --strip-components=1
    else
        wget -qO- "$url" | tar -xz -C "$TMP_DIR" --strip-components=1
    fi
    SRC_DIR="$TMP_DIR"
fi
IS_LOCAL=0
if [[ "$FORCE_LOCAL" == 1 || ( -z "$HOST" && -d "$ZYNTHIAN_ROOT/zynthian-ui/zyngui" ) ]]; then IS_LOCAL=1; fi
HOST="${HOST:-root@zynthian.local}"
case "$ACTION" in
    check) python3 "$SRC_DIR/tools/install_bundle.py" check; exit 0 ;;
    *)
        if [[ "$IS_LOCAL" == 1 ]]; then
            python3 "$SRC_DIR/tools/install_bundle.py" "$ACTION"
        else
            python3 "$SRC_DIR/tools/deploy.py" "$HOST" "$ACTION"
        fi ;;
esac
if [[ "$RESTART_UI" == 1 ]]; then
    if [[ "$IS_LOCAL" == 1 ]]; then systemctl restart zynthian
    else ssh -o BatchMode=yes -o ConnectTimeout=8 "$HOST" systemctl restart zynthian; fi
fi
