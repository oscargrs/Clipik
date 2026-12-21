# -*- mode: python ; coding: utf-8 -*-
# Build:  .\build.ps1   (ou: .venv\Scripts\pyinstaller app.spec --noconfirm)
#
# O ffmpeg NÃO é embutido (eram ~190 MB). O app usa um ffmpeg.exe que estiver
# ao lado do Clipik.exe ou no PATH, ou baixa uma vez para %LOCALAPPDATA%\Clipik.

a = Analysis(
    ['app.py'],
    pathex=[],
    binaries=[],
    datas=[('clipik.ico', '.'), ('fonts/Nunito_800ExtraBold.ttf', 'fonts'), ('fonts/OFL.txt', 'fonts')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # extras opcionais do yt-dlp que o Clipik não usa
        'Cryptodome', 'Crypto', 'websockets', 'mutagen', 'brotli', 'brotlicffi',
        'curl_cffi', 'secretstorage', 'requests', 'urllib3', 'certifi',
        # partes da biblioteca padrão que não são usadas
        'unittest', 'pydoc', 'doctest', 'test', 'lib2to3', 'idlelib', 'turtle',
        'turtledemo', 'tkinter.test', 'distutils', 'setuptools', 'pip',
        'xmlrpc', 'multiprocessing', 'asyncio.test',
        'PIL.ImageQt', 'PIL.ImageShow', 'PIL.ImageTk.test',
        # Pillow: o app só lê JPEG/PNG/WebP (miniaturas do YouTube)
        'PIL._avif', 'PIL.AvifImagePlugin', 'PIL._imagingft',
        'PIL.ImageCms', 'PIL._imagingcms',
        'numpy', 'darkdetect.test',
    ],
    noarchive=False,
    optimize=2,
)

# tkdnd vem com binários para todas as plataformas; fica só o do Windows x64
a.datas = [d for d in a.datas
           if not (d[0].replace('\\', '/').startswith('tkinterdnd2/tkdnd/')
                   and not d[0].replace('\\', '/').startswith('tkinterdnd2/tkdnd/win-x64/'))]

# Tcl/Tk: fusos horários, traduções e imagens de demonstração não são usados
_tcl_unused = ('_tcl_data/tzdata/', '_tcl_data/msgs/', '_tk_data/msgs/', '_tk_data/images/',
               '_tk_data/demos/')
a.datas = [d for d in a.datas if not d[0].replace('\\', '/').startswith(_tcl_unused)]
a.binaries = [b for b in a.binaries if 'avif' not in b[0].lower()]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Clipik',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['clipik.ico'],
)
