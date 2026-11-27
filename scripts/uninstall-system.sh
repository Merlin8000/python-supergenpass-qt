#!/bin/bash
# SuperGenPass system-wide uninstaller / cleanup (version-agnostic)
# Copyright (C) 2026  Paul Dunbar <merlin@ethernaut.net>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
# Removes all traces of SuperGenPass from the system:
#   - the version-agnostic install (package symlink, launcher, desktop
#     entry, icon),
#   - old pip-based installs (version-locked site-packages copies, the
#     duplicate /usr/local/sbin launcher, pip PySide6/shiboken6 wheels),
#   - user-level pip --user leftovers under ~/.local.
#
# The distribution's PySide6 (dnf's python3-pyside6) is kept by default,
# since other applications may use it; pass --remove-pyside6 to remove
# it as well.
#
# Usage:
#   sudo bash scripts/uninstall-system.sh [--remove-pyside6] [--dry-run]
#
# Without root, only the invoking user's ~/.local leftovers are removed.
# The script is idempotent: running it when nothing is installed is a
# no-op, so it is safe to run on machines that never had the app.

set -euo pipefail

REMOVE_PYSIDE6=0
DRY_RUN=0

for arg in "$@"; do
    case "$arg" in
        --remove-pyside6) REMOVE_PYSIDE6=1 ;;
        --dry-run) DRY_RUN=1 ;;
        -h|--help)
            echo "usage: sudo bash $(basename "$0") [--remove-pyside6] [--dry-run]"
            exit 0
            ;;
        *)
            echo "error: unknown option: $arg" >&2
            exit 2
            ;;
    esac
done

REMOVED=()

remove_path() {
    local p
    for p in "$@"; do
        if [ -e "$p" ] || [ -L "$p" ]; then
            if [ "$DRY_RUN" -eq 1 ]; then
                echo "dry-run: would remove: $p"
            else
                rm -rf -- "$p"
                echo "removed: $p"
            fi
            REMOVED+=("$p")
        fi
    done
}

IS_ROOT=0
if [ "$(id -u)" -eq 0 ]; then
    IS_ROOT=1
fi

# --- system-wide paths --------------------------------------------------
# Removing them requires root; in dry-run mode they are only inspected
# (read-only), so a non-root dry run still previews everything.
if [ "$IS_ROOT" -eq 1 ] || [ "$DRY_RUN" -eq 1 ]; then
    # Version-agnostic install (see install-system.sh).
    remove_path /usr/local/lib/supergenpass
    remove_path /usr/local/bin/supergenpass
    remove_path /usr/local/sbin/supergenpass
    remove_path /usr/local/share/applications/supergenpass.desktop
    for i in /usr/local/share/icons/hicolor/*/apps/supergenpass.png; do
        remove_path "$i"
    done

    # Old pip-based installs: version-locked copies of the package, and
    # pip PySide6/shiboken6 (the GUI dependency is dnf-managed now).
    for d in /usr/local/lib/python3.*/site-packages /usr/local/lib64/python3.*/site-packages; do
        [ -d "$d" ] || continue
        remove_path "$d/supergenpass" "$d"/supergenpass-*.dist-info
        remove_path "$d/PySide6" "$d/PySide6-Essentials" "$d/PySide6_Addons" \
                    "$d"/pyside6*.dist-info "$d/shiboken6" "$d"/shiboken6-*.dist-info
    done

    # Distribution PySide6, only on request.
    if [ "$REMOVE_PYSIDE6" -eq 1 ]; then
        if command -v rpm >/dev/null 2>&1 && rpm -q python3-pyside6 >/dev/null 2>&1; then
            if [ "$DRY_RUN" -eq 1 ]; then
                echo "dry-run: would run: dnf remove python3-pyside6"
            else
                dnf remove -y python3-pyside6
                echo "removed: python3-pyside6 (dnf)"
            fi
            REMOVED+=("python3-pyside6")
        else
            echo "note: python3-pyside6 is not installed via dnf"
        fi
    fi
else
    echo "note: not root; skipping system paths (re-run with sudo to remove them)"
fi

# --- user-level leftovers ----------------------------------------------
# When run via sudo, clean up the invoking user's ~/.local as well.
if [ "$IS_ROOT" -eq 1 ] && [ -n "${SUDO_USER:-}" ] && [ "$SUDO_USER" != "root" ]; then
    TARGET_USER="$SUDO_USER"
else
    TARGET_USER="$(id -un)"
fi
USER_HOME=$(getent passwd "$TARGET_USER" 2>/dev/null | cut -d: -f6) || USER_HOME=""

if [ -n "$USER_HOME" ] && [ -d "$USER_HOME" ]; then
    for d in "$USER_HOME"/.local/lib/python3.*/site-packages; do
        [ -d "$d" ] || continue
        remove_path "$d/supergenpass" "$d"/supergenpass-*.dist-info
        remove_path "$d/PySide6" "$d/PySide6-Essentials" "$d/PySide6_Addons" \
                    "$d"/pyside6*.dist-info "$d/shiboken6" "$d"/shiboken6-*.dist-info
    done
    remove_path "$USER_HOME/.local/bin/supergenpass"
    remove_path "$USER_HOME/.local/share/applications/supergenpass.desktop"
    for i in "$USER_HOME"/.local/share/icons/hicolor/*/apps/supergenpass.png; do
        remove_path "$i"
    done
fi

# --- summary ------------------------------------------------------------
echo
if [ "${#REMOVED[@]}" -eq 0 ]; then
    echo "Nothing to remove: no SuperGenPass traces found."
elif [ "$DRY_RUN" -eq 1 ]; then
    echo "Dry run: would remove ${#REMOVED[@]} item(s); nothing was actually removed."
else
    echo "Done: removed ${#REMOVED[@]} item(s)."
fi
