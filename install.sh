#!/bin/sh
set -e

BASE_URL="https://raw.githubusercontent.com/drmahmoud103/Al-Adel-RB/main"
SKIN_DIR="/usr/share/enigma2/AlAdel_RB"
CONV_PATH="/usr/lib/enigma2/python/Components/Converter/AlAdelInfo.py"

mkdir -p "$SKIN_DIR/fonts"

for f in skin.xml skin_epg_rec_4k.xml skin_extras_4k.xml skin_flash_epg.xml skin_infobar.xml skin_lists_dialogs.xml skin_menus_4k.xml skin_system_cam.xml skin_templates.xml skin_tools_4k.xml; do
    wget -q "$BASE_URL/$f" -O "$SKIN_DIR/$f"
done

wget -q "$BASE_URL/AlAdelInfo.py" -O "$CONV_PATH"
wget -q "$BASE_URL/fonts/Regular.ttf" -O "$SKIN_DIR/fonts/Regular.ttf" || true
wget -q "$BASE_URL/fonts/Bold.ttf" -O "$SKIN_DIR/fonts/Bold.ttf" || true

rm -f /usr/lib/enigma2/python/Components/Converter/AlAdelInfo.pyc
rm -rf /usr/lib/enigma2/python/Components/Converter/__pycache__/AlAdelInfo*.pyc

chmod -R 755 "$SKIN_DIR"
chmod 644 "$CONV_PATH"

echo "AlAdel RB 4K updated from GitHub. Restarting Enigma2..."
killall -9 enigma2
