# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Voice Typer.

Usage:
    pyinstaller voice_typer.spec          # CPU-only build
    pyinstaller voice_typer.spec          # GPU build (set env VOICE_TYPER_GPU=1)

Prefer using scripts/build.ps1 instead of calling pyinstaller directly.
"""

import os
import sys
from pathlib import Path

_PROJECT_ROOT = Path(SPECPATH)
_ENTRY_POINT = str(_PROJECT_ROOT / "src" / "voice_typer" / "main.py")
_INCLUDE_GPU = os.environ.get("VOICE_TYPER_GPU", "0") == "1"

# ── Collect packages ────────────────────────────────────────────
# faster-whisper and ctranslate2 ship C++ shared libs that
# PyInstaller cannot discover automatically.
_COLLECT_ALL_PACKAGES = [
    "faster_whisper",
    "ctranslate2",
]

# pystray / pynput / sounddevice use dynamic imports internally.
_HIDDEN_IMPORTS = [
    "pystray",
    "pystray._win32",
    "pynput",
    "pynput.keyboard",
    "pynput.keyboard._win32",
    "sounddevice",
    "_sounddevice_data",
    "pyperclip",
]

if _INCLUDE_GPU:
    _COLLECT_ALL_PACKAGES += [
        "nvidia.cublas",
        "nvidia.cudnn",
        "nvidia.cuda_nvrtc",
    ]

# ── Build collection lists ──────────────────────────────────────
datas = []
binaries = []
hidden_imports = list(_HIDDEN_IMPORTS)

for pkg in _COLLECT_ALL_PACKAGES:
    # collect_all returns (datas, binaries, hiddenimports)
    from PyInstaller.utils.hooks import collect_all
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hidden_imports += h

# ── Analysis ────────────────────────────────────────────────────
a = Analysis(
    [_ENTRY_POINT],
    pathex=[str(_PROJECT_ROOT / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "matplotlib",
        "IPython",
        "jupyter",
        "pytest",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,          # --onedir mode
    name="voice-typer",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,                  # no terminal window
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="voice-typer",
)
