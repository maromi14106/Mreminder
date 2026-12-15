"""Locate the user's Windows chimes without shipping any audio."""

import os
from pathlib import Path

PREFERRED = "windows notify system generic.wav"


def is_valid_wav_path(path_str: str) -> bool:
    """Accept existing WAV files, including mixed-case extensions."""
    try:
        path = Path(path_str)
        return path.suffix.casefold() == ".wav" and path.is_file()
    except (OSError, ValueError, TypeError):
        return False


def get_windows_media_wav_files() -> list[Path]:
    """Enumerate unique readable paths in a deterministic order."""
    folder = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Media"
    files: dict[Path, Path] = {}
    for root, _, names in os.walk(folder):
        for name in names:
            path = Path(root, name)
            if is_valid_wav_path(str(path)):
                try:
                    files.setdefault(path.resolve(), path)
                except (OSError, RuntimeError):
                    continue
    return sorted(files.values(), key=lambda path: os.path.normcase(str(path)))


def get_default_sound_path() -> Path | None:
    """Prefer the standard notification sound, then other notification WAVs."""

    def rank(path: Path) -> tuple[bool, bool]:
        name = path.name.casefold()
        return name != PREFERRED, "notify" not in name

    return min(get_windows_media_wav_files(), key=rank, default=None)
