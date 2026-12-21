#!/usr/bin/env python3
"""Regenerate the widget manifest and HTML help from widgets.json."""

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "ui-synths.zyngui.lv2"


def main():
    widgets = json.loads((ROOT / "widgets.json").read_text())
    ttl = [
        "# UI Synths: UIs for existing plugins, without duplicate lv2:Plugin declarations.",
        "@prefix ui: <http://lv2plug.in/ns/extensions/ui#> .",
        "@prefix zyngui: <http://zynthian.org/ns/lv2/zyngui#> .\n",
    ]
    for widget in widgets:
        name, filename = widget["name"], widget["file"]
        stem = Path(filename).stem
        symbol = stem.removeprefix("zynthian_widget_")
        uri = "http://zynthian.org/plugins/zyngui/user/ui-synths#" + symbol
        ttl.append(f'<{widget["uri"]}> ui:ui <{uri}> .\n'
                   f'<{uri}> a zyngui:widget ;\n'
                   f'    ui:binary <{filename}> ;\n'
                   f'    zyngui:apiVersion 1 ;\n'
                   f'    zyngui:help <{stem}.html> .\n')
        title = html.escape(name)
        pages = "".join(f"<li>{html.escape(page)}</li>" for page in widget["tabs"])
        if not pages:
            pages = "<li>Chorus modes and LFO rates</li>"
        outputs = ", ".join(html.escape(symbol) for symbol in widget["outputs"])
        help_text = (
            f"<h1>{title} — UI Synths</h1>\n"
            f"<p>{html.escape(widget['description'])}</p>\n"
            "<h2>Playing and editing</h2>\n"
            "<p>Select a tab and its bank or module, then use the four encoders. "
            "Drag a slider or graph to change its associated parameters. Double-tap "
            "a slider or supported graph handle to restore its default value. "
            "Hardware navigation: with ALT off, LEFT/RIGHT rotate chains, Short UP/DOWN "
            "rotate 2nd-level subsections/blocks, and Bold UP/DOWN rotate 1st-level sections; "
            "with ALT on, LEFT/RIGHT navigate 1st-level sections.</p>\n"
            "<h2>Pages</h2>\n<ul>" + pages + "</ul>\n"
            "<p>The page list shows the compact workstation tabs by default. Select a bank or module "
            "inside a tab to rebind its four encoders, or tap the top-right <b>A</b> button to toggle "
            "showing all original LV2 pages in the page list. Pages with filter, envelope or drawbar "
            "designations use Zynthian’s standard graphs.</p>\n"
            "<h2>Visualizations</h2>\n"
            "<p>Parameter curves illustrate the current settings; animated previews are "
            "illustrations, not captured audio. Live telemetry is available only from "
            "the plugin’s output control ports.</p>\n"
            + (f"<p>Available output controls: {outputs}.</p>\n" if outputs else
               "<p>This plugin exposes no output control ports; the widget displays input settings.</p>\n")
            + "<p>If an ECO button is shown, it limits demanding settings and restores the saved "
            "values when disabled. It changes plugin parameters and may change the sound.</p>\n"
        )
        (BUNDLE / f"{stem}.html").write_text(help_text)
    (BUNDLE / "manifest.ttl").write_text("\n".join(ttl))
    print(f"Updated manifest and {len(widgets)} help pages")


if __name__ == "__main__":
    main()
