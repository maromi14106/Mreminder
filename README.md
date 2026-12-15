# Mreminder

Windowsのシステムトレイに常駐する、シンプルなリマインダーです。指定した時刻にポップアップと通知音でお知らせします。

**[Windows 64ビット版をダウンロード](https://github.com/maromi14106/Mreminder/releases/download/v1.1.0/Mreminder-v1.1.0-windows-x64.zip)**　·　[リリース一覧](https://github.com/maromi14106/Mreminder/releases)　·　[変更履歴](CHANGELOG.md)

![Mreminder 1.1.0 のメイン画面。次の通知時刻とタスク一覧を表示した例](docs/images/main.png)

画面上部には次の通知時刻とタスク名が表示されます。予定がなければ現在時刻を表示します。一覧の鉛筆アイコンで編集、ごみ箱アイコンで削除できます。

> **1.0.0から更新する方へ**　タスクと通知音の設定は引き継がれます。旧版はシステムトレイの「終了」で閉じてから、新しいフォルダーに展開してください。詳しくは[アップデート方法](#アップデート方法)をご覧ください。

## 主な機能

- タスクの追加・編集・削除
- 一回・毎日・毎週の繰り返し
- 独自デザインの通知ポップアップ
- 通知からの完了操作
- 5分間のスヌーズ
- 通知音と音量の設定
- Windows Mediaフォルダー内のWAVファイル検出
- 任意のWAVファイルの選択
- システムトレイ常駐
- 15分後・30分後・1時間後のクイック追加
- Windowsログイン時の自動起動
- 二重起動の防止
- ダークテーマ
- Portable版としての配布

## 対応環境

- Windows 10 / Windows 11
- 64ビット環境
- Pythonのインストールは不要です

## ダウンロードと起動

1. [Mreminder-v1.1.0-windows-x64.zip](https://github.com/maromi14106/Mreminder/releases/download/v1.1.0/Mreminder-v1.1.0-windows-x64.zip) をダウンロードします。
2. ZIPを任意のフォルダーへ展開します。
3. 展開先の「Mreminder」フォルダーにある `Mreminder.exe` を実行します。

ZIPの整合性は、ダウンロード先で次のコマンドを実行し、結果を[公開しているSHA-256](https://github.com/maromi14106/Mreminder/releases/download/v1.1.0/Mreminder-v1.1.0-windows-x64.sha256.txt)と照合して確認できます。

```powershell
Get-FileHash .\Mreminder-v1.1.0-windows-x64.zip -Algorithm SHA256
```

MreminderはPortable版です。インストーラーはありません。

> [!IMPORTANT]
> `Mreminder.exe`だけを別の場所へ移動しないでください。  
> `_internal`フォルダーを含む、展開後のフォルダー全体をそのまま使用してください。

## 初回起動時の注意

Mreminderは現時点ではコード署名されていないため、Windows SmartScreenの警告が表示される場合があります。

警告が表示された場合は、配布元とファイル名を確認した上で操作してください。  
入手元が不明なファイルは実行しないでください。

## 基本的な使い方

### タスクを追加する

1. Mreminderを起動します。
2. メイン画面の「タスクを追加」を選択します。
3. タイトルと通知時刻を入力します。初期値は現在時刻の15分後です。「一回」では日付、「毎週」では曜日も選びます。
4. 下部で次に通知される日時を確認し、「追加する」を押します。

すぐに予定を入れたいときは、メイン画面かトレイの「クイック追加」で「15分後」「30分後」「1時間後」を選びます。登録された「クイックリマインダー」の名前はあとから変更できます。

### タスクを編集する

1. 対象の行をダブルクリックするか、鉛筆アイコンを押します。
2. 内容を変更し、「保存する」を押します。「通知を有効にする」をオフにすると、タスクを残したまま通知を止められます。

### タスクを削除する

1. 対象の行のごみ箱アイコンを押します。
2. タスク名を確認して削除を確定します。

### キーボード操作

| キー | 操作 |
| --- | --- |
| Ctrl + N | タスクを追加 |
| Ctrl + , | 設定 |
| Enter または F2 | 選択した行を編集 |
| Delete | 選択した行の削除確認 |

## 繰り返し設定

次の繰り返しに対応しています。

- 一回
- 毎日
- 毎週

## 通知

通知時刻になると、画面右下にMreminder独自のポップアップが表示されます。
通知ポップアップは通常のウィンドウより前面に表示されますが、現在操作中のアプリからキーボードフォーカスは奪いません。

通知から次の操作ができます。

- 「完了」で一回のタスクは無効になり、繰り返すタスクは次の予定に進みます。
- 「5分後に再通知」で、今回の通知だけを5分遅らせます。

同時に複数の通知が届いても音は一度だけ鳴ります。画面に収まらない通知は、表示中の通知を処理すると順番に現れます。操作する前にアプリを終了した場合、次回起動時に未対応の通知を音なしで復元します。

## 通知音の設定

設定画面から次の内容を変更できます。

- 通知音の有効化
- 通知音ファイル
- 音量（0～100）
- テスト再生

WAV形式のファイルに対応しています。

選択中の通知音ファイルが削除または移動された場合は、利用可能な音へフォールバックします。

## システムトレイ

メインウィンドウを閉じると、Mreminderは終了せずシステムトレイへ格納されます。

トレイアイコンのメニューから次の操作ができます。

- Mreminderを開く
- 15分後にクイック追加
- 30分後にクイック追加
- 1時間後にクイック追加
- アプリを終了

アプリを完全に終了する場合は、システムトレイの「終了」を選択してください。

## 自動起動

設定画面からWindowsログイン時の自動起動を有効または無効にできます。

自動起動を利用中で保存場所を変える場合は、新しいフォルダーから起動し、「設定」で「Windowsへのログイン時に起動」をオンにして保存してください。新しい実行ファイルの場所が登録されます。

## 二重起動

Mreminderは同じユーザー環境で複数の本体プロセスが動作しないよう制御します。

- 通常の起動操作を繰り返すと、既存のウィンドウが開きます。
- `--silent`で起動し直すと、画面はそのままでもう一方のプロセスが終了します。

## コマンドラインオプション

### サイレント起動

```powershell
Mreminder.exe --silent
```

ウィンドウを表示せず、システムトレイへ常駐します。  
Windowsの自動起動でもこのオプションを使用します。

## データ保存場所

タスクデータ、ログ、設定は、配布フォルダーではなくユーザー領域に保存されます。

### データベース

```text
%LOCALAPPDATA%\Mreminder\mreminder.db
```

### ログ

```text
%LOCALAPPDATA%\Mreminder\mreminder.log
```

ログはローテーションされ、一定サイズを超えると世代管理されます。

### アプリ設定

一部の設定はQtの`QSettings`を通じて、Windowsのユーザー設定領域へ保存されます。

## バックアップ

Mreminderを終了してから、次のファイルをコピーしてください。

```text
%LOCALAPPDATA%\Mreminder\mreminder.db
```

復元する場合も、必ずMreminderを終了してからファイルを戻してください。

## アップデート方法

1. システムトレイからMreminderを終了します。
2. 新しいバージョンのZIPをダウンロードします。
3. 新しいフォルダーへ展開します。
4. 新しい`Mreminder.exe`を起動します。
5. 自動起動を利用する場合は、新しいフォルダーで自動起動を有効にして保存します。

タスクデータは`%LOCALAPPDATA%\Mreminder`へ保存されているため、通常は配布フォルダーを変更しても維持されます。

念のため、アップデート前にデータベースをバックアップしてください。

## アンインストール

1. 自動起動を利用している場合は、設定画面で無効にして保存します。
2. システムトレイからMreminderを終了します。
3. Mreminderの配布フォルダーを削除します。

タスクや設定も削除する場合は、次のフォルダーを削除します。

```text
%LOCALAPPDATA%\Mreminder
```

この操作を行うと、保存済みタスクとログは元に戻せません。

## トラブルシューティング

### 起動しない

次を確認してください。

- ZIPを完全に展開している
- `Mreminder.exe`と`_internal`フォルダーが同じ配布フォルダー内にある
- `Mreminder.exe`だけを移動していない
- セキュリティソフトによってファイルが隔離されていない
- 通常権限で実行している

ログが作成されている場合は、次を確認してください。

```text
%LOCALAPPDATA%\Mreminder\mreminder.log
```

### ウィンドウが見つからない

システムトレイのMreminderアイコンをダブルクリックするか、メニューから「開く」を選択してください。

### 終了したい

ウィンドウ右上の閉じるボタンではなく、システムトレイのメニューから「終了」を選択してください。

### 通知音が鳴らない

- 音量が0になっていないか確認する
- 通知音ファイルが存在するか確認する
- 設定画面のテスト再生を試す
- Windows側の音量ミキサーを確認する

### 自動起動しない

自動起動設定を一度無効にし、再度有効にしてください。  
Portable版のフォルダーを移動した場合は、登録先の更新が必要です。

## 開発環境

今後の開発は1.1.0以降のコードを基準に `main` ブランチで続けます。実行ファイルは[GitHub Releases](https://github.com/maromi14106/Mreminder/releases)で配布します。

- Python 3.12
- PySide6
- SQLite
- PyInstaller
- pytest
- Ruff
- Black

## ソースから実行する

### 仮想環境の作成

```powershell
py -3.12 -m venv .venv
```

### 依存関係のインストール

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

### 起動

```powershell
.venv\Scripts\python.exe main.py
```

### サイレント起動

```powershell
.venv\Scripts\python.exe main.py --silent
```

## テスト

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m black --check .
```

## Windows EXEのビルド

通常権限のターミナルで実行してください。

```powershell
build.bat
```

または直接実行します。

```powershell
.venv\Scripts\python.exe -m PyInstaller --clean --noconfirm Mreminder.spec
```

出力先：

```text
dist\Mreminder\Mreminder.exe
```

## リリース前チェック

```powershell
run_final_check.bat
```

このスクリプトは、テスト、Ruff、Black、依存関係確認、PyInstallerビルドを順番に実行します。

## ライセンス

Mreminder本体は **MIT License** の下で提供されています。詳細は [LICENSE](LICENSE) ファイルを参照してください。

配布物に含まれる第三者コンポーネント（Python, Qt, PySide6, shiboken6, OpenSSL, PyInstaller bootloader 等）には、それぞれの第三者ライセンス条件が適用されます。詳細は [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) および [licenses/](licenses/) ディレクトリ配下の各ライセンス本文を参照してください。
