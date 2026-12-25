# UI Synths Migration Plan — COMPLETE (2026-12-24)

All widgets from `zynthian-ui-synths` have been migrated to `zyngui.zynthian_widget_touch.ZynthianTouchWidget` (with `short_bold_cuias = ("arrow_up", "arrow_down")` Zynthianic navigation) and extracted into standalone repositories in `~/projects/<name>.zyngui`:

## Bundle Projects (full plugin suites)
- `~/projects/calf.zyngui` — full Calf Studio Gear suite (51 LV2 plugins)
- `~/projects/dragonfly.zyngui` — full Dragonfly Reverb suite (4 LV2 plugins: Early Reflections, Hall, Plate, Room)
- `~/projects/x42.zyngui` — x42 DSP suite (14 LV2 plugins: Comp, DPL, EQ, Autotune, Whirl, IR Convolver)

## Standalone Synth Projects
- `~/projects/dexed.zyngui` (Dexed)
- `~/projects/surge_xt.zyngui` (Surge XT)
- `~/projects/ripplerx.zyngui` (RipplerX)
- `~/projects/monique.zyngui` (Monique)
- `~/projects/noize_mak3r.zyngui` (Noize Mak3r)
- `~/projects/ob_xf.zyngui` (OB-Xf)
- `~/projects/vaporizer2.zyngui` (Vaporizer2)
- `~/projects/vitalium.zyngui` (Vitalium)

## Standalone Effect Projects
- `~/projects/luftikus.zyngui` (Luftikus)
- `~/projects/aether.zyngui` (Aether)
- `~/projects/argotlunar2.zyngui` (Argotlunar2)
- `~/projects/chowtapemodel.zyngui` (CHOWTapeModel)
- `~/projects/shiroverb.zyngui` (Shiroverb)
- `~/projects/tal_dub_3.zyngui` (TAL-Dub-3)
- `~/projects/temper.zyngui` (Temper)
- `~/projects/yk_chorus.zyngui` (YK Chorus)

All 19 standalone `.zyngui.lv2` bundles are installed on Zynthian (`/zynthian/zynthian-plugins/lv2-widgets/`), and the obsolete monolithic `ui-synths.zyngui.lv2` bundle has been removed from Zynthian.
