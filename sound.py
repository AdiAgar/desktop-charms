"""Small synthesiser: writes WAVs once to the cache folder, then plays them."""
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import threading
import time
import wave

import places

RATE = 32000
DIR = places.SOUNDS
NOTES = (523.25, 587.33, 659.25, 783.99, 880.0)
PLAYER = shutil.which("afplay" if places.MAC else "paplay")


def tone(partials, secs):
    out = [0.0] * int(RATE * secs)
    for ratio_hz, amp, decay in partials:
        w = math.tau * ratio_hz / RATE
        k, env = math.exp(-1 / (decay * RATE)), amp
        for i in range(len(out)):
            out[i] += env * math.sin(w * i)
            env *= k
    return out


def noise(secs, decay, smooth):
    rnd, v, out = random.Random(3), 0.0, []
    for i in range(int(RATE * secs)):
        v += (rnd.uniform(-1, 1) - v) * smooth
        out.append(v * math.exp(-i / RATE / decay))
    return out


def growl(secs):
    out, phase = [], 0.0
    grit = noise(secs, secs, .25)
    for i in range(int(RATE * secs)):
        t = i / RATE
        phase += (95 - 35 * t / secs + 6 * math.sin(38 * t)) / RATE
        voice = sum(math.sin(math.tau * phase * k) / k ** .7 for k in range(1, 9))
        env = min(1, t / .06) * (1 - t / secs) ** .8
        out.append((voice * (.7 + .3 * math.sin(math.tau * 27 * t)) + grit[i] * 2.5) * env)
    return out


def save(name, data):
    path = os.path.join(DIR, name + ".wav")
    peak = max(map(abs, data)) or 1
    n = len(data)
    fade = RATE // 20
    vals = [int(26000 * d / peak * min(1, i / 40, (n - i) / fade)) for i, d in enumerate(data)]
    with wave.open(path + ".tmp", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(struct.pack(f"<{n}h", *vals))
    os.replace(path + ".tmp", path)


def build():
    os.makedirs(DIR, exist_ok=True)
    f = 620
    jobs = {
        "bell": lambda: tone([(f * .5, .35, 1.3), (f, 1, 1.1), (f * 1.004, .6, 1.1), (f * 2.01, .6, .7),
                              (f * 2.74, .45, .45), (f * 4.1, .3, .22), (f * 5.6, .2, .1)], 3.5),
        "pop": lambda: tone([(330, 1, .05), (520, .5, .03)], .25),
        "ward": lambda: tone([(392, 1, .4), (588, .6, .5), (786, .3, .6)], 1.2),
        "magic": lambda: [a + b for a, b in zip(tone([(1046, .7, .5), (1568, .5, .6)], 1.4),
                                                [0.0] * 3800 + tone([(1318, .7, .5), (2093, .4, .6)], 1.4))],
        "roar": lambda: growl(1.1),
        "whoosh": lambda: noise(.5, .12, .12),
    }
    for i, n in enumerate(NOTES):
        jobs[f"chime{i}"] = lambda n=n: tone([(n, 1, .9), (n * 2.76, .4, .35), (n * 5.4, .15, .1)], 2.2)
    for name, job in jobs.items():
        if not os.path.exists(os.path.join(DIR, name + ".wav")):
            save(name, job())


def start():
    threading.Thread(target=build, daemon=True).start()


def play_windows(path, vol):
    """Windows mixes every open waveOut device, so sounds can overlap (winsound plays only one)."""
    import ctypes as C
    from ctypes import wintypes as W

    class Format(C.Structure):
        _pack_ = 1
        _fields_ = [("tag", W.WORD), ("channels", W.WORD), ("rate", W.DWORD), ("bytes", W.DWORD),
                    ("align", W.WORD), ("bits", W.WORD), ("extra", W.WORD)]

    class Header(C.Structure):
        _fields_ = [("data", C.c_void_p), ("length", W.DWORD), ("recorded", W.DWORD), ("user", C.c_size_t),
                    ("flags", W.DWORD), ("loops", W.DWORD), ("next", C.c_void_p), ("reserved", C.c_size_t)]

    with wave.open(path, "rb") as w:
        n = w.getnframes()
        samples = struct.unpack(f"<{n}h", w.readframes(n))
    data = struct.pack(f"<{n}h", *(int(v * vol) for v in samples))
    mm, dev = C.WinDLL("winmm"), C.c_void_p()
    mm.waveOutOpen.argtypes = [C.c_void_p, W.UINT, C.c_void_p, C.c_size_t, C.c_size_t, W.DWORD]
    for f in (mm.waveOutPrepareHeader, mm.waveOutWrite, mm.waveOutUnprepareHeader):
        f.argtypes = [C.c_void_p, C.c_void_p, W.UINT]
    mm.waveOutReset.argtypes = mm.waveOutClose.argtypes = [C.c_void_p]
    fmt = Format(1, 1, RATE, RATE * 2, 2, 16, 0)
    if mm.waveOutOpen(C.byref(dev), 0xFFFFFFFF, C.byref(fmt), 0, 0, 0):
        return                                 # no sound device
    buf = C.create_string_buffer(data, len(data))
    head = Header(data=C.addressof(buf), length=len(data))
    size = C.sizeof(head)
    try:
        if mm.waveOutPrepareHeader(dev, C.byref(head), size) == 0:
            if mm.waveOutWrite(dev, C.byref(head), size) == 0:
                end = time.monotonic() + n / RATE + 2
                while not head.flags & 1 and time.monotonic() < end:
                    time.sleep(.05)
            mm.waveOutReset(dev)               # the buffer must be free before it goes away
            mm.waveOutUnprepareHeader(dev, C.byref(head), size)
    finally:
        mm.waveOutClose(dev)


def play_now(path, vol):
    try:
        if places.WIN:
            play_windows(path, vol)
        elif PLAYER:
            level = ["-v", f"{vol:.2f}"] if places.MAC else [f"--volume={int(65536 * vol)}"]
            subprocess.run([PLAYER, *level, path], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
    except (OSError, wave.Error) as e:
        print("Could not play a sound:", e, file=sys.stderr)


def play(name, vol=.7):
    path = os.path.join(DIR, name + ".wav")
    if os.path.exists(path):
        threading.Thread(target=play_now, args=(path, max(.05, min(1, vol))), daemon=True).start()
