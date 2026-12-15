"""Windows sign-in and notification sound preferences."""

from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QMessageBox,
    QSizePolicy,
    QSlider,
    QWidget,
)

from core.app_settings import AppSettingsError
from core.autostart import AutoStartError
from models.sound_settings import MAX_VOLUME, SoundSettings
from services.autostart_service import AutoStartService
from services.notification_sound_service import NotificationSoundService
from ui.dialogs.controls import OK, Choice, Form, Switch
from ui.widgets.glyphs import button, label


class VolumeSlider(QSlider):
    """Use the same visual thumb size and interaction area at every DPI."""

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            thumb = 8
            center = self.height() / 2
            pos = thumb + (self.width() - thumb * 2) * self.value() / MAX_VOLUME
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#34415a"))
            painter.drawRoundedRect(QRectF(0, center - 2, self.width(), 4), 2, 2)
            painter.setBrush(QColor("#8bb6ff" if self.isEnabled() else "#536887"))
            painter.drawRoundedRect(QRectF(0, center - 2, pos, 4), 2, 2)
            painter.setBrush(QColor("#d5e6ff" if self.isEnabled() else "#8394b0"))
            if self.hasFocus():
                painter.setPen(QColor("#5788e5"))
            painter.drawEllipse(QPointF(pos, center), thumb, thumb)


class SettingsDialog(Form):
    """Keep changes local until confirmation, including sound fallback."""

    def __init__(
        self,
        parent: QWidget | None,
        autostart_service: AutoStartService,
        sound_service: NotificationSoundService,
    ) -> None:
        super().__init__(parent, "設定", "settings", "保存する")
        self._autostart_service = autostart_service
        self._sound_service = sound_service
        self._paths: dict[Path, int] = {}
        self._autostart_checkbox = Switch("Windowsへのログイン時に起動")
        self.body.addWidget(self._autostart_checkbox)
        self.body.addWidget(
            label("起動時はウィンドウを開かず、トレイに常駐します。", "hint")
        )
        self.body.addSpacing(10)
        self._sound_enabled_check = Switch("通知音を鳴らす")
        self.body.addWidget(self._sound_enabled_check)
        self._sound_combo = Choice()
        self._sound_combo.setAccessibleName("通知音ファイル")
        self._sound_combo.setPlaceholderText("WAVファイルを選択")
        self._sound_combo.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed
        )
        self._sound_combo.setMaxVisibleItems(10)
        self._browse_button = button(" 参照", "folder")
        self._browse_button.clicked.connect(self._browse)
        paths = QHBoxLayout()
        paths.addWidget(self._sound_combo, 1)
        paths.addWidget(self._browse_button)
        self.body.addLayout(paths)
        self.body.addSpacing(8)
        self._volume_slider = VolumeSlider(Qt.Orientation.Horizontal)
        self._volume_slider.setAccessibleName("音量")
        self._volume_slider.setRange(0, MAX_VOLUME)
        self._volume_label = label("", "metric")
        self._volume_label.setFixedWidth(48)
        self._volume_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        volume = QHBoxLayout()
        volume.setSpacing(15)
        volume.addWidget(label("音量", "field"))
        volume.addWidget(self._volume_slider, 1)
        volume.addWidget(self._volume_label)
        self.body.addLayout(volume)
        self.body.addSpacing(6)
        self._test_button = button(" テスト再生", "play")
        self._test_button.clicked.connect(self._test)
        self.body.addWidget(self._test_button)
        self._button_box.accepted.connect(self._on_accepted)
        self._volume_slider.valueChanged.connect(self._volume)
        self._sound_enabled_check.toggled.connect(self._sync)
        self._sound_combo.currentIndexChanged.connect(self._sync)
        self._load()

    def _load(self) -> None:
        try:
            self._autostart_checkbox.setChecked(self._autostart_service.is_enabled())
            current = self._sound_service.get_settings()
            self._sound_enabled_check.setChecked(current.enabled)
            self._volume_slider.setValue(current.volume)
            self._volume(current.volume)
            for path in self._sound_service.get_available_windows_sounds():
                self._add_file(path)
            chosen = self._sound_service.resolve_sound_path(current.sound_path)
            if chosen:
                self._sound_combo.setCurrentIndex(self._add_file(chosen))
            elif self._paths:
                self._sound_combo.setCurrentIndex(0)
            self._sync()
        except (AppSettingsError, AutoStartError, OSError, RuntimeError) as exc:
            self._button_box.button(OK).setEnabled(False)
            QMessageBox.critical(self, "設定を読み込めませんでした", str(exc))

    def _add_file(self, path: Path) -> int:
        key = path.resolve()
        if key not in self._paths:
            index = self._sound_combo.count()
            self._paths[key] = index
            self._sound_combo.addItem(path.name, str(path))
            self._sound_combo.setItemData(index, str(path), Qt.ItemDataRole.ToolTipRole)
        return self._paths[key]

    def _volume(self, value: int) -> None:
        self._volume_label.setText(f"{value}%")

    def _sync(self) -> None:
        active = self._sound_enabled_check.isChecked()
        self._browse_button.setEnabled(active)
        self._volume_slider.setEnabled(active)
        self._sound_combo.setEnabled(active and bool(self._paths))
        self._sound_combo.setToolTip(self._sound_combo.currentData() or "")
        self._test_button.setEnabled(active and bool(self._sound_combo.currentData()))

    def _browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "通知音を選択", "", "WAV ファイル (*.wav)"
        )
        if path:
            self._sound_combo.setCurrentIndex(self._add_file(Path(path)))
            self._sync()

    def _test(self) -> None:
        if not self._sound_service.play_preview(
            self._sound_combo.currentData(), self._volume_slider.value()
        ):
            QMessageBox.warning(
                self, "テスト再生", "再生できるWAVファイルを選択してください。"
            )

    def _on_accepted(self) -> None:
        """Save sound first so an old portable launch path is never lost on failure."""
        sound = SoundSettings(
            self._sound_enabled_check.isChecked(),
            self._sound_combo.currentData() or "",
            self._volume_slider.value(),
        )
        launch = self._autostart_checkbox.isChecked()
        try:
            previous = self._sound_service.get_settings()
            before = self._autostart_service.is_enabled()
        except (AppSettingsError, AutoStartError) as exc:
            QMessageBox.critical(self, "設定を確認できませんでした", str(exc))
            return
        try:
            self._sound_service.save_settings(sound)
            if launch != before:
                self._autostart_service.set_enabled(launch)
        except (AppSettingsError, AutoStartError) as exc:
            message = str(exc)
            try:
                self._sound_service.save_settings(previous)
            except AppSettingsError as rollback:
                message += f"\n元の通知音に戻せませんでした。{rollback}"
            QMessageBox.critical(self, "設定を保存できませんでした", message)
            return
        self.accept()

    def done(self, result: int) -> None:
        """Stop the preview on all exit paths."""
        self._sound_service.stop()
        super().done(result)
