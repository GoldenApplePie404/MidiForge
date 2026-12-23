from PyQt6.QtCore import QEasingCurve, Qt, QTimer, QVariantAnimation
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QGridLayout, QLabel

from ui import style_qss as QSS
from ui.ba_theme import BAPanel, animations_enabled


class ChannelMatrix(BAPanel):
    def __init__(self, parent=None):
        super().__init__(parent)
        grid = QGridLayout(self)
        grid.setContentsMargins(12, 10, 12, 12)
        grid.setSpacing(6)
        self._cells = []
        self._timers: dict = {}
        for ch in range(16):
            cell = QLabel(f"CH{ch + 1}")
            cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cell.setMinimumSize(48, 30)
            cell.setStyleSheet(self._dull_style())
            grid.addWidget(cell, ch // 4, ch % 4)
            self._cells.append(cell)

    @staticmethod
    def _dull_style() -> str:
        return (f"background-color: {QSS.PALE}; color: {QSS.MUTED};"
                f"border-radius: 5px; border: 1px solid {QSS.BORDER};")

    @staticmethod
    def _lit_style() -> str:
        return (f"background-color: {QSS.CYAN}; color: {QSS.INK}; font-weight: 700;"
                f"border-radius: 5px; border: 1px solid #4FB9DF;")

    @staticmethod
    def _blend(c1: str, c2: str, t: float) -> str:
        a, b = QColor(c1), QColor(c2)
        r = round(a.red() + (b.red() - a.red()) * t)
        g = round(a.green() + (b.green() - a.green()) * t)
        bl = round(a.blue() + (b.blue() - a.blue()) * t)
        return f"#{r:02X}{g:02X}{bl:02X}"

    def pulse(self, channel: int) -> None:
        if not 0 <= channel < 16:
            return
        cell = self._cells[channel]
        cell.setStyleSheet(self._lit_style())
        old = self._timers.pop(channel, None)
        if old is not None:
            old.stop()
        if animations_enabled():
            # 实际运行：先保持点亮，再用缓动曲线平滑淡出（总计 460ms）
            anim = QVariantAnimation(self)
            anim.setDuration(460)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.Type.InOutSine)
            anim.valueChanged.connect(lambda value, ch=channel: self._on_fade_step(ch, float(value)))
            anim.finished.connect(lambda ch=channel: self._dim(ch))
            self._timers[channel] = anim
            anim.start()
        else:
            # 离屏/测试环境：保持原有的点亮 500ms 后恢复
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda ch=channel: self._dim(ch))
            self._timers[channel] = timer
            timer.start(500)

    def _on_fade_step(self, channel: int, value: float) -> None:
        if channel not in self._timers:
            return
        # 前 35% 保持点亮，其后 65% 从青蓝平滑过渡到浅蓝
        t = max(0.0, min(1.0, (value - 0.35) / 0.65))
        if t <= 0.0:
            return
        bg = self._blend(QSS.CYAN, QSS.PALE, t)
        fg = self._blend(QSS.INK, QSS.MUTED, t)
        bd = self._blend("#4FB9DF", QSS.BORDER, t)
        self._cells[channel].setStyleSheet(
            f"background-color: {bg}; color: {fg}; font-weight: 700;"
            f"border-radius: 5px; border: 1px solid {bd};")

    def _dim(self, channel: int) -> None:
        item = self._timers.pop(channel, None)
        if isinstance(item, QVariantAnimation):
            item.stop()
        self._cells[channel].setStyleSheet(self._dull_style())