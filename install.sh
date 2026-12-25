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

patch_py_compat() {
    TARGET_ROOT="$1"
    MODE="$2"

    [ -n "$PY_BIN" ] || return 0

    "$PY_BIN" - "$TARGET_ROOT" "$MODE" << 'PYEOF'
import glob
import os
import re
import sys

root_dir = sys.argv[1]
mode = sys.argv[2]

py_files = glob.glob(os.path.join(root_dir, "usr/lib/enigma2/python/**/*.py"), recursive=True)

for pf in py_files:
    try:
        with open(pf, "r", encoding="utf-8", errors="ignore") as f:
            src = f.read()
    except Exception:
        continue

    orig = src

    # توحيد استيراد urllib لتفادي أخطاء الاستيراد بين Py2 و Py3
    if "urlopen" in src and "urllib.request" not in src and "urllib2" not in src:
        compat_hdr = (
            "try:\n"
            "    from urllib.request import urlopen, Request\n"
            "except ImportError:\n"
            "    from urllib2 import urlopen, Request\n"
        )
        src = compat_hdr + src

    if mode == "PY3":
        src = re.sub(r"\bprint\s+([^(#][^\n]*)", r"print(\1)", src)
        src = re.sub(r"\bxrange\(", "range(", src)
        src = re.sub(r"\bunicode\b", "str", src)
        src = re.sub(r"\bfile\b(?=\s*\()", "open", src)
        src = re.sub(r"\.iteritems\(\)", ".items()", src)
        src = re.sub(r"\.itervalues\(\)", ".values()", src)
        src = re.sub(r"\.iterkeys\(\)", ".keys()", src)
    elif mode == "PY2":
        # إزالة فواصل أسطر print ذات الأقواس المبسطة إذا تسببت بمشاكل في Py2 القديم
        src = re.sub(r'encoding\s*=\s*["\']utf-8["\']', "", src)

    if src != orig:
        try:
            with open(pf, "w", encoding="utf-8") as f:
                f.write(src)
        except Exception:
            pass
PYEOF
}

compile_py_tree() {
    TARGET_ROOT="$1"
    [ -n "$PY_BIN" ] || return 0
    if command -v "$PY_BIN" >/dev/null 2>&1 || [ -x "$PY_BIN" ]; then
        "$PY_BIN" -m compileall -q "$TARGET_ROOT/usr/lib/enigma2/python" 2>/dev/null || true
    fi
}

echo "=== SmartLiteFHD Cross-Python (PY2/PY3) Installer ==="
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

STAGE_DIR="$TMP_DIR/stage"
mkdir -p "$STAGE_DIR"
cp -a "$SRC_USR" "$STAGE_DIR/"

patch_py_compat "$STAGE_DIR" "$PY_TAG"
compile_py_tree "$STAGE_DIR"

rm -rf /usr/share/enigma2/SmartLiteFHD
mkdir -p /usr
cp -a "$STAGE_DIR/usr/." /usr/

chmod -R 755 /usr/share/enigma2/SmartLiteFHD /usr/lib/enigma2/python/Components /usr/lib/enigma2/python/Plugins 2>/dev/null || true

echo "SmartLiteFHD installed successfully for $PY_TAG."
exit 0
