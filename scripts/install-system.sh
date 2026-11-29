#!/bin/bash
# SuperGenPass system-wide installer (version-agnostic)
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
# Installs supergenpass system-wide in a way that survives Python
# major-version upgrades:
#   - the package is copied from this checkout into /usr/local/lib
#     (a version-neutral location),
#   - /usr/local/bin/supergenpass is a #!/usr/bin/env python3 launcher,
#   - the GUI dependency is the distribution's PySide6 (dnf-managed),
#   - stale pip installs (version-locked site-packages copies) are removed
#     via scripts/uninstall-system.sh.
#
# Usage: sudo bash scripts/install-system.sh

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO_ROOT=$(dirname "$SCRIPT_DIR")
PKG_DIR="$REPO_ROOT/supergenpass"
LIB_PKG=/usr/local/lib/supergenpass

if [ ! -f "$PKG_DIR/__init__.py" ]; then
    echo "error: package directory not found at $PKG_DIR" >&2
    exit 1
fi
if [ "$(id -u)" -ne 0 ]; then
    echo "error: must be run as root (try: sudo bash scripts/install-system.sh)" >&2
    exit 1
fi

# 1. Remove old installs (stale pip copies, duplicate launchers, pip
#    PySide6/shiboken6, user-level leftovers) via the cleanup script.
#    This runs first, since it also removes /usr/local/bin/supergenpass.
bash "$SCRIPT_DIR/uninstall-system.sh"

# 2. GUI dependency: the distribution's PySide6, which follows the
#    distro's python and is kept up to date by dnf.
dnf install -y python3-pyside6

# 3. Version-neutral package location: a copy of the package from this
#    checkout (pure Python + data files), installed as root-owned files.
#    Re-run this script after 'git pull' to update the installed copy.
rm -rf -- "$LIB_PKG"
(
    cd "$PKG_DIR"
    find . -type d -name '__pycache__' -prune -o \
        -type f ! -name '*.pyc' -print0 |
    while IFS= read -r -d '' f; do
        install -Dm 0644 "$f" "$LIB_PKG/$f"
    done
)

# 4. Version-agnostic launcher (follows whatever python3 is current).
cat > /usr/local/bin/supergenpass <<'EOF'
#!/usr/bin/env python3
import sys

sys.path.insert(0, '/usr/local/lib')

from supergenpass.__main__ import main

if __name__ == '__main__':
    sys.argv[0] = sys.argv[0].removesuffix('.exe')
    sys.exit(main())
EOF
chmod 0755 /usr/local/bin/supergenpass

# 5. Desktop entry and icon.
install -m 0644 "$REPO_ROOT/data/supergenpass.desktop" /usr/local/share/applications/supergenpass.desktop
install -D -m 0644 "$PKG_DIR/data/supergenpass.png" /usr/local/share/icons/hicolor/100x100/apps/supergenpass.png

echo
echo "Installed:"
echo "  package:   $LIB_PKG (copied from $PKG_DIR)"
echo "  launcher:  /usr/local/bin/supergenpass"
echo "  desktop:   /usr/local/share/applications/supergenpass.desktop"
echo "  icon:      /usr/local/share/icons/hicolor/100x100/apps/supergenpass.png"
echo
echo "Verify with: supergenpass --help   (and 'supergenpass -g' for the GUI)"
echo "To update: git pull, then re-run this script."
