# -*- mode: python ; coding: utf-8 -*-

import sys
import os

# Добавляем путь к текущей директории
project_path = os.path.dirname(os.path.abspath(sys.argv[0]))

a = Analysis(
    ['main.py'],
    pathex=[project_path],
    binaries=[],
    datas=[
        ('date_calculation_example.json', '.'),
        ('date_calculation_example.py', '.'),
    ],
    hiddenimports=[
        'colorama',
        'colorama.initialise',
        'colorama.ansi',
        'colorama.ansitowin32',
        'calcdays',
        'calcdays.cli',
        'calcdays.domain',
        'calcdays.config_loader',
        'calcdays.file_utils',
        'calcdays.ics',
        'calcdays.input_utils',
        'calcdays.messages',
        'calcdays.logging_config',
        'calcdays.main',
        ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='calcdays',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
