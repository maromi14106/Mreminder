# Source Code Availability Notice

This document provides location references, repository URLs, Git tags, official source archive names, format descriptors, official distribution source links, and SHA-256 checksums for obtaining the source code of third-party open-source software components bundled with or used by Mreminder, in compliance with open-source license requirements (such as LGPLv3, Apache-2.0, and PSFL).

---

## 1. Qt Framework (v6.11.1)
- **Bundled Shared Libraries**: `Qt6Core.dll`, `Qt6Gui.dll`, `Qt6Widgets.dll`, `Qt6Multimedia.dll`, `Qt6Network.dll`, `Qt6OpenGL.dll`, platform and image format plugins
- **License**: GNU Lesser General Public License Version 3.0 (LGPLv3)
- **Official Source Archive File**: `qt-everywhere-src-6.11.1.tar.xz`
- **Distribution Format**: Single Official Source Archive (XZ Compressed Tarball)
- **Official Distribution Source**: Qt Official Downloads (https://download.qt.io/official_releases/qt/6.11/6.11.1/single/)
- **Archive SHA-256**: `252acef8c5ae68074d91cadba2ee4a83465051bbb970dd26e8f0daa0f3904e03`
- **Archive Download URL**: https://download.qt.io/official_releases/qt/6.11/6.11.1/single/qt-everywhere-src-6.11.1.tar.xz
- **Submodule Repositories & Git Tags**:
  - `qtbase` (Core, GUI, Widgets, Network, OpenGL): https://code.qt.io/cgit/qt/qtbase.git/ (Tag: `v6.11.1`)
  - `qtmultimedia` (Multimedia): https://code.qt.io/cgit/qt/qtmultimedia.git/ (Tag: `v6.11.1`)
- **Download Instructions**:
  ```bash
  # Git clone qtbase
  git clone https://code.qt.io/qt/qtbase.git -b v6.11.1

  # Git clone qtmultimedia
  git clone https://code.qt.io/qt/qtmultimedia.git -b v6.11.1
  ```

---

## 2. PySide6 & shiboken6 (v6.11.1)
- **Bundled Binding Libraries**: `QtCore.pyd`, `QtGui.pyd`, `QtWidgets.pyd`, `QtMultimedia.pyd`, `QtNetwork.pyd`, `pyside6.abi3.dll`, `shiboken6.abi3.dll`, `Shiboken.pyd`
- **License**: GNU Lesser General Public License Version 3.0 (LGPLv3)
- **Official Source Archive Directory**: `PySide6-6.11.1-src/`
- **Official Source Archive File**: `pyside-setup-everywhere-src-6.11.1.tar.xz`
- **Distribution Format**: Official QtForPython Source Archive (XZ Compressed Tarball)
- **Official Distribution Source**: QtForPython Official Releases (https://download.qt.io/official_releases/QtForPython/pyside6/)
- **Archive SHA-256**: `6ffd9835bb0dd2c56f061d62f1616bb1707cfc0202b80e3165d6be087f3965e2`
- **Archive Download URL**: https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.1-src/pyside-setup-everywhere-src-6.11.1.tar.xz
- **Source Code Repository**: https://code.qt.io/cgit/pyside/pyside-setup.git/
- **Git Tag**: `v6.11.1`
- **Download Instructions**:
  ```bash
  git clone https://code.qt.io/pyside/pyside-setup.git -b v6.11.1
  ```

---

## 3. Python Runtime (v3.12.0)
- **Bundled Standard Components**: `python312.dll`, `python3.dll`, `base_library.zip`, `_sqlite3.pyd`, `_ssl.pyd`, etc.
- **License**: Python Software Foundation License Version 2 (PSFL v2)
- **Official Source Archive File**: `Python-3.12.0.tgz`
- **Distribution Format**: Official CPython Source Release (Gzip Compressed Tarball)
- **Official Distribution Source**: Python Software Foundation FTP (https://www.python.org/ftp/python/)
- **Archive SHA-256**: `795f2575f0a0e98038b3014e7a8e52db9a35e07a67ee1c5cf15ee1eb8e860959`
- **Archive Download URL**: https://www.python.org/ftp/python/3.12.0/Python-3.12.0.tgz
- **Source Code Repository**: https://github.com/python/cpython
- **Git Tag**: `v3.12.0`
- **Download Instructions**:
  ```bash
  git clone https://github.com/python/cpython.git -b v3.12.0
  ```

---

## 4. OpenSSL Cryptographic Libraries (v3.0.11)
- **Bundled Shared Libraries**: `libcrypto-3.dll`, `libssl-3.dll`
- **License**: Apache License 2.0
- **Official Source Archive File**: `openssl-3.0.11.tar.gz`
- **Distribution Format**: Official OpenSSL Source Archive (Gzip Compressed Tarball)
- **Official Distribution Source**: OpenSSL Official Source Portal (https://www.openssl.org/source/old/3.0/)
- **Archive SHA-256**: `ae64ca1dbebe3d024e3c8ee94e109d854496fea64703aef4c76be7d7671752b0`
- **Archive Download URL**: https://www.openssl.org/source/old/3.0/openssl-3.0.11.tar.gz
- **Source Code Repository**: https://github.com/openssl/openssl
- **Git Tag**: `openssl-3.0.11`
- **Download Instructions**:
  ```bash
  git clone https://github.com/openssl/openssl.git -b openssl-3.0.11
  ```

---

## 5. PyInstaller Bootloader (v6.21.0)
- **Bundled Bootloader Executable**: `Mreminder.exe`
- **License**: GNU General Public License Version 2.0 with PyInstaller Special Exception
- **Official Source Archive File**: `pyinstaller-6.21.0.tar.gz`
- **Distribution Format**: GitHub Release Tag Source Archive (Gzip Compressed Tarball)
- **Official Distribution Source**: PyInstaller GitHub Releases (https://github.com/pyinstaller/pyinstaller/releases/tag/v6.21.0)
- **Archive SHA-256**: `045239fb8c5d9bf6c1ec91be9117621c172d1f93f6c8d76e48abdb6727eeef14`
- **Archive Download URL**: https://github.com/pyinstaller/pyinstaller/archive/refs/tags/v6.21.0.tar.gz
- **Source Code Repository**: https://github.com/pyinstaller/pyinstaller
- **Git Tag**: `v6.21.0`
- **Download Instructions**:
  ```bash
  git clone https://github.com/pyinstaller/pyinstaller.git -b v6.21.0
  ```
