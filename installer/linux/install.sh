#!/bin/sh
# RRK Browser for Linux: installs the unpacked folder for the current user (no root needed).
#   ./install.sh            copy to ~/.local/opt/rrk-browser, add a menu entry and the rrk-browser command
#   ./install.sh --remove   remove the app (profiles in ~/.local/share/rrk-browser stay)
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.local/opt/rrk-browser"
APPS="$HOME/.local/share/applications"
BIN="$HOME/.local/bin"

if [ "$1" = "--remove" ]; then
  rm -rf "$DEST" "$APPS/rrk-browser.desktop" "$BIN/rrk-browser"
  echo "RRK Browser removed. Profiles are kept in ~/.local/share/rrk-browser"
  exit 0
fi

if [ "$SRC" != "$DEST" ]; then
  rm -rf "$DEST"
  mkdir -p "$(dirname "$DEST")"
  cp -a "$SRC" "$DEST"
fi
mkdir -p "$APPS" "$BIN"
ln -sf "$DEST/AntyDetectBrowser" "$BIN/rrk-browser"
cat > "$APPS/rrk-browser.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=RRK Browser
Comment=Antidetect browser: profiles with their own fingerprint, cookies and proxy
Exec=$DEST/AntyDetectBrowser
Icon=$DEST/rrk-browser.png
Terminal=false
Categories=Network;WebBrowser;
DESKTOP
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS" >/dev/null 2>&1 || true
echo "RRK Browser installed: find it in the applications menu or run: rrk-browser"
