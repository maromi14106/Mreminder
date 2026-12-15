"""Use one Qt sound effect for previews and reminder playback."""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, QUrl
from PySide6.QtMultimedia import QSoundEffect

from core.app_settings import AppSettings
from core.logger import get_logger
from core.sound_files import (
    get_default_sound_path,
    get_windows_media_wav_files,
    is_valid_wav_path,
)
from models.sound_settings import MAX_VOLUME, SoundSettings


class NotificationSoundService(QObject):
    """Resolve missing sounds at playback time, without changing the user's choice."""

    def __init__(
        self,
        app_settings: AppSettings,
        sound_effect_factory: Callable[[], QSoundEffect] | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._app_settings = app_settings
        self._effect = (sound_effect_factory or QSoundEffect)()
        self._effect.setLoopCount(1)

    def get_settings(self) -> SoundSettings:
        """Read the saved choices."""
        return self._app_settings.get_sound_settings()

    def save_settings(self, settings: SoundSettings) -> None:
        """Persist the confirmed preferences."""
        self._app_settings.save_sound_settings(settings)

    def get_available_windows_sounds(self) -> list[Path]:
        """List installed audio files."""
        return get_windows_media_wav_files()

    def resolve_sound_path(self, sound_path: str) -> Path | None:
        """Substitute a system file when a custom file has disappeared."""
        return (
            Path(sound_path)
            if is_valid_wav_path(sound_path)
            else get_default_sound_path()
        )

    def play_notification(self) -> bool:
        """Respect the saved mute preference."""
        sound = self.get_settings()
        return sound.enabled and self.play_preview(sound.sound_path, sound.volume)

    def play_preview(self, sound_path: str, volume: int) -> bool:
        """Start one asynchronous WAV playback at the requested volume."""
        self.stop()
        path = self.resolve_sound_path(sound_path)
        if path is None:
            return False
        try:
            self._effect.setVolume(
                SoundSettings(volume=volume).bounded_volume / MAX_VOLUME
            )
            self._effect.setSource(QUrl.fromLocalFile(str(path.resolve())))
            self._effect.play()
            return True
        except Exception:
            get_logger().exception("Unable to play notification sound")
            return False

    def stop(self) -> None:
        """Allow shutdown even if an audio device has disconnected."""
        try:
            if self._effect.isPlaying():
                self._effect.stop()
        except Exception:
            get_logger().exception("Unable to stop audio device")
