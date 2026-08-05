# Third-Party Notices

Mreminderは、以下の第三者ソフトウェアを使用して開発・配布されています。

この文書はライセンス情報の概要です。  
正式なライセンス条文および著作権表示は、各プロジェクトの配布物・公式リポジトリ・公式ドキュメントを確認してください。

> [!IMPORTANT]
> 公開前に、実際の`dist/Mreminder`へ含まれるファイルと、最終的な`requirements.txt`／`requirements-dev.txt`を照合してください。
> 必要なライセンス本文は、配布ZIP内の`licenses/`フォルダーへ同梱することを推奨します。
> 本文書は法的助言ではありません。

## Runtime Components

### Python

- Project: Python
- Purpose: Application runtime
- License: Python Software Foundation License Version 2
- Copyright: Python Software Foundation and contributors
- Website: https://www.python.org/
- License information: https://docs.python.org/3/license.html

PyInstallerで作成したPortable版には、Pythonランタイムの一部が含まれます。

### PySide6

- Project: Qt for Python / PySide6
- Purpose: Graphical user interface, system tray, settings, networking, multimedia
- License options: LGPLv3 / GPLv3 / Qt Commercial License
- Copyright: The Qt Company and contributors
- Website: https://doc.qt.io/qtforpython-6/
- License information: https://doc.qt.io/qtforpython-6/licenses.html

Mreminderは、Qt Widgets、Qt Core、Qt GUI、Qt Network、Qt Multimediaなどのモジュールを利用します。

QtおよびPySide6には、モジュールごとに追加の第三者ライセンスが含まれる場合があります。  
配布時は、使用しているQtバイナリに同梱されるライセンス情報も確認してください。

### shiboken6

- Project: Shiboken6
- Purpose: Python and Qt C++ bindings used by PySide6
- License options: LGPLv3 / GPLv3 / Qt Commercial License
- Copyright: The Qt Company and contributors
- Website: https://doc.qt.io/qtforpython-6/shiboken6/
- License information: https://doc.qt.io/qtforpython-6/licenses.html

### SQLite

- Project: SQLite
- Purpose: Local task database
- License status: Public Domain
- Website: https://www.sqlite.org/
- Copyright information: https://www.sqlite.org/copyright.html

Python標準ライブラリの`sqlite3`モジュールを通じて使用します。

### PyInstaller Bootloader

- Project: PyInstaller
- Purpose: Packaging Mreminder as a standalone Windows application
- License: GPL with a special exception for bundled applications
- Website: https://pyinstaller.org/
- License information: https://pyinstaller.org/en/stable/license.html

PyInstaller本体はビルドツールです。  
配布EXEにはPyInstaller Bootloaderが含まれます。PyInstallerの例外により、PyInstallerで生成したアプリケーション自体へGPLを適用することは要求されないと説明されています。

## Development and Test Tools

以下のツールは主に開発・テスト・ビルドで使用します。通常、Mreminderの実行時配布物にはそのまま含めません。

### pytest

- Purpose: Automated testing
- License: MIT License
- Website: https://pytest.org/
- Repository: https://github.com/pytest-dev/pytest

### pytest-qt

- Purpose: Qt application testing support for pytest
- License: MIT License
- Repository: https://github.com/pytest-dev/pytest-qt

### pytest-mock

- Purpose: Mocking support for pytest
- License: MIT License
- Repository: https://github.com/pytest-dev/pytest-mock

### Ruff

- Purpose: Linting and static analysis
- License: MIT License
- Website: https://docs.astral.sh/ruff/
- Repository: https://github.com/astral-sh/ruff

### Black

- Purpose: Python code formatting
- License: MIT License
- Website: https://black.readthedocs.io/
- Repository: https://github.com/psf/black

## Recommended Distribution Layout

正式リリースのZIPには、必要に応じて次のような構成でライセンス本文を含めてください。

```text
Mreminder/
├─ Mreminder.exe
├─ _internal/
├─ README.md
├─ CHANGELOG.md
├─ THIRD_PARTY_NOTICES.md
└─ licenses/
   ├─ PYTHON_LICENSE.txt
   ├─ PYSIDE6_LICENSES.txt
   ├─ SHIBOKEN6_LICENSES.txt
   ├─ QT_LICENSES.txt
   ├─ PYINSTALLER_LICENSE.txt
   └─ その他、配布バイナリに必要なライセンス文書
```

## Verification Before Release

公開前に次を確認してください。

1. `dist/Mreminder`に実際に含まれるDLL、プラグイン、Pythonパッケージを一覧化する
2. QtおよびPySide6に同梱されるライセンスファイルを確認する
3. 必要な著作権表示とライセンス本文を`licenses/`へコピーする
4. `THIRD_PARTY_NOTICES.md`の記載と最終ビルドの内容が一致していることを確認する
5. Mreminder本体のライセンスを`LICENSE`ファイルで明示する
6. アイコンなど、自作または生成した素材の利用条件をプロジェクト内で明示する

## No Warranty

各第三者ソフトウェアは、それぞれのライセンス条項に従って提供されます。  
各ライセンスに記載される範囲で、明示または黙示の保証はありません。
