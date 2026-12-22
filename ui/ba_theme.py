"""BA 主题绘制层：背景、面板、斜面标题、顶部品牌栏、统一弹窗骨架。

QSS 负责颜色与控件状态，本模块负责 QSS 无法表达的几何结构：
- 浅蓝背景上的细网格、斜向亮带与三角装饰；
- 白色内容卡 + 左侧青色斜边 + 左下浅蓝三角；
- 藏青斜切栏目标题；
- 弹窗标题带、黄色短线、无外框关闭叉和内容区浅灰底。
"""

from __future__ import annotations

import math
import os
import time
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ui import style_qss as QSS

ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "ba"
LOGO_PATH = ASSETS_DIR / "midiforge-title.png"


def repolish(widget: QWidget) -> None:
    """属性变化后让样式表重新生效。"""
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)
    widget.update()


def set_button_variant(button: QPushButton, variant: str = "pale") -> QPushButton:
    """设置按钮的 BA 填充类型：primary / accent / pale / white / ghost。"""
    button.setProperty("ba", variant)
    repolish(button)
    return button


def make_button(text: str, variant: str = "pale", parent: QWidget | None = None) -> QPushButton:
    button = QPushButton(text, parent)
    return set_button_variant(button, variant)


def make_section_title(text: str, parent: QWidget | None = None) -> "BASectionTitle":
    return BASectionTitle(text, parent)


class BABackground(QWidget):
    """窗口底层背景：浅蓝渐变 + 细网格 + 斜向亮带 + 少量三角装饰。

    只有背景装饰层做 1.25 秒的透明度呼吸，不改动任何正文控件；
    离屏渲染环境默认关闭计时器，避免测试空转。
    """

    def __init__(self, parent: QWidget | None = None, animate: bool = True):
        super().__init__(parent)
        self.setObjectName("baBackground")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self._animate = animate and os.environ.get("QT_QPA_PLATFORM") != "offscreen"
        self._timer = QTimer(self)
        self._timer.setInterval(60)
        self._timer.timeout.connect(self._tick)
        self._start = time.monotonic()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._animate:
            self._timer.start()

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def _tick(self) -> None:
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        if w <= 0 or h <= 0:
            return

        # 底色：浅蓝纵向渐变
        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, QColor("#E7F5FE"))
        grad.setColorAt(0.55, QColor("#C9E8FA"))
        grad.setColorAt(1.0, QColor("#B7E0F6"))
        p.fillRect(self.rect(), grad)

        # 细网格
        step = 44.0
        p.setPen(QPen(QColor(255, 255, 255, 72), 1.0))
        x = 0.0
        while x <= w:
            p.drawLine(QPointF(x, 0), QPointF(x, h))
            x += step
        y = 0.0
        while y <= h:
            p.drawLine(QPointF(0, y), QPointF(w, y))
            y += step

        # 十字与细点
        p.setPen(QPen(QColor(255, 255, 255, 140), 1.0))
        gx = step * 2
        while gx < w:
            gy = step * 2
            while gy < h:
                p.drawLine(QPointF(gx - 5, gy), QPointF(gx + 5, gy))
                p.drawLine(QPointF(gx, gy - 5), QPointF(gx, gy + 5))
                gy += step * 4
            gx += step * 4
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 120))
        dx = step
        while dx < w:
            dy = step
            while dy < h:
                p.drawEllipse(QPointF(dx, dy), 1.1, 1.1)
                dy += step * 2
            dx += step * 2

        # 固定宽斜向亮带
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 34))
        p.drawPolygon(QPolygonF([
            QPointF(w * 0.56, 0), QPointF(w * 0.78, 0),
            QPointF(w * 0.36, h), QPointF(w * 0.14, h),
        ]))
        p.setBrush(QColor(255, 255, 255, 22))
        p.drawPolygon(QPolygonF([
            QPointF(w * 0.86, 0), QPointF(w * 0.94, 0),
            QPointF(w * 0.52, h), QPointF(w * 0.44, h),
        ]))

        # 装饰层呼吸：只动背景亮带透明度（0.2 到 0.5 的近似）
        if self._animate:
            phase = (time.monotonic() - self._start) / 2.5
            alpha = int(255 * (0.35 + 0.15 * math.sin(phase * math.tau)))
            p.setBrush(QColor(255, 255, 255, max(0, min(80, alpha // 3))))
            offset = 10.0 * math.sin(phase * math.tau)
            p.drawPolygon(QPolygonF([
                QPointF(w * 0.30 + offset, 0), QPointF(w * 0.44 + offset, 0),
                QPointF(w * 0.08 + offset, h), QPointF(-w * 0.06 + offset, h),
            ]))

        # 角落几何装饰
        p.setBrush(QColor(255, 255, 255, 58))
        p.drawPolygon(QPolygonF([
            QPointF(0, 0), QPointF(min(300.0, w * 0.32), 0), QPointF(0, min(220.0, h * 0.38)),
        ]))
        p.setBrush(QColor(114, 218, 255, 42))
        p.drawPolygon(QPolygonF([
            QPointF(w, h), QPointF(w - min(320.0, w * 0.34), h), QPointF(w, h - min(230.0, h * 0.4)),
        ]))


class BASectionTitle(QLabel):
    """藏青斜切标题块 + 左侧青边 + 白色粗体标题。"""

    def __init__(self, text: str = "", parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setObjectName("baSectionTitle")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        font = self.font()
        font.setBold(True)
        font.setPointSizeF(max(font.pointSizeF(), 10.5))
        self.setFont(font)

    def setText(self, text: str) -> None:
        super().setText(text)
        self.updateGeometry()
        self.update()

    def _metrics(self) -> QFontMetrics:
        return QFontMetrics(self.font())

    def sizeHint(self) -> QSize:
        fm = self._metrics()
        return QSize(fm.horizontalAdvance(self.text()) + 54, max(30, fm.height() + 14))

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        if w <= 0 or h <= 0:
            return
        top, bottom = 1.0, h - 1.0
        skew = min(14.0, (h - 4.0) * 0.45)
        plate = QPolygonF([
            QPointF(skew + 6, top), QPointF(w - 2, top),
            QPointF(w - skew - 2, bottom), QPointF(0, bottom),
        ])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(QSS.NAVY))
        p.drawPolygon(plate)
        edge = QPolygonF([
            QPointF(skew + 6, top), QPointF(skew + 11, top),
            QPointF(5, bottom), QPointF(0, bottom),
        ])
        p.setBrush(QColor(QSS.CYAN))
        p.drawPolygon(edge)
        p.setPen(QColor(QSS.WHITE))
        p.setFont(self.font())
        text_rect = QRectF(skew + 14, 0, w - skew - 22, h)
        p.drawText(text_rect, int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), self.text())


class BAPanel(QFrame):
    """BA 内容卡：白色圆角底板 + 轻阴影 + 青色斜边 + 浅蓝三角脚。"""

    def __init__(self, parent: QWidget | None = None, accent: bool = True):
        super().__init__(parent)
        self.setObjectName("baPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self._accent = accent

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -3.0)
        if rect.width() <= 2 or rect.height() <= 2:
            return
        radius = 10.0
        # 轻阴影
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(45, 76, 114, 24))
        p.drawRoundedRect(rect.translated(0, 2), radius, radius)
        # 白色卡片
        p.setBrush(QColor(QSS.PAPER))
        p.setPen(QPen(QColor(QSS.BORDER), 1.0))
        p.drawRoundedRect(rect, radius, radius)

        if self._accent:
            path = QPainterPath()
            path.addRoundedRect(rect, radius, radius)
            p.save()
            p.setClipPath(path)
            l, t, r, b = rect.left(), rect.top(), rect.right(), rect.bottom()
            # 左下浅蓝三角
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(QSS.PALE))
            p.drawPolygon(QPolygonF([
                QPointF(l, b - 20), QPointF(l + 20, b), QPointF(l, b),
            ]))
            # 左侧连续青色斜边
            p.setBrush(QColor(QSS.CYAN))
            p.drawPolygon(QPolygonF([
                QPointF(l - 1, t), QPointF(l + 6, t),
                QPointF(l + 1, b), QPointF(l - 1, b),
            ]))
            p.restore()


class BATopBar(QWidget):
    """唯一顶层品牌区：白底 + 左侧半透明三角拼片 + 生成的 MidiForge 主标题标志。"""

    def __init__(self, logo_path: Path | str | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("baTopBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.setFixedHeight(76)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(22, 8, 20, 8)
        layout.setSpacing(14)

        self.logo_label = QLabel(self)
        self.logo_label.setObjectName("baBrandLogo")
        self.logo_label.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        path = Path(logo_path) if logo_path else LOGO_PATH
        pixmap = QPixmap(str(path)) if path.exists() else QPixmap()
        if not pixmap.isNull():
            scaled = pixmap.scaledToHeight(52, Qt.TransformationMode.SmoothTransformation)
            self.logo_label.setPixmap(scaled)
            self.logo_label.setFixedSize(scaled.size())
            self.logo_label.setAccessibleName("MidiForge")
            self.logo_label.setToolTip("MidiForge")
        else:
            self.logo_label.setText("MidiForge")
            self.logo_label.setStyleSheet(
                f"color: {QSS.NAVY}; font-size: 26px; font-weight: 800; background: transparent;")
        layout.addWidget(self.logo_label, 0, Qt.AlignmentFlag.AlignVCenter)

        divider = QFrame(self)
        divider.setObjectName("baTopDivider")
        divider.setFrameShape(QFrame.Shape.VLine)
        divider.setFixedHeight(34)
        divider.setStyleSheet(f"color: {QSS.BORDER}; background-color: {QSS.BORDER};")
        layout.addWidget(divider, 0, Qt.AlignmentFlag.AlignVCenter)

        self.subtitle = QLabel("MIDI 监控 · 信号绑定 · 插件工作台", self)
        self.subtitle.setObjectName("baTopSubtitle")
        sub_font = self.subtitle.font()
        sub_font.setPointSizeF(max(sub_font.pointSizeF(), 9.5))
        self.subtitle.setFont(sub_font)
        self.subtitle.setStyleSheet(
            f"color: {QSS.MUTED}; background: transparent; padding-top: 4px;")
        layout.addWidget(self.subtitle, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addStretch(1)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        p.fillRect(self.rect(), QColor(QSS.WHITE))
        # 左侧半透明三角拼片（对应顶栏装饰）
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(114, 218, 255, 48))
        p.drawPolygon(QPolygonF([
            QPointF(0, 0), QPointF(min(230.0, w * 0.25), 0), QPointF(0, h),
        ]))
        p.setBrush(QColor(205, 239, 255, 92))
        p.drawPolygon(QPolygonF([
            QPointF(min(120.0, w * 0.14), 0), QPointF(min(330.0, w * 0.34), 0),
            QPointF(min(170.0, w * 0.18), h), QPointF(0, h),
        ]))
        p.setBrush(QColor(255, 255, 255, 120))
        p.drawPolygon(QPolygonF([
            QPointF(min(260.0, w * 0.27), 0), QPointF(min(360.0, w * 0.37), 0),
            QPointF(min(180.0, w * 0.19), h), QPointF(min(90.0, w * 0.09), h),
        ]))
        # 底部细线
        p.setPen(QPen(QColor(QSS.BORDER), 1.0))
        p.drawLine(QPointF(0, h - 1), QPointF(w, h - 1))


class BADialogHeader(QWidget):
    """BA 弹窗标题带：浅灰底 + 左侧拼片 + 居中标题 + 短黄线 + 无外框关闭叉。"""

    close_clicked = pyqtSignal()

    def __init__(self, title: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("baDialogHeader")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.setFixedHeight(68)
        self._drag_offset = None

        self.title_label = QLabel(title, self)
        self.title_label.setObjectName("baDialogTitle")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_font = self.title_label.font()
        title_font.setBold(True)
        title_font.setPointSizeF(max(title_font.pointSizeF(), 15.0))
        self.title_label.setFont(title_font)
        self.title_label.setStyleSheet(f"color: {QSS.INK}; background: transparent;")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(56, 6, 56, 16)
        layout.addWidget(self.title_label, 1, Qt.AlignmentFlag.AlignCenter)

        self.close_btn = QPushButton("×", self)
        self.close_btn.setObjectName("baDialogClose")
        self.close_btn.setFixedSize(38, 38)
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.setFlat(True)
        self.close_btn.setAccessibleName("关闭")
        self.close_btn.setToolTip("关闭")
        self.close_btn.setStyleSheet(
            f"QPushButton#baDialogClose {{ background: transparent; border: none; color: {QSS.INK};"
            f" font-size: 24px; font-weight: 700; padding: 0; }}"
            f"QPushButton#baDialogClose:hover {{ color: #168DC3; background: {QSS.PALE}; border-radius: 19px; }}"
        )
        self.close_btn.clicked.connect(self.close_clicked.emit)

    def set_title(self, title: str) -> None:
        self.title_label.setText(title)
        self.update()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.close_btn.move(self.width() - self.close_btn.width() - 12,
                            (self.height() - self.close_btn.height()) // 2)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        p.fillRect(self.rect(), QColor("#EEF3F4"))
        # 左侧半透明拼片
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(205, 239, 255, 120))
        p.drawPolygon(QPolygonF([
            QPointF(0, 0), QPointF(min(230.0, w * 0.36), 0),
            QPointF(min(120.0, w * 0.2), h), QPointF(0, h),
        ]))
        p.setBrush(QColor(255, 255, 255, 120))
        p.drawPolygon(QPolygonF([
            QPointF(min(90.0, w * 0.14), 0), QPointF(min(190.0, w * 0.3), 0),
            QPointF(min(80.0, w * 0.12), h), QPointF(0, h),
        ]))
        # 底部边线
        p.setPen(QPen(QColor("#D7DFE2"), 1.0))
        p.drawLine(QPointF(0, h - 1), QPointF(w, h - 1))
        # 标题下方短黄线
        p.setPen(QPen(QColor(QSS.YELLOW_LINE), 3.0))
        cx = w / 2.0
        p.drawLine(QPointF(cx - 28, h - 9), QPointF(cx + 28, h - 9))

    # 无边框弹窗：拖动标题带移动窗口
    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)


class BADialogBody(QWidget):
    """弹窗内容区：浅灰底 + 右下淡色几何装饰。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("baDialogBody")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        p.fillRect(self.rect(), QColor("#F8F8F8"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(114, 218, 255, 24))
        p.drawPolygon(QPolygonF([
            QPointF(w, h), QPointF(w - min(260.0, w * 0.45), h),
            QPointF(w, h - min(180.0, h * 0.55)),
        ]))
        p.setBrush(QColor(255, 255, 255, 110))
        p.drawPolygon(QPolygonF([
            QPointF(w, h - min(90.0, h * 0.32)), QPointF(w - min(130.0, w * 0.28), h),
            QPointF(w, h),
        ]))


class BADialog(QDialog):
    """BA 统一弹窗外壳：标题带 + 可滚动内容区 + 底栏。

    子类把内容加入 self.body_layout，把操作按钮加入 self.footer_layout。
    隐藏系统标题栏，保留 Esc 关闭与模态语义。
    """

    def __init__(self, title: str, parent: QWidget | None = None,
                 wide: bool = False, min_width: int | None = None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setModal(True)
        self.setMinimumWidth(min_width if min_width is not None else (760 if wide else 540))

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.header = BADialogHeader(title, self)
        self.body = BADialogBody(self)
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(22, 16, 22, 14)
        self.body_layout.setSpacing(10)

        self.footer = QWidget(self)
        self.footer.setObjectName("baDialogFooter")
        self.footer.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.footer.setStyleSheet(
            f"QWidget#baDialogFooter {{ background-color: #F0F2F3;"
            f" border-top: 1px solid #D2DCE1; }}")
        self.footer_layout = QHBoxLayout(self.footer)
        self.footer_layout.setContentsMargins(22, 10, 22, 10)
        self.footer_layout.setSpacing(10)

        root.addWidget(self.header)
        root.addWidget(self.body, 1)
        root.addWidget(self.footer)
        self.header.close_clicked.connect(self.reject)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#F8F8F8"))
        p.setPen(QPen(QColor("#BBD6E8"), 1.0))
        p.drawRect(self.rect().adjusted(0, 0, -1, -1))

    def add_button_box(self, ok_text: str = "确定", cancel_text: str | None = "取消",
                       accept_slot=None) -> QDialogButtonBox:
        box = QDialogButtonBox(self.footer)
        ok_btn = box.addButton(ok_text, QDialogButtonBox.ButtonRole.AcceptRole)
        set_button_variant(ok_btn, "primary")
        ok_btn.setDefault(True)
        if cancel_text is not None:
            cancel_btn = box.addButton(cancel_text, QDialogButtonBox.ButtonRole.RejectRole)
            set_button_variant(cancel_btn, "white")
        if accept_slot is not None:
            ok_btn.clicked.connect(accept_slot)
        box.rejected.connect(self.reject)
        self.footer_layout.addStretch(1)
        self.footer_layout.addWidget(box)
        return box
