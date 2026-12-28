// GNOME does not let an app see the cursor outside its own windows, so this tells the charms where it is.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {getPointerWatcher} from 'resource:///org/gnome/shell/ui/pointerWatcher.js';

const APP = 'in.fun.DesktopCharms';

export default class DesktopCharmsExtension extends Extension {
    enable() {
        this._name = Gio.bus_watch_name(Gio.BusType.SESSION, APP, Gio.BusNameWatcherFlags.NONE,
            (bus, _name, owner) => {
                this._stop();
                this._watch = getPointerWatcher().addWatch(40, (x, y) => this._tell(bus, owner, x, y));
            },
            () => this._stop());
    }

    disable() {
        Gio.bus_unwatch_name(this._name);
        this._stop();
    }

    _stop() {
        this._watch?.remove();
        this._watch = null;
    }

    // Sent as a share of the main screen, so display scaling does not matter.
    _tell(bus, owner, x, y) {
        const screen = Main.layoutManager.primaryMonitor;
        if (screen) {
            const at = [(x - screen.x) / screen.width, (y - screen.y) / screen.height];
            bus.emit_signal(owner, '/in/fun/DesktopCharms', APP, 'Cursor', new GLib.Variant('(dd)', at));
        }
    }
}
