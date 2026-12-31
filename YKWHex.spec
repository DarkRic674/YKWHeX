# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['ykwhex.py'],
    pathex=[],
    binaries=[],
    datas=[('theme', 'theme'), ('lang', 'lang'), ('lang_ui.json', '.'), ('yw2_data.json', '.'), ('yw1_data.json', '.'), ('lang_yw1', 'lang_yw1'), ('yw3_data.json', '.'), ('lang_yw3', 'lang_yw3')],
    hiddenimports=['ywtheme', 'ywi18n', 'ywkey', 'yw3gui', 'yw3save', 'yw1gui', 'yw1save'],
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
    name='YKWHex',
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
    icon=['theme/icon.ico'],
)
