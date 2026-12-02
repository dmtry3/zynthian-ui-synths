#!/usr/bin/python3
# -*- coding: utf-8 -*-
# ******************************************************************************
# ZynAddSubFX Workstation Widget for Zynthian (V5 800x480 & touchscreens)
# Part of UI Synths (zynthian-ui-synths)
#
# Replaces ZynAddSubFX's 11 raw controller pages with 6 dynamic workstation
# tabs + compact sub-banks mapped 1-to-1 to Zynthian's 4 physical encoders:
#   Main | Osc | Filter | Env | LFO/Mod | FX/Voice
#
# Deep synthesis parameters (ADSynth, SUBSynth, PADSynth, Global Filter,
# Amp/Filter/Freq ADSR Envelopes, Amp/Filter LFOs, Part FX) are bound via
# ZynAddSubFX's native OSC API (/part{i}/...) through zynthian_controller so
# both touchscreen and the 4 physical encoders work seamlessly.
# ******************************************************************************

import logging
import math
import re
import time
import tkinter
import tkinter.font

from zyngui import zynthian_gui_config
from zyngui import zynthian_widget_base

try:
    from zyngine.zynthian_controller import zynthian_controller as _ZynthianController
except Exception:
    try:
        from zyngine import zynthian_controller as _ZynthianController
    except Exception:
        _ZynthianController = None

MULTI_INSTANCE = True
UPDATE_PERIOD = 0.06
DOUBLE_TAP_S = 0.35

COL_BG = zynthian_gui_config.color_bg
COL_PANEL = getattr(zynthian_gui_config, "color_panel_bg", "#1b1c22") or "#1b1c22"
COL_PANEL_HI = getattr(zynthian_gui_config, "color_panel_hl", "#252730") or "#252730"
COL_BORDER = getattr(zynthian_gui_config, "color_off", "#333644") or "#333644"
COL_TEXT = zynthian_gui_config.color_tx
COL_DIM = getattr(zynthian_gui_config, "color_tx_off", "#808496") or "#808496"
# Guaranteed contrast against COL_PANEL and COL_BORDER
COL_TRACK = "#12141b" if str(COL_PANEL).lower() != "#12141b" else "#282a36"
COL_GRID = "#262833" if str(COL_BORDER).lower() != "#262833" else "#1f222c"

TABS = ["Main", "Osc", "Filter", "Env", "LFO/Mod", "FX/Voice"]
TAB_ACCENTS = {
    "Main":     "#4dabf7",  # blue
    "Osc":      "#cc5de8",  # violet
    "Filter":   "#ff922b",  # orange
    "Env":      "#51cf66",  # green
    "LFO/Mod":  "#ffd43b",  # yellow
    "FX/Voice": "#ff6b6b",  # coral
}

FLT_TYPES = ["LP2", "HP2", "LP1", "HP1", "BP", "Notch", "Peak", "LoSh", "HiSh"]
LFO_TYPES = ["Sine", "Tri", "Sqr", "RUp", "RDn", "Exp1", "Exp2"]
FX_TYPES = ["Off", "Reverb", "Echo", "Chorus", "Phaser", "AliWah", "Dist", "EQ", "DynFlt"]

# Deep ZynAddSubFX OSC parameters: key -> (osc_suffix, label, default, vmin, vmax, is_float, labels)
OSC_SYNTH_DEFS = {
    # Engine toggles
    "osc_add_on":    ("kit0/Padenabled", "ADD", 1, 0, 1, False, ["OFF", "ON"]),
    "osc_sub_on":    ("kit0/Psubenabled", "SUB", 0, 0, 1, False, ["OFF", "ON"]),
    "osc_pad_on":    ("kit0/Ppadenabled", "PAD", 0, 0, 1, False, ["OFF", "ON"]),
    # ADSynth Global
    "ad_detune":     ("kit0/adpars/GlobalPar/PDetune", "AD Detun", 8192, 0, 16383, False, None),
    "ad_volume":     ("kit0/adpars/GlobalPar/PVolume", "AD Vol", 90, 0, 127, False, None),
    "ad_punch":      ("kit0/adpars/GlobalPar/PPunchStrength", "Punch", 0, 0, 127, False, None),
    "ad_stereo":     ("kit0/adpars/GlobalPar/PStereo", "Stereo", 1, 0, 1, False, ["Mono", "Stereo"]),
    # SUBSynth
    "sub_volume":    ("kit0/subpars/PVolume", "SUB Vol", 96, 0, 127, False, None),
    "sub_bw":        ("kit0/subpars/Pbandwidth", "SUB BW", 40, 0, 127, False, None),
    "sub_stages":    ("kit0/subpars/Pnumstages", "Stages", 1, 1, 5, False, None),
    "sub_spread":    ("kit0/subpars/POvertoneSpread.par1", "Spread", 0, 0, 255, False, None),
    # ADSynth Global Filter
    "ad_flt_freq":   ("kit0/adpars/GlobalPar/GlobalFilter/Pfreq", "AD Cut", 94, 0, 127, False, None),
    "ad_flt_q":      ("kit0/adpars/GlobalPar/GlobalFilter/Pq", "AD Q", 40, 0, 127, False, None),
    "ad_flt_type":   ("kit0/adpars/GlobalPar/GlobalFilter/Ptype", "Flt Type", 0, 0, 8, False, FLT_TYPES),
    "ad_flt_stages": ("kit0/adpars/GlobalPar/GlobalFilter/Pstages", "Stages", 0, 0, 4, False, ["1x", "2x", "3x", "4x", "5x"]),
    # Envelopes (Amp / Filter / Freq)
    "env_amp_a":     ("kit0/adpars/GlobalPar/AmpEnvelope/PA_dt", "Attack", 0, 0, 127, False, None),
    "env_amp_d":     ("kit0/adpars/GlobalPar/AmpEnvelope/PD_dt", "Decay", 40, 0, 127, False, None),
    "env_amp_s":     ("kit0/adpars/GlobalPar/AmpEnvelope/PS_val", "Sustain", 127, 0, 127, False, None),
    "env_amp_r":     ("kit0/adpars/GlobalPar/AmpEnvelope/PR_dt", "Release", 25, 0, 127, False, None),
    "env_flt_a":     ("kit0/adpars/GlobalPar/FilterEnvelope/PA_dt", "Attack", 40, 0, 127, False, None),
    "env_flt_d":     ("kit0/adpars/GlobalPar/FilterEnvelope/PD_dt", "Decay", 70, 0, 127, False, None),
    "env_flt_s":     ("kit0/adpars/GlobalPar/FilterEnvelope/PS_val", "Sustain", 64, 0, 127, False, None),
    "env_flt_r":     ("kit0/adpars/GlobalPar/FilterEnvelope/PR_dt", "Release", 60, 0, 127, False, None),
    "env_frq_a":     ("kit0/adpars/GlobalPar/FreqEnvelope/PA_dt", "Attack", 50, 0, 127, False, None),
    "env_frq_d":     ("kit0/adpars/GlobalPar/FreqEnvelope/PD_dt", "Decay", 60, 0, 127, False, None),
    "env_frq_s":     ("kit0/adpars/GlobalPar/FreqEnvelope/PS_val", "Sustain", 64, 0, 127, False, None),
    "env_frq_r":     ("kit0/adpars/GlobalPar/FreqEnvelope/PR_dt", "Release", 60, 0, 127, False, None),
    # LFOs (Amp / Filter)
    "lfo_amp_frq":   ("kit0/adpars/GlobalPar/AmpLfo/Pfreq", "LFO Frq", 0.30, 0.0, 1.0, True, None),
    "lfo_amp_int":   ("kit0/adpars/GlobalPar/AmpLfo/Pintensity", "LFO Dep", 0, 0, 127, False, None),
    "lfo_amp_typ":   ("kit0/adpars/GlobalPar/AmpLfo/PLFOtype", "Shape", 0, 0, 6, False, LFO_TYPES),
    "lfo_amp_dly":   ("kit0/adpars/GlobalPar/AmpLfo/Pdelay", "Delay", 0, 0, 127, False, None),
    "lfo_flt_frq":   ("kit0/adpars/GlobalPar/FilterLfo/Pfreq", "LFO Frq", 0.35, 0.0, 1.0, True, None),
    "lfo_flt_int":   ("kit0/adpars/GlobalPar/FilterLfo/Pintensity", "LFO Dep", 0, 0, 127, False, None),
    "lfo_flt_typ":   ("kit0/adpars/GlobalPar/FilterLfo/PLFOtype", "Shape", 0, 0, 6, False, LFO_TYPES),
    "lfo_flt_dly":   ("kit0/adpars/GlobalPar/FilterLfo/Pdelay", "Delay", 0, 0, 127, False, None),
    # Part FX Slot 0
    "pfx_type":      ("partefx0/efftype", "FX Type", 0, 0, 8, False, FX_TYPES),
    "pfx_p0":        ("partefx0/parameter0", "FX Mix", 64, 0, 127, False, None),
    "pfx_p1":        ("partefx0/parameter1", "FX P1", 64, 0, 127, False, None),
    "pfx_p2":        ("partefx0/parameter2", "FX P2", 64, 0, 127, False, None),
}


def _norm_key(name):
    return re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")


class _FallbackOscCtrl:
    """Lightweight OSC controller fallback used when zynthian_controller is unavailable."""

    def __init__(self, engine, symbol, short_name, osc_path, default, vmin, vmax, is_float=False, labels=None):
        self.engine = engine
        self.symbol = symbol
        self.name = short_name
        self.short_name = short_name
        self.osc_path = osc_path
        self.value = default
        self.value_default = default
        self.value_min = vmin
        self.value_max = vmax
        self.is_integer = not is_float
        self.is_toggle = (vmin == 0 and vmax == 1 and not is_float)
        self.labels = labels
        self.ticks = list(range(len(labels))) if labels else None

    def get_value(self):
        return self.value

    def set_value(self, val, send=True):
        v = max(self.value_min, min(self.value_max, float(val)))
        if self.is_integer:
            v = int(round(v))
        self.value = v
        if send and self.engine is not None:
            srv = getattr(self.engine, "osc_server", None)
            tgt = getattr(self.engine, "osc_target", None)
            if srv is not None and tgt is not None:
                try:
                    srv.send(tgt, self.osc_path, v)
                except Exception as e:
                    logging.debug(f"ZynAddSubFX OSC send error ({self.osc_path}): {e}")

    def reset_value(self):
        self.set_value(self.value_default, send=True)

    def get_value2label(self):
        if self.labels:
            idx = max(0, min(len(self.labels) - 1, int(round(self.value))))
            return self.labels[idx]
        return str(self.value)


class zynthian_widget_zynaddsubfx(zynthian_widget_base.zynthian_widget_base):

    def __init__(self, parent):
        super().__init__(parent)
        self.next_update = 0.0
        self.active_tab = "Main"
        self.osc_bank = 0   # 0: ADSynth, 1: SUBSynth, 2: Tone/BW
        self.flt_bank = 0   # 0: Master, 1: ADSynth Flt, 2: Formant Res
        self.env_idx = 0    # 0: Amp, 1: Filter, 2: Freq
        self.mod_bank = 0   # 0: Amp LFO, 1: Flt LFO, 2: ModWheel, 3: PitchWheel
        self.fx_bank = 0    # 0: Part FX, 1: Glide, 2: Voice/Vel
        self.eco_on = False
        self._eco_saved = {}
        self._show_all_pages = False
        self._owned_screens = None

        self.last_screen_title = None
        self.last_snapshot = None
        self._ctrl_index = {}
        self._osc_ctrls = {}
        self._bound_proc_id = None
        self._original_screens = {}
        self.hitboxes = []
        self.drag_target = None
        self.last_tap = (None, 0.0)
        self._font_cache = {}
        self._tk_font_cache = {}

        self.widget_canvas = tkinter.Canvas(self, highlightthickness=0, relief="flat", bg=COL_BG)
        self.widget_canvas.grid(sticky="news")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.widget_canvas.bind("<ButtonPress-1>", self._on_press)
        self.widget_canvas.bind("<B1-Motion>", self._on_drag)
        self.widget_canvas.bind("<ButtonRelease-1>", self._on_release)

    def set_processor(self, processor):
        if processor is not self.processor:
            self._original_screens = dict(processor.ctrl_screens_dict) if processor else {}
            self._bound_proc_id = None
            self._osc_ctrls = {}
        super().set_processor(processor)
        if processor is None:
            return
        pid = id(processor)
        self._build_ctrl_index(processor)
        if self._bound_proc_id != pid:
            self._bound_proc_id = pid
            self._rebuild_pages(rebuild_list=True)

    def destroy(self):
        if self.processor and self._original_screens:
            self.processor.ctrl_screens_dict = self._original_screens
        super().destroy()

    def _make_osc_ctrl(self, processor, key, spec):
        suffix, label, default, vmin, vmax, is_float, labels = spec
        part_i = getattr(processor, "part_i", 0)
        if part_i is None:
            part_i = 0
        osc_path = f"/part{part_i}/{suffix}"
        engine = getattr(processor, "engine", None)
        if _ZynthianController is not None and engine is not None:
            try:
                opts = {
                    "processor": processor,
                    "name": label,
                    "short_name": label,
                    "osc_path": osc_path,
                    "value": default,
                    "value_default": default,
                    "value_min": vmin,
                    "value_max": vmax,
                    "is_integer": not is_float,
                    "is_toggle": (vmin == 0 and vmax == 1 and not is_float),
                }
                if labels:
                    opts["labels"] = labels
                    opts["ticks"] = list(range(len(labels)))
                zctrl = _ZynthianController(engine, key, opts)
                zctrl.processor = processor
                return zctrl
            except Exception as e:
                logging.warning(f"ZynAddSubFX OSC zctrl fallback ({key}): {e}")
        return _FallbackOscCtrl(engine, key, label, osc_path, default, vmin, vmax, is_float, labels)

    def _build_ctrl_index(self, processor):
        idx = {}
        for sym, z in processor.controllers_dict.items():
            if z is None:
                continue
            k = _norm_key(sym)
            if k:
                idx[k] = z
            zn = getattr(z, "name", None)
            if zn:
                kn = _norm_key(zn)
                if kn and kn not in idx:
                    idx[kn] = z
        for key, spec in OSC_SYNTH_DEFS.items():
            nk = _norm_key(key)
            if nk not in idx:
                if key not in self._osc_ctrls:
                    self._osc_ctrls[key] = self._make_osc_ctrl(processor, key, spec)
                z = self._osc_ctrls[key]
                idx[nk] = z
                if key not in processor.controllers_dict:
                    processor.controllers_dict[key] = z
        self._ctrl_index = idx

    def _get_zctrl(self, sym):
        return self._ctrl_index.get(_norm_key(sym)) if self.processor else None

    def _env_prefix(self):
        return ("env_amp", "env_flt", "env_frq")[self.env_idx]

    def _tab_items(self, tab):
        if tab == "Main":
            return [
                ("volume",           "Volume"),
                ("panning",          "Pan"),
                ("filter cutoff",    "Cutoff"),
                ("filter resonance", "Reso"),
            ]
        if tab == "Osc":
            if self.osc_bank == 1:
                return [
                    ("sub_volume", "SUB Vol"),
                    ("sub_bw",     "SUB BW"),
                    ("sub_stages", "Stages"),
                    ("sub_spread", "Spread"),
                ]
            if self.osc_bank == 2:
                return [
                    ("bandwidth",       "Bandwdth"),
                    ("bandwidth depth", "BW Dpth"),
                    ("bandwidth exp",   "BW Exp"),
                    ("panning depth",   "Pan Dpth"),
                ]
            return [
                ("ad_detune", "AD Detun"),
                ("ad_volume", "AD Vol"),
                ("ad_punch",  "Punch"),
                ("ad_stereo", "Stereo"),
            ]
        if tab == "Filter":
            if self.flt_bank == 1:
                return [
                    ("ad_flt_freq",   "AD Cut"),
                    ("ad_flt_q",      "AD Q"),
                    ("ad_flt_type",   "Flt Type"),
                    ("ad_flt_stages", "Stages"),
                ]
            if self.flt_bank == 2:
                return [
                    ("resonance center",    "Res Ctr"),
                    ("resonance bandwidth", "Res BW"),
                    ("rescenter depth",     "Ctr Dpth"),
                    ("resbw depth",         "BW Dpth"),
                ]
            return [
                ("filter cutoff",       "Cutoff"),
                ("filter resonance",    "Reso"),
                ("filter.cutoff depth", "Cut Dpth"),
                ("filter.Q depth",      "Q Dpth"),
            ]
        if tab == "Env":
            ep = self._env_prefix()
            return [
                (f"{ep}_a", "Attack"),
                (f"{ep}_d", "Decay"),
                (f"{ep}_s", "Sustain"),
                (f"{ep}_r", "Release"),
            ]
        if tab == "LFO/Mod":
            if self.mod_bank == 0:
                return [
                    ("lfo_amp_frq", "LFO Frq"),
                    ("lfo_amp_int", "LFO Dep"),
                    ("lfo_amp_typ", "Shape"),
                    ("lfo_amp_dly", "Delay"),
                ]
            if self.mod_bank == 1:
                return [
                    ("lfo_flt_frq", "LFO Frq"),
                    ("lfo_flt_int", "LFO Dep"),
                    ("lfo_flt_typ", "Shape"),
                    ("lfo_flt_dly", "Delay"),
                ]
            if self.mod_bank == 3:
                return [
                    ("bendrange",       "Bend Up"),
                    ("bendrange down",  "Bend Dn"),
                    ("bendrange split", "Split"),
                    ("panning depth",   "Pan Dpth"),
                ]
            return [
                ("modulation",           "ModWhl"),
                ("modulation amplitude", "Mod Amp"),
                ("modwheel depth",       "MW Dpth"),
                ("modwheel exp",         "MW Exp"),
            ]
        # FX/Voice
        if self.fx_bank == 1:
            return [
                ("portamento time",    "Time"),
                ("portamento up/down", "Up/Down"),
                ("threshold",          "Thresh"),
                ("portamento enable",  "Enable"),
            ]
        if self.fx_bank == 2:
            return [
                ("velocity sens.", "Vel Sens"),
                ("velocity offs.", "Vel Offs"),
                ("assign mode",    "Mode"),
                ("voice limit",    "Voices"),
            ]
        return [
            ("pfx_type", "FX Type"),
            ("pfx_p0",   "FX Mix"),
            ("pfx_p1",   "FX P1"),
            ("pfx_p2",   "FX P2"),
        ]

    def _build_page_zctrls(self, tab):
        zl = []
        for k, lbl in self._tab_items(tab):
            z = self._get_zctrl(k)
            if z is not None:
                z.short_name = lbl
                zl.append(z)
        return zl

    def _apply_pages_mode(self):
        if not self.processor or self._owned_screens is None:
            return
        if self._show_all_pages and self._original_screens:
            merged = dict(self._owned_screens)
            for title, ctrls in self._original_screens.items():
                key = title if title not in merged else f"· {title}"
                merged[key] = ctrls
            self.processor.ctrl_screens_dict = merged
        else:
            self.processor.ctrl_screens_dict = dict(self._owned_screens)
        idx = getattr(self.processor, "current_screen_index", 0)
        if not 0 <= idx < len(self.processor.ctrl_screens_dict):
            self.processor.current_screen_index = 0

    def _toggle_all_pages(self):
        self._show_all_pages = not self._show_all_pages
        self._apply_pages_mode()
        try:
            if self.processor and self.zyngui_control.get_current_processor() is self.processor:
                self.zyngui_control.fill_list()
        except Exception:
            pass
        self.last_snapshot = None
        self._draw()

    def _rebuild_pages(self, rebuild_list=False):
        if not self.processor:
            return
        screens = {}
        for t in TABS:
            zl = self._build_page_zctrls(t)
            if zl:
                screens[t] = zl
        if not screens:
            return
        self._owned_screens = screens
        self._apply_pages_mode()
        if rebuild_list:
            self.after(25, lambda: self._sync_list(self.active_tab))
        else:
            self._live_swap(self.active_tab)

    def _live_swap(self, tab):
        if not self.processor:
            return
        zl = self._build_page_zctrls(tab)
        self.processor.ctrl_screens_dict[tab] = zl
        try:
            if self.zyngui_control.get_current_processor() is self.processor:
                if self.last_screen_title != tab:
                    self._select_page(tab)
                else:
                    self.zyngui_control.zcontrollers = zl
                    for i in range(4):
                        self.zyngui_control.set_zcontroller(i, zl[i] if i < len(zl) else None)
        except Exception as e:
            logging.debug(f"ZynAddSubFX live swap error: {e}")

    def _sync_list(self, tab):
        try:
            if not self.processor or self.zyngui_control.get_current_processor() is not self.processor:
                return
            self.zyngui_control.fill_list()
            self._select_page(tab)
            self._draw()
        except Exception as e:
            logging.debug(f"ZynAddSubFX sync error: {e}")

    def _select_page(self, title):
        try:
            for i, row in enumerate(self.zyngui_control.list_data):
                if len(row) >= 5 and row[2] == title and row[3] is self.processor:
                    self.zyngui_control.select(i)
                    self.active_tab = title
                    self.last_screen_title = title
                    return True
        except Exception:
            pass
        return False

    def _follow_page(self):
        try:
            info = self.zyngui_control.screen_info
            if info and len(info) >= 5 and info[3] is self.processor:
                t = info[2]
                if t != self.last_screen_title and t in TABS:
                    self.last_screen_title = t
                    self.active_tab = t
                    self.last_snapshot = None
        except Exception:
            pass

    @staticmethod
    def _raw(z, default=0.0):
        if z is None:
            return default
        try:
            return float(z.get_value())
        except Exception:
            return default

    @staticmethod
    def _norm(z, default=0.0):
        if z is None:
            return default
        try:
            ticks = getattr(z, "ticks", None)
            if ticks and len(ticks) > 1:
                v = z.get_value()
                try:
                    idx = ticks.index(v)
                except ValueError:
                    idx = min(range(len(ticks)), key=lambda i: abs(float(ticks[i]) - float(v)))
                return max(0.0, min(1.0, idx / (len(ticks) - 1)))
            v = float(z.get_value())
            vmin, vmax = float(z.value_min), float(z.value_max)
            return max(0.0, min(1.0, (v - vmin) / (vmax - vmin))) if vmax > vmin else default
        except Exception:
            return default

    @staticmethod
    def _set_norm(z, n):
        if z is None:
            return
        n = max(0.0, min(1.0, float(n)))
        ticks = getattr(z, "ticks", None)
        if ticks and len(ticks) > 1:
            z.set_value(ticks[int(round(n * (len(ticks) - 1)))], send=True)
            return
        vmin, vmax = float(z.value_min), float(z.value_max)
        if vmax > vmin:
            val = vmin + n * (vmax - vmin)
            if getattr(z, "is_integer", False) or getattr(z, "is_toggle", False):
                val = int(round(val))
            z.set_value(max(vmin, min(vmax, val)), send=True)

    @staticmethod
    def _cycle_enum(z):
        if z is None:
            return
        ticks = getattr(z, "ticks", None)
        if ticks and len(ticks) > 1:
            v = z.get_value()
            try:
                idx = ticks.index(v)
            except ValueError:
                idx = min(range(len(ticks)), key=lambda i: abs(float(ticks[i]) - float(v)))
            z.set_value(ticks[(idx + 1) % len(ticks)], send=True)
        else:
            cur = zynthian_widget_zynaddsubfx._raw(z)
            vmin, vmax = float(z.value_min), float(z.value_max)
            z.set_value(vmin if cur >= (vmin + vmax) * 0.5 else vmax, send=True)

    @staticmethod
    def _is_on(z):
        if z is None:
            return False
        return zynthian_widget_zynaddsubfx._norm(z, 0.0) >= 0.5

    @staticmethod
    def _fmt(z, key=""):
        if z is None:
            return "--"
        if getattr(z, "labels", None):
            try:
                return str(z.get_value2label())
            except Exception:
                pass
        v = zynthian_widget_zynaddsubfx._raw(z)
        n = zynthian_widget_zynaddsubfx._norm(z)
        if key == "voice limit":
            return "Unlim" if int(round(v)) == 0 else f"{int(round(v))}v"
        if key == "panning":
            p = int(round((n - 0.5) * 100))
            return "C" if abs(p) <= 2 else (f"L{abs(p)}" if p < 0 else f"R{p}")
        if key == "ad_detune":
            c_val = int(round((v - 8192.0) / 81.92))
            return f"{c_val:+d}ct"
        if key in ("lfo_amp_frq", "lfo_flt_frq"):
            hz = 0.05 * (400.0 ** n)
            return f"{hz:.2f}Hz" if hz < 10 else f"{hz:.1f}Hz"
        if key in ("bendrange", "bendrange down"):
            return f"{v / 100.0:+.1f}st" if abs(v) >= 50 else f"{v:+.0f}"
        return f"{int(round(n * 100))}%"

    def on_size(self, event):
        if super().on_size(event):
            self.last_snapshot = None
            self._draw()
            return True
        return False

    def show(self):
        super().show()
        self.last_snapshot = None
        self._draw()

    def refresh_gui(self):
        now = time.monotonic()
        if now < self.next_update:
            return
        self.next_update = now + UPDATE_PERIOD
        if not self.processor or self.width < 40 or self.height < 40:
            return
        self._follow_page()
        items = self._tab_items(self.active_tab)
        snap = (
            self.width, self.height, self.active_tab,
            self.osc_bank, self.flt_bank, self.env_idx, self.mod_bank, self.fx_bank, self.eco_on,
            tuple(round(self._raw(self._get_zctrl(k)), 3) for k, _ in items),
            round(self._raw(self._get_zctrl("osc_add_on")), 1),
            round(self._raw(self._get_zctrl("osc_sub_on")), 1),
            round(self._raw(self._get_zctrl("osc_pad_on")), 1),
        )
        if snap != self.last_snapshot:
            self.last_snapshot = snap
            self._draw()

    def _font(self, size, bold=False):
        key = (size, bold)
        if key not in self._font_cache:
            fam = zynthian_gui_config.font_family
            self._font_cache[key] = (fam, size, "bold") if bold else (fam, size)
        return self._font_cache[key]

    def _fit_font(self, text, max_w, size, bold=False, min_size=7):
        fam = zynthian_gui_config.font_family
        s = max(min_size, int(size))
        txt = str(text)
        while s > min_size:
            k = (s, bold)
            tf = self._tk_font_cache.get(k)
            if tf is None:
                try:
                    tf = tkinter.font.Font(family=fam, size=s, weight="bold" if bold else "normal")
                except Exception:
                    tf = None
                self._tk_font_cache[k] = tf
            if tf is None or tf.measure(txt) <= max_w:
                break
            s -= 1
        return self._font(s, bold=bold)

    def _fs(self, scale=1.0):
        return max(8, int(round(max(9, min(13, self.height // 34)) * scale)))

    def _draw_pill(self, x0, y0, x1, y1, text, active, accent, kind, payload, subtext=None):
        c = self.widget_canvas
        c.create_rectangle(x0, y0, x1, y1, fill=accent if active else COL_PANEL,
                           outline=accent if active else COL_BORDER, width=2 if active else 1)
        mw = max(16, (x1 - x0) - 6)
        if subtext is not None:
            c.create_text((x0 + x1) / 2, y0 + (y1 - y0) * 0.30, text=text,
                          fill="#1a1c22" if active else COL_DIM,
                          font=self._fit_font(text, mw, self._fs(0.74)))
            c.create_text((x0 + x1) / 2, y0 + (y1 - y0) * 0.72, text=subtext,
                          fill="#0d0e12" if active else COL_TEXT,
                          font=self._fit_font(subtext, mw, self._fs(0.86), bold=True))
        else:
            c.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=text,
                          fill="#0d0e12" if active else COL_TEXT,
                          font=self._fit_font(text, mw, self._fs(0.88), bold=True))
        self.hitboxes.append((x0, y0, x1, y1, kind, payload))

    def _draw_bank_bar(self, x0, y0, x1, y1, labels, active_idx, accent, kind):
        gap = 6
        bw = (x1 - x0 - gap * (len(labels) - 1)) / len(labels)
        for i, lbl in enumerate(labels):
            bx0 = x0 + i * (bw + gap)
            act = (i == active_idx)
            self._draw_pill(bx0, y0, bx0 + bw, y1, f"● {lbl}" if act else lbl, act, accent, kind, i)

    def _draw_param_box(self, x0, y0, x1, y1, key, label, accent, bipolar=False):
        c = self.widget_canvas
        z = self._get_zctrl(key)
        n = self._norm(z)
        c.create_rectangle(x0, y0, x1, y1, fill=COL_PANEL, outline=COL_BORDER, width=1)
        tx0, tx1 = x0 + 8, x1 - 8
        by1 = y1 - 6
        by0 = by1 - 11
        val_txt = self._fmt(z, key)
        avail = max(24, (tx1 - tx0) - 6)
        c.create_text(tx0, y0 + (by0 - y0) / 2, text=label, anchor="w", fill=COL_DIM,
                      font=self._fit_font(label, avail * 0.48, self._fs(0.84)))
        c.create_text(tx1, y0 + (by0 - y0) / 2, text=val_txt, anchor="e", fill=COL_TEXT,
                      font=self._fit_font(val_txt, avail * 0.52, self._fs(0.88), bold=True))
        c.create_rectangle(tx0, by0, tx1, by1, fill=COL_TRACK, outline="")
        fx = tx0 + n * (tx1 - tx0)
        if bipolar:
            mx = (tx0 + tx1) / 2
            c.create_rectangle(min(mx, fx), by0, max(mx, fx), by1, fill=accent, outline="")
            c.create_line(mx, by0 - 1, mx, by1 + 1, fill=COL_TEXT, width=1)
        elif fx > tx0 + 1:
            c.create_rectangle(tx0, by0, fx, by1, fill=accent, outline="")
        c.create_line(fx, by0, fx, by1, fill="#ffffff", width=2)
        self.hitboxes.append((x0, y0, x1, y1, "hfader", {"key": key, "tx0": tx0, "tx1": tx1}))

    def _draw_vfader(self, x0, y0, x1, y1, key, label, accent, bipolar=False):
        c = self.widget_canvas
        z = self._get_zctrl(key)
        n = self._norm(z)
        c.create_rectangle(x0, y0, x1, y1, fill=COL_PANEL, outline=COL_BORDER, width=1)
        tx0, tx1 = x0 + 6, x1 - 6
        ty0, ty1 = y0 + 20, y1 - 20
        mw = max(16, (x1 - x0) - 8)
        c.create_text((x0 + x1) / 2, y0 + 10, text=label, fill=COL_TEXT,
                      font=self._fit_font(label, mw, self._fs(0.82), bold=True))
        c.create_rectangle(tx0, ty0, tx1, ty1, fill=COL_TRACK, outline="")
        fy = ty1 - n * (ty1 - ty0)
        if bipolar:
            my = (ty0 + ty1) / 2
            c.create_rectangle(tx0, min(my, fy), tx1, max(my, fy), fill=accent, outline="")
            c.create_line(tx0 - 1, my, tx1 + 1, my, fill=COL_TEXT, width=1)
        elif ty1 - fy > 1:
            c.create_rectangle(tx0, fy, tx1, ty1, fill=accent, outline="")
        c.create_line(tx0, fy, tx1, fy, fill="#ffffff", width=2)
        vtxt = self._fmt(z, key)
        c.create_text((x0 + x1) / 2, y1 - 10, text=vtxt, fill=COL_DIM,
                      font=self._fit_font(vtxt, mw, self._fs(0.76)))
        self.hitboxes.append((x0, y0, x1, y1, "vfader", {"key": key, "ty0": ty0, "ty1": ty1}))

    def _toggle_eco(self):
        """ECO: limits Voice Limit to 8, restoring original (including 0=Unlimited)."""
        vl_z = self._get_zctrl("voice limit")
        if not self.eco_on:
            if vl_z is not None:
                self._eco_saved["voice limit"] = vl_z.get_value()
                ticks = getattr(vl_z, "ticks", None)
                if ticks:
                    num = [t for t in ticks if isinstance(t, (int, float)) and t > 0]
                    target = min(num, key=lambda t: abs(t - 8)) if num else ticks[min(len(ticks) - 1, 1)]
                    vl_z.set_value(target, send=True)
                else:
                    vmin, vmax = float(getattr(vl_z, "value_min", 0)), float(getattr(vl_z, "value_max", 60))
                    vl_z.set_value(int(round(max(vmin, min(vmax, 8)))), send=True)
            self.eco_on = True
        else:
            if vl_z is not None and "voice limit" in self._eco_saved:
                saved = self._eco_saved["voice limit"]
                vl_z.set_value(saved if saved is not None else 0, send=True)
            self.eco_on = False
        self.last_snapshot = None
        self._draw()

    def _draw(self):
        c = self.widget_canvas
        w, h = self.width, self.height
        if w < 40 or h < 40:
            return
        c.delete("all")
        self.hitboxes = []

        pad, gap = 6, 6
        accent = TAB_ACCENTS[self.active_tab]
        hdr_h = max(36, min(46, int(h * 0.11)))

        # Compact "A" (All pages) + ECO buttons on top-right
        all_w = 34
        eco_w = max(46, int(w * 0.075))
        self._draw_pill(w - pad - all_w, pad, w - pad, pad + hdr_h, "A", self._show_all_pages, "#ffd43b", "all_pages", None)
        eco_x1 = w - pad - all_w - gap
        self._draw_pill(eco_x1 - eco_w, pad, eco_x1, pad + hdr_h, "ECO", self.eco_on, "#40c057", "eco", None)

        tabs_x1 = eco_x1 - eco_w - gap
        tw = (tabs_x1 - pad - (len(TABS) - 1) * gap) / len(TABS)
        for i, t in enumerate(TABS):
            tx0 = pad + i * (tw + gap)
            self._draw_pill(tx0, pad, tx0 + tw, pad + hdr_h, t, t == self.active_tab, TAB_ACCENTS[t], "tab", t)

        by0, by1 = pad + hdr_h + gap, h - pad
        bx0, bx1 = pad, w - pad

        if self.active_tab == "Main":
            self._draw_tab_main(bx0, by0, bx1, by1, accent)
        elif self.active_tab == "Osc":
            self._draw_tab_osc(bx0, by0, bx1, by1, accent)
        elif self.active_tab == "Filter":
            self._draw_tab_filter(bx0, by0, bx1, by1, accent)
        elif self.active_tab == "Env":
            self._draw_tab_env(bx0, by0, bx1, by1, accent)
        elif self.active_tab == "LFO/Mod":
            self._draw_tab_mod(bx0, by0, bx1, by1, accent)
        else:
            self._draw_tab_fx(bx0, by0, bx1, by1, accent)

    def _draw_bottom_grid(self, x0, y0, x1, y1, tab, accent):
        items = self._tab_items(tab)
        cw = (x1 - x0 - 6) / 2
        ch = (y1 - y0 - 4) / 2
        for i, (k, lbl) in enumerate(items):
            px0 = x0 + (i % 2) * (cw + 6)
            py0 = y0 + (i // 2) * (ch + 4)
            bip = k in ("panning", "ad_detune", "portamento up/down", "bendrange", "bendrange down")
            self._draw_param_box(px0, py0, px0 + cw, py0 + ch, k, lbl, accent, bipolar=bip)

    def _draw_tab_main(self, x0, y0, x1, y1, accent):
        gap = 6
        r1_h = 38
        # Engine toggles (ADD / SUB / PAD) + Assign Mode + Drum Mode
        pills = [
            ("ADD",    self._is_on(self._get_zctrl("osc_add_on")), "#cc5de8", "cycle", "osc_add_on", None),
            ("SUB",    self._is_on(self._get_zctrl("osc_sub_on")), "#4dabf7", "cycle", "osc_sub_on", None),
            ("PAD",    self._is_on(self._get_zctrl("osc_pad_on")), "#51cf66", "cycle", "osc_pad_on", None),
            ("Assign", False, accent, "cycle", "assign mode", self._fmt(self._get_zctrl("assign mode"))),
            ("Drum",   self._is_on(self._get_zctrl("drum mode")), "#ff922b", "cycle", "drum mode", None),
        ]
        pw = (x1 - x0 - gap * (len(pills) - 1)) / len(pills)
        for i, (lbl, on, col, knd, pld, sub) in enumerate(pills):
            px0 = x0 + i * (pw + gap)
            self._draw_pill(px0, y0, px0 + pw, y0 + r1_h, lbl, on, col, knd, pld, subtext=sub)

        fy0 = y0 + r1_h + gap
        faders = [
            ("volume",           "VOLUME", "#51cf66", False),
            ("panning",          "PAN",    "#4dabf7", True),
            ("filter cutoff",    "CUTOFF", "#ff922b", False),
            ("filter resonance", "RESO",   "#ff922b", False),
            ("modulation",       "MOD",    "#ffd43b", False),
        ]
        fw = (x1 - x0 - (len(faders) - 1) * gap) / len(faders)
        for i, (k, lbl, col, bip) in enumerate(faders):
            fx0 = x0 + i * (fw + gap)
            self._draw_vfader(fx0, fy0, fx0 + fw, y1, k, lbl, col, bipolar=bip)

    def _draw_tab_osc(self, x0, y0, x1, y1, accent):
        c = self.widget_canvas
        gap = 6
        r1_h = 34
        self._draw_bank_bar(x0, y0, x1, y0 + r1_h, ["ADSynth", "SUBSynth", "Tone / BW"], self.osc_bank, accent, "osc_bank")

        bot_h = 92
        gy0, gy1 = y0 + r1_h + gap, y1 - bot_h - gap
        c.create_rectangle(x0, gy0, x1, gy1, fill=COL_PANEL, outline=accent, width=1)
        gx0, gx1 = x0 + 14, x1 - 14
        g_top, g_bot = gy0 + 22, gy1 - 12
        gw, gh = max(20, gx1 - gx0), max(20, g_bot - g_top)

        if self.osc_bank == 0:
            det = self._norm(self._get_zctrl("ad_detune"), 0.5)
            pnc = self._norm(self._get_zctrl("ad_punch"), 0.0)
            hdr = "ADSynth Global  (Drag 2D: X=Detune, Y=Punch Strength)"
            c.create_text(gx0, gy0 + 11, text=hdr, anchor="w", fill=COL_DIM,
                          font=self._fit_font(hdr, gw, self._fs(0.80), bold=True))
            mid_y = (g_top + g_bot) / 2.0
            c.create_line(gx0, mid_y, gx1, mid_y, fill=COL_GRID, dash=(2, 4))
            spread = abs(det - 0.5) * 2.0
            for layer in (-1, 0, 1):
                pts = []
                for i in range(65):
                    t = i / 64.0
                    ph = t * 4.0 * math.pi * (1.0 + layer * spread * 0.14)
                    env_p = 1.0 + pnc * 0.65 * math.exp(-t * 5.0)
                    y = (math.sin(ph) + 0.35 * math.sin(2.0 * ph)) * 0.55 * min(1.3, env_p)
                    pts.extend([gx0 + t * gw, mid_y - max(-1.0, min(1.0, y)) * (gh * 0.44)])
                c.create_line(pts, fill=accent if layer == 0 else "#6e3882", width=2.4 if layer == 0 else 1.2)
            hx, hy = gx0 + det * gw, g_bot - pnc * gh
            c.create_oval(hx - 8, hy - 8, hx + 8, hy + 8, fill=accent, outline="#ffffff", width=2)
            self.hitboxes.append((x0, gy0, x1, gy1, "xy_pad",
                                  {"gx0": gx0, "gx1": gx1, "gy0": g_top, "gy1": g_bot, "xk": "ad_detune", "yk": "ad_punch"}))
        elif self.osc_bank == 1:
            bw = self._norm(self._get_zctrl("sub_bw"), 0.3)
            spr = self._norm(self._get_zctrl("sub_spread"), 0.0)
            hdr = "SUBSynth Harmonic Filter Bank  (Drag 2D: X=Bandwidth, Y=Overtone Spread)"
            c.create_text(gx0, gy0 + 11, text=hdr, anchor="w", fill=COL_DIM,
                          font=self._fit_font(hdr, gw, self._fs(0.80), bold=True))
            for k in range(1, 13):
                fx = gx0 + ((k - 1) / 11.0) * gw * (0.65 + 0.35 * (1.0 - spr * 0.4))
                amp = (1.0 / (k ** 0.55)) * (0.4 + 0.6 * (1.0 - bw * 0.5))
                bw_px = max(2.0, bw * 14.0)
                c.create_rectangle(fx - bw_px / 2, g_bot - amp * gh, fx + bw_px / 2, g_bot,
                                   fill="#332040", outline=accent, width=1.4)
            hx, hy = gx0 + bw * gw, g_bot - spr * gh
            c.create_oval(hx - 8, hy - 8, hx + 8, hy + 8, fill=accent, outline="#ffffff", width=2)
            self.hitboxes.append((x0, gy0, x1, gy1, "xy_pad",
                                  {"gx0": gx0, "gx1": gx1, "gy0": g_top, "gy1": g_bot, "xk": "sub_bw", "yk": "sub_spread"}))
        else:
            bw = self._norm(self._get_zctrl("bandwidth"), 0.5)
            bwd = self._norm(self._get_zctrl("bandwidth depth"), 0.5)
            hdr = "Harmonic Detune Bandwidth  (Drag 2D: X=Bandwidth, Y=Depth)"
            c.create_text(gx0, gy0 + 11, text=hdr, anchor="w", fill=COL_DIM,
                          font=self._fit_font(hdr, gw, self._fs(0.80), bold=True))
            mid_x = (gx0 + gx1) / 2
            spread = (0.04 + bw * 0.42) * gw
            for k in range(-4, 5):
                lx = mid_x + (k / 4.0) * spread
                amp = (1.0 - abs(k) * 0.16) * (0.3 + 0.7 * bwd)
                c.create_line(lx, g_bot, lx, g_bot - amp * gh, fill=accent if k == 0 else "#7a3b91", width=3 if k == 0 else 2)
            hx, hy = gx0 + bw * gw, g_bot - bwd * gh
            c.create_oval(hx - 8, hy - 8, hx + 8, hy + 8, fill=accent, outline="#ffffff", width=2)
            self.hitboxes.append((x0, gy0, x1, gy1, "xy_pad",
                                  {"gx0": gx0, "gx1": gx1, "gy0": g_top, "gy1": g_bot, "xk": "bandwidth", "yk": "bandwidth depth"}))

        self._draw_bottom_grid(x0, gy1 + gap, x1, y1, "Osc", accent)

    def _draw_tab_filter(self, x0, y0, x1, y1, accent):
        c = self.widget_canvas
        gap = 6
        r1_h = 34
        self._draw_bank_bar(x0, y0, x1, y0 + r1_h, ["Master Flt", "ADSynth Flt", "Formant Res"], self.flt_bank, accent, "flt_bank")

        bot_h = 92
        gy0, gy1 = y0 + r1_h + gap, y1 - bot_h - gap
        c.create_rectangle(x0, gy0, x1, gy1, fill=COL_PANEL, outline=accent, width=1)
        gx0, gx1 = x0 + 14, x1 - 14
        g_top, g_bot = gy0 + 22, gy1 - 12
        gw, gh = max(20, gx1 - gx0), max(20, g_bot - g_top)
        base_y = g_top + gh * 0.56
        c.create_line(gx0, base_y, gx1, base_y, fill=COL_GRID, dash=(2, 4))

        if self.flt_bank == 1:
            cut = self._norm(self._get_zctrl("ad_flt_freq"), 0.7)
            res = self._norm(self._get_zctrl("ad_flt_q"), 0.3)
            ft = max(0, min(len(FLT_TYPES) - 1, int(round(self._raw(self._get_zctrl("ad_flt_type"), 0)))))
            hdr = f"ADSynth Filter [{FLT_TYPES[ft]}]  (Drag 2D: X=AD Cutoff, Y=AD Q)"
            c.create_text(gx0, gy0 + 11, text=hdr, anchor="w", fill=COL_DIM,
                          font=self._fit_font(hdr, gw, self._fs(0.80), bold=True))
            xk, yk, hx, hy = "ad_flt_freq", "ad_flt_q", gx0 + cut * gw, g_bot - res * gh
            pts = []
            for i in range(65):
                t = i / 64.0
                d = (t - cut) * 10.0
                if ft in (1, 3):  # HP
                    resp = -max(0.0, -d) * 0.34 + res * 0.45 * math.exp(-(d * 1.5) ** 2)
                elif ft == 4:  # BP
                    resp = -abs(d) * 0.25 + (0.2 + res * 0.45) * math.exp(-(d * 1.4) ** 2)
                elif ft == 5:  # Notch
                    resp = -0.55 * math.exp(-(d * 1.8) ** 2)
                else:  # LP / Shelf / Peak
                    resp = -max(0.0, d) * 0.34 + res * 0.48 * math.exp(-(d * 1.5) ** 2)
                py = max(g_top + 2, min(g_bot - 2, base_y - resp * (gh * 0.72)))
                pts.extend([gx0 + t * gw, py])
            c.create_line(pts, fill=accent, width=2.6)
        else:
            cut = self._norm(self._get_zctrl("filter cutoff"), 0.5)
            res = self._norm(self._get_zctrl("filter resonance"), 0.5)
            rc = self._norm(self._get_zctrl("resonance center"), 0.5)
            rbw = self._norm(self._get_zctrl("resonance bandwidth"), 0.5)
            if self.flt_bank == 0:
                hdr = "Master Filter  (Drag 2D: X=Cutoff, Y=Resonance)"
                xk, yk, hx, hy = "filter cutoff", "filter resonance", gx0 + cut * gw, g_bot - res * gh
            else:
                hdr = "Formant Resonance  (Drag 2D: X=Res Center, Y=Res Bandwidth)"
                xk, yk, hx, hy = "resonance center", "resonance bandwidth", gx0 + rc * gw, g_bot - rbw * gh
            c.create_text(gx0, gy0 + 11, text=hdr, anchor="w", fill=COL_DIM,
                          font=self._fit_font(hdr, gw, self._fs(0.80), bold=True))
            pts = []
            for i in range(65):
                t = i / 64.0
                d = (t - cut) * 10.0
                resp = -max(0.0, d) * 0.32 + res * 0.48 * math.exp(-(d * 1.5) ** 2)
                resp += 0.22 * math.exp(-((t - rc) / max(0.05, 0.25 - rbw * 0.18)) ** 2)
                py = max(g_top + 2, min(g_bot - 2, base_y - resp * (gh * 0.72)))
                pts.extend([gx0 + t * gw, py])
            c.create_line(pts, fill=accent, width=2.6)

        c.create_oval(hx - 8, hy - 8, hx + 8, hy + 8, fill=accent, outline="#ffffff", width=2)
        self.hitboxes.append((x0, gy0, x1, gy1, "xy_pad", {"gx0": gx0, "gx1": gx1, "gy0": g_top, "gy1": g_bot, "xk": xk, "yk": yk}))
        self._draw_bottom_grid(x0, gy1 + gap, x1, y1, "Filter", accent)

    def _draw_tab_env(self, x0, y0, x1, y1, accent):
        c = self.widget_canvas
        gap = 6
        r1_h = 34
        self._draw_bank_bar(x0, y0, x1, y0 + r1_h, ["Amp Env", "Filter Env", "Freq Env"], self.env_idx, accent, "env_idx")

        bot_h = 92
        gy0, gy1 = y0 + r1_h + gap, y1 - bot_h - gap
        c.create_rectangle(x0, gy0, x1, gy1, fill=COL_PANEL, outline=accent, width=1)
        gx0, gx1 = x0 + 16, x1 - 16
        g_top, g_bot = gy0 + 24, gy1 - 14
        gw, gh = max(20, gx1 - gx0), max(20, g_bot - g_top)

        ep = self._env_prefix()
        an = self._norm(self._get_zctrl(f"{ep}_a"), 0.05)
        dn = self._norm(self._get_zctrl(f"{ep}_d"), 0.35)
        sn = self._norm(self._get_zctrl(f"{ep}_s"), 0.80)
        rn = self._norm(self._get_zctrl(f"{ep}_r"), 0.25)

        ename = ("Amp", "Filter", "Freq")[self.env_idx]
        hdr = f"ADSynth {ename} Envelope  (Drag Nodes: A, D/S, R · 2xTap resets)"
        c.create_text(gx0, gy0 + 11, text=hdr, anchor="w", fill=COL_DIM,
                      font=self._fit_font(hdr, gw, self._fs(0.78), bold=True))

        for frac in (0.25, 0.5, 0.75):
            c.create_line(gx0, g_top + frac * gh, gx1, g_top + frac * gh, fill=COL_GRID, dash=(2, 4))

        seg_w = gw * 0.28
        xa = gx0 + max(4.0, an * seg_w)
        xd = xa + max(4.0, dn * seg_w)
        ys = g_bot - sn * gh
        xs = xd + gw * 0.16
        xr = min(gx1, xs + max(4.0, rn * seg_w))

        c.create_polygon(gx0, g_bot, xa, g_top, xd, ys, xs, ys, xr, g_bot, fill="#1c3322", outline="")
        c.create_line(gx0, g_bot, xa, g_top, xd, ys, xs, ys, xr, g_bot, fill=accent, width=2.6)

        for hx, hy, lbl in ((xa, g_top, "A"), (xd, ys, "D/S"), (xr, g_bot - 8, "R")):
            c.create_oval(hx - 9, hy - 9, hx + 9, hy + 9, fill=accent, outline="#ffffff", width=2)
            c.create_text(hx, hy - 14 if hy > g_top + 18 else hy + 15, text=lbl, fill=COL_TEXT,
                          font=self._font(self._fs(0.72), bold=True))

        self.hitboxes.append((x0, gy0, x1, gy1, "env_graph", {
            "ep": ep, "gx0": gx0, "gw": gw, "g_top": g_top, "g_bot": g_bot,
            "xa": xa, "xd": xd, "ys": ys, "xs": xs, "xr": xr,
        }))
        self._draw_bottom_grid(x0, gy1 + gap, x1, y1, "Env", accent)

    def _draw_tab_mod(self, x0, y0, x1, y1, accent):
        c = self.widget_canvas
        gap = 6
        r1_h = 34
        self._draw_bank_bar(x0, y0, x1, y0 + r1_h, ["Amp LFO", "Flt LFO", "ModWheel", "PitchWheel"],
                            self.mod_bank, accent, "mod_bank")

        bot_h = 92
        gy0, gy1 = y0 + r1_h + gap, y1 - bot_h - gap
        c.create_rectangle(x0, gy0, x1, gy1, fill=COL_PANEL, outline=accent, width=1)
        gx0, gx1 = x0 + 14, x1 - 14
        g_top, g_bot = gy0 + 22, gy1 - 12
        gw, gh = max(20, gx1 - gx0), max(20, g_bot - g_top)

        if self.mod_bank in (0, 1):
            lp = "lfo_amp" if self.mod_bank == 0 else "lfo_flt"
            frq = self._norm(self._get_zctrl(f"{lp}_frq"), 0.3)
            dep = self._norm(self._get_zctrl(f"{lp}_int"), 0.4)
            dly = self._norm(self._get_zctrl(f"{lp}_dly"), 0.0)
            lt = max(0, min(len(LFO_TYPES) - 1, int(round(self._raw(self._get_zctrl(f"{lp}_typ"), 0)))))
            hdr = f"{'Amp' if self.mod_bank == 0 else 'Filter'} LFO [{LFO_TYPES[lt]}]  (Drag 2D: X=Freq, Y=Depth)"
            c.create_text(gx0, gy0 + 11, text=hdr, anchor="w", fill=COL_DIM,
                          font=self._fit_font(hdr, gw, self._fs(0.80), bold=True))
            mid_y = (g_top + g_bot) / 2.0
            c.create_line(gx0, mid_y, gx1, mid_y, fill=COL_GRID, dash=(2, 4))
            cycles = 1.2 + frq * 5.5
            d_frac = dly * 0.30
            pts = []
            for i in range(81):
                t = i / 80.0
                p = (t * cycles) % 1.0
                if lt == 0: y = math.sin(2.0 * math.pi * p)
                elif lt == 1: y = 1.0 - 4.0 * abs(p - 0.5)
                elif lt == 2: y = 1.0 if p < 0.5 else -1.0
                elif lt == 3: y = 2.0 * p - 1.0
                elif lt == 4: y = 1.0 - 2.0 * p
                else: y = math.exp(-p * 3.0) * 2.0 - 1.0
                env = 0.0 if t < d_frac else min(1.0, (t - d_frac) / 0.15)
                pts.extend([gx0 + t * gw, mid_y - y * env * (0.15 + 0.80 * dep) * (gh * 0.45)])
            c.create_line(pts, fill=accent, width=2.5)
            hx, hy = gx0 + frq * gw, g_bot - dep * gh
            c.create_oval(hx - 8, hy - 8, hx + 8, hy + 8, fill=accent, outline="#ffffff", width=2)
            self.hitboxes.append((x0, gy0, x1, gy1, "xy_pad",
                                  {"gx0": gx0, "gx1": gx1, "gy0": g_top, "gy1": g_bot, "xk": f"{lp}_frq", "yk": f"{lp}_int"}))
        elif self.mod_bank == 2:
            mw = self._norm(self._get_zctrl("modulation"), 0.0)
            mwd = self._norm(self._get_zctrl("modwheel depth"), 0.6)
            exp_on = self._is_on(self._get_zctrl("modwheel exp"))
            hdr = f"ModWheel ({'Exponential' if exp_on else 'Linear'})  (Drag 2D: X=Mod, Y=Depth)"
            c.create_text(gx0, gy0 + 11, text=hdr, anchor="w", fill=COL_DIM,
                          font=self._fit_font(hdr, gw, self._fs(0.80), bold=True))
            pts = []
            for i in range(49):
                t = i / 48.0
                yv = (t ** 2.4 if exp_on else t) * mwd
                pts.extend([gx0 + t * gw, g_bot - yv * gh])
            c.create_line(pts, fill=accent, width=2.6)
            hx, hy = gx0 + mw * gw, g_bot - mwd * gh
            c.create_oval(hx - 8, hy - 8, hx + 8, hy + 8, fill=accent, outline="#ffffff", width=2)
            self.hitboxes.append((x0, gy0, x1, gy1, "xy_pad",
                                  {"gx0": gx0, "gx1": gx1, "gy0": g_top, "gy1": g_bot, "xk": "modulation", "yk": "modwheel depth"}))
        else:
            br_z = self._get_zctrl("bendrange")
            brd_z = self._get_zctrl("bendrange down")
            spl_z = self._get_zctrl("bendrange split")
            br = self._norm(br_z, 0.5)
            brd = self._norm(brd_z, 0.5)
            split_on = self._is_on(spl_z)
            hdr = "Pitch Bend Range  (Drag 2D: X=Bend Up, Y=Bend Down)"
            c.create_text(gx0, gy0 + 11, text=hdr, anchor="w", fill=COL_DIM,
                          font=self._fit_font(hdr, gw, self._fs(0.80), bold=True))
            mid_y = (g_top + g_bot) / 2.0
            c.create_line(gx0, mid_y, gx1, mid_y, fill=COL_GRID, dash=(2, 4))
            up_tip = g_top + (1.0 - br) * (mid_y - g_top) + 2
            dn_tip = mid_y + brd * (g_bot - mid_y) - 2
            c.create_polygon(gx0, mid_y, gx1, mid_y, gx1, up_tip, gx0, up_tip, fill="#332c16", outline="")
            c.create_line(gx0, up_tip, gx1, up_tip, fill=accent, width=2.2)
            c.create_polygon(gx0, mid_y, gx1, mid_y, gx1, dn_tip, gx0, dn_tip, fill="#331a1a", outline="")
            c.create_line(gx0, dn_tip, gx1, dn_tip, fill="#ff6b6b", width=2.2)
            c.create_text(gx1 - 6, up_tip + 10, text=f"Up {self._fmt(br_z, 'bendrange')}", anchor="e",
                          fill=accent, font=self._font(self._fs(0.80), bold=True))
            c.create_text(gx1 - 6, dn_tip - 10, text=f"Dn {self._fmt(brd_z, 'bendrange down')}", anchor="e",
                          fill="#ff6b6b", font=self._font(self._fs(0.80), bold=True))
            if split_on:
                c.create_line((gx0 + gx1) / 2, g_top, (gx0 + gx1) / 2, g_bot, fill="#ffd43b", width=2, dash=(4, 3))
            hx, hy = gx0 + br * gw, g_bot - brd * gh
            c.create_oval(hx - 8, hy - 8, hx + 8, hy + 8, fill=accent, outline="#ffffff", width=2)
            self.hitboxes.append((x0, gy0, x1, gy1, "xy_pad",
                                  {"gx0": gx0, "gx1": gx1, "gy0": g_top, "gy1": g_bot, "xk": "bendrange", "yk": "bendrange down"}))

        self._draw_bottom_grid(x0, gy1 + gap, x1, y1, "LFO/Mod", accent)

    def _draw_tab_fx(self, x0, y0, x1, y1, accent):
        c = self.widget_canvas
        gap = 6
        r1_h = 34
        self._draw_bank_bar(x0, y0, x1, y0 + r1_h, ["Part FX", "Glide", "Voice & Vel"], self.fx_bank, accent, "fx_bank")

        bot_h = 92
        gy0, gy1 = y0 + r1_h + gap, y1 - bot_h - gap
        c.create_rectangle(x0, gy0, x1, gy1, fill=COL_PANEL, outline=accent, width=1)
        gx0, gx1 = x0 + 14, x1 - 14
        g_top, g_bot = gy0 + 22, gy1 - 12
        gw, gh = max(20, gx1 - gx0), max(20, g_bot - g_top)

        if self.fx_bank == 0:
            ft = max(0, min(len(FX_TYPES) - 1, int(round(self._raw(self._get_zctrl("pfx_type"), 0)))))
            p0 = self._norm(self._get_zctrl("pfx_p0"), 0.5)
            p1 = self._norm(self._get_zctrl("pfx_p1"), 0.5)
            p2 = self._norm(self._get_zctrl("pfx_p2"), 0.5)
            hdr = f"Part FX Slot 1: {FX_TYPES[ft]}  (Drag 2D: X=Param 1, Y=FX Mix)"
            c.create_text(gx0, gy0 + 11, text=hdr, anchor="w", fill=COL_DIM,
                          font=self._fit_font(hdr, gw, self._fs(0.80), bold=True))
            # Tail / effect intensity visual
            poly = [gx0, g_bot]
            line = []
            for i in range(49):
                t = i / 48.0
                amp = math.exp(-t / max(0.10, 0.15 + p2 * 0.80)) * (0.15 + 0.80 * p0) if ft > 0 else 0.08
                py = g_bot - amp * gh
                poly.extend([gx0 + t * gw, py])
                line.extend([gx0 + t * gw, py])
            poly.extend([gx1, g_bot])
            c.create_polygon(poly, fill="#331c1c" if ft > 0 else "#1d1f26", outline="")
            c.create_line(line, fill=accent if ft > 0 else COL_DIM, width=2.4)
            hx, hy = gx0 + p1 * gw, g_bot - p0 * gh
            c.create_oval(hx - 8, hy - 8, hx + 8, hy + 8, fill=accent, outline="#ffffff", width=2)
            self.hitboxes.append((x0, gy0, x1, gy1, "xy_pad",
                                  {"gx0": gx0, "gx1": gx1, "gy0": g_top, "gy1": g_bot, "xk": "pfx_p1", "yk": "pfx_p0"}))
        elif self.fx_bank == 1:
            pt = self._norm(self._get_zctrl("portamento time"), 0.5)
            pud = self._norm(self._get_zctrl("portamento up/down"), 0.5)
            hdr = "Portamento Glide Curve  (Drag 2D: X=Time, Y=Up/Down Stretch)"
            c.create_text(gx0, gy0 + 11, text=hdr, anchor="w", fill=COL_DIM,
                          font=self._fit_font(hdr, gw, self._fs(0.80), bold=True))
            pts = []
            k_exp = 0.5 + pt * 4.0
            for i in range(49):
                t = i / 48.0
                y = 1.0 - math.exp(-t * (5.0 / max(0.4, k_exp)))
                pts.extend([gx0 + t * gw, g_bot - y * gh])
            c.create_line(pts, fill=accent, width=2.6)
            hx, hy = gx0 + pt * gw, g_bot - pud * gh
            c.create_oval(hx - 8, hy - 8, hx + 8, hy + 8, fill=accent, outline="#ffffff", width=2)
            self.hitboxes.append((x0, gy0, x1, gy1, "xy_pad",
                                  {"gx0": gx0, "gx1": gx1, "gy0": g_top, "gy1": g_bot, "xk": "portamento time", "yk": "portamento up/down"}))
        else:
            vs = self._norm(self._get_zctrl("velocity sens."), 0.5)
            vo = self._norm(self._get_zctrl("velocity offs."), 0.5)
            hdr = "Velocity Response Curve  (Drag 2D: X=Sensitivity, Y=Offset)"
            c.create_text(gx0, gy0 + 11, text=hdr, anchor="w", fill=COL_DIM,
                          font=self._fit_font(hdr, gw, self._fs(0.80), bold=True))
            pts = []
            for i in range(49):
                t = i / 48.0
                y = max(0.0, min(1.0, (1.0 - vs) + vs * t + (vo - 0.5) * 0.6))
                pts.extend([gx0 + t * gw, g_bot - y * gh])
            c.create_line(pts, fill=accent, width=2.6)
            hx, hy = gx0 + vs * gw, g_bot - vo * gh
            c.create_oval(hx - 8, hy - 8, hx + 8, hy + 8, fill=accent, outline="#ffffff", width=2)
            self.hitboxes.append((x0, gy0, x1, gy1, "xy_pad",
                                  {"gx0": gx0, "gx1": gx1, "gy0": g_top, "gy1": g_bot, "xk": "velocity sens.", "yk": "velocity offs."}))

        self._draw_bottom_grid(x0, gy1 + gap, x1, y1, "FX/Voice", accent)

    def _on_press(self, event):
        self.drag_target = None
        now = time.monotonic()
        for x0, y0, x1, y1, kind, payload in reversed(self.hitboxes):
            if x0 <= event.x <= x1 and y0 <= event.y <= y1:
                if kind == "all_pages":
                    self._toggle_all_pages()
                    return
                if kind == "eco":
                    self._toggle_eco()
                    return
                if kind == "tab":
                    if payload != self.active_tab:
                        self.active_tab = payload
                        self._live_swap(payload)
                        self._select_page(payload)
                        self.last_snapshot = None
                        self._draw()
                    return
                if kind in ("osc_bank", "flt_bank", "env_idx", "mod_bank", "fx_bank"):
                    if getattr(self, kind) != payload:
                        setattr(self, kind, payload)
                        self._live_swap(self.active_tab)
                        self.last_snapshot = None
                        self._draw()
                    return
                if kind == "cycle":
                    self._cycle_enum(self._get_zctrl(payload))
                    self.last_snapshot = None
                    self._draw()
                    return
                if kind == "env_graph":
                    da = math.hypot(event.x - payload["xa"], event.y - payload["g_top"])
                    dd = math.hypot(event.x - payload["xd"], event.y - payload["ys"])
                    dr = math.hypot(event.x - payload["xr"], event.y - (payload["g_bot"] - 8))
                    node = "A" if (da <= dd and da <= dr) else ("DS" if dd <= dr else "R")
                    ep = payload["ep"]
                    tid = ("env_graph", ep, node)
                    if tid == self.last_tap[0] and (now - self.last_tap[1]) <= DOUBLE_TAP_S:
                        self.last_tap = (None, 0.0)
                        rks = [f"{ep}_a"] if node == "A" else ([f"{ep}_d", f"{ep}_s"] if node == "DS" else [f"{ep}_r"])
                        for rk in rks:
                            z = self._get_zctrl(rk)
                            if z is not None:
                                z.reset_value()
                        self.last_snapshot = None
                        self._draw()
                        return
                    self.last_tap = (tid, now)
                    self.drag_target = ("env_node", dict(payload, node=node))
                    self._apply_drag(event.x, event.y)
                    return
                if kind in ("vfader", "hfader", "xy_pad"):
                    tid = (kind, payload.get("key") or payload.get("xk"))
                    if tid == self.last_tap[0] and (now - self.last_tap[1]) <= DOUBLE_TAP_S:
                        self.last_tap = (None, 0.0)
                        rks = [payload["key"]] if kind != "xy_pad" else [payload["xk"], payload["yk"]]
                        for rk in rks:
                            z = self._get_zctrl(rk)
                            if z is not None:
                                z.reset_value()
                        self.last_snapshot = None
                        self._draw()
                        return
                    self.last_tap = (tid, now)
                    self.drag_target = (kind, payload)
                    self._apply_drag(event.x, event.y)
                    return

    def _on_drag(self, event):
        if self.drag_target is not None:
            self._apply_drag(event.x, event.y)

    def _on_release(self, event):
        self.drag_target = None

    def _apply_drag(self, x, y):
        kind, p = self.drag_target
        if kind == "vfader" and p["ty1"] > p["ty0"]:
            self._set_norm(self._get_zctrl(p["key"]), (p["ty1"] - y) / (p["ty1"] - p["ty0"]))
        elif kind == "hfader" and p["tx1"] > p["tx0"]:
            self._set_norm(self._get_zctrl(p["key"]), (x - p["tx0"]) / (p["tx1"] - p["tx0"]))
        elif kind == "xy_pad":
            if p["gx1"] > p["gx0"]:
                self._set_norm(self._get_zctrl(p["xk"]), (x - p["gx0"]) / (p["gx1"] - p["gx0"]))
            if p["gy1"] > p["gy0"]:
                self._set_norm(self._get_zctrl(p["yk"]), (p["gy1"] - y) / (p["gy1"] - p["gy0"]))
        elif kind == "env_node":
            ep = p["ep"]
            seg_w = max(10.0, p["gw"] * 0.28)
            node = p["node"]
            if node == "A":
                self._set_norm(self._get_zctrl(f"{ep}_a"), (x - p["gx0"]) / seg_w)
            elif node == "DS":
                self._set_norm(self._get_zctrl(f"{ep}_d"), (x - p["xa"]) / seg_w)
                if p["g_bot"] > p["g_top"]:
                    self._set_norm(self._get_zctrl(f"{ep}_s"), (p["g_bot"] - y) / (p["g_bot"] - p["g_top"]))
            elif node == "R":
                self._set_norm(self._get_zctrl(f"{ep}_r"), (x - p["xs"]) / seg_w)
        self.last_snapshot = None
        self._draw()
