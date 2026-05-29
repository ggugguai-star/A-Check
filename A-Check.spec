# -*- mode: python ; coding: utf-8 -*-
import os

site_packages = r"C:\Users\ggugg\AppData\Local\Python\pythoncore-3.14-64\Lib\site-packages"

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        (os.path.join(site_packages, 'customtkinter'), 'customtkinter'),
        (os.path.join(site_packages, 'tkinterdnd2'), 'tkinterdnd2'),
        ('help.html', '.'),
        ('images', 'images'),
    ],
    hiddenimports=[
        'customtkinter',
        'tkinterdnd2',
        'openpyxl',
        'xlrd',
        'PIL',
        'PIL._tkinter_finder',
        'version',
        'core.updater',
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
    name='A-Check',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
