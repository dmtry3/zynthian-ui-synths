#!/bin/bash
# Draft catalog package, Widgets / UI Synths. License confirmation is pending.
# Requires the zynthian-packages shared library; no per-package installer logic.
source "${ZYNTHIAN_DIR:-/zynthian}/zynthian-packages/zynpackage_lib.sh"
PACKAGE_TYPE="lv2_widget"
GITHUB="dmtry3/zynthian-ui-synths"
VERSION=""
BUNDLE="ui-synths.zyngui.lv2"
zynpackage_main "$@"
