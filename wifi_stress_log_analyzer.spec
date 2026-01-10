# -*- mode: python ; coding: utf-8 -*-

from __future__ import annotations

from pathlib import Path

project_dir = Path.cwd()

icon_file = project_dir / "app.ico"
icon_path = str(icon_file) if icon_file.exists() else None

block_cipher = None

datas = [
    (str(project_dir / "technexion_logo.svg"), "."),
    (str(project_dir / "wifi_stress.svg"), "."),
]

a = Analysis(
    ["wifi_stress_log_analyzer.py"],
    pathex=[str(project_dir)],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="WiFiStressLogAnalyzer",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    icon=icon_path,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="WiFiStressLogAnalyzer",
)
