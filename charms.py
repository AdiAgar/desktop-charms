#!/usr/bin/python3
"""Desktop Charms: lucky charms that hang from the top edge of your screen."""
import sys

import places

HELP = """charms.py            start; run again to roll the charms up or down
charms.py --gust     blow a gust of wind
charms.py --ring     ring the bell
charms.py --click-through  turn click-through on or off
charms.py --quit     quit"""


def main(argv):
    if {"-h", "--help"} & set(argv):
        print(HELP + ("" if places.WIN or places.MAC else "\ncharms.py --install  add Desktop Charms to your app menu"
                      "\ncharms.py --follow-cursor  let the eyes follow your cursor on GNOME"))
        return 0
    if "--install" in argv and not (places.WIN or places.MAC):
        places.write(places.LAUNCHER, places.desktop_entry())
        print("Added to your app menu:", places.LAUNCHER)
        return 0
    if "--follow-cursor" in argv and not (places.WIN or places.MAC):
        return places.add_gnome_extension()
    import toolkit
    if toolkit.QT:
        import qt_app as window
    else:
        import gtk_app as window
    return window.run(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
