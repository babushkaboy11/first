# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['launcher.py'],
    pathex=['c:\\Users\\User\\Desktop\\trea.ai project\\ig_parser_pro'],
    binaries=[],
    datas=[
        ('database', 'database'),
        ('ui', 'ui'),
        ('core', 'core')
    ],
    hiddenimports=['database', 'database.db', 'ui', 'ui.main', 'ui.views', 'ui.theme', 'core', 'core.engine', 'core.exporter', 'core.assets_updater', 'core.utils'],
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
    name='IGParserPro',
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
