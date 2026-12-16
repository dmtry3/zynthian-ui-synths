"""Shared, UI-thread-only support for the UI Synths widget extension bundle."""

from functools import wraps
import time
import tkinter
import tkinter.font

from zyngui import zynthian_gui_config
from zyngui import zynthian_widget_base


def _parse_hex(color):
    if not isinstance(color, str):
        return None
    s = color.strip()
    if not s.startswith("#"):
        return None
    h = s[1:]
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        return None
    try:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except ValueError:
        return None


def _fmt_hex(r, g, b):
    return f"#{max(0, min(255, int(round(r)))):02x}{max(0, min(255, int(round(g)))):02x}{max(0, min(255, int(round(b)))):02x}"


def mix_hex(c1, c2, t, fallback=None):
    """Linearly blend two #RRGGBB colors (t=0 -> c1, t=1 -> c2)."""
    rgb1 = _parse_hex(c1)
    rgb2 = _parse_hex(c2)
    if rgb1 is None or rgb2 is None:
        return fallback if fallback is not None else c1
    return _fmt_hex(
        rgb1[0] + (rgb2[0] - rgb1[0]) * t,
        rgb1[1] + (rgb2[1] - rgb1[1]) * t,
        rgb1[2] + (rgb2[2] - rgb1[2]) * t,
    )


def shift_hex(color, delta, fallback=None):
    """Brighten (delta > 0) or darken (delta < 0) a #RRGGBB color."""
    rgb = _parse_hex(color)
    if rgb is None:
        return fallback if fallback is not None else color
    return _fmt_hex(rgb[0] + delta, rgb[1] + delta, rgb[2] + delta)


def build_palette(cfg=None):
    """Derive a high-contrast workstation palette from Zynthian's theme config.

    Guarantees distinct track vs. panel and subtle grid vs. border even when
    the host theme uses identical or close base tokens.
    """
    cfg = cfg or zynthian_gui_config
    bg = getattr(cfg, "color_bg", "#0d0e12") or "#0d0e12"
    panel = getattr(cfg, "color_panel_bg", "#1b1c22") or "#1b1c22"
    panel_hi = getattr(cfg, "color_panel_hl", "#252730") or "#252730"
    border = getattr(cfg, "color_off", "#333644") or "#333644"
    text = getattr(cfg, "color_tx", "#f1f3f5") or "#f1f3f5"
    dim = getattr(cfg, "color_tx_off", "#808496") or "#808496"

    # Recessed slider track: clearly distinct from panel background
    rgb_p = _parse_hex(panel)
    rgb_bg = _parse_hex(bg)
    if rgb_p is not None and rgb_bg is not None:
        lum_p = 0.299 * rgb_p[0] + 0.587 * rgb_p[1] + 0.114 * rgb_p[2]
        if lum_p >= 24:
            track = mix_hex(panel, bg, 0.58, fallback="#101218")
            if track.lower() == panel.lower():
                track = shift_hex(panel, -18, fallback="#101218")
        else:
            track = shift_hex(panel, 22, fallback="#282a36")
    else:
        track = "#12141b" if str(panel).lower() != "#12141b" else "#282a36"

    # Subtle graph grid: dimmer than panel border, distinct from both border and panel
    grid = mix_hex(panel, border, 0.45, fallback="#262833")
    if grid.lower() == border.lower() or grid.lower() == panel.lower():
        grid = shift_hex(panel, 16, fallback="#262833")

    if panel_hi.lower() == panel.lower():
        panel_hi = shift_hex(panel, 16, fallback="#252730")

    return {
        "bg": bg,
        "panel": panel,
        "panel_hi": panel_hi,
        "border": border,
        "grid": grid,
        "track": track,
        "text": text,
        "dim": dim,
    }


def reset_zctrl(z):
    """Reset a controller to its default value safely across Tomita and mocks."""
    if z is None:
        return
    if hasattr(z, "reset_value"):
        try:
            z.reset_value()
            return
        except Exception:
            pass
    default = getattr(z, "value_default", None)
    if default is not None:
        z.set_value(default, send=True)


def _flatten(values):
    if len(values) == 1 and isinstance(values[0], (tuple, list)):
        values = values[0]
    if all(not isinstance(v, (tuple, list)) for v in values):
        return tuple(values)
    result = []
    for value in values:
        if isinstance(value, (tuple, list)):
            result.extend(_flatten(value))
        else:
            result.append(value)
    return tuple(result)


class RetainedCanvas(tkinter.Canvas):
    """Keep canvas items between layouts and send only changed data to Tk.

    Existing drawing functions describe a frame using create_* calls. Slots are
    reused by primitive type, option names and occurrence. Switching tabs can
    grow the pool once; unused items are hidden and reused on subsequent visits.
    No items are deleted during drawing and identical frames make no Tk calls.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._pool = {}
        self._counts = {}
        self._used = set()
        self._order = []
        self._z_order = []
        self._header_scale = None

    def begin_frame(self, header_scale=None):
        self._counts = {}
        self._used = set()
        self._order = []
        self._header_scale = header_scale

    def _create(self, kind, args, kwargs):
        coords = _flatten(args)
        hs = self._header_scale
        if hs is not None and len(coords) >= 2:
            pad, hdr_bottom, scale_x = hs
            ys = coords[1::2]
            if ys and min(ys) >= 0 and max(ys) <= hdr_bottom:
                out = list(coords)
                for i in range(0, len(out), 2):
                    out[i] = pad + (out[i] - pad) * scale_x
                coords = tuple(out)
        options = dict(kwargs)
        options.setdefault("state", "normal")
        shape = (kind, tuple(sorted(options)))
        index = self._counts.get(shape, 0)
        self._counts[shape] = index + 1
        key = (shape, index)
        slot = self._pool.get(key)
        if slot is None:
            item = super()._create(kind, coords, options)
            slot = [item, coords, options, False]
            self._pool[key] = slot
            self._z_order.append(item)
        else:
            item, old_coords, old_options, hidden = slot
            if old_coords != coords:
                super().coords(item, *coords)
            changed = {k: v for k, v in options.items() if old_options.get(k) != v}
            if hidden:
                changed["state"] = options["state"]
            if changed:
                super().itemconfigure(item, **changed)
            slot[:] = [item, coords, options, False]
        self._used.add(key)
        self._order.append(slot[0])
        return slot[0]

    def end_frame(self):
        self._header_scale = None
        for key, slot in self._pool.items():
            if key not in self._used and not slot[3]:
                super().itemconfigure(slot[0], state="hidden")
                slot[3] = True
        it = iter(self._z_order)
        if not all(item in it for item in self._order):
            pos = {item: i for i, item in enumerate(self._z_order)}
            last_p = -1
            mismatch = len(self._order)
            for idx, item in enumerate(self._order):
                p = pos.get(item, -1)
                if p <= last_p:
                    mismatch = idx
                    break
                last_p = p
            tail = self._order[mismatch:]
            for item in tail:
                super().tag_raise(item)
            tail_set = set(tail)
            self._z_order = [x for x in self._z_order if x not in tail_set] + tail


class SynthsWidgetBase(zynthian_widget_base.zynthian_widget_base):
    """Use Tomita's update lifecycle, preserving the workstation tab layouts."""

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        draw = cls.__dict__.get("_draw")
        if draw:
            @wraps(draw)
            def retained_draw(self, *args, **kwargs):
                canvas = self.widget_canvas
                w, h = getattr(self, "width", 0), getattr(self, "height", 0)
                hs = None
                btn_rect = None
                if w >= 120 and h >= 80:
                    pad = 6
                    gap = 6
                    hdr_h = max(36, min(46, int(h * 0.11)))
                    btn_w = 34
                    reserve = btn_w + gap
                    inner_w = max(1.0, w - 2 * pad)
                    scale_x = max(0.5, (inner_w - reserve) / inner_w)
                    hdr_bottom = pad + hdr_h + 4
                    hs = (pad, hdr_bottom, scale_x)
                    btn_rect = (w - pad - btn_w, pad, w - pad, pad + hdr_h)
                canvas.begin_frame(header_scale=hs)
                try:
                    res = draw(self, *args, **kwargs)
                    if hs is not None and btn_rect is not None:
                        pad, hdr_bottom, scale_x = hs
                        # Detect exact top/bottom/margin of this widget's own header buttons
                        hbs = getattr(self, "hitboxes", None)
                        if isinstance(hbs, list):
                            top_hbs = [
                                hb for hb in hbs
                                if len(hb) >= 4 and 0 <= hb[1] <= 12 and hb[3] <= hdr_bottom + 2
                            ]
                            if top_hbs:
                                ay0 = min(hb[1] for hb in top_hbs)
                                ay1 = max(hb[3] for hb in top_hbs)
                                r_pad = max(4, min(10, int(round(w - max(hb[2] for hb in top_hbs)))))
                                btn_rect = (w - r_pad - btn_w, ay0, w - r_pad, ay1)
                            for i, hb in enumerate(hbs):
                                if len(hb) >= 4 and hb[1] >= 0 and hb[3] <= hdr_bottom + 2:
                                    nx0 = pad + (hb[0] - pad) * scale_x
                                    nx1 = pad + (hb[2] - pad) * scale_x
                                    hbs[i] = (nx0, hb[1], nx1, hb[3]) + tuple(hb[4:])
                        # Draw compact top-right "A" button matching exact header height
                        canvas._header_scale = None
                        self._draw_all_pages_btn(canvas, btn_rect)
                    self._all_btn_rect = btn_rect
                    return res
                finally:
                    canvas.end_frame()
            cls._draw = retained_draw

        on_press = cls.__dict__.get("_on_press")
        if on_press:
            @wraps(on_press)
            def wrapped_press(self, event, *args, **kwargs):
                rect = getattr(self, "_all_btn_rect", None)
                if rect is not None and event is not None:
                    ax0, ay0, ax1, ay1 = rect
                    if ax0 <= event.x <= ax1 and ay0 <= event.y <= ay1:
                        self._toggle_all_pages()
                        return
                return on_press(self, event, *args, **kwargs)
            cls._on_press = wrapped_press

        get_mon = cls.__dict__.get("get_monitors")
        if get_mon:
            @wraps(get_mon)
            def throttled_get_monitors(self):
                if time.monotonic() < self._next_refresh:
                    return
                return get_mon(self)
            cls.get_monitors = throttled_get_monitors

        refresh = cls.__dict__.get("refresh_gui")
        if refresh:
            @wraps(refresh)
            def throttled_refresh(self):
                now = time.monotonic()
                if now < self._next_refresh:
                    return
                self._next_refresh = now + 0.06
                return refresh(self)
            cls.refresh_gui = throttled_refresh

    def __init__(self, parent):
        super().__init__(parent)
        self._next_refresh = 0.0
        self._original_screens = {}
        self._owned_screens = None
        self._active_screens = None
        self._show_all_pages = False
        self._all_btn_rect = None
        self._base_pal = build_palette(zynthian_gui_config)
        self._font_cache = {}
        self._tk_font_cache = {}
        self._fit_font_cache = {}

    def get_monitors(self):
        if time.monotonic() < self._next_refresh:
            return
        super().get_monitors()

    def _draw_all_pages_btn(self, canvas, rect):
        ax0, ay0, ax1, ay1 = rect
        pal = self._base_pal
        active = self._show_all_pages
        fill = "#ffd43b" if active else pal["panel"]
        outline = "#ffd43b" if active else pal["border"]
        fg = "#0d0e12" if active else pal["dim"]
        canvas.create_rectangle(ax0, ay0, ax1, ay1, fill=fill, outline=outline, width=2 if active else 1)
        fam = zynthian_gui_config.font_family
        fsz = max(9, min(13, int(round((ay1 - ay0) * 0.34))))
        canvas.create_text((ax0 + ax1) / 2.0, (ay0 + ay1) / 2.0, text="A", fill=fg, font=(fam, fsz, "bold"))

    def _apply_pages_mode(self):
        if not self.processor or self._owned_screens is None:
            return
        if self._show_all_pages and self._original_screens:
            merged = dict(self._owned_screens)
            for title, ctrls in self._original_screens.items():
                key = title if title not in merged else f"· {title}"
                merged[key] = ctrls
            self._active_screens = merged
        else:
            self._active_screens = dict(self._owned_screens)
        self.processor.ctrl_screens_dict = self._active_screens
        index = getattr(self.processor, "current_screen_index", 0)
        if not 0 <= index < len(self._active_screens):
            self.processor.current_screen_index = 0

    def _toggle_all_pages(self):
        self._show_all_pages = not self._show_all_pages
        self._apply_pages_mode()
        try:
            if (
                self.processor
                and getattr(self, "zyngui_control", None) is not None
                and self.zyngui_control.get_current_processor() is self.processor
            ):
                self.zyngui_control.fill_list()
        except Exception:
            pass
        if hasattr(self, "last_snapshot"):
            self.last_snapshot = None
        if hasattr(self, "_draw"):
            self._draw()

    def _fit_font(self, text, max_w, size, bold=False, min_size=7):
        """Return a font tuple shrunk to fit text within max_w pixels."""
        fam = zynthian_gui_config.font_family
        s = max(min_size, int(size))
        txt = str(text)
        if not txt or max_w <= 0:
            return (fam, s, "bold") if bold else (fam, s)
        ck = (txt, int(max_w), s, bool(bold), min_size)
        cached = self._fit_font_cache.get(ck)
        if cached is not None:
            return cached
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
        key = (s, bold)
        if key not in self._font_cache:
            self._font_cache[key] = (fam, s, "bold") if bold else (fam, s)
        res = self._font_cache[key]
        if len(self._fit_font_cache) >= 512:
            self._fit_font_cache.clear()
        self._fit_font_cache[ck] = res
        return res

    @staticmethod
    def _reset_zctrl(z):
        reset_zctrl(z)

    def set_processor(self, processor):
        if processor is not self.processor or (
            processor and processor.ctrl_screens_dict is not self._active_screens
        ):
            self._original_screens = dict(processor.ctrl_screens_dict) if processor else {}
            self._bound_proc_id = None
            self._owned_screens = None
            self._active_screens = None
            self._show_all_pages = False
        super().set_processor(processor)

    def set_widget_pages(self, pages):
        """Expose only the compact workstation pages; banks rebind their knobs."""
        self._owned_screens = dict(pages)
        self._apply_pages_mode()

    def show(self):
        self._next_refresh = 0.0
        super().show()

    def destroy(self):
        if self.processor and self.processor.ctrl_screens_dict is self._active_screens:
            self.processor.ctrl_screens_dict = self._original_screens
        super().destroy()
