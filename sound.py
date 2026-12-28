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
LONGEST = 10                                   # seconds that your own sound may play
FAILED = set()                                 # your own sounds that could not be played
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


def chime_note(n):
    return tone([(n, 1, .9), (n * 2.76, .4, .35), (n * 5.4, .15, .1)], 2.2)


def note_name(semitones):
    """The sound for a chime tube tuned this far above C. The usual five are made at the start, others when needed."""
    usual = (0, 2, 4, 7, 9)
    return f"chime{usual.index(semitones)}" if semitones in usual else f"chime_note_{semitones}"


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
        jobs[f"chime{i}"] = lambda n=n: chime_note(n)
    for name, job in jobs.items():
        if not os.path.exists(os.path.join(DIR, name + ".wav")):
            save(name, job())


def start():
    threading.Thread(target=build, daemon=True).start()


def read_wav(path, longest):
    """Channels, rate and 16-bit samples of a WAV file, which may use 8, 16, 24 or 32 bits."""
    with wave.open(path, "rb") as w:
        channels, width, rate = w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(min(w.getnframes(), int(rate * longest)))
    if width == 1:                             # 8-bit samples have no sign
        return channels, rate, [(b - 128) << 8 for b in raw]
    top = bytearray(len(raw) // width * 2)     # the two highest bytes of each sample
    top[0::2], top[1::2] = raw[width - 2::width], raw[width - 1::width]
    return channels, rate, struct.unpack(f"<{len(top) // 2}h", top)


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

    channels, rate, samples = read_wav(path, LONGEST)
    data = struct.pack(f"<{len(samples)}h", *(int(v * vol) for v in samples))
    mm, dev = C.WinDLL("winmm"), C.c_void_p()
    mm.waveOutOpen.argtypes = [C.c_void_p, W.UINT, C.c_void_p, C.c_size_t, C.c_size_t, W.DWORD]
    for f in (mm.waveOutPrepareHeader, mm.waveOutWrite, mm.waveOutUnprepareHeader):
        f.argtypes = [C.c_void_p, C.c_void_p, W.UINT]
    mm.waveOutReset.argtypes = mm.waveOutClose.argtypes = [C.c_void_p]
    fmt = Format(1, channels, rate, rate * channels * 2, channels * 2, 16, 0)
    if mm.waveOutOpen(C.byref(dev), 0xFFFFFFFF, C.byref(fmt), 0, 0, 0):
        return                                 # no sound device
    buf = C.create_string_buffer(data, len(data))
    head = Header(data=C.addressof(buf), length=len(data))
    size = C.sizeof(head)
    try:
        if mm.waveOutPrepareHeader(dev, C.byref(head), size) == 0:
            if mm.waveOutWrite(dev, C.byref(head), size) == 0:
                end = time.monotonic() + len(samples) / channels / rate + 2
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


def make_note(name):
    with _making:
        if not os.path.exists(os.path.join(DIR, name + ".wav")):
            os.makedirs(DIR, exist_ok=True)
            save(name, chime_note(NOTES[0] * 2 ** (int(name.rsplit("_", 1)[1]) / 12)))


def prepare(names):
    """Makes notes ahead of time, so the first ring is not late."""
    names = [n for n in names if n.startswith("chime_note_")]
    threading.Thread(target=lambda: [make_note(n) for n in names], daemon=True).start()


def play(name, vol=.7):
    path = os.path.join(DIR, name + ".wav")

    def run():
        if name.startswith("chime_note_"):
            make_note(name)
        play_now(path, max(.05, min(1, vol)))
    if os.path.exists(path) or name.startswith("chime_note_"):
        threading.Thread(target=run, daemon=True).start()


def play_media(path, vol):
    """Windows' own player, for MP3 and unusual WAV files."""
    import ctypes as C
    mci = C.WinDLL("winmm").mciSendStringW
    mci.argtypes = [C.c_wchar_p, C.c_wchar_p, C.c_uint, C.c_void_p]
    name, answer = f"charm{threading.get_ident()}", C.create_unicode_buffer(64)

    def ask(command):
        error = mci(command, answer, 64, None)
        if error:
            raise OSError(f"Windows could not play it (error {error})")
        return answer.value
    ask(f'open "{path}" type mpegvideo alias {name}')
    try:
        ask(f"setaudio {name} volume to {int(1000 * vol)}")
        ask(f"play {name}")
        end = time.monotonic() + LONGEST
        while time.monotonic() < end and ask(f"status {name} mode") == "playing":
            time.sleep(.05)
    finally:
        mci(f"close {name}", None, 0, None)


def play_own(path, vol=.7):
    """Plays your own sound. It does not start again while it is still playing."""
    def run():
        try:
            if places.WIN:
                try:
                    play_windows(path, vol)
                except (wave.Error, EOFError):
                    play_media(path, vol)
            elif PLAYER:
                level = ["-v", f"{vol:.2f}"] if places.MAC else [f"--volume={int(65536 * vol)}"]
                subprocess.run([PLAYER, *level, path], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=LONGEST, check=True)
        except subprocess.TimeoutExpired:
            pass                               # long enough
        except (OSError, subprocess.CalledProcessError) as e:
            print("Could not play your sound:", e, file=sys.stderr)
            FAILED.add(path)
        finally:
            _playing.discard(path)
    if path not in _playing:
        _playing.add(path)
        threading.Thread(target=run, daemon=True).start()


_playing, _making = set(), threading.Lock()
