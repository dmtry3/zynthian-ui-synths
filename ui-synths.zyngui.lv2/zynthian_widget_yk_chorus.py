#!/usr/bin/python3
# -*- coding: utf-8 -*-
# ******************************************************************************
# YK Chorus Widget for Zynthian (V5 800x480 & touchscreens)
# Part of UI Synths (zynthian-ui-synths)
#
# Roland Juno-60 style BBD Chorus UI with large tactile Mode buttons
# (OFF / I / II / I+II), live dual-LFO BBD modulation scope, and 2-way sync
# with Zynthian's 4 physical encoders.
# ******************************************************************************

import logging
import math
import re
import time
import tkinter

from zyngui import zynthian_gui_config
# Resolve the shared runtime by file path: Tomita imports widgets outside sys.path.
import importlib.util as _importlib_util
from pathlib import Path as _Path
import sys as _sys
_common_path = _Path(__file__).with_name("ui_synths_common.py")
_common_stamp = (_common_path.stat().st_mtime_ns, _common_path.stat().st_size)
_ui_synths_common = _sys.modules.get("_ui_synths_common")
if getattr(_ui_synths_common, "_source_stamp", None) != _common_stamp:
    _common_spec = _importlib_util.spec_from_file_location("_ui_synths_common", _common_path)
    _ui_synths_common = _importlib_util.module_from_spec(_common_spec)
    _common_spec.loader.exec_module(_ui_synths_common)
    _ui_synths_common._source_stamp = _common_stamp
    _sys.modules["_ui_synths_common"] = _ui_synths_common

MULTI_INSTANCE = True
UPDATE_PERIOD = 0.06
DOUBLE_TAP_S = 0.35

_PAL = _ui_synths_common.build_palette(zynthian_gui_config)
COL_BG = _PAL["bg"]
COL_PANEL = _PAL["panel"]
COL_PANEL_HI = _PAL["panel_hi"]
COL_BORDER = _PAL["border"]
COL_GRID = _PAL["grid"]
COL_TRACK = _PAL["track"]
COL_TEXT = _PAL["text"]
COL_DIM = _PAL["dim"]
ACCENT = "#4dabf7"
ACCENT_2 = "#ff922b"

PAGE_TITLE = "YK Chorus"


def _norm_key(name):
    return re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")


class zynthian_widget_yk_chorus(_ui_synths_common.SynthsWidgetBase):

    def __init__(self, parent):
        super().__init__(parent)
        self.last_snapshot = None
        self._ctrl_index = {}
        self._bound_proc_id = None
        self.hitboxes = []
        self.drag_target = None
        self.last_tap = (None, 0.0)
        self._font_cache = {}

        self.widget_canvas = _ui_synths_common.RetainedCanvas(
            self, highlightthickness=0, relief="flat", bg=COL_BG
        )
        self.widget_canvas.grid(sticky="news")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.widget_canvas.bind("<ButtonPress-1>", self._on_press)
        self.widget_canvas.bind("<B1-Motion>", self._on_drag)
        self.widget_canvas.bind("<ButtonRelease-1>", self._on_release)

    def set_processor(self, processor):
        super().set_processor(processor)
        if processor is None:
            return
        pid = id(processor)
        self._build_ctrl_index(processor)
        if self._bound_proc_id != pid:
            self._bound_proc_id = pid
            self._rebuild_pages()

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
        self._ctrl_index = idx

    def _get_zctrl(self, sym):
        if not self.processor:
            return None
        return self._ctrl_index.get(_norm_key(sym))

    def _rebuild_pages(self):
        if not self.processor:
            return
        items = [
            ("chorus_1_enable",   "Mode I"),
            ("chorus_2_enable",   "Mode II"),
            ("chorus_1_lfo_rate", "Rate I"),
            ("chorus_2_lfo_rate", "Rate II"),
        ]
        zlist = []
        for k, lbl in items:
            z = self._get_zctrl(k)
            if z is not None:
                z.short_name = lbl
                zlist.append(z)
        if zlist:
            self.set_widget_pages({PAGE_TITLE: zlist})
            self.after(25, self._sync_list)

    def _sync_list(self):
        try:
            if not self.processor or self.zyngui_control.get_current_processor() is not self.processor:
                return
            self.zyngui_control.fill_list()
            for i, row in enumerate(self.zyngui_control.list_data):
                if len(row) >= 5 and row[2] == PAGE_TITLE and row[3] is self.processor:
                    self.zyngui_control.select(i)
                    break
            self._draw()
        except Exception as e:
            logging.debug(f"YK Chorus widget sync error: {e}")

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
            v = float(z.get_value())
            vmin, vmax = float(z.value_min), float(z.value_max)
            if vmax <= vmin:
                return default
            return max(0.0, min(1.0, (v - vmin) / (vmax - vmin)))
        except Exception:
            return default

    @staticmethod
    def _set_norm(z, n):
        if z is None:
            return
        n = max(0.0, min(1.0, float(n)))
        vmin, vmax = float(z.value_min), float(z.value_max)
        if vmax > vmin:
            z.set_value(vmin + n * (vmax - vmin), send=True)

    @staticmethod
    def _set_bool(z, state):
        if z is None:
            return
        ticks = getattr(z, "ticks", None)
        if ticks and len(ticks) >= 2:
            z.set_value(ticks[1] if state else ticks[0], send=True)
        else:
            z.set_value(1.0 if state else 0.0, send=True)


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
        if not self.processor or self.width < 40 or self.height < 40:
            return
        snap = (
            self.width, self.height,
            round(self._raw(self._get_zctrl("chorus_1_enable")), 2),
            round(self._raw(self._get_zctrl("chorus_2_enable")), 2),
            round(self._raw(self._get_zctrl("chorus_1_lfo_rate")), 3),
            round(self._raw(self._get_zctrl("chorus_2_lfo_rate")), 3),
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

    def _fs(self, scale=1.0):
        base = max(9, min(14, self.height // 32))
        return max(8, int(round(base * scale)))

    def _draw(self):
        c = self.widget_canvas
        w, h = self.width, self.height
        if w < 40 or h < 40:
            return
        self.hitboxes = []

        pad = 6
        gap = 8
        c1_on = self._raw(self._get_zctrl("chorus_1_enable")) >= 0.5
        c2_on = self._raw(self._get_zctrl("chorus_2_enable")) >= 0.5
        r1 = self._raw(self._get_zctrl("chorus_1_lfo_rate"), 5.0)
        r2 = self._raw(self._get_zctrl("chorus_2_lfo_rate"), 8.3)

        # Header
        hdr_h = max(38, min(46, int(h * 0.11)))
        c.create_rectangle(pad, pad, w - pad, pad + hdr_h, fill=COL_PANEL, outline=ACCENT, width=1)
        c.create_text(pad + 12, pad + hdr_h / 2, text="YK CHORUS  —  JUNO-60 BBD ENSEMBLE",
                      anchor="w", fill=ACCENT, font=self._font(self._fs(1.0), bold=True))
        mode_lbl = "I + II" if (c1_on and c2_on) else ("MODE I" if c1_on else ("MODE II" if c2_on else "BYPASS"))
        c.create_text(w - pad - 12, pad + hdr_h / 2, text=mode_lbl,
                      anchor="e", fill="#51cf66" if (c1_on or c2_on) else COL_DIM,
                      font=self._font(self._fs(1.0), bold=True))

        # Big Retro Juno Mode Buttons
        btn_y0 = pad + hdr_h + gap
        btn_h = max(56, int(h * 0.19))
        btn_y1 = btn_y0 + btn_h
        modes = [
            ("OFF",     False, False, "#808496"),
            ("MODE I",  True,  False, ACCENT),
            ("MODE II", False, True,  ACCENT_2),
            ("I + II",  True,  True,  "#51cf66"),
        ]
        bw = (w - 2 * pad - 3 * gap) / 4
        for i, (lbl, m1, m2, col) in enumerate(modes):
            bx0 = pad + i * (bw + gap)
            act = (c1_on == m1 and c2_on == m2)
            c.create_rectangle(bx0, btn_y0, bx0 + bw, btn_y1,
                               fill=col if act else COL_PANEL,
                               outline=col if act else COL_BORDER, width=2 if act else 1)
            c.create_text(bx0 + bw / 2, (btn_y0 + btn_y1) / 2, text=lbl,
                          fill="#0d0e12" if act else COL_TEXT,
                          font=self._font(self._fs(1.15), bold=True))
            self.hitboxes.append((bx0, btn_y0, bx0 + bw, btn_y1, "mode", (m1, m2)))

        # Dual BBD LFO Scope (Interactive 2D Pad: X=Rate I, Y=Rate II)
        sl_h = 62
        sc_y0 = btn_y1 + gap
        sc_y1 = h - pad - sl_h - gap
        sc_accent = "#51cf66" if (c1_on and c2_on) else (ACCENT if c1_on else (ACCENT_2 if c2_on else COL_BORDER))
        c.create_rectangle(pad, sc_y0, w - pad, sc_y1, fill=COL_PANEL, outline=sc_accent, width=1)
        gx0, gx1 = pad + 14, w - pad - 14
        gy0, gy1 = sc_y0 + 22, sc_y1 - 12
        gw, gh = max(20, gx1 - gx0), max(20, gy1 - gy0)
        mid_y = (gy0 + gy1) / 2
        hdr_t = f"Dual BBD LFO Scope  (Drag 2D: X=Rate I [{r1:.2f}Hz], Y=Rate II [{r2:.2f}Hz])"
        c.create_text(gx0, sc_y0 + 11, text=hdr_t, anchor="w", fill=COL_DIM,
                      font=self._fit_font(hdr_t, gw, self._fs(0.78), bold=True))
        c.create_line(gx0, mid_y, gx1, mid_y, fill=COL_GRID, dash=(3, 4))

        for active, rate, col, ph in ((c1_on, r1, ACCENT, 0.0), (c2_on, r2, ACCENT_2, 1.4)):
            pts = []
            cycles = 1.0 + (rate / 10.0) * 6.0
            for i in range(97):
                t = i / 96.0
                y = math.sin(t * cycles * 2.0 * math.pi + ph)
                pts.extend([gx0 + t * gw, mid_y - y * (gh * 0.42)])
            c.create_line(pts, fill=col if active else COL_GRID, width=2.8 if active else 1.3)

        r1_n = self._norm(self._get_zctrl("chorus_1_lfo_rate"), 0.5)
        r2_n = self._norm(self._get_zctrl("chorus_2_lfo_rate"), 0.5)
        hx = gx0 + r1_n * gw
        hy = gy1 - r2_n * gh
        c.create_line(hx, gy0, hx, gy1, fill=COL_GRID, dash=(2, 3))
        c.create_line(gx0, hy, gx1, hy, fill=COL_GRID, dash=(2, 3))
        c.create_oval(hx - 9, hy - 9, hx + 9, hy + 9,
                      fill=sc_accent if (c1_on or c2_on) else COL_PANEL, outline="#ffffff", width=2)
        self.hitboxes.append((pad, sc_y0, w - pad, sc_y1, "xy_pad", {
            "gx0": gx0, "gx1": gx1, "gy0": gy0, "gy1": gy1,
            "xk": "chorus_1_lfo_rate", "yk": "chorus_2_lfo_rate",
        }))

        # Bottom 2 large horizontal rate faders
        fy0 = sc_y1 + gap
        fy1 = h - pad
        fw = (w - 2 * pad - gap) / 2
        self._draw_slider(pad, fy0, pad + fw, fy1, "chorus_1_lfo_rate", "Chorus I Rate", f"{r1:.2f} Hz", ACCENT if c1_on else COL_DIM)
        self._draw_slider(pad + fw + gap, fy0, w - pad, fy1, "chorus_2_lfo_rate", "Chorus II Rate", f"{r2:.2f} Hz", ACCENT_2 if c2_on else COL_DIM)

    def _draw_slider(self, x0, y0, x1, y1, key, lbl, val_str, col):
        c = self.widget_canvas
        z = self._get_zctrl(key)
        n = self._norm(z)
        c.create_rectangle(x0, y0, x1, y1, fill=COL_PANEL, outline=COL_BORDER, width=1)
        tx0, tx1 = x0 + 10, x1 - 10
        by1 = y1 - 8
        by0 = by1 - 16
        avail = max(24, (tx1 - tx0) - 6)
        c.create_text(tx0, y0 + 16, text=lbl, anchor="w", fill=COL_DIM,
                      font=self._fit_font(lbl, avail * 0.52, self._fs(0.9)))
        c.create_text(tx1, y0 + 16, text=val_str, anchor="e", fill=COL_TEXT,
                      font=self._fit_font(val_str, avail * 0.48, self._fs(0.95), bold=True))
        c.create_rectangle(tx0, by0, tx1, by1, fill=COL_TRACK, outline="")
        fx = tx0 + n * (tx1 - tx0)
        if fx > tx0 + 1:
            c.create_rectangle(tx0, by0, fx, by1, fill=col, outline="")
        c.create_line(fx, by0, fx, by1, fill="#ffffff", width=2)
        self.hitboxes.append((x0, y0, x1, y1, "hfader", {"key": key, "tx0": tx0, "tx1": tx1}))

    def _on_press(self, event):
        self.drag_target = None
        for x0, y0, x1, y1, kind, payload in reversed(self.hitboxes):
            if x0 <= event.x <= x1 and y0 <= event.y <= y1:
                if kind == "mode":
                    m1, m2 = payload
                    self._set_bool(self._get_zctrl("chorus_1_enable"), m1)
                    self._set_bool(self._get_zctrl("chorus_2_enable"), m2)
                    self.last_snapshot = None
                    self._draw()
                    return
                if kind in ("hfader", "xy_pad"):
                    now = time.monotonic()
                    tid = (kind, payload.get("key") or payload.get("xk"))
                    if tid == self.last_tap[0] and (now - self.last_tap[1]) <= DOUBLE_TAP_S:
                        self.last_tap = (None, 0.0)
                        rks = [payload["key"]] if kind == "hfader" else [payload["xk"], payload["yk"]]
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
        if kind == "hfader" and p["tx1"] > p["tx0"]:
            self._set_norm(self._get_zctrl(p["key"]), (x - p["tx0"]) / (p["tx1"] - p["tx0"]))
        elif kind == "xy_pad":
            if p["gx1"] > p["gx0"]:
                self._set_norm(self._get_zctrl(p["xk"]), (x - p["gx0"]) / (p["gx1"] - p["gx0"]))
            if p["gy1"] > p["gy0"]:
                self._set_norm(self._get_zctrl(p["yk"]), (p["gy1"] - y) / (p["gy1"] - p["gy0"]))
        self.last_snapshot = None
        self._draw()
