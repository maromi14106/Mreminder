"""Sound preferences shared by the player and settings view."""

from dataclasses import dataclass

MAX_VOLUME = 100


@dataclass(frozen=True, slots=True)
class SoundSettings:
    """Persist a selected WAV even when playback is disabled."""

    enabled: bool = True
    sound_path: str = ""
    volume: int = 70

    @property
    def bounded_volume(self) -> int:
        """Accept legacy or manually modified values."""
        return min(MAX_VOLUME, max(0, self.volume))
