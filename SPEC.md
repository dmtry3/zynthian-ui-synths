# UI Synths — Tomita widget bundle

Case B of zynthian-lv2-plugin: touch workstation widgets for existing LV2 plugins.
The name, DSP, plugin URIs and controller symbols remain unchanged. This migration
was requested on 2026-12-01; all three UI patches must stay disabled and their
files must remain available.

## Identity and delivery

- One multi-plugin extension bundle: `ui-synths.zyngui.lv2` (32 UIs).
- No new plugin declarations, DSP binaries, native X11 UIs or dependencies.
- Widget modules retain their names and module-level `MULTI_INSTANCE = True`.
- The loader finds each class by the exact file stem, including the existing
  exported aliases for OB-Xf, TAL-Dub-3 and x42.
- Each UI has `zyngui:apiVersion 1`, a Python binary and an HTML help fragment.
- Source metadata: `widgets.json`; run `tools/update_metadata.py` after edits.
- Install to `zynthian-plugins/lv2-widgets`; update `lv2.stamp`; no service restart
  or engine database rebuild by default. Local, SSH and curl modes remain.
- Legacy native-engine ZynAddSubFX is retained in `legacy/` and excluded from
  installation. It is not the ZynAddSubFX LV2 plugin.

## Data, controls and interaction

Controllers are supplied by the existing plugins. Actual URI, port and host
controller metadata was read from the user's Tomita `314e5a05` instrument,
including URI-prefixed JUCE parameters. Input values are read from controllers;
changes go through `zctrl.set_value(..., send=True)`. Live telemetry comes only
from the engine's output control ports. Curves and simulated animations derived
from settings are illustrations, not measured audio; help pages distinguish them.
Existing ECO controls and level visualizations are retained from the original
workstation design. No new audio meters are added.

The full-height, tabbed workstation layout is intentional: it has interactive
sliders, 2D handles and module/bank selectors. Tab/bank changes keep the four
physical encoders bound to the corresponding controls. Drag and double-tap
behavior is preserved. As clarified by the user, the visible page list contains
only the compact workstation tabs: up to six per synth, with sub-banks and modules
rebinding the existing four encoders. Raw LV2 pages are not appended. All plugin
controllers remain intact; the original page map is retained internally only for
widget destruction/hot reload. An out-of-range old page index resets to zero.
This preserves the established workstation navigation instead of exposing the
plugin's full port-group page list. Host filter,
envelope and drawbar designations are preserved, so designated pages display
Zynthian's standard graphs. Port symbols and LV2 port groups are not modified.
Theme background, panel and text colors come from Zynthian; semantic tab accents
retain the existing workstation palette.

## Lifecycle and rendering

Use the unmodified host `update()` and its visibility checks / monitor polling.
Only `refresh_gui()` is throttled to approximately 16 Hz. There are no independent
polling loops or threads; the existing delayed page-list updates are single-shot.
The shared `RetainedCanvas` allocates primitive slots on first use and reuses them
on subsequent frames and tab visits. Unused slots are hidden. Identical frames
make no Canvas changes; changed frames send only changed coordinates and options.
Layout changes may allocate additional slots once. x42 widgets redraw at most
once per refresh. Surge's factory-FXP fallback runs only when attached/shown for
a changed preset; it does not scan or read preset files in `refresh_gui()`.

## Legacy migration and patches

The instrument already has 32 generated `<symbol>-zyngui.lv2` wrappers with the
old code. `legacy-widgets.json` records the exact Python and manifest hashes of
these known versions. Installation verifies them before changing the destination,
then preserves matching old bundles under `config/ui-synths-backups/`, outside
LV2_PATH. Modified wrappers cause an explicit stop; they are never overwritten.
A failed replacement restores the prior bundle and any migrated wrappers.
Uninstall removes only `ui-synths.zyngui.lv2`; backups remain available.

Patches are archived unchanged. Both entrypoints reject application. The patch
helper defaults to inspection and permits explicit reverse application only when
the patch matches. Widget installation/uninstallation never changes the UI repo.
The three archived patches were checked as inactive on the instrument.

## Available plugins

The input count includes hidden controls returned by the host. Output lists contain
only output control ports, never audio or atom ports.

| Plugin | URI | Input controls | Available monitors |
| --- | --- | --- | --- |
| Aether | `http://github.com/Dougal-s/Aether` | 47 |  |
| Argotlunar2 | `http://argotlunar.info/` | 39 | `lv2_latency` |
| Calf Crusher | `http://calf.sourceforge.net/plugins/Crusher` | 12 | `meter_inL`, `meter_inR`, `meter_outL`, `meter_outR`, `clip_inL`, `clip_inR`, `clip_outL`, `clip_outR` |
| Calf Multi Chorus | `http://calf.sourceforge.net/plugins/MultiChorus` | 16 | `meter_inL`, `meter_inR`, `meter_outL`, `meter_outR`, `clip_inL`, `clip_inR`, `clip_outL`, `clip_outR` |
| Calf Organ | `http://calf.sourceforge.net/plugins/Organ` | 125 |  |
| Calf Reverb | `http://calf.sourceforge.net/plugins/Reverb` | 12 | `meter_inL`, `meter_inR`, `clip_outL`, `meter_outL`, `meter_outR`, `clip_inL`, `clip_inR`, `clip_outR` |
| Calf Saturator | `http://calf.sourceforge.net/plugins/Saturator` | 15 | `meter_inL`, `meter_inR`, `meter_outL`, `meter_outR`, `clip_inL`, `clip_inR`, `clip_outL`, `clip_outR` |
| Calf Sidechain Compressor | `http://calf.sourceforge.net/plugins/SidechainCompressor` | 19 | `meter_in`, `meter_out`, `clip_in`, `clip_out`, `compression`, `f1_active`, `f2_active` |
| Calf Stereo Tools | `http://calf.sourceforge.net/plugins/StereoTools` | 19 | `meter_inL`, `meter_inR`, `meter_outL`, `meter_outR`, `clip_inL`, `clip_inR`, `clip_outL`, `clip_outR`, `meter_phase` |
| Calf Tape Simulator | `http://calf.sourceforge.net/plugins/TapeSimulator` | 10 | `meter_inL`, `meter_inR`, `meter_outL`, `meter_outR`, `clip_inL`, `clip_inR`, `clip_outL`, `clip_outR` |
| Calf Transient Designer | `http://calf.sourceforge.net/plugins/TransientDesigner` | 18 | `meter_inL`, `meter_inR`, `meter_outL`, `meter_outR`, `clip_inL`, `clip_inR`, `clip_outL`, `clip_outR` |
| CHOWTapeModel | `https://github.com/jatinchowdhury18/AnalogTapeModel` | 53 | `lv2_latency` |
| Dexed | `https://github.com/dcoredump/dexed.lv2` | 168 |  |
| Dragonfly Hall Reverb | `https://github.com/michaelwillis/dragonfly-reverb` | 18 |  |
| Dragonfly Plate Reverb | `urn:dragonfly:plate` | 9 |  |
| Dragonfly Room Reverb | `urn:dragonfly:room` | 17 |  |
| Luftikus | `https://code.google.com/p/lkjb-plugins/luftikus` | 12 |  |
| Monique | `https://surge-synthesizer.github.io/lv2/MoniqueMonosynth` | 113 | `latency` |
| Noize Mak3r | `http://kunz.corrupt.ch/products/tal-noisemaker` | 93 |  |
| OB-Xf | `urn:org.surge-synth-team.OB-Xf` | 104 | `latency` |
| RipplerX | `https://github.com/tiagolr/ripplerx` | 79 | `latency` |
| Shiroverb | `https://github.com/ninodewit/SHIRO-Plugins/plugins/shiroverb` | 8 |  |
| Surge XT | `https://surge-synthesizer.github.io/lv2/surge-xt` | 777 | `latency` |
| Tal-Dub-3 | `urn:juce:TalDub3` | 15 |  |
| Temper | `https://github.com/creativeintent/temper` | 8 |  |
| Vaporizer2 | `https://www.vast-dynamics.com/plugins/VASTvaporizer2` | 757 | `latency` |
| Vitalium | `urn:distrho:vitalium` | 773 |  |
| x42-comp - Dynamic Compressor Mono | `http://gareus.org/oss/lv2/darc#mono` | 7 | `gain_min`, `gain_max`, `rms` |
| x42-comp - Dynamic Compressor Stereo | `http://gareus.org/oss/lv2/darc#stereo` | 7 | `gain_min`, `gain_max`, `rms` |
| x42-dpl - Digital Peak Limiter Mono | `http://gareus.org/oss/lv2/dpl#mono` | 5 | `level`, `latency` |
| x42-dpl - Digital Peak Limiter Stereo | `http://gareus.org/oss/lv2/dpl#stereo` | 5 | `level`, `latency` |
| YK Chorus | `https://chrisarndt.de/plugins/ykchorus` | 4 |  |

## Validation and release status

Headless tests use a counting Tk backend and can use the actual Tomita base
class (`TOMITA_UI_DIR`). They cover all widgets and tab layouts, unchanged-frame
behavior, item reuse, compact page counts, sub-bank rebinding, host designations, x42 refresh counts, install
rollback and scoped uninstall. `UI_SYNTHS_PORTS` accepts the captured device JSON
for an additional test with real controller metadata.

A separate, temporary lilv world on the instrument checks discovery and help
resolution after simulating removal of the known legacy wrappers in that private
world. This does not install files or change the running UI, chains or audio.
Visual validation after an actual installation is still required.

The `package/` catalog entry is a draft. Author dmtry3 is taken from the repository
identity; license confirmation is pending (`NOASSERTION` is a placeholder for an
undeclared license, not a license grant). Its screenshot is the existing Surge XT
image, not a new screenshot of this migration. Confirm the license and add its
LICENSE text, refresh the screenshot on the instrument, then review the catalog
package before publishing. No catalog PR or release tag is requested in this task.
