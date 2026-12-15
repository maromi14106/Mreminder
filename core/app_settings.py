"""Keep the installed application's QSettings keys stable."""

from PySide6.QtCore import QSettings

from core.sound_files import get_default_sound_path
from models.sound_settings import SoundSettings

ENABLED = "notification_sound_enabled"
PATH = "notification_sound_path"
VOLUME = "notification_sound_volume"


class AppSettingsError(Exception):
    """The user settings store failed."""


class AppSettings:
    """Read and write a single validated group of notification preferences."""

    def __init__(self, settings: QSettings | None = None) -> None:
        self._store = QSettings() if settings is None else settings

    def get_sound_settings(self) -> SoundSettings:
        """Apply defaults in memory without persisting them on startup."""
        defaults = SoundSettings()
        try:
            get = self._store.value
            sound = SoundSettings(
                get(ENABLED, defaults.enabled, type=bool),
                get(PATH, defaults.sound_path, type=str),
                get(VOLUME, defaults.volume, type=int),
            )
        except Exception as exc:
            raise AppSettingsError(f"通知音設定の型変換に失敗しました。{exc}") from exc
        if self._store.status() != QSettings.Status.NoError:
            raise AppSettingsError("通知音設定の読み込みに失敗しました。")
        path = sound.sound_path or str(get_default_sound_path() or "")
        return SoundSettings(sound.enabled, path, sound.bounded_volume)

    def save_sound_settings(self, settings: SoundSettings) -> None:
        """Flush all three keys together and surface write errors."""
        try:
            for key, value in (
                (ENABLED, settings.enabled),
                (PATH, settings.sound_path),
                (VOLUME, settings.bounded_volume),
            ):
                self._store.setValue(key, value)
            self._store.sync()
        except Exception as exc:
            raise AppSettingsError(f"通知音の設定を保存できません。{exc}") from exc
        if self._store.status() != QSettings.Status.NoError:
            raise AppSettingsError("Failed to save notification sound settings.")
