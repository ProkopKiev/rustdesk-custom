#!/usr/bin/env bash
# Build the custom RustDesk client on Linux (Debian/Ubuntu examples).
# See https://rustdesk.com/docs/en/dev/build/linux/ for the full toolchain.
set -euo pipefail

cd "$(dirname "$0")/.."

python3 custom/apply.py --check

missing=0
check() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "missing: $1 — $2" >&2
    missing=1
  fi
}

check flutter "Flutter 3.24.5"
check cargo "Rust 1.81+ via rustup"
check flutter_rust_bridge_codegen "cargo install flutter_rust_bridge_codegen --version 1.80.1 --features uuid"
check python3 "Python 3"
check pkg-config "pkg-config"

if [[ -z "${VCPKG_ROOT:-}" ]]; then
  echo "missing: VCPKG_ROOT — clone vcpkg and export VCPKG_ROOT" >&2
  missing=1
fi

if [[ "$missing" -ne 0 ]]; then
  echo
  echo "Install the toolchain first (Ubuntu/Debian example):"
  echo "  sudo apt install -y build-essential cmake ninja-build pkg-config libssl-dev libgtk-3-dev libayatana-appindicator3-dev"
  echo "  git clone https://github.com/microsoft/vcpkg && cd vcpkg && ./bootstrap-vcpkg.sh -disableMetrics"
  echo "  export VCPKG_ROOT=\"\$PWD\""
  echo "  rustup default 1.81.0"
  echo "  cargo install flutter_rust_bridge_codegen --version 1.80.1 --features uuid"
  exit 1
fi

flutter_rust_bridge_codegen \
  --rust-input ./src/flutter_ffi.rs \
  --dart-output ./flutter/lib/generated_bridge.dart

python3 ./build.py --flutter --hwcodec --unix-file-copy-paste

echo
echo "Build finished. Look for the bundle/package in the repository root."
ls -lh ./rustdesk*.deb ./rustdesk*.rpm ./rustdesk*.AppImage 2>/dev/null || true
