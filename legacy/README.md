# Native ZynAddSubFX widget

Preserved unchanged from the widgets_user implementation. It targets Zynthian's
native OSC/MIDI ZynAddSubFX engine, not the separate LV2 plugin. Its old loader
integration is archived in patches/03-zynaddsubfx-custom-widget.patch.

It is excluded from installation while UI patches are disabled. The LV2 bundle
contains the other 32 widgets; installing it never patches the native engine.
