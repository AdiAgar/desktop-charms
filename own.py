"""The parts people choose themselves: a wind chime's design, a sound and a picture."""
import os
import random
import shutil
import sys
import uuid

import places
import sound
from toolkit import text

PICTURES = ("png", "jpg", "jpeg", "webp", "gif", "bmp")
SOUNDS = ("wav", "mp3") + (() if places.WIN else ("m4a", "aiff", "aif") if places.MAC else ("ogg", "oga", "flac"))
MAX_SOUND = 30_000_000

COLOURS = {  # name: (menu label, one colour or a colour for each tube)
    "silver": ("Silver", (.70, .76, .83)),
    "gold": ("Gold", (.90, .66, .20)),
    "copper": ("Copper", (.80, .42, .24)),
    "sky": ("Sky blue", (.25, .58, .92)),
    "rose": ("Rose", (.93, .42, .58)),
    "green": ("Green", (.22, .68, .42)),
    "rainbow": ("Rainbow", ((.90, .25, .25), (.96, .55, .15), (.95, .82, .20), (.30, .72, .35),
                            (.20, .70, .78), (.25, .45, .92), (.52, .35, .85), (.90, .40, .70))),
}
# name: (menu label, notes in semitones above C, order the tubes play in when clicked)
TUNES = {
    "breeze": ("Gentle breeze", (0, 2, 4, 7, 9, 12, 14, 16), None),
    "morning": ("Bright morning", (0, 2, 4, 7, 11, 12, 14, 16), (0, 2, 3, 4, 3, 5)),
    "night": ("Quiet night", (0, 3, 5, 8, 10, 12, 15, 17), (4, 3, 2, 1, 2, 0)),
    "garden": ("Zen garden", (0, 2, 3, 7, 8, 12, 14, 15), (3, 4, 3, 1, 2, 0)),
    "temple": ("Deep temple", (-12, -10, -8, -5, -3, 0, 2, 4), (0, 2, 4, 2, 0)),
}
TUBES = (3, 4, 5, 6, 7, 8)


def design(data):
    """A chime's design with anything missing or unusable replaced by the usual look."""
    return dict(data, tubes=data.get("tubes") if data.get("tubes") in TUBES else 5,
                colour=data.get("colour") if data.get("colour") in COLOURS else "silver",
                tune=data.get("tune") if data.get("tune") in TUNES else "breeze", tag=str(data.get("tag") or ""))


def surprise(data):
    return dict(data, tubes=random.choice(TUBES), colour=random.choice(list(COLOURS)), tune=random.choice(list(TUNES)))


def path(name):
    """Where a kept file is. Only plain names count, so settings can't point outside the folder."""
    return os.path.join(places.OWN, os.path.basename(name)) if name else None


def keep_picture(source):
    """Copies a picture, made small, so the charm survives if the original moves. Returns its details or None."""
    name = uuid.uuid4().hex + ".png"
    os.makedirs(places.OWN, exist_ok=True)
    try:
        got = text.shrink_picture(source, path(name), 384)
    except Exception as e:                     # a damaged file, or one that is not a picture
        print("Could not open the picture:", e, file=sys.stderr)
        return None
    if not got:
        return None
    w, h, clear = got
    k = min(112 / w, 132 / h)
    return dict(picture=name, w=max(24, round(w * k)), h=max(24, round(h * k)), frame=not clear)


def keep_sound(source):
    """Copies a sound. Returns its name or None."""
    kind = os.path.splitext(source)[1].lower().lstrip(".")
    try:
        if kind not in SOUNDS or os.path.getsize(source) > MAX_SOUND:
            return None
        name = f"{uuid.uuid4().hex}.{kind}"
        os.makedirs(places.OWN, exist_ok=True)
        shutil.copyfile(source, path(name))
        return name
    except OSError as e:
        print("Could not copy the sound:", e, file=sys.stderr)
        return None


def forget(name):
    """Deletes our copy of a file. The original is never touched."""
    if name:
        sound.FAILED.discard(path(name))
        try:
            os.remove(path(name))
        except OSError:
            pass                               # already gone, or still playing on Windows
