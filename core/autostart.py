"""User-only Windows Run entry. No elevation or service is required."""

import winreg

from core.version import APP_NAME


class AutoStartError(Exception):
    """Windows could not read or change the user's startup preference."""


class AutoStartRegistry:
    """Keep all registry operations behind a narrow adapter."""

    VALUE_NAME = APP_NAME
    REGISTRY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"

    def get_command(self) -> str | None:
        """Read the command without creating keys on first run."""
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.REGISTRY_PATH) as key:
                return str(winreg.QueryValueEx(key, self.VALUE_NAME)[0])
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise AutoStartError(
                f"自動起動の設定を確認できませんでした。{exc}"
            ) from exc

    def set_command(self, command: str) -> None:
        """Register the selected executable for the current user."""
        try:
            with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, self.REGISTRY_PATH, 0, winreg.KEY_SET_VALUE
            ) as key:
                winreg.SetValueEx(key, self.VALUE_NAME, 0, winreg.REG_SZ, command)
        except OSError as exc:
            raise AutoStartError(f"自動起動を設定できませんでした。{exc}") from exc

    def remove(self) -> None:
        """Disabling an absent entry is a no-op."""
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, self.REGISTRY_PATH, 0, winreg.KEY_SET_VALUE
            ) as key:
                winreg.DeleteValue(key, self.VALUE_NAME)
        except FileNotFoundError:
            return
        except OSError as exc:
            raise AutoStartError(f"自動起動を解除できませんでした。{exc}") from exc
