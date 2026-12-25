"""Picks what draws the charms: GTK and cairo on Linux, Qt on Windows and Mac."""
import os
import sys

QT = not sys.platform.startswith("linux") or bool(os.environ.get("CHARMS_QT"))

if QT:
    import qtcairo as cairo
    text = cairo
else:
    import bridge as text
    import cairo
