#!/bin/sh
set -e

REPO_URL="https://github.com/drmahmoud103/Al-Adel-RB.git"
BRANCH="main"
TMP_DIR="/tmp/smartlitefhd_install_$$"

cleanup() {
    rm -rf "$TMP_DIR"
}
trap cleanup EXIT

detect_python_env() {
    PY_BIN=""
    PY_VER=""
    PY_MAJOR=""

    if command -v python3 >/dev/null 2>&1; then
        PY_BIN="python3"
    elif [ -x /usr/bin/python3 ]; then
        PY_BIN="/usr/bin/python3"
    elif command -v python >/dev/null 2>&1; then
        PY_BIN="python"
    elif [ -x /usr/bin/python ]; then
        PY_BIN="/usr/bin/python"
    fi

    if [ -n "$PY_BIN" ]; then
        PY_VER="$("$PY_BIN" -c 'import sys; print(sys.version.split()[0])' 2>/dev/null || echo "unknown")"
        PY_MAJOR="$("$PY_BIN" -c 'import sys; print(sys.version_info[0])' 2>/dev/null || echo "0")"
    fi

    if [ "$PY_MAJOR" = "3" ]; then
        PY_TAG="PY3"
    elif [ "$PY_MAJOR" = "2" ]; then
        PY_TAG="PY2"
    else
        if opkg list-installed 2>/dev/null | grep -qi "python3"; then
            PY_TAG="PY3"
            [ -z "$PY_BIN" ] && PY_BIN="python3"
        else
            PY_TAG="PY2"
            [ -z "$PY_BIN" ] && PY_BIN="python"
        fi
    fi
}

compile_py_tree() {
    TARGET_DIR="$1"
    [ -n "$PY_BIN" ] || return 0
    if command -v "$PY_BIN" >/dev/null 2>&1 || [ -x "$PY_BIN" ]; then
        "$PY_BIN" -m compileall -q "$TARGET_DIR" 2>/dev/null || true
    fi
}

echo "=== Al-Adel Pro FHD Installer (PY2/PY3 Auto-Detect) ==="
detect_python_env
echo "Detected Environment: $PY_TAG (version: ${PY_VER:-N/A}, binary: ${PY_BIN:-none})"

mkdir -p "$TMP_DIR"

if command -v git >/dev/null 2>&1; then
    git clone --depth 1 -b "$BRANCH" "$REPO_URL" "$TMP_DIR/repo" >/dev/null 2>&1 || {
        echo "Error: git clone failed."
        exit 1
    }
    SRC_USR="$TMP_DIR/repo/usr"
else
    ARCHIVE_URL="https://github.com/drmahmoud103/Al-Adel-RB/archive/refs/heads/${BRANCH}.tar.gz"
    wget -qO "$TMP_DIR/repo.tar.gz" "$ARCHIVE_URL" || curl -fsSL "$ARCHIVE_URL" -o "$TMP_DIR/repo.tar.gz" || {
        echo "Error: failed to download repository archive."
        exit 1
    }
    tar -xzf "$TMP_DIR/repo.tar.gz" -C "$TMP_DIR"
    SRC_USR="$(find "$TMP_DIR" -maxdepth 2 -type d -name "usr" | head -n 1)"
fi

if [ -z "$SRC_USR" ] || [ ! -d "$SRC_USR" ]; then
    echo "Error: usr directory not found in repository."
    exit 1
fi

rm -rf /usr/share/enigma2/SmartLiteFHD /usr/share/enigma2/AlAdelProFHD
mkdir -p /usr
cp -a "$SRC_USR/." /usr/

compile_py_tree /usr/lib/enigma2/python

chmod -R 755 /usr/share/enigma2/AlAdelProFHD /usr/lib/enigma2/python/Components /usr/lib/enigma2/python/Plugins 2>/dev/null || true

echo "Al-Adel Pro FHD installed and byte-compiled for $PY_TAG."
exit 0
