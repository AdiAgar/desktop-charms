"""The Linux window: GTK 3 through XWayland."""
import os
import shutil
import signal
import sys
import time

os.environ["GDK_BACKEND"] = "x11"  # native Wayland windows may not place themselves; XWayland ones may

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk

import bridge
import sound
from core import HEIGHT, WATCHERS, Show


class Strip(Show, Gtk.Window):
    """One transparent window along the top edge. Only the charms themselves take clicks."""

    def __init__(self, app):
        Gtk.Window.__init__(self, type=Gtk.WindowType.POPUP)
        self.app = app
        self.dialog = None
        self.forget = 0                        # timer that ends following a still cursor
        self.set_title("Desktop Charms")
        self.set_app_paintable(True)
        self.set_visual(self.get_screen().get_rgba_visual() or self.get_screen().get_system_visual())
        self.load()
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.SCROLL_MASK
                        | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        bridge.connect_draw(self, self.on_draw)
        self.connect("button-press-event", self.on_press)
        self.connect("button-release-event", self.on_release)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("scroll-event", self.on_scroll)
        self.connect("leave-notify-event", self.on_leave)
        self.get_screen().connect("monitors-changed", lambda *_: self.screen_changed())
        self.get_screen().connect("size-changed", lambda *_: self.screen_changed())
        self.realize()
        self.update_shape()
        self.show_all()
        self.begin()

    # ---- what Show needs ------------------------------------------------
    def place(self):
        disp = Gdk.Display.get_default()
        mon = disp.get_primary_monitor() or disp.get_monitor(0)
        if not mon:
            return
        g = mon.get_geometry()
        self.width, self.screen_h = g.width, g.height
        self.h = min(HEIGHT, g.height)
        w, h, x = (44, 30, self.tab_at(g.width)) if self.tab else (g.width, self.h, 0)
        self.set_size_request(w, h)
        self.resize(w, h)
        self.move(g.x + x, g.y)

    def redraw(self):
        self.queue_draw()

    def redraw_area(self, *rect):
        self.queue_draw_area(*rect)

    def set_input(self, rects):
        bridge.set_input_shape(self.get_window(), rects)

    def later(self, ms, fn):
        def run():
            fn()
            return False
        return GLib.timeout_add(ms, run)

    def cancel(self, source):
        GLib.source_remove(source)

    def cursor(self, name):
        self.get_window().set_cursor(Gdk.Cursor.new_from_name(self.get_display(), name) if name else None)

    def notify(self, message):
        if shutil.which("notify-send"):
            Gio.Subprocess.new(["notify-send", "-a", "Desktop Charms", "Desktop Charms", message],
                               Gio.SubprocessFlags.STDERR_SILENCE)

    def ask_file(self, title, kind, endings, done):
        d = Gtk.FileChooserDialog(title=title, action=Gtk.FileChooserAction.OPEN)
        d.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Choose", Gtk.ResponseType.ACCEPT)
        some = Gtk.FileFilter()
        some.set_name(kind)
        for e in endings:
            some.add_pattern("*." + "".join(f"[{ch}{ch.upper()}]" if ch.isalpha() else ch for ch in e))
        d.add_filter(some)
        self.show_dialog(d, d.get_filename, done)

    def ask_text(self, title, value, done):
        d = Gtk.Dialog(title=title)
        d.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Save", Gtk.ResponseType.ACCEPT)
        entry = Gtk.Entry(text=value, activates_default=True, width_chars=32, margin=16)
        d.get_content_area().add(entry)
        self.show_dialog(d, entry.get_text, done)

    def show_dialog(self, d, answer, done):
        if self.dialog:
            self.dialog.destroy()
        self.dialog = d

        def closed(_d, response):
            value = answer() if response == Gtk.ResponseType.ACCEPT else None
            self.dialog = None
            d.destroy()
            if value is not None:
                done(value)
        d.connect("response", closed)
        d.set_default_response(Gtk.ResponseType.ACCEPT)
        d.set_position(Gtk.WindowPosition.CENTER)
        d.show_all()
        d.present_with_time(Gtk.get_current_event_time())

    def quit(self):
        self.app.quit()

    # ---- events -----------------------------------------------------------
    def on_draw(self, _w, c):
        c.set_operator(cairo.OPERATOR_SOURCE)
        c.set_source_rgba(0, 0, 0, 0)
        c.paint()
        c.set_operator(cairo.OPERATOR_OVER)
        x0, _, x1, _ = c.clip_extents()
        self.paint(c, x0, x1)
        return True

    def on_press(self, _w, e):
        if e.button == 3 and e.type == Gdk.EventType.BUTTON_PRESS and not self.tab:
            c = self.at(e.x, e.y)
            if c:
                self.popup(c, e)
        elif e.type == Gdk.EventType.BUTTON_PRESS and (e.button == 1 or self.tab):
            self.pressed(e.x, e.y)
        elif e.button == 1 and e.type == Gdk.EventType._2BUTTON_PRESS and self.press:
            self.press["double"] = True
        return True

    def on_motion(self, _w, e):
        self.moved(e.x, e.y)
        return True

    def on_release(self, _w, e):
        if e.button == 1:
            self.released()
        return True

    def on_leave(self, *_):
        self.pointer = None

    def cursor_at(self, x, y):
        """The GNOME extension says where the cursor is, as a share of the main screen."""
        if self.tab or self.press or not any(c.kind in WATCHERS for c in self.charms):
            return
        self.pointer = (x * self.width, y * self.screen_h)
        if self.forget:
            self.cancel(self.forget)
        self.forget = self.later(1500, self.cursor_still)
        if time.monotonic() - self.last > .03:
            self.wake()

    def cursor_still(self):
        self.forget = 0
        if not self.press:
            self.pointer = None

    def on_scroll(self, _w, e):
        ok, _dx, dy = e.get_scroll_deltas()
        if not ok:
            dy = {Gdk.ScrollDirection.UP: -1, Gdk.ScrollDirection.DOWN: 1}.get(e.direction, 0)
        self.scrolled(e.x, e.y, dy)
        return True

    def popup(self, c, event):
        menus = []

        def build(items):
            menu = Gtk.Menu()
            menus.append(menu)
            for entry in items:
                if entry is None:
                    m = Gtk.SeparatorMenuItem()
                elif len(entry) == 3:
                    m = Gtk.CheckMenuItem(label=entry[0], active=entry[1])
                    m.connect("toggled", lambda w, fn=entry[2]: fn(w.get_active()))
                else:
                    m = Gtk.MenuItem(label=entry[0])
                    if isinstance(entry[1], list):
                        m.set_submenu(build(entry[1]))
                    elif entry[1]:
                        m.connect("activate", lambda _w, fn=entry[1]: fn())
                    else:
                        m.set_sensitive(False)
                menu.append(m)
            return menu

        menu = self.menu = build(self.menu_items(c))
        menu.attach_to_widget(self, None)

        # XWayland can't see clicks on native Wayland windows, so also close
        # the menu once the pointer has been away from it for a moment.
        timer = [0]

        def close():
            timer[0] = 0
            menu.popdown()
            return False

        def cancel():
            if timer[0]:
                GLib.source_remove(timer[0])
                timer[0] = 0

        def crossing(_w, e):
            cancel()
            if e.type == Gdk.EventType.LEAVE_NOTIFY:
                timer[0] = GLib.timeout_add(1800, close)
            return False
        for m in menus:
            m.connect("enter-notify-event", crossing)
            m.connect("leave-notify-event", crossing)
        menu.connect("deactivate", lambda *_: cancel())
        menu.show_all()
        menu.popup_at_pointer(event)


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="in.fun.DesktopCharms", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.strip = None

    def do_command_line(self, cl):
        args = cl.get_arguments()[1:]
        first = self.strip is None
        if "--quit" in args:
            self.quit()
            return 0
        if first:
            sound.start()
            self.strip = Strip(self)
            self.get_dbus_connection().signal_subscribe(
                "org.gnome.Shell", "in.fun.DesktopCharms", "Cursor", "/in/fun/DesktopCharms", None,
                Gio.DBusSignalFlags.NONE, lambda *a: self.strip.cursor_at(*a[5].unpack()))
            self.hold()
        self.strip.command(args, first)
        return 0


def run(argv):
    GLib.set_prgname("desktop-charms")
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    return App().run(argv)
