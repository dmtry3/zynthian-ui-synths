"""Exercise widgets against the host lifecycle and a counting Tk backend.

TOMITA_UI_DIR may point to a real Tomita checkout to use its unmodified base
class. No display, audio client, hardware access or changes to chains are needed.
"""

import ast
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "ui-synths.zyngui.lv2"


class Frame:
    def __init__(self, *args, **kwargs):
        pass

    def __getattr__(self, name):
        return lambda *args, **kwargs: None

    def destroy(self):
        pass


class Canvas(Frame):
    def __init__(self, *args, **kwargs):
        self.items = {}
        self.calls = Counter()

    def _create(self, kind, coords, options):
        self.calls["create"] += 1
        item = len(self.items) + 1
        self.items[item] = [kind, coords, dict(options)]
        return item

    def coords(self, item, *coords):
        self.calls["coords"] += 1
        self.items[item][1] = coords

    def itemconfigure(self, item, **kwargs):
        self.calls["configure"] += 1
        self.items[item][2].update(kwargs)

    def tag_raise(self, item):
        self.calls["raise"] += 1

    def winfo_width(self):
        return 640

    def winfo_height(self):
        return 400


for _kind in ("rectangle", "text", "line", "oval", "polygon", "arc"):
    def _create_item(self, *args, _kind=_kind, **kwargs):
        return self._create(_kind, args, kwargs)
    setattr(Canvas, "create_" + _kind, _create_item)


class Font:
    def __init__(self, *args, **kwargs):
        self.size = kwargs.get("size", 10)

    def measure(self, text):
        return len(str(text)) * self.size * 0.6

    def metrics(self, *args):
        return self.size


class Controller:
    """Controller values and symbols from get_plugin_ports() on the instrument."""

    def __init__(self, info):
        self.symbol = info["symbol"]
        self.name = self.short_name = info["name"]
        self.value = info["value"]
        self.value_min = info["range"]["min"] or 0
        self.value_max = info["range"]["max"] or 1
        self.value_default = info["range"]["default"]
        self.value_range = self.value_max - self.value_min
        self.value_mid = (self.value_min + self.value_max) / 2
        self.is_integer = info["is_integer"]
        self.is_toggle = info["is_toggled"]
        self.is_logarithmic = info["is_logarithmic"]
        self.range_reversed = False
        self.labels = [p["label"] for p in info["scale_points"]] or None
        self.ticks = [p["value"] for p in info["scale_points"]] or None
        self.value2label = {str(p["value"]): p["label"] for p in info["scale_points"]}
        self.label2value = {p["label"]: p["value"] for p in info["scale_points"]}
        for attr in ("filter", "envelope", "drawbar"):
            if info[attr]:
                setattr(self, attr, info[attr])

    def get_value(self):
        return self.value

    def set_value(self, value, send=True):
        self.value = value

    def get_normalized_value(self):
        return (self.value - self.value_min) / (self.value_range or 1)

    def set_normalized_value(self, value, send=True):
        self.value = self.value_min + value * self.value_range

    def get_value2index(self):
        return min(range(len(self.ticks)), key=lambda i: abs(self.ticks[i] - self.value)) if self.ticks else 0

    def get_value2label(self, value=None):
        value = self.value if value is None else value
        return self.value2label.get(str(value), str(value))

    def reset_value(self):
        self.value = self.value_default


class HostBase(Frame):
    def __init__(self, parent):
        self.zyngui_control = parent
        self.zyngui = MagicMock()
        self.processor = None
        self.shown = False
        self.width = self.height = 1
        self.rows = 4
        self.monitors = None

    def set_processor(self, processor):
        self.processor = processor

    def show(self):
        self.shown = True

    def hide(self):
        self.shown = False

    def get_monitors(self):
        self.monitors = self.processor.engine.get_monitors_dict()

    def update(self):
        if self.shown and self.zyngui_control.shown:
            self.get_monitors()
            self.refresh_gui()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class WidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tk = types.ModuleType("tkinter")
        tk.Frame, tk.Canvas, tk.LAST = Frame, Canvas, "last"
        font = types.ModuleType("tkinter.font")
        font.Font = Font
        tk.font = font
        package = types.ModuleType("zyngui")
        config = types.ModuleType("zyngui.zynthian_gui_config")
        config.font_family = "sans"
        config.color_bg = config.color_tx = "#222222"
        config.zyngui = MagicMock()
        base = types.ModuleType("zyngui.zynthian_widget_base")
        base.zynthian_widget_base = HostBase
        cls.stub_modules = patch.dict(sys.modules, {
            "tkinter": tk, "tkinter.font": font, "zyngui": package,
            "zyngui.zynthian_gui_config": config, "zyngui.zynthian_widget_base": base,
        })
        cls.stub_modules.start()
        cls.addClassCleanup(cls.stub_modules.stop)
        package.zynthian_gui_config = config
        if os.environ.get("TOMITA_UI_DIR"):
            base = load("zyngui.zynthian_widget_base", Path(os.environ["TOMITA_UI_DIR"]) / "zyngui/zynthian_widget_base.py")
            sys.modules[base.__name__] = base
        package.zynthian_widget_base = base
        cls.modules = [load(p.stem, p) for p in sorted(BUNDLE.glob("zynthian_widget_*.py"))]
        cls.common = sys.modules["_ui_synths_common"]

    def make_widget(self, module):
        parent = MagicMock()
        parent.layout = {"rows": 4}
        parent.shown = True
        parent.screen_title = ""
        widget = getattr(module, module.__name__)(parent)
        sentinel = types.SimpleNamespace(symbol="unmapped", name="Unmapped", value=0,
                                         filter="cutoffFrequency", envelope="attack")
        processor = types.SimpleNamespace(controllers_dict={"unmapped": sentinel},
                                         ctrl_screens_dict={"Original": [sentinel]},
                                         engine=MagicMock(), id=1, preset_info=None,
                                         bank_name="", preset_name="")
        processor.engine.get_monitors_dict.return_value = {}
        widget.set_processor(processor)
        widget.width, widget.height = 640, 400
        return widget, processor, sentinel

    def test_all_widgets_load_render_and_preserve_host_designations(self):
        self.assertEqual(len(self.modules), 16)
        with patch("time.monotonic", return_value=100):
            for module in self.modules:
                with self.subTest(module=module.__name__):
                    widget, processor, sentinel = self.make_widget(module)
                    widget.show()
                    widget.update()
                    self.assertEqual(sentinel.filter, "cutoffFrequency")
                    self.assertEqual(sentinel.envelope, "attack")
                    self.assertIn("Original", processor.ctrl_screens_dict)
                    tabs = getattr(module, "TABS", [None])
                    for _ in range(2):
                        for tab in tabs:
                            if tab is not None:
                                widget.active_tab = tab
                            widget._draw()
                    created = widget.widget_canvas.calls["create"]
                    for tab in tabs:
                        if tab is not None:
                            widget.active_tab = tab
                        widget._draw()
                    self.assertEqual(widget.widget_canvas.calls["create"], created)
                    widget.hide()
                    processor.engine.get_monitors_dict.reset_mock()
                    widget.update()
                    processor.engine.get_monitors_dict.assert_not_called()

    def test_retained_canvas_sends_only_changes_and_restores_hidden_items(self):
        canvas = self.common.RetainedCanvas()
        def draw(x=10, extra=True):
            canvas.begin_frame()
            first = canvas.create_rectangle(0, 0, x, 20, fill="red")
            if extra:
                canvas.create_text(5, 5, text="test")
            canvas.end_frame()
            return first
        item = draw()
        before = canvas.calls.copy()
        self.assertEqual(draw(), item)
        self.assertEqual(canvas.calls, before)
        draw(11)
        self.assertEqual(canvas.calls["coords"], before["coords"] + 1)
        self.assertEqual(canvas.calls["create"], 2)
        draw(11, False)
        self.assertEqual(canvas.items[2][2]["state"], "hidden")
        draw(11, True)
        self.assertEqual(canvas.items[2][2]["state"], "normal")
        self.assertEqual(canvas.calls["create"], 2)

    def test_compact_pages_replace_raw_pages_and_restore_them_on_destroy(self):
        widget, processor, sentinel = self.make_widget(self.modules[0])
        processor.current_screen_index = 199
        widget.set_widget_pages({"Main": ["custom"], "Filter": ["filter"]})
        self.assertEqual(processor.ctrl_screens_dict, {"Main": ["custom"], "Filter": ["filter"]})
        self.assertEqual(processor.current_screen_index, 0)
        self.assertEqual(processor.controllers_dict, {"unmapped": sentinel})
        widget.destroy()
        self.assertEqual(processor.ctrl_screens_dict, {"Original": [sentinel]})

    def test_x42_draws_at_most_once_per_tick(self):
        for module in self.modules:
            if "x42" not in module.__name__:
                continue
            with self.subTest(module=module.__name__), patch("time.monotonic", return_value=100):
                widget, _, _ = self.make_widget(module)
                widget.show()
                widget._draw = MagicMock()
                widget.update()
                self.assertEqual(widget._draw.call_count, 1)
                widget.update()
                self.assertEqual(widget._draw.call_count, 1)

    def test_bundle_references_all_modules_and_help(self):
        manifest = (BUNDLE / "manifest.ttl").read_text()
        widgets = json.loads((ROOT / "widgets.json").read_text())
        self.assertEqual(len(widgets), 16)
        self.assertNotIn("lv2:Plugin", manifest.replace("# UI Synths: UIs for existing plugins, without duplicate lv2:Plugin declarations.", ""))
        for widget in widgets:
            self.assertIn("<" + widget["uri"] + "> ui:ui", manifest)
            self.assertIn("<" + widget["file"] + ">", manifest)
            self.assertTrue((BUNDLE / widget["file"]).with_suffix(".html").is_file())
            tree = ast.parse((BUNDLE / widget["file"]).read_text())
            self.assertFalse(any(isinstance(n, ast.FunctionDef) and n.name == "update" for n in ast.walk(tree)))

    def test_bindings_with_real_device_controller_metadata(self):
        capture = os.environ.get("UI_SYNTHS_PORTS")
        if not capture:
            self.skipTest("UI_SYNTHS_PORTS not set for real-device controller metadata")
        plugins = {p["uri"]: p for p in json.loads(Path(capture).read_text())["plugins"]}
        entries = {Path(p["file"]).stem: p for p in json.loads((ROOT / "widgets.json").read_text())}
        with patch("time.monotonic", return_value=100):
            for module in self.modules:
                with self.subTest(module=module.__name__):
                    widget, processor, _ = self.make_widget(module)
                    controls = plugins[entries[module.__name__]["uri"]]["controllers"]
                    processor.controllers_dict = {p["symbol"]: Controller(p) for p in controls}
                    original = list(processor.controllers_dict.values())
                    processor.ctrl_screens_dict = {
                        f"Raw {i // 4}": original[i:i + 4] for i in range(0, len(original), 4)
                    }
                    processor.current_screen_index = len(processor.ctrl_screens_dict) - 1
                    widget.set_processor(processor)
                    expected = list(module.TABS) if hasattr(module, "TABS") else [module.PAGE_TITLE]
                    if module.__name__ == "zynthian_widget_monique":
                        # The installed Monique exposes only part of its parameter set.
                        self.assertTrue(processor.ctrl_screens_dict)
                        self.assertTrue(set(processor.ctrl_screens_dict) <= set(expected))
                    else:
                        self.assertEqual(list(processor.ctrl_screens_dict), expected)
                    self.assertLessEqual(len(processor.ctrl_screens_dict), 8)
                    self.assertLess(processor.current_screen_index, len(expected))
                    self.assertEqual(list(processor.controllers_dict.values()), original)
                    widget.show()
                    for tab in getattr(module, "TABS", [None]):
                        if tab is not None:
                            widget.active_tab = tab
                        widget._draw()
                    for page in processor.ctrl_screens_dict.values():
                        self.assertLessEqual(len(page), 4)
                        for controller in page:
                            self.assertIn(controller, original)

    def test_subbank_rebinds_controls_without_adding_pages(self):
        module = next(m for m in self.modules if m.__name__ == "zynthian_widget_vitalium")
        widget, processor, _ = self.make_widget(module)
        bank0 = ["macro_control_1", "macro_control_2", "macro_control_3", "macro_control_4"]
        bank1 = ["portamento_time", "voice_transpose", "voice_tune", "velocity_track"]
        keys = bank0 + bank1
        processor.controllers_dict = {
            key: types.SimpleNamespace(symbol=key, name=key, value=0) for key in keys
        }
        widget.set_processor(processor)
        widget._rebuild_all_pages()
        pages = list(processor.ctrl_screens_dict)
        self.assertEqual(processor.ctrl_screens_dict["Macro"], [processor.controllers_dict[k] for k in bank0])
        widget.macro_bank = 1
        widget._live_swap_encoders("Macro")
        self.assertEqual(list(processor.ctrl_screens_dict), pages)
        self.assertEqual(processor.ctrl_screens_dict["Macro"], [processor.controllers_dict[k] for k in bank1])

    def test_monique_subbanks_and_module_selectors_keep_six_pages(self):
        module = next(m for m in self.modules if m.__name__ == "zynthian_widget_monique")
        widget, processor, _ = self.make_widget(module)
        controls = {}
        def controller(key):
            return controls.setdefault(key, types.SimpleNamespace(symbol=key, name=key, value=0, ticks=[]))
        widget._get_zctrl = controller
        widget._rebuild_all_pages()
        self.assertEqual(list(processor.ctrl_screens_dict), module.TABS)
        for title, tab in module.ENCODER_PAGES:
            widget._apply_page_to_state(title)
            widget._live_swap_encoders(title)
            self.assertEqual(list(processor.ctrl_screens_dict), module.TABS)
            self.assertEqual(processor.ctrl_screens_dict[tab], [controller(key) for key, _ in widget._page_items(title)])
        widget._draw = MagicMock()
        for kind, payload in [("flt_idx", 1), ("env_idx", 2), ("arp_step_toggle", (5, 1))]:
            widget._find_hit = lambda x, y, kind=kind, payload=payload: (kind, payload)
            widget._on_press(types.SimpleNamespace(x=10, y=10))
            self.assertEqual(list(processor.ctrl_screens_dict), module.TABS)

    def test_palette_contrast_and_fit_font_across_all_widgets(self):
        for module in self.modules:
            with self.subTest(widget=module.__name__):
                self.assertNotEqual(
                    module.COL_TRACK.lower(), module.COL_PANEL.lower(),
                    f"{module.__name__}: COL_TRACK must contrast with COL_PANEL",
                )
                self.assertNotEqual(
                    module.COL_GRID.lower(), module.COL_BORDER.lower(),
                    f"{module.__name__}: COL_GRID must contrast with COL_BORDER",
                )
                widget, _, _ = self.make_widget(module)
                self.assertTrue(callable(getattr(widget, "_fit_font", None)))
                fitted = widget._fit_font("Very Long Filter Parameter Name", 40, 12, bold=True)
                self.assertIsInstance(fitted, (tuple, Font))
                size = fitted[1] if isinstance(fitted, tuple) else fitted.size
                self.assertGreaterEqual(size, 6)

    def test_all_pages_toggle_button_shows_and_hides_raw_pages(self):
        for module in self.modules:
            with self.subTest(widget=module.__name__):
                widget, processor, _ = self.make_widget(module)
                raw_screens = {"Raw 1": [MagicMock()], "Raw 2": [MagicMock()]}
                processor.ctrl_screens_dict = dict(raw_screens)
                widget.set_processor(processor)
                widget.set_widget_pages({"Tab 1": [MagicMock()]})
                widget.show()
                widget._draw()

                self.assertEqual(list(processor.ctrl_screens_dict), ["Tab 1"])
                self.assertIsNotNone(widget._all_btn_rect)
                ax0, ay0, ax1, ay1 = widget._all_btn_rect
                cx, cy = (ax0 + ax1) / 2.0, (ay0 + ay1) / 2.0

                # Tap "A" -> shows raw plugin pages alongside workstation tabs
                widget._on_press(types.SimpleNamespace(x=cx, y=cy))
                self.assertTrue(widget._show_all_pages)
                self.assertIn("Raw 1", processor.ctrl_screens_dict)
                self.assertIn("Raw 2", processor.ctrl_screens_dict)
                self.assertIn("Tab 1", processor.ctrl_screens_dict)

                # Tap "A" again -> hides raw pages back to compact workstation tabs
                widget._on_press(types.SimpleNamespace(x=cx, y=cy))
                self.assertFalse(widget._show_all_pages)
                self.assertEqual(list(processor.ctrl_screens_dict), ["Tab 1"])

    def test_hardware_navigation_alt_short_bold_and_left_right(self):
        cfg = sys.modules["zyngui.zynthian_gui_config"]
        # Simulate V5 custom switch wiring: swi 14 = UP (Push), swi 18 = DOWN (Push),
        # swi 17 = LEFT (Push), swi 19 = RIGHT (Push). Index = swi - 4.
        custom_actions = [{} for _ in range(20)]
        custom_actions[14 - 4] = {"P": "ARROW_UP", "S": "", "B": ""}
        custom_actions[18 - 4] = {"P": "ARROW_DOWN", "S": "", "B": ""}
        custom_actions[17 - 4] = {"P": "ARROW_LEFT", "S": "", "B": ""}
        custom_actions[19 - 4] = {"P": "ARROW_RIGHT", "S": "", "B": ""}
        cfg.custom_switch_ui_actions = custom_actions

        # 1) Multi-level synth (Vitalium):
        vit_mod = next(m for m in self.modules if m.__name__ == "zynthian_widget_vitalium")
        widget, processor, _ = self.make_widget(vit_mod)
        widget.zyngui_control.get_alt_mode = MagicMock(return_value=False)
        widget.zyngui_control.param_editor_zctrl = None
        widget.zyngui.alt_mode = False
        widget.set_widget_pages({t: [MagicMock()] for t in vit_mod.TABS})
        widget.active_tab = "Macro"
        widget.macro_bank = 0

        # ALT disabled: LEFT / RIGHT must NOT be captured (standard chain rotation)
        self.assertFalse(widget.cuia_arrow_left())
        self.assertFalse(widget.cuia_arrow_right())
        self.assertFalse(widget.switch(17, "P"))
        self.assertFalse(widget.switch(19, "P"))
        self.assertEqual(widget.active_tab, "Macro")

        # ALT disabled: Short UP / DOWN rotates 2nd-level subsections (blocks)
        self.assertTrue(widget.cuia_arrow_down())
        self.assertEqual(widget.active_tab, "Macro")
        self.assertEqual(widget.macro_bank, 1)
        self.assertTrue(widget.cuia_arrow_up())
        self.assertEqual(widget.macro_bank, 0)
        self.assertTrue(widget.cuia_arrow_up())
        self.assertEqual(widget.macro_bank, 3)  # wraps around 4 macro banks

        # V5 physical push-bound UP/DOWN: Push is deferred, Short steps subsection, Bold steps section
        self.assertTrue(widget.switch(18, "P"))  # deferred
        self.assertEqual(widget.macro_bank, 3)
        self.assertTrue(widget.switch(18, "S"))  # short release -> subsection
        self.assertEqual(widget.macro_bank, 0)
        self.assertEqual(widget.active_tab, "Macro")

        self.assertTrue(widget.switch(18, "P"))  # deferred
        self.assertTrue(widget.switch(18, "B"))  # bold release -> 1st-level section
        self.assertEqual(widget.active_tab, "Osc")
        self.assertTrue(widget.switch(14, "B"))  # bold UP -> back to Macro
        self.assertEqual(widget.active_tab, "Macro")

        # Bold CUIA UP / DOWN also rotates 1st-level sections
        self.assertTrue(widget.cuia_arrow_down(["B"]))
        self.assertEqual(widget.active_tab, "Osc")
        self.assertTrue(widget.cuia_arrow_up("B"))
        self.assertEqual(widget.active_tab, "Macro")

        # ALT enabled: LEFT / RIGHT navigates 1st-level sections
        widget.zyngui_control.get_alt_mode.return_value = True
        self.assertTrue(widget.cuia_arrow_right())
        self.assertEqual(widget.active_tab, "Osc")
        self.assertTrue(widget.cuia_arrow_left())
        self.assertEqual(widget.active_tab, "Macro")
        self.assertTrue(widget.cuia_arrow_left())
        self.assertEqual(widget.active_tab, "FX")

        # 2) Multi-level effect (Aether): Short UP/DOWN toggles sub_bank; Bold switches tab & resets sub_bank
        aet_mod = next(m for m in self.modules if m.__name__ == "zynthian_widget_aether")
        aw, _, _ = self.make_widget(aet_mod)
        aw.zyngui_control.get_alt_mode = MagicMock(return_value=False)
        aw.zyngui_control.param_editor_zctrl = None
        aw.zyngui.alt_mode = False
        aw.set_widget_pages({t: [MagicMock()] for t in aet_mod.TABS})
        aw.active_tab = "Mix & Space"
        aw.sub_bank = 0
        self.assertTrue(aw.cuia_arrow_down())
        self.assertEqual(aw.sub_bank, 1)
        self.assertEqual(aw.active_tab, "Mix & Space")
        self.assertTrue(aw.cuia_arrow_down(["B"]))
        self.assertEqual(aw.active_tab, "Early")
        self.assertEqual(aw.sub_bank, 0)

        # 3) Single-level tabbed effect (Shiroverb): Short & Bold rotate tabs; LEFT/RIGHT only with ALT
        rev_mod = next(m for m in self.modules if m.__name__ == "zynthian_widget_shiroverb")
        rw, _, _ = self.make_widget(rev_mod)
        rw.zyngui_control.get_alt_mode = MagicMock(return_value=False)
        rw.zyngui_control.param_editor_zctrl = None
        rw.zyngui.alt_mode = False
        rw.set_widget_pages({t: [MagicMock()] for t in rev_mod.TABS})
        rw.active_tab = rev_mod.TABS[0]
        self.assertFalse(rw.cuia_arrow_left())
        self.assertFalse(rw.cuia_arrow_right())
        self.assertTrue(rw.cuia_arrow_down())
        self.assertEqual(rw.active_tab, rev_mod.TABS[1])
        self.assertTrue(rw.cuia_arrow_up(["B"]))
        self.assertEqual(rw.active_tab, rev_mod.TABS[0])
        rw.zyngui_control.get_alt_mode.return_value = True
        self.assertTrue(rw.cuia_arrow_right())
        self.assertEqual(rw.active_tab, rev_mod.TABS[1])

        # 4) All 10 multi-level widgets step cleanly across every tab without raising
        multi_names = {
            "zynthian_widget_aether", "zynthian_widget_argotlunar2",
            "zynthian_widget_chowtapemodel", "zynthian_widget_calf_organ",
            "zynthian_widget_monique", "zynthian_widget_noize_mak3r",
            "zynthian_widget_ob-xf", "zynthian_widget_ripplerx",
            "zynthian_widget_vaporizer2", "zynthian_widget_vitalium",
        }
        for mod in self.modules:
            if mod.__name__ not in multi_names:
                continue
            with self.subTest(multi=mod.__name__):
                w, _, _ = self.make_widget(mod)
                w.zyngui_control.get_alt_mode = MagicMock(return_value=False)
                w.zyngui_control.param_editor_zctrl = None
                w.zyngui.alt_mode = False
                w.set_widget_pages({t: [MagicMock()] for t in mod.TABS})
                for tab in mod.TABS:
                    w.active_tab = tab
                    self.assertTrue(w.cuia_arrow_down())
                    self.assertTrue(w.cuia_arrow_up())


if __name__ == "__main__":
    unittest.main()
