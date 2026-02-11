# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules

# pystray dynamically imports its platform backend (pystray._win32 on Windows).
pystray_imports = collect_submodules('pystray')

a = Analysis(
    ['lens_snip.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        *pystray_imports,
        'pystray._win32',
        'win32clipboard',
        'win32api',
        'win32con',
        'win32gui',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='LensSnip',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon='assets/lenssnip.ico',
)
