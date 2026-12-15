"""Explicit user control over silent sign-in startup."""

import sys
from pathlib import Path

from core.autostart import AutoStartRegistry


class AutoStartService:
    """Build a quoted launcher for either Python or the portable executable."""

    def __init__(self, registry: AutoStartRegistry) -> None:
        self._registry = registry

    def get_launch_command(self) -> str:
        """Compute the command for this installation, including spaces."""
        binary = Path(sys.executable).resolve()
        if getattr(sys, "frozen", False):
            parts = [binary]
        else:
            windowed = binary.with_name("pythonw.exe")
            main = Path(__file__).resolve().parents[1] / "main.py"
            parts = [windowed if windowed.is_file() else binary, main]
        return " ".join(f'"{path}"' for path in parts) + " --silent"

    def is_enabled(self) -> bool:
        """Detect stale paths after a portable install was moved."""
        return self._registry.get_command() == self.get_launch_command()

    def set_enabled(self, enabled: bool) -> None:
        """Change only Mreminder's startup entry."""
        if not enabled:
            self._registry.remove()
            return
        self._registry.set_command(self.get_launch_command())
