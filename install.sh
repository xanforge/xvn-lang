#!/bin/sh
# Xvn installer (Linux/macOS) — no sudo, no pip, no PYTHONPATH.
# Installs the single-file xvn.pyz plus an `xvn` launcher into
# ${XVN_INSTALL_DIR:-~/.local/bin}. Uses a local xvn.pyz next to this
# script (bundle) if present, otherwise downloads the GitHub release.
# Pin a version with XVN_VERSION=v2.1.0. Requires python3 >= 3.9.
set -eu
REPO="xanforge/xvn-lang"
INSTALL_DIR="${XVN_INSTALL_DIR:-$HOME/.local/bin}"
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" 2>/dev/null && pwd || echo .)"

command -v python3 >/dev/null 2>&1 || { echo "xvn: python3 not found — install Python 3.9+ first" >&2; exit 1; }
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)' \
  || { echo "xvn: Python 3.9+ required" >&2; exit 1; }

mkdir -p "$INSTALL_DIR"
if [ -f "$SCRIPT_DIR/xvn.pyz" ]; then
  cp "$SCRIPT_DIR/xvn.pyz" "$INSTALL_DIR/xvn.pyz"
  echo "xvn: installed bundled xvn.pyz"
else
  VERSION="${XVN_VERSION:-latest}"
  if [ "$VERSION" = "latest" ]; then
    URL="https://github.com/$REPO/releases/latest/download/xvn.pyz"
  else
    URL="https://github.com/$REPO/releases/download/$VERSION/xvn.pyz"
  fi
  echo "xvn: downloading $URL"
  if command -v curl >/dev/null 2>&1; then curl -fsSL "$URL" -o "$INSTALL_DIR/xvn.pyz"
  elif command -v wget >/dev/null 2>&1; then wget -q "$URL" -O "$INSTALL_DIR/xvn.pyz"
  else echo "xvn: need curl or wget to download" >&2; exit 1; fi
fi
chmod +x "$INSTALL_DIR/xvn.pyz"
cat > "$INSTALL_DIR/xvn" <<EOF
#!/bin/sh
exec python3 "$INSTALL_DIR/xvn.pyz" "\$@"
EOF
chmod +x "$INSTALL_DIR/xvn"
"$INSTALL_DIR/xvn" --version
case ":$PATH:" in
  *":$INSTALL_DIR:"*) echo "xvn: ready — try: xvn doctor" ;;
  *) echo "xvn: add $INSTALL_DIR to your PATH, then: xvn doctor" ;;
esac
