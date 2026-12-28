"""The Windows and Mac window, made with Qt."""
import getpass
import signal
import sys
import time

from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QCursor, QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QInputDialog, QMenu, QSystemTrayIcon, QWidget

import art
import places
import qtcairo
import sound
from core import HEIGHT, WATCHERS, Show

SERVER = "desktop-charms-" + getpass.getuser()
CURSORS = {"grab": Qt.CursorShape.OpenHandCursor, "grabbing": Qt.CursorShape.ClosedHandCursor}


if places.WIN:
    import ctypes
    _u = ctypes.WinDLL("user32")
    _u.GetWindowLongPtrW.restype = _u.SetWindowLongPtrW.restype = ctypes.c_ssize_t
    _u.GetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int]
    _u.SetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]

    def prepare(widget):
        pass

    def set_passes_clicks(widget, on):
        """WS_EX_TRANSPARENT on a WS_EX_LAYERED window sends clicks to whatever is behind."""
        hwnd, ex_style = int(widget.winId()), -20
        style = _u.GetWindowLongPtrW(hwnd, ex_style) | 0x80000
        _u.SetWindowLongPtrW(hwnd, ex_style, style | 0x20 if on else style & ~0x20)

elif places.MAC:
    import ctypes
    import ctypes.util
    _o = ctypes.CDLL(ctypes.util.find_library("objc"))
    _o.sel_registerName.restype = _o.objc_getClass.restype = ctypes.c_void_p
    _o.sel_registerName.argtypes = _o.objc_getClass.argtypes = [ctypes.c_char_p]

    def _send(obj, name, *args, types=(), result=None):
        call = ctypes.CFUNCTYPE(result, ctypes.c_void_p, ctypes.c_void_p, *types)(("objc_msgSend", _o))
        return call(obj, _o.sel_registerName(name), *args)

    def _native(widget):
        return _send(int(widget.winId()), b"window", result=ctypes.c_void_p)

    def prepare(widget):
        app = _send(_o.objc_getClass(b"NSApplication"), b"sharedApplication", result=ctypes.c_void_p)
        _send(app, b"setActivationPolicy:", 1, types=(ctypes.c_long,), result=ctypes.c_bool)  # no Dock icon
        win = _native(widget)
        if win:                                # every desktop, and still while Mission Control is open
            _send(win, b"setCollectionBehavior:", 1 | 1 << 4 | 1 << 6, types=(ctypes.c_ulong,))

    def come_forward():
        """An app without a Dock icon has to ask before its dialogs can be typed in."""
        app = _send(_o.objc_getClass(b"NSApplication"), b"sharedApplication", result=ctypes.c_void_p)
        _send(app, b"activateIgnoringOtherApps:", True, types=(ctypes.c_bool,))

    def set_passes_clicks(widget, on):
        win = _native(widget)
        if win:
            _send(win, b"setIgnoresMouseEvents:", bool(on), types=(ctypes.c_bool,))

else:                                          # only for trying the Qt version on Linux
    def prepare(widget):
        pass

    def set_passes_clicks(widget, on):
        pass


if not places.MAC:
    def come_forward():
        pass


def picture(size):
    """The evil eye, for the tray and the app icon."""
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    c = qtcairo.Context(p)
    k = size / 92
    c.scale(k, k)
    c.translate(46, 46 - 50)
    # only the round eye, which art.eye draws around (0, 50)
    c.rectangle(-46, 4, 92, 92)
    c.clip()
    art.eye(c, dict(look=[0, 0], blink=0, lag=0, shake=0, squash=0, glow=0, t=0))
    p.end()
    return pix


class Strip(Show, QWidget):
    """One transparent window along the top edge. It takes clicks only while the pointer is on a charm."""

    def __init__(self):
        QWidget.__init__(self, None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.Tool | Qt.WindowType.NoDropShadowWindowHint
                         | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setWindowTitle("Desktop Charms")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.setMouseTracking(True)
        self.rects, self.passing, self.menu, self.away, self.dialog = [], None, None, 0, None
        self.seen, self.seen_at = None, 0
        self.load()
        self.show()
        prepare(self)
        self.update_shape()
        self.tray = QSystemTrayIcon(QIcon(picture(64)), self)
        self.tray.setToolTip("Desktop Charms")
        self.tray_menu = QMenu()
        self.fill_tray()
        self.tray_menu.aboutToShow.connect(self.fill_tray)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.show()
        self.watch_screen()
        QGuiApplication.instance().primaryScreenChanged.connect(self.watch_screen)
        self.poller = QTimer(self)
        self.poller.timeout.connect(self.poll)
        self.poller.start(30)
        self.begin()

    def watch_screen(self, *_):
        old, self.screen_now = getattr(self, "screen_now", None), QGuiApplication.primaryScreen()
        if old is self.screen_now:
            return
        if self.screen_now:
            self.screen_now.availableGeometryChanged.connect(self.screen_changed_soon)
            self.screen_now.geometryChanged.connect(self.screen_changed_soon)
            if old:
                self.screen_changed_soon()

    def screen_changed_soon(self, *_):
        QTimer.singleShot(0, self.screen_changed)

    # ---- what Show needs ------------------------------------------------
    def place(self):
        screen = QGuiApplication.primaryScreen()
        if not screen:
            return
        g, free = screen.geometry(), screen.availableGeometry()
        self.width = g.width()                  # hides QWidget.width, which nothing here calls
        self.h = min(HEIGHT, g.height())
        w, h, x = (44, 30, self.tab_at(self.width)) if self.tab else (self.width, self.h, 0)
        self.setGeometry(g.x() + x, free.y(), w, h)  # below the Mac menu bar

    def redraw(self):
        self.update()

    def redraw_area(self, x, y, w, h):
        self.update(QRect(x, y, w, h))

    def set_input(self, rects):
        self.rects = rects
        self.poll()

    def later(self, ms, fn):
        t = QTimer(self)
        t.setSingleShot(True)
        t.setTimerType(Qt.TimerType.PreciseTimer)

        def run():
            t.deleteLater()
            fn()
        t.timeout.connect(run)
        t.start(ms)
        return t

    def cancel(self, timer):
        timer.stop()
        timer.deleteLater()

    def cursor(self, name):
        self.setCursor(CURSORS.get(name, Qt.CursorShape.ArrowCursor))

    def notify(self, message):
        self.tray.showMessage("Desktop Charms", message)

    def ask_file(self, title, kind, endings, done):
        d = QFileDialog(None, title, "", f"{kind} ({' '.join('*.' + e for e in endings)})")
        d.setFileMode(QFileDialog.FileMode.ExistingFile)
        self.show_dialog(d, lambda: d.selectedFiles()[0], done)

    def ask_text(self, title, value, done):
        d = QInputDialog(None)
        d.setWindowTitle("Desktop Charms")
        d.setLabelText(title)
        d.setTextValue(value)
        self.show_dialog(d, d.textValue, done)

    def show_dialog(self, d, answer, done):
        if self.dialog:
            self.dialog.reject()
        self.dialog = d

        def closed(result):
            value = answer() if result == QDialog.DialogCode.Accepted else None
            if self.dialog is d:
                self.dialog = None
            d.deleteLater()
            if value is not None:
                done(value)
        d.finished.connect(closed)
        d.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        come_forward()
        d.show()
        d.raise_()
        d.activateWindow()

    def quit(self):
        self.tray.hide()
        QApplication.exit(0)

    # ---- pointer ----------------------------------------------------------
    def poll(self):
        """Follows the pointer everywhere, so clicks go to a charm or to the window behind."""
        pos = QCursor.pos()
        self.look_at(pos.x() - self.x(), pos.y() - self.y())
        if self.menu:                          # clicks elsewhere do not always reach us, so close the menu ourselves
            menus = [self.menu, *self.menu.findChildren(QMenu)]
            over = any(m.isVisible() and m.geometry().contains(pos) for m in menus)
            self.away = 0 if over else self.away + self.poller.interval()
            if self.away > 1800:
                self.menu.close()

    def look_at(self, x, y):
        now = time.monotonic()
        if (x, y) != self.seen:
            self.seen, self.seen_at = (x, y), now
        if not self.press:
            self.pointer = (x, y) if now - self.seen_at < 1.5 else None
        if self.tab:
            on = 0 <= x < 44 and 0 <= y < 30
        else:
            on = bool(self.press) or (self.roll < .02 and self.at(x, y) is not None)
        if self.passing is not (not on):
            self.passing = not on
            set_passes_clicks(self, self.passing)
        if self.pointer and not self.tab and now - self.last > .03 and any(c.kind in WATCHERS for c in self.charms):
            self.wake()

    # ---- events -----------------------------------------------------------
    def paintEvent(self, e):
        p = QPainter(self)
        if places.WIN:                         # Windows ignores clicks on fully clear pixels
            for r in self.rects:
                p.fillRect(QRect(*r), qtcairo.colour(0, 0, 0, .008))
        r = e.rect()
        self.paint(qtcairo.Context(p), r.x(), r.x() + r.width())
        p.end()

    def mousePressEvent(self, e):
        x, y = e.position().x(), e.position().y()
        if e.button() == Qt.MouseButton.RightButton and not self.tab:
            c = self.at(x, y)
            if c:
                self.popup(c, e.globalPosition().toPoint())
        elif e.button() == Qt.MouseButton.LeftButton or self.tab:
            self.pressed(x, y)

    def mouseDoubleClickEvent(self, e):
        self.mousePressEvent(e)
        if self.press:
            self.press["double"] = True

    def mouseMoveEvent(self, e):
        self.moved(e.position().x(), e.position().y())

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.released()

    def wheelEvent(self, e):
        self.scrolled(e.position().x(), e.position().y(), -e.angleDelta().y() / 120)

    def closeEvent(self, e):
        e.accept()                             # refusing would block quitting and logging out
        self.quit()

    # ---- menu -------------------------------------------------------------
    def build(self, menu, items):
        for entry in items:
            if entry is None:
                menu.addSeparator()
            elif len(entry) == 3:
                a = menu.addAction(entry[0])
                a.setCheckable(True)
                a.setChecked(entry[1])
                a.triggered.connect(lambda on, fn=entry[2]: fn(on))
            elif isinstance(entry[1], list):
                self.build(menu.addMenu(entry[0]), entry[1])
            else:
                a = menu.addAction(entry[0])
                if entry[1]:
                    a.triggered.connect(lambda _on=False, fn=entry[1]: fn())
                else:
                    a.setEnabled(False)

    def fill_tray(self):
        self.tray_menu.clear()
        items = self.menu_items(self.charms[0], about=False)
        if self.cfg["rolled"]:
            items = [("Roll down", lambda: self.set_rolled(False)) if i and i[0] == "Roll up" else i for i in items]
        self.build(self.tray_menu, items)

    def popup(self, c, pos):
        self.menu, self.away = QMenu(self), 0
        self.build(self.menu, self.menu_items(c))
        self.menu.aboutToHide.connect(self.menu_closed)
        self.menu.popup(pos + QPoint(1, 1))

    def menu_closed(self):
        menu, self.menu = self.menu, None
        if menu:
            menu.deleteLater()


def send(args):
    """Passes a command to the copy that is already running, if there is one."""
    s = QLocalSocket()
    s.connectToServer(SERVER)
    if not s.waitForConnected(500):
        return False
    s.write(("\n".join(args) + "\n\n").encode())
    s.waitForBytesWritten(1000)
    s.waitForReadyRead(3000)                   # Windows drops unread data if we hang up before the reply
    s.disconnectFromServer()
    if s.state() != QLocalSocket.LocalSocketState.UnconnectedState:
        s.waitForDisconnected(1000)
    return True


def listen(on_command):
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    if not server.listen(SERVER):
        QLocalServer.removeServer(SERVER)      # left over from a crash
        server.listen(SERVER)

    def connected():
        while s := server.nextPendingConnection():
            def read(s=s, got=bytearray()):  # defaults are made anew for each connection
                done = b"\n\n" in got
                got += bytes(s.readAll())
                if b"\n\n" in got and not done:
                    s.write(b"ok\n")
                    s.flush()
                    on_command(got.decode("utf-8", "replace").split())
            s.readyRead.connect(read)
            s.disconnected.connect(s.deleteLater)
            read()                             # it may have arrived already
    server.newConnection.connect(connected)
    return server


def run(argv):
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app = QApplication(argv[:1])
    app.setApplicationName("Desktop Charms")
    app.setQuitOnLastWindowClosed(False)
    args = argv[1:]
    if send(args) or "--quit" in args:
        return 0
    sound.start()
    strip = Strip()
    server = listen(lambda a: strip.quit() if "--quit" in a else strip.command(a, False))
    strip.command(args, True)
    code = app.exec()
    server.close()
    return code
