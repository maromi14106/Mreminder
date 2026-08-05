"""Version information."""

APP_NAME = "Mreminder"
APP_VERSION = "1.0.0"


def get_release_zip_name() -> str:
    """リリース用のZIPファイル名を生成して返す。"""
    return f"{APP_NAME}-v{APP_VERSION}-windows-x64.zip"


def get_release_hash_name() -> str:
    """リリース用のSHA-256ファイル名を生成して返す。"""
    return f"{APP_NAME}-v{APP_VERSION}-windows-x64.sha256.txt"
