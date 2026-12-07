# Build the custom RustDesk client on Windows.
# Run this from a "Developer PowerShell" (or Git Bash) with the RustDesk
# toolchain installed: Visual Studio C++, Rust, vcpkg, LLVM, Flutter.
# See https://rustdesk.com/docs/en/dev/build/windows/
$ErrorActionPreference = "Stop"

Set-Location (Split-Path $PSScriptRoot -Parent)

python custom/apply.py --check
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

function Require-Command($name, $hint) {
    if (-not (Get-Command $name -ErrorAction SilentlyContinue)) {
        Write-Error "missing: $name - $hint"
        exit 1
    }
}

Require-Command flutter "Flutter 3.24.5"
Require-Command cargo "Rust 1.81+ via rustup"
Require-Command flutter_rust_bridge_codegen "cargo install flutter_rust_bridge_codegen --version 1.80.1 --features uuid"
Require-Command python "Python 3"

if (-not $env:VCPKG_ROOT) {
    Write-Error "missing: VCPKG_ROOT - clone vcpkg, run bootstrap-vcpkg.bat and set VCPKG_ROOT"
    exit 1
}
if (-not $env:LIBCLANG_PATH) {
    Write-Error "missing: LIBCLANG_PATH - install LLVM 15 and point it to the LLVM bin directory"
    exit 1
}

flutter_rust_bridge_codegen `
    --rust-input ./src/flutter_ffi.rs `
    --dart-output ./flutter/lib/generated_bridge.dart

python ./build.py --portable --flutter --skip-portable-pack --hwcodec

Write-Host ""
Write-Host "Build finished. Look for the portable/installer artifacts in the repository root."
Get-ChildItem -Filter "rustdesk*.exe" | Format-Table Name, Length
