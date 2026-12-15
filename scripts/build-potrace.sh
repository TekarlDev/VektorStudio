#!/usr/bin/env bash
# Build a private Potrace 1.16 into vendor/potrace (no sudo required).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="1.16"
TARBALL="$ROOT/vendor/potrace-$VERSION.tar.gz"
SRC="$ROOT/vendor/potrace-$VERSION"
PREFIX="$ROOT/vendor/potrace"
URL="https://potrace.sourceforge.net/download/$VERSION/potrace-$VERSION.tar.gz"
SHA256="be8248a17dedd6ccbaab2fcc45835bb0502d062e40fbded3bc56028ce5eb7acc"

if [[ -x "$PREFIX/bin/potrace" && "${1:-}" != "--force" ]]; then
  echo "Potrace is already built: $PREFIX/bin/potrace"
  exit 0
fi

mkdir -p "$ROOT/vendor"

if [[ ! -f "$TARBALL" ]]; then
  echo "Downloading Potrace $VERSION..."
  curl -fL --retry 3 --max-time 120 -o "$TARBALL.part" "$URL"
  mv "$TARBALL.part" "$TARBALL"
fi

echo "Verifying SHA256 checksum..."
echo "$SHA256  $TARBALL" | sha256sum -c -

echo "Extracting source archive..."
rm -rf "$SRC"
tar xzf "$TARBALL" -C "$ROOT/vendor"

echo "Configuring and building..."
(
  cd "$SRC"
  ./configure --prefix="$PREFIX" --without-libpaper
  make -j"$(nproc 2>/dev/null || echo 2)"
  make install
)

echo
echo "Done: $("$PREFIX/bin/potrace" --version | head -1)"
