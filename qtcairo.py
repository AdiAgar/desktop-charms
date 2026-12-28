"""The part of the cairo drawing API that the charms use, drawn with Qt.

As in cairo, changing the scale or rotation does not move path points already added."""
import functools
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QImage, QImageReader, QLinearGradient, QPainter, QPainterPath, QPen,
                           QRadialGradient, QTextLayout, QTextOption, QTransform)

LINE_CAP_ROUND = Qt.PenCapStyle.RoundCap
LINE_JOIN_ROUND = Qt.PenJoinStyle.RoundJoin


def colour(r, g, b, a=1.0):
    return QColor.fromRgbF(*(max(0.0, min(1.0, v)) for v in (r, g, b, a)))


class Pattern:
    def add_color_stop_rgba(self, offset, r, g, b, a):
        self.gradient.setColorAt(max(0.0, min(1.0, offset)), colour(r, g, b, a))

    def add_color_stop_rgb(self, offset, r, g, b):
        self.add_color_stop_rgba(offset, r, g, b, 1)


class LinearGradient(Pattern):
    def __init__(self, x0, y0, x1, y1):
        self.gradient = QLinearGradient(x0, y0, x1, y1)


class RadialGradient(Pattern):
    def __init__(self, x0, y0, r0, x1, y1, r1):
        self.gradient = QRadialGradient(QPointF(x1, y1), r1, QPointF(x0, y0), r0)


class Context:
    """The current path is kept in the current scale and rotation, and converted when those change."""

    def __init__(self, painter):
        self.p = painter
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        self.base = painter.worldTransform()
        self.m = QTransform()
        self.brush, self.brush_m = QBrush(colour(0, 0, 0)), None
        self.width, self.cap, self.join = 2.0, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.MiterJoin
        self.stack = []
        self.new_path()

    # ---- state
    def save(self):
        self.p.save()
        self.stack.append((QTransform(self.m), self.brush, self.brush_m, self.width, self.cap, self.join))

    def restore(self):
        old = self.m
        self.m, self.brush, self.brush_m, self.width, self.cap, self.join = self.stack.pop()
        self.p.restore()
        self._moved(old)

    def _moved(self, old):
        """Keeps path points where they were on the page."""
        if self.open:
            self.path = (old * self.m.inverted()[0]).map(self.path)

    def translate(self, x, y):
        old = QTransform(self.m)
        self.m.translate(x, y)
        self._moved(old)

    def scale(self, x, y):
        old = QTransform(self.m)
        self.m.scale(x or 1e-6, y or 1e-6)     # a scale of 0 could not be undone
        self._moved(old)

    def rotate(self, a):
        old = QTransform(self.m)
        self.m.rotateRadians(a)
        self._moved(old)

    def set_source(self, pattern):
        self.brush, self.brush_m = QBrush(pattern.gradient), QTransform(self.m)

    def set_source_rgba(self, r, g, b, a=1.0):
        self.brush, self.brush_m = QBrush(colour(r, g, b, a)), None

    set_source_rgb = set_source_rgba

    def set_line_width(self, w):
        self.width = w

    def set_line_cap(self, cap):
        self.cap = cap

    def set_line_join(self, join):
        self.join = join

    # ---- path
    def new_path(self):
        self.path = QPainterPath()
        self.path.setFillRule(Qt.FillRule.WindingFill)
        self.open = False                      # there is a current point

    def move_to(self, x, y):
        self.path.moveTo(x, y)
        self.open = True

    def line_to(self, x, y):
        if self.open:
            self.path.lineTo(x, y)
        else:
            self.move_to(x, y)

    def curve_to(self, x1, y1, x2, y2, x3, y3):
        if not self.open:
            self.move_to(x1, y1)
        self.path.cubicTo(x1, y1, x2, y2, x3, y3)

    def arc(self, x, y, r, a0, a1):
        while a1 < a0:
            a1 += math.tau
        if r <= 0:
            self.line_to(x, y)
            return
        box, start = (x - r, y - r, 2 * r, 2 * r), -math.degrees(a0)
        if not self.open:
            self.path.arcMoveTo(*box, start)
            self.open = True
        self.path.arcTo(*box, start, -math.degrees(a1 - a0))

    def rectangle(self, x, y, w, h):
        self.path.addRect(x, y, w, h)
        self.open = True

    def close_path(self):
        if self.open:
            self.path.closeSubpath()

    def copy_path(self):
        return QPainterPath(self.path)

    def append_path(self, path):
        self.path.addPath(path)
        self.open = True

    # ---- painting
    def _brush(self):
        if self.brush_m is None or self.brush_m == self.m:
            return self.brush
        b = QBrush(self.brush)
        b.setTransform(self.brush_m * self.m.inverted()[0])
        return b

    def _aim(self):
        self.p.setWorldTransform(self.m * self.base)

    def fill_preserve(self):
        self._aim()
        self.p.fillPath(self.path, self._brush())

    def fill(self):
        self.fill_preserve()
        self.new_path()

    def stroke(self):
        self._aim()
        self.p.strokePath(self.path, QPen(self._brush(), self.width, Qt.PenStyle.SolidLine, self.cap, self.join))
        self.new_path()

    def clip_preserve(self):
        self._aim()
        self.p.setClipPath(self.path, Qt.ClipOperation.IntersectClip)

    def clip(self):
        self.clip_preserve()
        self.new_path()


# ---- pictures ---------------------------------------------------------------
def shrink_picture(source, target, size):
    """Saves a small PNG copy. Returns its width, height and whether parts of it are clear."""
    reader = QImageReader(source)
    reader.setAutoTransform(True)              # photos may be stored sideways
    reader.setDecideFormatFromContent(True)
    pic = reader.read()
    if pic.isNull():
        raise ValueError(reader.errorString())
    if max(pic.width(), pic.height()) > size:
        pic = pic.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    clear = pic.hasAlphaChannel() and any(
        pic.pixelColor(x, y).alpha() < 250 for y in range(0, pic.height(), 4) for x in range(0, pic.width(), 4))
    if not pic.save(target, "PNG"):
        raise OSError("could not save the copy")
    return pic.width(), pic.height(), clear


def load_picture(path):
    """The picture, and ever smaller copies: Qt draws a much reduced picture roughly."""
    pic = QImage(path)
    if pic.isNull():
        raise OSError("could not read " + path)
    sizes = [pic.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)]
    while min(sizes[-1].width(), sizes[-1].height()) > 32:
        sizes.append(sizes[-1].scaled(sizes[-1].width() // 2, sizes[-1].height() // 2, Qt.AspectRatioMode.IgnoreAspectRatio,
                                      Qt.TransformationMode.SmoothTransformation))
    return sizes


def draw_picture(c, sizes, x, y, w, h):
    c._aim()
    t = c.p.deviceTransform()
    real = w * math.hypot(t.m11(), t.m12())
    pic = next((s for s in reversed(sizes) if s.width() >= real), sizes[0])
    c.p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    c.p.drawImage(QRectF(x, y, w, h), pic)


# ---- text -------------------------------------------------------------------
def layout(string, width):
    """Wrapped text for a speech bubble, with its size."""
    font = QFont()
    font.setPixelSize(15)
    lay = QTextLayout(string, font)
    option = QTextOption()
    option.setWrapMode(QTextOption.WrapMode.WordWrap)
    lay.setTextOption(option)
    lay.beginLayout()
    y = w = 0
    while (ln := lay.createLine()).isValid():
        ln.setLineWidth(width)
        ln.setPosition(QPointF(0, y))
        y += ln.height()
        w = max(w, ln.naturalTextWidth())
    lay.endLayout()
    return lay, math.ceil(w), math.ceil(y)


def show(c, lay, x, y):
    c.p.setWorldTransform(c.m * c.base)
    c.p.setPen(QPen(c.brush.color()))
    lay.draw(c.p, QPointF(x, y))
    c.new_path()


@functools.lru_cache(maxsize=32)
def outline(string):
    """The shape of some bold text, centred on (0, 0)."""
    font = QFont()
    font.setPixelSize(64)
    font.setBold(True)
    font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    path = QPainterPath()
    path.addText(0, 0, font, string)
    path.setFillRule(Qt.FillRule.WindingFill)
    return path.translated(-path.boundingRect().center())


def fit(c, string, w, h, col):
    """Draws bold text centred on (0, 0), as large as fits in w by h.

    It is filled as a shape: drawText moves letters to whole pixels, so they jitter as a charm swings."""
    path = outline(string)
    ink = path.boundingRect()
    k = min(w / max(1, ink.width()), h / max(1, ink.height()))
    c.scale(k, k)
    c.set_source_rgb(*col)
    c._aim()
    c.p.fillPath(path, c._brush())
