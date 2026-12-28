# Desktop Charms

**Lucky charms that hang from the top edge of your screen, on Windows, Mac and Linux.**

![Demo: clicking, dragging and blowing wind on the charms](docs/demo.webp)

[Watch it as a video](docs/demo.mp4)

Hang an evil eye, nimbu mirchi, temple bell, marigold garland, diya, wind chime, nazar battu or dreamcatcher above your work. They swing on real threads, bump into each other and ring. Click one and it does its own thing: the evil eye counts the buri nazar it has blocked, the nazar battu roars, and the dreamcatcher gives you a blessing.

- **Always on the edge:** drag a charm anywhere along the top, or pull it down and let go.
- **Out of your way:** let clicks pass through the charms, or roll them all up into a small tab.
- **Your own:** design a wind chime, give it your own sound, or hang any picture as a charm.
- **A little useful:** the bell can ring a timer or strike the hour, and the nimbu mirchi dries out over a week until you hang a fresh one.

![All eight charms](docs/charms.png)

## Install

Get the file for your computer from the [latest release](https://github.com/AdiAgar/desktop-charms/releases/latest).

| Computer | File |
|---|---|
| Windows 10 or 11 (64-bit) | `DesktopCharms-Windows.exe` |
| Mac with an M-series chip, macOS 14 or later | `DesktopCharms-Mac-Apple-Silicon.zip` |
| Mac with an Intel chip, macOS 14 or later | `DesktopCharms-Mac-Intel.zip` |
| Ubuntu or Debian | `DesktopCharms-Linux.deb` |

On Ubuntu or Debian, install it with `sudo apt install ./DesktopCharms-Linux.deb`, then open **Desktop Charms** from your apps or run `desktop-charms`. It is made for the GNOME desktop.

The Windows and Mac apps are not signed with a paid developer certificate, so the first start shows a warning:

- Windows: choose **More info**, then **Run anyway**.
- Mac: try to open it once, then go to **System Settings > Privacy & Security** and choose **Open Anyway**.

**To make the eyes follow your cursor on GNOME,** run `desktop-charms --follow-cursor` (or `./charms.py --follow-cursor` from source), then log out and back in once. GNOME hides the cursor from apps, so this adds a small extension that tells the charms, and nothing else, where the cursor is. It needs GNOME 45 or later. Windows and Mac don't need it.

**From source on Linux:** needs Python 3, GTK 3 and pycairo, which Ubuntu GNOME already ships.

    git clone https://github.com/AdiAgar/desktop-charms
    cd desktop-charms
    ./charms.py            # start; run again to roll the charms up or down
    ./charms.py --install  # add it to your app menu

**From source on Windows or Mac:** `python -m pip install -r requirements.txt`, then `python charms.py`.

## Use

| Do this | What happens |
|---|---|
| Drag | Slides along the top edge; pull down and let go to bounce it |
| Click | Each charm does its own thing |
| Scroll on a charm | Shorter or longer thread |
| Double-click the nimbu mirchi | Hangs a fresh one (it dries out over a week) |
| Turn on Click-through (right-click menu) | Clicks go to the window behind; the gold bead at the top still drags, opens the menu, and turns it off with a click |
| Right-click | Add or remove charms, hang your own, size, timers, sound, breeze, hourly bell, start at login, roll up, quit |

**Hang your own:** right-click any charm and choose **Hang your own**.

- **Wind chime:** right-click the new chime and choose **Design this chime** for 3 to 8 tubes, a colour, a tune and a name on the tag.
- **Picture:** PNG, JPG, WebP, GIF or BMP. Pictures with a clear background hang as they are; others get a brass frame. You can also choose what it says when clicked.
- **Sound:** chimes and pictures can play your own WAV or MP3 (also OGG and FLAC on Linux, M4A and AIFF on Mac), for up to 10 seconds.

The charms keep their own copies, so you can move or delete the originals.

On Windows and Mac the same menu is on the evil eye in the system tray or menu bar. On a Mac the charms hang just below the menu bar.

Commands: `--gust` blows wind, `--ring` rings the bell, `--click-through` turns click-through on or off, `--quit` quits. On GNOME, `--follow-cursor` sets up the eyes.

## Files

| File | What it does |
|---|---|
| `charms.py` | Starts the app |
| `core.py` | Movement, clicks, timers and menu, the same everywhere |
| `own.py` | Your own chimes, pictures and sounds |
| `art.py`, `sound.py` | Draw the charms and make the sounds |
| `gtk_app.py`, `bridge.py` | The Linux window |
| `gnome-extension/` | Tells the Linux version where the cursor is |
| `qt_app.py`, `qtcairo.py` | The Windows and Mac window |
| `places.py` | Settings folders and start at login |

Run the checks with `python3 tests/test_charms.py`. Pushing a tag such as `v1.0.1` builds the apps and publishes a release.

The Windows and Mac apps include [Qt for Python](https://doc.qt.io/qtforpython-6/), used under the LGPL.
