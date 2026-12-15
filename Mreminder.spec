# -*- mode: python ; coding: utf-8 -*-

excluded_modules = [
    # pywin32
    'win32',
    'win32api',
    'win32evtlog',
    'win32evtlogutil',
    'win32con',
    'pywin32',
    'pywin32_system32',
    'pywintypes',
    # Qt VirtualKeyboard (GPLv3)
    'PySide6.QtVirtualKeyboard',
    'Qt6VirtualKeyboard',
    # Qt PDF
    'PySide6.QtPdf',
    'PySide6.QtPdfWidgets',
    'Qt6Pdf',
    # Qt QML & Quick
    'PySide6.QtQml',
    'PySide6.QtQuick',
    'PySide6.QtQmlMeta',
    'PySide6.QtQmlModels',
    'PySide6.QtQmlWorkerScript',
    'PySide6.QtQuickWidgets',
    'Qt6Qml',
    'Qt6Quick',
    # Qt MultimediaWidgets (Audio-only app)
    'PySide6.QtMultimediaWidgets',
    'Qt6MultimediaWidgets',
    # Qt SVG (Excluded to resolve vulnerability concerns and SVG dependency)
    'PySide6.QtSvg',
    'PySide6.QtSvgWidgets',
    'Qt6Svg',
    'Qt6SvgWidgets',
]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('assets/Mreminder.ico', 'assets')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excluded_modules,
    noarchive=False,
    optimize=0,
)

# Strict binary and data exclusion patterns
excluded_patterns = [
    # pywin32
    'win32', 'pywin32', 'pywintypes',
    # Qt VirtualKeyboard & PDF & QML/Quick
    'Qt6VirtualKeyboard', 'qtvirtualkeyboard',
    'Qt6Pdf', 'qpdf',
    'Qt6Qml', 'Qt6Quick',
    'opengl32sw',
    # Qt MultimediaWidgets
    'Qt6MultimediaWidgets', 'QtMultimediaWidgets',
    # Qt SVG components
    'Qt6Svg', 'QtSvg', 'qsvg', 'qsvgicon',
    # FFmpeg components (WAV playback uses native windowsmediaplugin)
    'ffmpeg', 'avcodec', 'avformat', 'avutil', 'swresample', 'swscale',
    # Extra Platform plugins (Windows only requires qwindows.dll)
    'qdirect2d', 'qminimal', 'qoffscreen',
    # Unused plugins
    'qnetworklistmanager', 'qtuiotouchplugin',
    'qcertonlybackend', 'qopensslbackend', 'qschannelbackend',
    # Unused image formats (keep qico, qpng)
    'qgif', 'qicns', 'qjpeg', 'qtga', 'qtiff', 'qwbmp', 'qwebp',
]

def is_unwanted(file_path):
    lower_path = file_path.lower().replace('\\', '/')
    # Windows 10 and 11 supply these. Do not bundle copies from unrelated PATH entries.
    name = lower_path.rsplit('/', 1)[-1]
    if name == 'ucrtbase.dll' or name.startswith('api-ms-win-'):
        return True
    # Filter unwanted binaries / datas by pattern
    if any(pattern.lower() in lower_path for pattern in excluded_patterns):
        return True
    # Filter translations: keep only qtbase_ja.qm and qt_ja.qm
    if 'translations/' in lower_path or 'translations\\' in lower_path:
        filename = lower_path.split('/')[-1]
        if filename not in ['qtbase_ja.qm', 'qt_ja.qm']:
            return True
    return False

a.binaries = [x for x in a.binaries if not is_unwanted(x[0])]
a.datas = [x for x in a.datas if not is_unwanted(x[0])]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Mreminder',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/Mreminder.ico',
    uac_admin=False,
    version='resources/windows_version_info.txt',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='Mreminder',
)
