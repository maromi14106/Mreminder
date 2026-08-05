# Third-Party Notices

Mreminder incorporates and depends on third-party software components.
This document provides notice and license information for components bundled with the release distribution of Mreminder.

---

## 1. Runtime Components

### Python Runtime (v3.12.0)
- **Bundled Files**: `python312.dll`, `python3.dll`, `base_library.zip`, `_sqlite3.pyd`, `_ssl.pyd`, etc.
- **License**: Python Software Foundation License Version 2 (PSFL v2)
- **License File Path**: `licenses/Python/LICENSE.txt`
- **Project Reference**: https://www.python.org/

### PySide6 / Qt6 (v6.11.1)
- **Bundled Files**: `Qt6Core.dll`, `Qt6Gui.dll`, `Qt6Widgets.dll`, `Qt6Multimedia.dll`, `Qt6Network.dll`, `Qt6OpenGL.dll`, `QtCore.pyd`, `QtGui.pyd`, `QtWidgets.pyd`, `QtMultimedia.pyd`, `QtNetwork.pyd`, `pyside6.abi3.dll`, `plugins/platforms/qwindows.dll`, `plugins/styles/qmodernwindowsstyle.dll`, etc.
- **License**: GNU Lesser General Public License Version 3.0 (LGPLv3)
- **Notice**: Mreminder uses Qt 6.11.1 and PySide6 6.11.1 under the terms of the **GNU Lesser General Public License Version 3.0 (LGPLv3)**. The complete text of GNU GPLv3 is included as it is incorporated by reference into LGPLv3.
- **License File Paths**: `licenses/GNU/LGPL-3.0-only.txt`, `licenses/GNU/GPL-3.0-only.txt`, `licenses/Qt/LICENSES/LGPL-3.0-only.txt`, `licenses/PySide6/LICENSES/LGPL-3.0-only.txt`
- **Attribution & Project Reference**: https://doc.qt.io/qtforpython-6/ and `licenses/Qt/attributions/qtbase.pro.ast`

### shiboken6 (v6.11.1)
- **Bundled Files**: `shiboken6.abi3.dll`, `Shiboken.pyd`
- **License**: GNU Lesser General Public License Version 3.0 (LGPLv3)
- **License File Path**: `licenses/shiboken6/LICENSES/LGPL-3.0-only.txt`
- **Project Reference**: https://doc.qt.io/qtforpython-6/shiboken6/

### OpenSSL (v3.0.11)
- **Bundled Files**: `libcrypto-3.dll`, `libssl-3.dll`
- **License**: Apache License 2.0
- **License File Path**: `licenses/OpenSSL/LICENSE.txt`
- **Project Reference**: https://www.openssl.org/

### PyInstaller Bootloader (v6.21.0)
- **Bundled File**: `Mreminder.exe` (Bootloader wrapper)
- **License**: GNU General Public License Version 2.0 with PyInstaller Special Exception
- **License File Path**: `licenses/PyInstaller/COPYING.txt`
- **Project Reference**: https://pyinstaller.org/
- **Notice**: PyInstaller bootloader special exception allows distributing application binaries without requiring the application itself (Mreminder) to be licensed under GPL.

### SQLite (v3.42.0)
- **Bundled File**: `sqlite3.dll`
- **License Status**: Public Domain (No copyright or licensing restrictions)
- **Project Reference**: https://www.sqlite.org/copyright.html

### Microsoft Visual C++ Runtime (v14.34 / v14.44)
- **Bundled Files**: `VCRUNTIME140.dll`, `VCRUNTIME140_1.dll`, `MSVCP140.dll`, `MSVCP140_1.dll`, `MSVCP140_2.dll`
- **License Reference**: Microsoft Visual C++ 2015-2022 Redistributable Software License Terms (REDIST LIST)
- **Notice**: Bundled for execution support under Microsoft Visual Studio redistributable terms. File hashes and origins are recorded in `runtime_provenance.json`.

---

## 2. Qt / PySide6 Dynamic Linking Notice

Mreminder links dynamically to Qt and PySide6 shared libraries (`.dll` and `.pyd` files located under `_internal/PySide6/`).

- Mreminder is structured as an independent application that interfaces with PySide6 and Qt using standard shared library mechanisms.
- Mreminder does not technically or programmatically prevent users from modifying, updating, or replacing the bundled PySide6 and Qt shared libraries with compatible custom builds.
- Notice: This technical description outlines the software architecture and should not be construed as a formal legal opinion on LGPL compliance.

---

## 3. License Text Locations & Manifest

All third-party license text files, attributions, and the complete license manifest are located in the release package:

- `licenses/GNU/LGPL-3.0-only.txt` (GNU Lesser General Public License v3.0)
- `licenses/GNU/GPL-3.0-only.txt` (GNU General Public License v3.0)
- `licenses/Python/LICENSE.txt`
- `licenses/PySide6/LICENSES/LGPL-3.0-only.txt`
- `licenses/shiboken6/LICENSES/LGPL-3.0-only.txt`
- `licenses/Qt/LICENSES/LGPL-3.0-only.txt`
- `licenses/Qt/attributions/qtbase.pro.ast`
- `licenses/Qt/attributions/qt_third_party_attributions.txt`
- `licenses/OpenSSL/LICENSE.txt`
- `licenses/PyInstaller/COPYING.txt`
- `licenses_manifest.json` (Automated SHA-256 verification manifest)

---

## 4. Source Availability

Corresponding source code information, Git tags, official archive links, and download instructions for all open-source components are documented in [SOURCE_AVAILABILITY.md](SOURCE_AVAILABILITY.md).

---

## 5. Disclaimer

THE THIRD-PARTY SOFTWARE COMPONENTS ARE PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES.
