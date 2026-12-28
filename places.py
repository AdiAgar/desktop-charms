"""Where settings and sounds live, and how to start at login, on each system."""
import os
import plistlib
import sys

NAME = "desktop-charms"
HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
WIN, MAC = sys.platform == "win32", sys.platform == "darwin"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

if WIN:
    _config = os.environ.get("APPDATA") or os.path.join(HOME, "AppData", "Roaming")
    _cache = os.environ.get("LOCALAPPDATA") or os.path.join(HOME, "AppData", "Local")
elif MAC:
    _config = os.path.join(HOME, "Library", "Application Support")
    _cache = os.path.join(HOME, "Library", "Caches")
else:
    _config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config")
    _cache = os.environ.get("XDG_CACHE_HOME") or os.path.join(HOME, ".cache")
    _data = os.environ.get("XDG_DATA_HOME") or os.path.join(HOME, ".local", "share")
    EXTENSION = "desktop-charms@AdiAgar.github.io"
    LAUNCHER = os.path.join(_data, "applications", "desktop-charms.desktop")

CONFIG = os.path.join(_config, NAME, "state.json")
SOUNDS = os.path.join(_cache, NAME, "v1")
OWN = os.path.join(_config, NAME, "own")       # copies of your own pictures and sounds
AGENT = os.path.join(HOME, "Library", "LaunchAgents", "in.fun.DesktopCharms.plist")
AUTOSTART = os.path.join(_config, "autostart", "desktop-charms.desktop")


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
    os.replace(path + ".tmp", path)


def command():
    """The program and arguments that start this app."""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    program = sys.executable
    if WIN:                                    # pythonw does not open a console window
        quiet = os.path.join(os.path.dirname(program), "pythonw.exe")
        program = quiet if os.path.exists(quiet) else program
    return [program, os.path.join(HERE, "charms.py")]


def desktop_entry():
    return ("[Desktop Entry]\nType=Application\nName=Desktop Charms\nComment=Lucky charms on the top edge of your screen\n"
            f'Exec=/usr/bin/python3 "{os.path.join(HERE, "charms.py")}"\nIcon=face-smile\nCategories=Utility;\n')


def add_gnome_extension():
    """Installs and turns on the small GNOME extension that tells the charms where the cursor is."""
    from gi.repository import Gio
    schemas = Gio.SettingsSchemaSource.get_default()
    if not schemas or not schemas.lookup("org.gnome.shell", True):
        print("This needs the GNOME desktop.", file=sys.stderr)
        return 1
    for name in ("metadata.json", "extension.js"):
        with open(os.path.join(HERE, "gnome-extension", name), "rb") as f:
            write(os.path.join(_data, "gnome-shell", "extensions", EXTENSION, name), f.read())
    shell = Gio.Settings.new("org.gnome.shell")
    on, off = shell.get_strv("enabled-extensions"), shell.get_strv("disabled-extensions")
    if EXTENSION not in on:
        shell.set_strv("enabled-extensions", [*on, EXTENSION])
    if EXTENSION in off:
        shell.set_strv("disabled-extensions", [e for e in off if e != EXTENSION])
    Gio.Settings.sync()
    print("Done. Log out and back in once, and the eyes will follow your cursor.")
    if shell.get_boolean("disable-user-extensions"):
        print("Extensions are turned off on this computer. Turn them on in the Extensions app.")
    return 0


def starts_at_login():
    if WIN:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
                winreg.QueryValueEx(k, NAME)
            return True
        except OSError:
            return False
    return os.path.exists(AGENT if MAC else AUTOSTART)


def start_at_login(on):
    try:
        if WIN:
            import winreg
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
                if on:
                    winreg.SetValueEx(k, NAME, 0, winreg.REG_SZ, " ".join(f'"{p}"' for p in command()))
                elif starts_at_login():
                    winreg.DeleteValue(k, NAME)
            return
        path = AGENT if MAC else AUTOSTART
        if on and MAC:
            write(path, plistlib.dumps(dict(Label="in.fun.DesktopCharms", ProgramArguments=command(), RunAtLoad=True)))
        elif on:
            write(path, desktop_entry())
        elif os.path.exists(path):
            os.remove(path)
    except OSError as e:
        print("Could not change start at login:", e, file=sys.stderr)
