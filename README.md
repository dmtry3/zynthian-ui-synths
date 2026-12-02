# UI Synths (`zynthian-ui-synths`)

**🇬🇧 English** | **🇷🇺 [Русский](README.ru.md)**

Custom touch-first workstation widgets for **Zynthian** (V5 800×480 & touchscreens) with dynamic 4-encoder binding, authentic DSP scales, live visualizations, and Tomita widget bundles.

---

## Screenshots

| Surge XT | Dexed |
| :---: | :---: |
| ![Surge XT](screenshots/surge_xt.png) | ![Dexed](screenshots/dexed.png) |
| **RipplerX** | **Calf Multi Chorus** |
| ![RipplerX](screenshots/ripplerx.png) | ![Calf Multi Chorus](screenshots/calf_multi_chorus.png) |
| **Dragonfly Hall Reverb** | **Archived menu patch (disabled)** |
| ![Dragonfly Hall Reverb](screenshots/dragonfly_hall_reverb.png) | ![Menu Highlight](screenshots/menu_highlight_patch.png) |

---

## Key Features

- **Touch-First UX (800×480)**: Large touch targets (`≥ 34–44 px`), comfortable spacing, smooth full-screen drag, and **double-tap reset** on sliders and 2D pads.
- **2-Way 4-Encoder Sync**: Switching tabs, sub-banks, oscillators, filters, or FX modules instantly rebinds Zynthian's 4 physical encoders; turning encoders or switching pages keeps the UI in sync.
- **Authentic DSP Scales & Live Visualizers**: Real units (`Hz`/`kHz`, `ms`/`s`, `dB`, semitones, tempo divisions), live LV2 output metering where available, filter Bode curves, ADSR graphs, transfer curves, and oscilloscopes.
- **`ECO` CPU Tamer**: One-tap polyphony/oversampling cap for heavy synths on Raspberry Pi with clean restore of preset values.
- **Unified Design System**: Consistent dark Zynthian palette, color-coded tabs, and CPU-friendly `~16 FPS` dirty-checked updates with retained Canvas items.

---

## Included Synthesizers (9)

| Synth | Widget File | Highlights |
| --- | --- | --- |
| **Surge XT** | `zynthian_widget_surge_xt.py` | 6 tabs (`Macro`, `Osc`, `Filter`, `Env`, `LFO/Mod`, `Mix/FX`), Scene A/B, dual F1/F2 Bode curve, dynamic osc params, `ECO` tamer |
| **Monique** | `zynthian_widget_monique.py` | 6 tabs (`Morph`, `Osc/FM`, `Filter`, `Env/LFO`, `Arp/Seq`, `EQ/FX`), 4 morph faders + MFO, 3 parallel filters, 16-step seq, 7-band EQ |
| **Vitalium** | `zynthian_widget_vitalium.py` | 6 tabs (`Macro`, `Osc`, `Filter`, `Env`, `LFO`, `FX`), 3 oscs + sample, 3 filters (F1/F2/FX), 6 ENVs, 8 LFO/RND, 8 FX modules, `ECO` tamer |
| **Vaporizer2** | `zynthian_widget_vaporizer2.py` | 6 tabs (`Macro`, `Osc`, `Filter`, `Env`, `LFO/Arp`, `FX`), 16-slot Mod Matrix, 4× WT oscs + Sampler, 3× 62-model filters, 5 MSEGs, 3 FX busses, `ECO` tamer |
| **Dexed** | `zynthian_widget_dexed.py` | 6 tabs (`Algo`, `Osc`, `Env`, `Scale`, `LFO`, `Filter`), live 32-algorithm DX7 diagram, 6-OP mixer, 4-stage R1–4/L1–4 2D envelopes, `ECO` voice cap |
| **RipplerX** | `zynthian_widget_ripplerx.py` | 6 tabs (`Couple`, `Model`, `Body`, `Mallet`, `Noise`, `VelMod`), `A+B`/`A>B` signal flow, 12 acoustic models, 16 mallets, `ECO` partial cap |
| **Noize Mak3r** | `zynthian_widget_noize_mak3r.py` | 6 tabs (`Osc`, `Filter`, `Env`, `LFO`, `FX`, `Perf`), dual oscs + sub, 11 filter models, 2D ADSR + Free AD, 2 LFOs, Juno Chorus I/II + Reverb/Delay |
| **OB-Xf** | `zynthian_widget_ob-xf.py` | 6 tabs (`Osc`, `Filter`, `Env`, `LFO`, `Voices`, `Perf`), Oberheim dual VCOs + X-Mod, 2P morph + 4P/15 Xpander filters, 8-voice pan spread, `ECO` tamer |
| **Calf Organ** | `zynthian_widget_calf_organ.py` | 6 tabs (`Drawbars`, `Harmonic`, `Perc`, `Filter`, `Env`, `Vib/EQ`), 9 color-coded Hammond B3 drawbars + 4 registrations, 36 waveforms, FM perc, `ECO` voice cap |

---

## Included Audio Effects (23 widgets)

| Effect | Widget File(s) | Highlights |
| --- | --- | --- |
| **YK Chorus** | `zynthian_widget_yk_chorus.py` | Retro Juno-60 BBD Chorus buttons (`OFF` / `I` / `II` / `I+II`), live dual-LFO scope |
| **Calf Multi Chorus** | `zynthian_widget_calf_multi_chorus.py` | 3 tabs (`Chorus`, `Filter`, `I/O & Mix`), 8-voice phase LFO scope & dual bandpass 2D pads |
| **Aether** | `zynthian_widget_aether.py` | 4 tabs (`Mix & Space`, `Early`, `Late`, `EQ & Sat`), early taps + late tail + EQ curve |
| **Dragonfly Hall / Plate / Room** | `zynthian_widget_dragonfly_*_reverb.py` | Dedicated Hall, Plate, and Room reverb UIs with 2D `Size/Decay` pads, early taps & stereo width |
| **Calf Reverb** | `zynthian_widget_calf_reverb.py` | 3 tabs (`Space`, `EQ & Damp`, `Mix & I/O`), 6 room types, decay tail, EQ/damping & 2D Wet×Dry pad |
| **Shiroverb** | `zynthian_widget_shiroverb.py` | 2 tabs (`Shimmer`, `Space & Tone`), 1-tap pitch ratio pills (`-1 Oct`..`+1 Oct`), shimmer cascade visualizer |
| **Argotlunar2** | `zynthian_widget_argotlunar2.py` | 5 tabs (`Grains`, `Pitch`, `Filter`, `Env`, `Mix/Mod`) + `FREEZE`, live granular cloud |
| **TAL-Dub-3** | `zynthian_widget_tal-dub-3.py` | 3 tabs (`Delay`, `Filter`, `Dub Mix`) + `x2 L`/`x2 R`/`LIVE`, tempo-sync bar, echo tap timeline & feedback filter |
| **CHOWTapeModel** | `zynthian_widget_chowtapemodel.py` | 5 tabs (`Tape`, `Wow/Flt`, `Loss`, `Degrade`, `Tone/Comp`) + `ECO`, live B-H hysteresis loop & head-loss curve |
| **Calf Tape Simulator** | `zynthian_widget_calf_tape_simulator.py` | 3 tabs (`Tape`, `Filter`, `I/O`), animated reel-to-reel deck, head-bump curve & live stereo VU/clip meters |
| **Calf Saturator** | `zynthian_widget_calf_saturator.py` | 3 tabs (`Drive`, `Pre/Post`, `Tone & I/O`), live Tape↔Tube waveshaping transfer curve & Pre/Post EQ |
| **Calf Crusher** | `zynthian_widget_calf_crusher.py` | 3 tabs (`Crush`, `LFO`, `I/O & DC`), live quantized staircase bitcrusher scope |
| **Temper** | `zynthian_widget_temper.py` | 2 tabs (`Distort`, `Filter & Out`), live phase-distortion transfer curve & resonant filter 2D pad |
| **Luftikus** | `zynthian_widget_luftikus.py` | 2 tabs (`EQ Bands`, `Air & Master`), Maag EQ4 6-band draggable curve & dedicated 5-freq Air Band (`2.5`–`40 kHz`) |
| **Calf Sidechain Compressor** | `zynthian_widget_calf_sidechain_compressor.py` | 4 tabs (`Comp`, `Time`, `S/C EQ`, `S/C Route`) + `SC` Listen, live GR meter, Ducking Scope & dual-node S/C EQ |
| **Calf Transient Designer** | `zynthian_widget_calf_transient_designer.py` | 3 tabs (`Shape`, `Filter`, `I/O & Adv`) + `LISTEN`, dual 2D Attack/Release envelope & detector HP/LP filter |
| **Calf Stereo Tools** | `zynthian_widget_calf_stereo_tools.py` | 4 tabs (`Stereo`, `M/S`, `Matrix`, `I/O`), live goniometer vectorscope, 2D Mid/Side stage & 7-mode matrix |
| **x42-comp (Mono / Stereo)** | `zynthian_widget_x42-comp_-_dynamic_compressor_{mono,stereo}.py` | 2 tabs (`Comp`, `Time`) + `HOLD`, live LV2 RMS/Gain telemetry, DARC auto-makeup curve & rolling scope |
| **x42-dpl (Mono / Stereo)** | `zynthian_widget_x42-dpl_-_digital_peak_limiter_{mono,stereo}.py` | 2 tabs (`Limiter`, `Scope`) + `4x TRUE PEAK`, live brickwall ceiling curve, top-down GR meter & 2s peak scope |

---

## Installation (Tomita)

Requires Zynthian UI with `zyngui:widget` support (tested against Tomita `314e5a05`).
The bundle contains **32 LV2 widgets**, their HTML help and a shared Canvas runtime.
It extends existing plugins and does not install or change their DSP binaries.
Sources are in [`ui-synths.zyngui.lv2/`](ui-synths.zyngui.lv2/); plugin URI mappings are in
[`widgets.json`](widgets.json).

```bash
# On Zynthian, from a clone:
./install.sh --local

# From a computer, over SSH:
./install.sh root@zynthian.local

# Validate the bundle without installing:
./install.sh --check

# Remove only this widget bundle:
./install.sh root@zynthian.local --uninstall
```

For a direct download on Zynthian:

```bash
curl -fsSL https://raw.githubusercontent.com/dmtry3/zynthian-ui-synths/main/install.sh | bash
```

Installation copies the complete `ui-synths.zyngui.lv2` directory to
`/zynthian/zynthian-plugins/lv2-widgets/` and touches `lv2.stamp`.
Show the widget again to load an update; a service restart and engine database rebuild
are unnecessary. `--restart` remains available for an explicit restart.

The page list contains only the compact workstation tabs (up to six for each synth).
Bank and module selectors inside a tab rebind the same four encoders without
adding pages. All plugin controllers remain available to the widget. Standard
filter, envelope and drawbar pages keep Zynthian's built-in widgets. Canvas items
are retained between frames; only changed coordinates and options are sent to Tk.

## Archived patches and ZynAddSubFX

**All three patches in `patches/` are disabled and their files are retained.**
`--with-patches` and `patches/apply_patches.sh --apply` exit without making changes.
The patch helper defaults to a read-only check:

```bash
./install.sh --check-patches
./install.sh --revert-patches
# The helper also supports --local and an explicit SSH host.
```

Rollback only reverses an archived patch when its reverse check succeeds. It does
not reset the UI checkout or revert patches from other projects. Installing or
uninstalling widgets does not apply or revert any UI patch.

ZynAddSubFX's native-engine widget is preserved in [`legacy/`](legacy/), but is not
installed: its old integration required a UI patch. It is not interchangeable
with the separate ZynAddSubFX LV2 plugin. Old `widgets_user` copies are left intact;
Tomita's LV2 resolver does not use them.

Known old per-widget bundles are verified by SHA-256 and preserved in
`/zynthian/config/ui-synths-backups/` during migration. Modified copies stop the
installation. Backups are retained after uninstall.

## Development and validation

```bash
python3 tools/update_metadata.py  # after editing widgets.json
python3 -m unittest discover -s tests -v
# Optional: use an actual Tomita base class during the same headless tests:
TOMITA_UI_DIR=/path/to/zynthian-ui python3 -m unittest discover -s tests -v
```

Tests cover loading all 32 widgets, tab rendering, Canvas reuse, preservation of
compact page counts, sub-bank bindings, host designations, x42 refresh counts, install/update/uninstall and
rollback after a failed bundle replacement. They use a counting Tk backend and
complement visual testing on the instrument. See [`SPEC.md`](SPEC.md).
