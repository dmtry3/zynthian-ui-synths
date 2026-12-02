# Archived Zynthian UI patches / Архив патчей Zynthian UI

All patches are disabled. Files are retained for review and rollback only.
Все патчи отключены. Файлы сохранены для просмотра и отката.

| File | Historical purpose |
| --- | --- |
| `03-zynaddsubfx-custom-widget.patch` | Connect the native ZynAddSubFX widget |

`apply_patches.sh` defaults to **check**, never apply. Explicit application is rejected.
`--revert` reverses only archived patches that pass a reverse applicability check.
It does not reset zynthian-ui or change patches from other repositories.

```bash
./patches/apply_patches.sh --check root@zynthian.local
./patches/apply_patches.sh --revert root@zynthian.local
# On Zynthian: add --local instead of a host.
```

Tomita loads LV2 widgets from `zyngui:widget` extension bundles. No UI patch is required.
