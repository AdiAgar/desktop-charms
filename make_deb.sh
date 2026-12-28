#!/bin/sh
# Builds the Linux package: ./make_deb.sh <version> <output.deb>
set -eu
cd "$(dirname "$0")"
mkdir -p build
root=$(mktemp -d build/deb.XXXXXX)
app="$root/usr/share/desktop-charms"
mkdir -p "$app/gnome-extension" "$root/DEBIAN" "$root/usr/bin" "$root/usr/share/applications"
install -m 644 art.py bridge.py core.py gtk_app.py own.py places.py sound.py toolkit.py README.md "$app"
install -m 644 gnome-extension/* "$app/gnome-extension"
install -m 755 charms.py "$app"
ln -s ../share/desktop-charms/charms.py "$root/usr/bin/desktop-charms"
cat > "$root/usr/share/applications/desktop-charms.desktop" <<END
[Desktop Entry]
Type=Application
Name=Desktop Charms
Comment=Lucky charms on the top edge of your screen
Exec=desktop-charms
Icon=face-smile
Categories=Utility;
END
cat > "$root/DEBIAN/control" <<END
Package: desktop-charms
Version: $1
Architecture: all
Maintainer: AdiAgar <AdiAgar@users.noreply.github.com>
Depends: python3 (>= 3.8), python3-gi, python3-cairo, gir1.2-gtk-3.0, gir1.2-gdkpixbuf-2.0
Recommends: pulseaudio-utils, libnotify-bin, fonts-noto-core
Section: misc
Priority: optional
Homepage: https://github.com/AdiAgar/desktop-charms
Description: Lucky charms that hang from the top edge of your screen
 Evil eye, nimbu mirchi, temple bell, diya and more. Drag them along the edge,
 click them, or let clicks pass through.
END
find "$root" -type d -exec chmod 755 {} +
chmod 644 "$root/DEBIAN/control" "$root/usr/share/applications/desktop-charms.desktop"
dpkg-deb --root-owner-group --build "$root" "$2"
