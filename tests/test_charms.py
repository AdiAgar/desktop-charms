"""Runs the real window with temporary settings and drives it.

Linux: python3 tests/test_charms.py
Qt version: CHARMS_QT=1 python tests/test_charms.py (always Qt on Windows and Mac)"""
import json
import os
import sys
import tempfile
import threading
import time
import traceback

TMP = tempfile.mkdtemp(prefix="charms-test-")
for name in ("APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME"):
    os.environ[name] = TMP
if sys.platform == "darwin":
    os.environ["HOME"] = TMP


def report(kind, error, trace):
    """Shows the failure on the GitHub build page, where the full log needs a sign-in."""
    message = "".join(traceback.format_exception(kind, error, trace))
    print(message, file=sys.stderr)
    if "GITHUB_ACTIONS" in os.environ:
        print("::error title=Test failed::" + message.replace("%", "%25").replace("\r", "").replace("\n", "%0A"))
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(1)


sys.excepthook = report
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import toolkit
import art
import core
import places
import sound

assert places.CONFIG.startswith(TMP), places.CONFIG
played = []
sound.play = lambda name, vol=.7: played.append(name)
core.random.seed(4)

if toolkit.QT:
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtWidgets import QApplication
    from PySide6.QtTest import QTest
    import qt_app
    app = QApplication([])
    strip = qt_app.Strip()
    strip.poller.stop()                      # the test decides where the pointer is

    def pump(secs):
        QTest.qWait(int(secs * 1000))

    def point(x, y):
        strip.look_at(x, y)
else:
    import gtk_app
    from gi.repository import GLib, Gtk
    strip = gtk_app.Strip(None)

    def pump(secs):
        GLib.timeout_add(int(secs * 1000), Gtk.main_quit)
        Gtk.main()

    def point(x, y):
        strip.pointer = (x, y)


def drag(x, y, dx, dy, let_go=True):
    strip.pressed(x, y)
    for i in range(1, 11):
        strip.moved(x + dx * i / 10, y + dy * i / 10)
        pump(.02)
    pump(.5)
    if let_go:
        strip.released()


def click(c, double=False):
    x, y = c.center(strip.cfg["scale"]) if not strip.cfg["through"] else (c.ax, 5)
    strip.pressed(x, y)
    assert strip.press and strip.press["c"] is c, c.kind
    strip.press["double"] = double
    strip.released()


def settle(limit=25):
    strip.pointer = None
    strip.cfg["breeze"], strip.gust = False, 0
    end = time.time() + limit
    while time.time() < end:
        pump(.3)
        if not any(c.busy() for c in strip.charms) and not strip.particles:
            return
    raise AssertionError("the charms never came to rest")


strip.cfg["breeze"] = False
settle()
assert [c.kind for c in strip.charms] == ["nimbu", "eye", "bell", "diya"]

c = strip.charms[1]                            # dragging moves it along the edge, and it stays tied to the edge
x0 = c.ax
drag(*c.center(strip.cfg["scale"]), 220, 600, let_go=False)
assert core.math.hypot(c.x - c.ax, c.y) <= c.length + core.PULL + 1
strip.released()
settle()
assert abs(c.ax - x0 - 220) < 12, (x0, c.ax)
assert abs(c.y - c.length) < 12

for kind in art.KINDS:                         # every charm can be added and clicked
    if kind not in [c.kind for c in strip.charms]:
        strip.add_charm(kind)
settle(40)
for c in list(strip.charms):
    click(c)
    pump(.6)
assert {"ward", "pop", "bell", "whoosh", "roar", "magic"} <= set(played), played
assert any(p.startswith("chime") for p in played)
nimbu = strip.charms[0]
nimbu.hung -= 5 * core.WEEK
click(nimbu, double=True)
assert time.time() - nimbu.hung < 5

eye = strip.charms[1]                          # the eye looks at the pointer
settle(40)
for _ in range(20):
    point(eye.ax + 500, 60)
    strip.wake()
    pump(.03)
assert eye.s["look"][0] > .5, eye.s["look"]

strip.set_through(True)                        # click-through: only the bead answers
sc = strip.cfg["scale"]
assert strip.at(*eye.center(sc)) is None and strip.at(eye.ax, 5) is eye
if toolkit.QT:
    point(*eye.center(sc))
    assert strip.passing is True
    point(eye.ax, 5)
    assert strip.passing is False
click(eye)
assert strip.cfg["through"] is False
if toolkit.QT:
    settle(40)
    point(*eye.center(sc))
    assert strip.passing is False
    point(strip.width / 2, 700)
    assert strip.passing is True

strip.set_rolled(True)                         # up to the small tab and back
pump(2.5)
assert strip.tab
strip.pressed(20, 10)
pump(2)
assert not strip.tab and strip.roll == 0

played.clear()                                 # a timer rings
strip.cfg["timers"].append([time.time() + .2, "1 min"])
pump(1.5)
assert "bell" in played and not strip.cfg["timers"]

menu = strip.menu_items(nimbu)
assert menu[0] == ("Nimbu mirchi", None)
n = len(strip.charms)
next(i for i in menu if i and i[0] == "Remove this charm")[1]()
assert len(strip.charms) == n - 1
if toolkit.QT:
    strip.popup(strip.charms[0], strip.pos())
    pump(.2)
    assert len(strip.menu.actions()) > 10
    strip.menu.close()
    pump(.1)
    assert strip.menu is None
    eye = strip.charms[0]                      # real Qt mouse events
    strip.wake()
    settle(40)
    x, y = eye.center(sc)
    before = strip.cfg["blocked"]
    QTest.mouseClick(strip, Qt.MouseButton.LeftButton, pos=QPointF(x, y).toPoint())
    assert strip.cfg["blocked"] == before + 1
    assert not strip.grab().toImage().isNull()

    got = []                                   # a second start talks to the first
    server = qt_app.listen(got.append)
    notes = []

    def send(args):
        began = time.time()
        notes.append((args, qt_app.send(args), round(time.time() - began, 2)))

    for args in (["--gust"], []):
        sender = threading.Thread(target=send, args=(args,))
        sender.start()
        end = time.time() + 10
        while sender.is_alive() and time.time() < end:   # the running copy must keep working to answer
            pump(.05)
        pump(.2)
    assert got == [["--gust"], []], (got, notes)
    server.close()

with open(places.CONFIG, encoding="utf-8") as f:
    saved = json.load(f)
assert len(saved["charms"]) == n - 1

if "CI" in os.environ and sys.platform in ("win32", "darwin"):   # never touches a real computer's login items
    assert not places.starts_at_login()
    places.start_at_login(True)
    assert places.starts_at_login()
    places.start_at_login(False)
    assert not places.starts_at_login()

if not toolkit.QT:                             # the eyes follow what the GNOME extension reports
    eye = next(c for c in strip.charms if c.kind == "eye")
    for side in (0, 1):
        strip.cursor_at(side, .5)
        pump(.6)
        assert (eye.s["look"][0] > .3) == bool(side), (side, eye.s["look"])
    pump(1.6)
    assert strip.pointer is None

if toolkit.QT:                                 # the word on the nazar battu moves smoothly with its tongue
    from PySide6.QtGui import QImage, QPainter
    import qtcairo

    def word_centre(i):
        """Where the word's centre is on the turning charm, which should be the same for every i."""
        image = QImage(80, 80, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        ctx = qtcairo.Context(painter)
        x, turn = 40 + i * .05, i * .002
        ctx.translate(x, 40)
        ctx.rotate(turn)
        ctx.scale(.5, .5)
        toolkit.text.fit(ctx, "हाय", 80, 46, (1, 1, 1))
        painter.end()
        data, line = bytes(image.constBits()), image.bytesPerLine()
        ink = [(px, py, data[py * line + px * 4 + 3]) for py in range(80) for px in range(80)]
        total = sum(v for _, _, v in ink)
        assert total > 0, "the word was not drawn"
        dx = sum(px * v for px, _, v in ink) / total + .5 - x
        dy = sum(py * v for _, py, v in ink) / total + .5 - 40
        return complex(dx, dy) * complex(core.math.cos(turn), -core.math.sin(turn))

    centres = [word_centre(i) for i in range(60)]
    jump = max(abs(b - a) for a, b in zip(centres, centres[1:]))
    assert jump < .08, f"the word jumps by {jump:.2f} pixels"

if toolkit.QT:                                 # start, command and quit, as separate programs
    import subprocess
    main = [sys.executable, os.path.join(places.HERE, "charms.py")]
    proc = subprocess.Popen(main)
    time.sleep(6)
    assert subprocess.run([*main, "--gust"], timeout=20).returncode == 0 and proc.poll() is None
    for rolled in (True, False):               # starting again rolls up, then down
        assert subprocess.run(main, timeout=20).returncode == 0
        time.sleep(1)
        with open(places.CONFIG, encoding="utf-8") as f:
            assert json.load(f)["rolled"] is rolled
    assert subprocess.run([*main, "--quit"], timeout=20).returncode == 0
    assert proc.wait(10) == 0

sound.build()
assert len(os.listdir(places.SOUNDS)) == 11
if sys.platform == "win32":
    sound.play_windows(os.path.join(places.SOUNDS, "pop.wav"), .5)
print("All checks passed", "(Qt)" if toolkit.QT else "(GTK)")
sys.stdout.flush()
os._exit(0)
