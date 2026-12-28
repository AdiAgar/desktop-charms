"""Connects GTK 3 to pycairo with ctypes, so the python3-gi-cairo package is not needed."""
import ctypes as C

import cairo
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GdkPixbuf, Pango, PangoCairo

_gtk = C.CDLL("libgtk-3.so.0")
_gdk = C.CDLL("libgdk-3.so.0")
_gobj = C.CDLL("libgobject-2.0.so.0")
_cairo = C.CDLL("libcairo.so.2")
_pc = C.CDLL("libpangocairo-1.0.so.0")
P = C.c_void_p


class _Rect(C.Structure):
    _fields_ = [(n, C.c_int) for n in ("x", "y", "width", "height")]


class _CAPI(C.Structure):  # the start of Pycairo_CAPI_t
    _fields_ = [("Context_Type", P), ("Context_FromContext", C.PYFUNCTYPE(C.py_object, P, P, P))]


C.pythonapi.PyCapsule_Import.restype = P
C.pythonapi.PyCapsule_Import.argtypes = [C.c_char_p, C.c_int]
_capi = _CAPI.from_address(C.pythonapi.PyCapsule_Import(b"cairo.CAPI", 0))

_cairo.cairo_reference.restype = P
_cairo.cairo_reference.argtypes = [P]
_cairo.cairo_region_create_rectangles.restype = P
_cairo.cairo_region_create_rectangles.argtypes = [P, C.c_int]
_cairo.cairo_region_destroy.argtypes = [P]
_gdk.gdk_window_input_shape_combine_region.argtypes = [P, P, C.c_int, C.c_int]
_pc.pango_cairo_show_layout.argtypes = [P, P]
_pc.pango_cairo_update_layout.argtypes = [P, P]
_DRAW = C.CFUNCTYPE(C.c_int, P, P, P)
_gobj.g_signal_connect_data.argtypes = [P, C.c_char_p, _DRAW, P, P, C.c_int]
_gobj.g_signal_connect_data.restype = C.c_ulong
_keep = []


def _ptr(gobject):
    return hash(gobject)  # PyGObject hashes an object to its C address


def connect_draw(widget, fn):
    def handler(_w, cr, _data):
        ctx = _capi.Context_FromContext(_cairo.cairo_reference(cr), _capi.Context_Type, None)
        return int(bool(fn(widget, ctx)))
    cb = _DRAW(handler)
    _keep.append(cb)
    _gobj.g_signal_connect_data(_ptr(widget), b"draw", cb, None, None, 0)


def set_input_shape(window, rects):
    arr = (_Rect * max(1, len(rects)))(*[_Rect(*map(int, r)) for r in rects])
    region = _cairo.cairo_region_create_rectangles(arr, len(rects))
    _gdk.gdk_window_input_shape_combine_region(_ptr(window), region, 0, 0)
    _cairo.cairo_region_destroy(region)


def show_layout(ctx, layout):
    cr = P.from_address(id(ctx) + object.__basicsize__).value  # cairo_t* follows PyObject_HEAD
    _pc.pango_cairo_update_layout(cr, _ptr(layout))
    _pc.pango_cairo_show_layout(cr, _ptr(layout))


def shrink_picture(source, target, size):
    """Saves a small PNG copy. Returns its width, height and whether parts of it are clear."""
    pic = GdkPixbuf.Pixbuf.new_from_file(source).apply_embedded_orientation()
    w, h = pic.get_width(), pic.get_height()
    k = min(1, size / max(w, h))
    pic = pic.scale_simple(max(1, round(w * k)), max(1, round(h * k)), GdkPixbuf.InterpType.HYPER)
    data, line = pic.get_pixels(), pic.get_rowstride()
    clear = pic.get_has_alpha() and any(
        data[y * line + x * 4 + 3] < 250
        for y in range(0, pic.get_height(), 4) for x in range(0, pic.get_width(), 4))
    pic.savev(target, "png", [], [])
    return pic.get_width(), pic.get_height(), clear


def load_picture(path):
    return cairo.ImageSurface.create_from_png(path)


def draw_picture(ctx, pic, x, y, w, h):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(w / pic.get_width(), h / pic.get_height())
    ctx.set_source_surface(pic, 0, 0)
    ctx.paint()
    ctx.restore()


def layout(string, width):
    """Wrapped text for a speech bubble, with its size."""
    lay = Pango.Layout.new(Gdk.pango_context_get())
    lay.set_font_description(Pango.FontDescription("Sans 11"))
    lay.set_width(width * Pango.SCALE)
    lay.set_wrap(Pango.WrapMode.WORD)
    lay.set_text(string, -1)
    box = lay.get_pixel_extents()[1]
    return lay, box.width, box.height


def show(ctx, lay, x, y):
    ctx.move_to(x - lay.get_pixel_extents()[1].x, y)
    show_layout(ctx, lay)


def fit(ctx, string, w, h, col):
    """Draws bold text centred on (0, 0), as large as fits in w by h."""
    lay = Pango.Layout.new(PangoCairo.FontMap.get_default().create_context())
    lay.set_font_description(Pango.FontDescription("Noto Sans Devanagari, Lohit Devanagari, Sans Bold 32"))
    lay.set_text(string, -1)
    ext = lay.get_pixel_extents()[0]
    k = min(w / max(1, ext.width), h / max(1, ext.height))
    ctx.scale(k, k)
    ctx.move_to(-ext.x - ext.width / 2, -ext.y - ext.height / 2)
    ctx.set_source_rgb(*col)
    show_layout(ctx, lay)
