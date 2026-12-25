"""Draws the app icons for the builds: python make_icons.py <folder>"""
import os
import struct
import sys

os.environ["CHARMS_QT"] = "1"
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtWidgets import QApplication

import qt_app


def png(size):
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    qt_app.picture(size).save(buf, "PNG")
    return bytes(buf.data())


app = QApplication([])
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
images = [(n, png(n)) for n in (16, 32, 48, 256)]
offset, entries = 6 + 16 * len(images), b""
for n, data in images:
    entries += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(data), offset)
    offset += len(data)
with open(os.path.join(out, "charms.ico"), "wb") as f:
    f.write(struct.pack("<HHH", 0, 1, len(images)) + entries + b"".join(d for _, d in images))
body = b"".join(tag + struct.pack(">I", len(d) + 8) + d
                for tag, d in ((b"ic07", png(128)), (b"ic08", png(256)), (b"ic09", png(512)), (b"ic10", png(1024))))
with open(os.path.join(out, "charms.icns"), "wb") as f:
    f.write(b"icns" + struct.pack(">I", len(body) + 8) + body)
