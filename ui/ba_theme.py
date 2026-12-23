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

from PyQt6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QParallelAnimationGroup,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QApplication,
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
from ui.resources import BA_ASSETS_DIR

ASSETS_DIR = BA_ASSETS_DIR
ICONS_DIR = ASSETS_DIR / "icons"
LOGO_PATH = ASSETS_DIR / "midiforge-title.png"


def animations_enabled() -> bool:
    """动效总开关：离屏环境（测试/截图）直接关闭，避免计时器与重绘干扰。"""
    if os.environ.get("QT_QPA_PLATFORM") == "offscreen":
        return False
    app = QApplication.instance()
    if app is None:
        return False
    try:
        return str(app.platformName()).lower() != "offscreen"
    except Exception:
        return False


def repolish(widget: QWidget) -> None:
    """属性变化后让样式表重新生效。"""
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)
    widget.update()


class _BAClickOverlay(QWidget):
    """按钮点击扩散波：透明子级，按时间线叠加 BA 四层反馈并淡出。

    1) 中心白芯闪点 + 青蓝/白色径向蓝盘柔光（前段淡入淡出）；
    2) 白色/青色双断环反向旋转扩散；
    3) 小三角碎片自点击点向外飞散、旋转并淡出。
    离屏环境不创建（由 _BAClickFilter 判定），总时长 1050ms。
    """

    DURATION_MS = 1050

    def __init__(self, button: QPushButton):
        super().__init__(button)
        self._button = button
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._t = 0.0
        self._origin = QPointF(button.width() / 2.0, button.height() / 2.0)
        self._max_r = 80.0
        self._particles: list[tuple[float, float, float, float, int]] = []
        # 圆角按钮（如弹窗关闭叉）按半径裁剪，普通按钮按 6px 圆角裁剪
        self._clip_radius = (min(button.width(), button.height()) / 2.0
                             if button.isFlat() else 6.0)
        variant = str(button.property("ba") or "pale")
        if variant == "primary":
            # 青蓝底：白盘 + 白/青双环 + 白/浅蓝/黄/藏青碎片
            self._core_rgb = (255, 255, 255)
            self._ring_outer = (255, 255, 255)
            self._ring_inner = (54, 183, 237)
            self._particle_colors = ((255, 255, 255), (234, 244, 255), (255, 211, 64), (45, 76, 114))
        elif variant == "accent":
            # 黄底：白盘 + 白/青双环 + 白/浅蓝/青/藏青碎片
            self._core_rgb = (255, 255, 255)
            self._ring_outer = (255, 255, 255)
            self._ring_inner = (54, 183, 237)
            self._particle_colors = ((255, 255, 255), (234, 244, 255), (54, 183, 237), (45, 76, 114))
        else:
            # 浅底/白底：青蓝盘 + 青/深蓝双环 + 青/深蓝/黄/藏青碎片
            self._core_rgb = (114, 218, 255)
            self._ring_outer = (114, 218, 255)
            self._ring_inner = (54, 183, 237)
            self._particle_colors = ((54, 183, 237), (114, 218, 255), (255, 211, 64), (45, 76, 114))
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(self.DURATION_MS)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.Linear)
        self._anim.valueChanged.connect(self._on_value)
        self._anim.finished.connect(self._on_finished)

    def start(self, pos: QPointF) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        self._origin = QPointF(pos)
        self.setGeometry(parent.rect())
        w, h = float(parent.width()), float(parent.height())
        ox, oy = self._origin.x(), self._origin.y()
        self._max_r = math.hypot(max(ox, w - ox), max(oy, h - oy)) * 0.9 + 6.0
        # 四枚三角碎片：方向按点击点确定性扰动，距离随点击位置微调
        base = (ox * 0.37 + oy * 0.61) % 1.0
        particles = []
        for i in range(4):
            ang = i * math.pi / 2.0 + 0.62 + 0.18 * math.sin(base * math.tau + i * 1.9)
            dist = max(18.0, min(54.0, self._max_r * (0.30 + 0.075 * i)))
            size = (5.6, 4.4, 6.2, 4.0)[i]
            spin = (3.2, -2.6, 2.4, -3.4)[i]
            particles.append((ang, dist, size, spin, i))
        self._particles = particles
        self._anim.stop()
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._t = 0.0
        self.show()
        self.raise_()
        self._anim.start()

    def _on_value(self, value) -> None:
        self._t = float(value)
        self.update()

    def _on_finished(self) -> None:
        parent = self.parentWidget()
        if getattr(parent, "_ba_click_overlay", None) is self:
            parent._ba_click_overlay = None
        self.hide()
        self.deleteLater()

    @staticmethod
    def _clamp01(value: float) -> float:
        return max(0.0, min(1.0, float(value)))

    @staticmethod
    def _ease_out(value: float) -> float:
        v = max(0.0, min(1.0, float(value)))
        return 1.0 - (1.0 - v) ** 3

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        clip = QPainterPath()
        shape_fn = getattr(self._button, "_shape_path", None)
        if callable(shape_fn):
            try:
                clip = shape_fn(2.0)
            except Exception:
                clip = QPainterPath()
        if clip.isEmpty():
            clip.addRoundedRect(QRectF(self.rect()), self._clip_radius, self._clip_radius)
        p.setClipPath(clip)

        t = self._clamp01(self._t)
        w, h = float(self.width()), float(self.height())
        ox, oy = self._origin.x(), self._origin.y()
        origin = QPointF(ox, oy)
        max_r = self._max_r

        # ---- 0) 中心白芯闪点（前 160ms 快速收束）----
        if t < 0.16:
            k = t / 0.16
            core_alpha = int(215 * (1.0 - k) ** 1.6)
            if core_alpha > 0:
                core_r = 3.5 + 9.0 * self._ease_out(k)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 255, 255, core_alpha))
                p.drawEllipse(origin, core_r, core_r)

        # ---- 1) 径向蓝盘柔光：前 500ms 淡入、保持、淡出 ----
        if t < 0.56:
            grow = self._ease_out(min(1.0, t / 0.30))
            radius = max(6.0, max_r * (0.16 + 0.30 * grow))
            fade_in = self._clamp01(t / 0.07)
            fade_out = 1.0 - self._clamp01((t - 0.20) / 0.34)
            env = fade_in * (fade_out ** 1.2)
            if env > 0.01:
                base_alpha = 160 if self._core_rgb == (255, 255, 255) else 145
                alpha = max(0, min(255, int(base_alpha * env)))
                r, g, b = self._core_rgb
                grad = QRadialGradient(origin, radius)
                grad.setColorAt(0.0, QColor(r, g, b, alpha))
                grad.setColorAt(0.62, QColor(r, g, b, max(0, int(alpha * 0.55))))
                grad.setColorAt(1.0, QColor(r, g, b, 0))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(grad)
                p.drawEllipse(origin, radius, radius)

        # ---- 2) 双断环：旋转扩散并收尾淡出 ----
        if t >= 0.04:
            tr = self._clamp01((t - 0.04) / 0.96)
            ease = self._ease_out(tr)
            r_out = max(7.0, max_r * (0.10 + 0.86 * ease))
            fade = ((1.0 - tr) ** 1.35) * self._clamp01((t - 0.04) / 0.08)
            if fade > 0.01:
                outer_alpha = max(0, min(255, int(190 * fade)))
                inner_alpha = max(0, min(255, int(155 * fade)))
                rot = t * 260.0
                p.setBrush(Qt.BrushStyle.NoBrush)
                # 外环：两段 105° 圆弧，顺时间方向旋转
                if outer_alpha > 0:
                    r, g, b = self._ring_outer
                    pen = QPen(QColor(r, g, b, outer_alpha))
                    pen.setWidthF(2.2)
                    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                    p.setPen(pen)
                    rect = QRectF(ox - r_out, oy - r_out, r_out * 2.0, r_out * 2.0)
                    for start_deg in (rot, rot + 180.0):
                        p.drawArc(rect, int(start_deg * 16), int(105 * 16))
                # 内环：稍小、反向旋转、弧更短
                if inner_alpha > 0:
                    r_in = r_out * 0.80
                    r, g, b = self._ring_inner
                    pen = QPen(QColor(r, g, b, inner_alpha))
                    pen.setWidthF(1.8)
                    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                    p.setPen(pen)
                    rect_in = QRectF(ox - r_in, oy - r_in, r_in * 2.0, r_in * 2.0)
                    for start_deg in (-rot * 1.25 + 35.0, -rot * 1.25 + 215.0):
                        p.drawArc(rect_in, int(start_deg * 16), int(72 * 16))

        # ---- 3) 小三角碎片：自点击点飞散、自转、淡出 ----
        if t >= 0.03 and self._particles:
            pt = self._clamp01((t - 0.03) / 0.76)
            if pt < 1.0:
                travel = self._ease_out(pt)
                alpha_env = (1.0 - pt ** 1.6) * self._clamp01((t - 0.03) / 0.06)
                scale = 1.0 - 0.42 * pt
                p.setPen(Qt.PenStyle.NoPen)
                for ang, dist, size, spin, ci in self._particles:
                    px = ox + math.cos(ang) * (5.0 + dist * travel)
                    py = oy + math.sin(ang) * (5.0 + dist * travel)
                    alpha = max(0, min(255, int(235 * alpha_env)))
                    if alpha <= 2:
                        continue
                    r, g, b = self._particle_colors[ci % len(self._particle_colors)]
                    s = max(1.6, size * scale)
                    p.save()
                    p.translate(px, py)
                    p.rotate(math.degrees(ang) + math.degrees(spin * pt))
                    p.setBrush(QColor(r, g, b, alpha))
                    tri = QPainterPath()
                    tri.moveTo(s * 1.15, 0.0)
                    tri.lineTo(-s * 0.78, -s * 0.72)
                    tri.lineTo(-s * 0.78, s * 0.72)
                    tri.closeSubpath()
                    p.drawPath(tri)
                    p.restore()


class _BAClickFilter(QObject):
    """应用级过滤器：所有可用 QPushButton 按下时生成扩散波（不拦截鼠标事件）。"""

    def eventFilter(self, obj, event) -> bool:
        if (event.type() == QEvent.Type.MouseButtonPress
                and isinstance(obj, QPushButton)
                and event.button() == Qt.MouseButton.LeftButton
                and obj.isEnabled()
                and animations_enabled()
                and obj.width() > 0 and obj.height() > 0):
            overlay = getattr(obj, "_ba_click_overlay", None)
            if overlay is None:
                overlay = _BAClickOverlay(obj)
                obj._ba_click_overlay = overlay
            try:
                overlay.start(event.position())
            except RuntimeError:
                obj._ba_click_overlay = None
        return False


def _ensure_click_filter() -> None:
    """安装按钮点击动效过滤器（每个 QApplication 仅一次）。"""
    app = QApplication.instance()
    if app is None:
        return
    if getattr(app, "_ba_click_filter", None) is None:
        flt = _BAClickFilter(app)
        app._ba_click_filter = flt
        app.installEventFilter(flt)


class _BATabSweepOverlay(QWidget):
    """页签切换时的轻扫层：斜向白/青带随切换方向扫过并淡出。

    仅作为页签容器的透明子控件叠加显示，不改动页面本身（避免影响
    QWebEngineView 等复杂子页面）。
    """

    def __init__(self, tabs: QWidget):
        super().__init__(tabs)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setGeometry(tabs.rect())
        self._t = 0.0
        self._from_right = False
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(150)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_value)
        self._anim.finished.connect(self._on_finished)
        self.hide()

    def start(self, from_right: bool = False) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        self._from_right = from_right
        self._t = 0.0
        self.setGeometry(parent.rect())
        self._anim.stop()
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self.show()
        self.raise_()
        self._anim.start()

    def _on_value(self, value) -> None:
        self._t = float(value)
        self.update()

    def _on_finished(self) -> None:
        self.hide()
        self._t = 0.0

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        t = max(0.0, min(1.0, self._t))
        w, h = float(self.width()), float(self.height())
        if w <= 0 or h <= 0:
            return

        # 1) 全区域淡浅蓝罩层，随扫过收束淡出
        veil = int(40 * (1.0 - t) ** 1.2)
        if veil > 0:
            p.fillRect(self.rect(), QColor(234, 244, 255, veil))

        # 2) 斜向高光带：t=0 从一侧屏外进入，t=1 从另一侧屏外离开
        band = max(120.0, w * 0.26)
        skew = h * 0.22
        span = w + 2.0 * band + 2.0 * skew
        if self._from_right:
            lead = w + band + skew - span * t
            x0, x1 = lead, lead + band
        else:
            lead = -band - skew + span * t
            x0, x1 = lead - band, lead
        fade = (1.0 - t) ** 0.85

        p.setPen(Qt.PenStyle.NoPen)
        # 主带（白）
        p.setBrush(QColor(255, 255, 255, int(125 * fade)))
        p.drawPolygon(QPolygonF([
            QPointF(x0 + skew, 0), QPointF(x1 + skew, 0),
            QPointF(x1 - skew, h), QPointF(x0 - skew, h),
        ]))
        # 青色窄带
        c0, c1 = x0 + band * 0.30, x0 + band * 0.52
        p.setBrush(QColor(114, 218, 255, int(95 * fade)))
        p.drawPolygon(QPolygonF([
            QPointF(c0 + skew, 0), QPointF(c1 + skew, 0),
            QPointF(c1 - skew, h), QPointF(c0 - skew, h),
        ]))
        # 前缘亮线
        p.setPen(QPen(QColor(255, 255, 255, int(170 * fade)), 2.0))
        p.drawLine(QPointF(lead + skew, 0), QPointF(lead - skew, h))


class _BATabSweep(QObject):
    """页签轻扫控制器：监听 currentChanged，按切换方向触发扫光。"""

    def __init__(self, tabs: QWidget):
        super().__init__(tabs)
        self._tabs = tabs
        self._last = tabs.currentIndex()
        self._overlay = _BATabSweepOverlay(tabs)
        tabs.installEventFilter(self)
        try:
            tabs.currentChanged.connect(self._on_changed)
        except Exception:
            pass

    def sync(self) -> None:
        """页签被重新挂载（removeTab/insertTab）后同步当前页，避免方向误判。"""
        self._last = self._tabs.currentIndex()

    def eventFilter(self, obj, event) -> bool:
        if obj is self._tabs and event.type() == QEvent.Type.Resize:
            self._overlay.setGeometry(self._tabs.rect())
            if self._overlay.isVisible():
                self._overlay.raise_()
        return False

    def _on_changed(self, index: int) -> None:
        prev, self._last = self._last, index
        if prev == index or prev < 0 or index < 0:
            return
        if getattr(self._tabs, "_suspend_sweep", False) or not animations_enabled():
            return
        try:
            self._overlay.start(from_right=index < prev)
        except RuntimeError:
            pass


def install_tab_sweep(tabs) -> None:
    """为 QTabWidget / PluginTabs 安装页签切换轻扫过渡（幂等）。"""
    if tabs is None or getattr(tabs, "_ba_tab_sweep", None) is not None:
        return
    tabs._ba_tab_sweep = _BATabSweep(tabs)


# BA 按钮填充与状态配色（仅使用青蓝/浅蓝/白/黄四色填充，危险操作用白底暗红描边文字）
_BUTTON_PALETTE = {
    "primary": {
        "bg": QSS.CYAN, "hover": "#8BE2FF", "press": QSS.PRESS, "checked": QSS.PRESS,
        "border": "#4FB9DF", "hover_border": "#4FB9DF", "press_border": "#3FA9CC",
        "text": QSS.INK, "icon": QSS.INK,
    },
    "accent": {
        "bg": QSS.YELLOW, "hover": "#FFE06B", "press": "#F2C22F", "checked": "#F2C22F",
        "border": "#E3BC2B", "hover_border": "#E3BC2B", "press_border": "#D4AE1F",
        "text": QSS.NAVY, "icon": QSS.NAVY,
    },
    "pale": {
        "bg": QSS.PALE, "hover": QSS.HOVER, "press": QSS.CYAN, "checked": QSS.CYAN,
        "border": "#9FD3EF", "hover_border": QSS.CYAN, "press_border": "#4FB9DF",
        "text": QSS.INK, "icon": QSS.ICON,
    },
    "white": {
        "bg": QSS.WHITE, "hover": QSS.PALE, "press": QSS.CYAN, "checked": QSS.CYAN,
        "border": QSS.BORDER, "hover_border": QSS.CYAN, "press_border": "#4FB9DF",
        "text": QSS.INK, "icon": QSS.ICON,
    },
    "ghost": {
        "bg": None, "hover": QSS.PALE, "press": QSS.CYAN, "checked": QSS.CYAN,
        "border": None, "hover_border": QSS.BORDER, "press_border": "#4FB9DF",
        "text": QSS.NAVY, "icon": QSS.NAVY,
    },
    "danger": {
        "bg": QSS.WHITE, "hover": QSS.PALE, "press": QSS.PALE, "checked": QSS.PALE,
        "border": QSS.ERROR, "hover_border": QSS.ERROR, "press_border": QSS.ERROR,
        "text": QSS.ERROR, "icon": QSS.ERROR,
    },
}


class BAPushButton(QPushButton):
    """BA 斜切按钮：背景为小角度平行四边形，文字与图标保持正立。

    - ba 属性决定填充：primary / accent / pale / white / ghost / danger；
    - _ba_angle 控制背景倾斜（默认 10°，密集小按钮可设 0°，入口类可设 30°）；
    - 按下时视觉缩放 0.95 并回弹（离屏环境跳过动画，保留终态）；
    - 保留 QPushButton 的点击、焦点、键盘与无障碍语义，不倾斜内容与命中区域。
    """

    def __init__(self, text: str = "", parent: QWidget | None = None,
                 variant: str = "pale", angle: float = 10.0, icon=None):
        super().__init__(text, parent)
        self.setProperty("ba", variant)
        self._ba_angle = float(angle)
        self._ba_icon_src = None
        self._ba_icon_cache: dict = {}
        self._press_scale = 1.0
        self._scale_anim: QVariantAnimation | None = None
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        if icon is not None:
            self.set_icon(icon)
        self.pressed.connect(lambda: self._animate_scale(0.95))
        self.released.connect(lambda: self._animate_scale(1.0))
        self.toggled.connect(lambda _checked: self.update())

    # ---- 图标 ----

    def set_icon(self, icon) -> None:
        """设置按钮图标：支持 QIcon、SVG/PNG 路径或图标库名称（如 send）。"""
        if isinstance(icon, str) and icon and not Path(icon).suffix:
            icon = ICONS_DIR / f"{icon}.svg"
        self._ba_icon_src = icon
        self._ba_icon_cache.clear()
        self.updateGeometry()
        self.update()

    def _icon_size(self, height: float) -> int:
        return 12 if height < 24.0 else 16

    def _icon_pixmap(self, size: int) -> QPixmap | None:
        src = self._ba_icon_src
        if src is None:
            return None
        key = (id(src), int(size))
        if key not in self._ba_icon_cache:
            pix = QPixmap()
            try:
                if isinstance(src, QIcon):
                    pix = src.pixmap(QSize(size, size))
                elif str(src):
                    pix = QIcon(str(src)).pixmap(QSize(size, size))
            except Exception:
                pix = QPixmap()
            self._ba_icon_cache[key] = pix
        pix = self._ba_icon_cache[key]
        return pix if not pix.isNull() else None

    # ---- 几何 ----

    def _slant(self, height: float) -> float:
        if not self._ba_angle:
            return 0.0
        return height * math.tan(math.radians(self._ba_angle))

    def _shape_path(self, inset: float = 2.0) -> QPainterPath:
        """返回斜切底板路径（按钮局部坐标），供自绘与点击特效裁剪复用。"""
        w, h = float(self.width()), float(self.height())
        if w <= 2.0 or h <= 2.0:
            path = QPainterPath()
            path.addRect(QRectF(0.0, 0.0, max(0.0, w), max(0.0, h)))
            return path
        inset = min(max(0.0, float(inset)), (h - 1.0) / 2.0, (w - 1.0) / 2.0)
        inner_h = h - 2.0 * inset
        inner_w = w - 2.0 * inset
        skew = min(self._slant(inner_h), inner_w * 0.45)
        path = QPainterPath()
        path.moveTo(inset + skew, inset)
        path.lineTo(w - inset, inset)
        path.lineTo(w - inset - skew, h - inset)
        path.lineTo(inset, h - inset)
        path.closeSubpath()
        return path

    def _content_height(self) -> float:
        fm = QFontMetrics(self.font())
        return float(max(30, fm.height() + 12))

    def sizeHint(self) -> QSize:
        h = self._content_height()
        fm = QFontMetrics(self.font())
        icon_size = self._icon_size(h)
        has_icon = self._icon_pixmap(icon_size) is not None
        content = fm.horizontalAdvance(self.text()) + (icon_size + 6 if has_icon else 0)
        pad = 14.0
        w = math.ceil(content + 2.0 * (pad + self._slant(h)))
        if not self.text():
            w = max(w, 44)
        return QSize(int(w), int(round(h)))

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    # ---- 状态配色 ----

    def _state_colors(self) -> tuple[str | None, str | None, str, str]:
        """返回 (填充色或 None, 描边色或 None, 文字色, 图标色)。"""
        variant = str(self.property("ba") or "pale")
        pal = _BUTTON_PALETTE.get(variant, _BUTTON_PALETTE["pale"])
        if not self.isEnabled():
            return QSS.DISABLED_BG, "#C9D5DF", QSS.DISABLED_TEXT, QSS.DISABLED_TEXT
        if self.isDown():
            return pal["press"], pal["press_border"], pal["text"], pal["icon"]
        if self.isChecked():
            return pal["checked"], pal["press_border"], pal["text"], pal["icon"]
        if self.underMouse():
            return pal["hover"], pal["hover_border"], pal["text"], pal["icon"]
        return pal["bg"], pal["border"], pal["text"], pal["icon"]

    # ---- 按压缩放 ----

    def _animate_scale(self, target: float) -> None:
        if not animations_enabled():
            self._press_scale = float(target)
            self._scale_anim = None
            self.update()
            return
        if self._scale_anim is None:
            anim = QVariantAnimation(self)
            anim.valueChanged.connect(self._on_scale_value)
            self._scale_anim = anim
        anim = self._scale_anim
        anim.stop()
        anim.setStartValue(float(self._press_scale))
        anim.setEndValue(float(target))
        if target < 1.0:
            anim.setDuration(70)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        else:
            anim.setDuration(167)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()

    def _on_scale_value(self, value) -> None:
        self._press_scale = float(value)
        self.update()

    def hideEvent(self, event) -> None:
        # 隐藏时清理按压残留，避免再次出现时停在缩小态
        if self._scale_anim is not None:
            self._scale_anim.stop()
        self._press_scale = 1.0
        super().hideEvent(event)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange:
            self.update()

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        self.update()

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self.update()

    # ---- 绘制 ----

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        if w <= 0 or h <= 0:
            return

        scale = self._press_scale
        if abs(scale - 1.0) > 1e-4:
            cx, cy = w / 2.0, h / 2.0
            p.translate(cx, cy)
            p.scale(scale, scale)
            p.translate(-cx, -cy)

        bg, border, text_color, icon_color = self._state_colors()
        plate = self._shape_path(2.0)

        # 1) 斜切底板
        if bg is not None:
            p.fillPath(plate, QColor(bg))
        # 2) 亮面棱层：顶部白色高光向下渐隐（白底/禁用态不需要）
        if bg is not None and self.isEnabled() and bg.upper() != QSS.WHITE.upper():
            gloss = QLinearGradient(0.0, 2.0, 0.0, max(3.0, h * 0.62))
            gloss.setColorAt(0.0, QColor(255, 255, 255, 82))
            gloss.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillPath(plate, gloss)
        # 3) 描边
        if border:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(border), 1.2))
            p.drawPath(plate)

        # 4) 焦点轮廓：藏青细环，位于斜切底板外侧但不裁切
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(QSS.NAVY), 1.8))
            p.drawPath(self._shape_path(0.7))

        # 5) 图标 + 文字（保持正立，整体居中）
        fm = QFontMetrics(self.font())
        icon_size = self._icon_size(h)
        pix = self._icon_pixmap(icon_size)
        display = self.text()
        slant = self._slant(h)
        avail = max(0.0, w - 2.0 * (slant + 8.0) - (icon_size + 6 if pix is not None else 0))
        if display and fm.horizontalAdvance(display) > avail > 0:
            display = fm.elidedText(display, Qt.TextElideMode.ElideRight, int(avail))
        tw = fm.horizontalAdvance(display)
        has_icon = pix is not None
        total = tw + (icon_size + 6 if has_icon else 0)
        x = (w - total) / 2.0
        if has_icon:
            dpr = max(1.0, float(pix.devicePixelRatio()))
            ph = pix.height() / dpr
            if not self.isEnabled():
                p.setOpacity(0.55)
            p.drawPixmap(QPointF(x, (h - ph) / 2.0), pix)
            if not self.isEnabled():
                p.setOpacity(1.0)
            x += icon_size + 6
        p.setPen(QColor(text_color))
        p.setFont(self.font())
        baseline = (h + fm.ascent() - fm.descent()) / 2.0
        p.drawText(QPointF(x, baseline), display)


def set_button_variant(button: QPushButton, variant: str = "pale") -> QPushButton:
    """设置按钮的 BA 填充类型：primary / accent / pale / white / ghost / danger。"""
    _ensure_click_filter()
    button.setProperty("ba", variant)
    repolish(button)
    return button


def make_button(text: str, variant: str = "pale", parent: QWidget | None = None,
                icon=None, angle: float = 10.0) -> QPushButton:
    button = BAPushButton(text, parent=parent, variant=variant, angle=angle, icon=icon)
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
            self._draw_ambient(p, w, h)

        # 角落几何装饰
        p.setBrush(QColor(255, 255, 255, 58))
        p.drawPolygon(QPolygonF([
            QPointF(0, 0), QPointF(min(300.0, w * 0.32), 0), QPointF(0, min(220.0, h * 0.38)),
        ]))
        p.setBrush(QColor(114, 218, 255, 42))
        p.drawPolygon(QPolygonF([
            QPointF(w, h), QPointF(w - min(320.0, w * 0.34), h), QPointF(w, h - min(230.0, h * 0.4)),
        ]))

    def _draw_ambient(self, p: QPainter, w: float, h: float) -> None:
        """环境动效：缓慢掠过的斜向高光带 + 轻微上浮的淡色几何碎片。

        只由现有 60ms 定时器驱动，不新增控件或定时器；离屏模式下不会执行。
        """
        elapsed = time.monotonic() - self._start
        # 1) 约 7.5 秒从左到右掠过一次的斜向高光带
        sweep = (elapsed % 7.5) / 7.5
        band_x = -0.28 * w + sweep * 1.56 * w
        band_w = max(70.0, w * 0.075)
        skew = h * 0.42
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 44))
        p.drawPolygon(QPolygonF([
            QPointF(band_x, 0), QPointF(band_x + band_w, 0),
            QPointF(band_x + band_w - skew, h), QPointF(band_x - skew, h),
        ]))
        p.setBrush(QColor(114, 218, 255, 26))
        p.drawPolygon(QPolygonF([
            QPointF(band_x + band_w * 0.55, 0), QPointF(band_x + band_w * 0.85, 0),
            QPointF(band_x + band_w * 0.85 - skew, h), QPointF(band_x + band_w * 0.55 - skew, h),
        ]))

        # 2) 5 个缓慢上浮的几何碎片：三角 / 菱形交替，进出时淡入淡出
        shapes = (
            (0.12, 0.20, 13.0, 18.0, 0),
            (0.84, 0.30, 17.0, 23.0, 1),
            (0.26, 0.78, 15.0, 26.0, 1),
            (0.72, 0.84, 11.0, 21.0, 0),
            (0.48, 0.12, 9.0, 29.0, 0),
        )
        for fx, fy, size, period, kind in shapes:
            prog = ((elapsed / period) + fy) % 1.0
            fade = math.sin(prog * math.pi)
            if fade <= 0.02:
                continue
            cy = h * (1.05 - prog * 1.1)
            cx = w * fx + math.sin((elapsed / period + fx * 5.0) * math.tau) * 16.0
            grow = 0.75 + 0.25 * math.sin((prog + fx) * math.pi)
            s = size * grow
            alpha = int(48 * fade)
            if kind == 0:
                p.setBrush(QColor(255, 255, 255, alpha))
                p.drawPolygon(QPolygonF([
                    QPointF(cx, cy - s * 0.6), QPointF(cx + s * 0.6, cy + s * 0.45),
                    QPointF(cx - s * 0.55, cy + s * 0.5),
                ]))
            else:
                p.setBrush(QColor(114, 218, 255, min(255, alpha + 12)))
                p.drawPolygon(QPolygonF([
                    QPointF(cx, cy - s * 0.65), QPointF(cx + s * 0.5, cy),
                    QPointF(cx, cy + s * 0.65), QPointF(cx - s * 0.5, cy),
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
    """唯一顶层品牌区：白底 + 左侧半透明三角拼片 + 生成的 MidiForge 主标题标志。

    右侧承载原菜单栏的「管理插件」「音频设置」入口，底缘带 BA 短黄线。
    """

    plugin_manager_clicked = pyqtSignal()
    audio_settings_clicked = pyqtSignal()

    def __init__(self, logo_path: Path | str | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("baTopBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.setFixedHeight(76)
        _ensure_click_filter()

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

        # 右侧功能入口：替代原生菜单栏，使用更大斜角呼应 BA 入口卡
        self.btn_plugins = make_button("管理插件…", "white", self, icon="plugin", angle=30.0)
        self.btn_plugins.setObjectName("baTopAction")
        self.btn_plugins.setAccessibleName("管理插件")
        self.btn_plugins.setToolTip("打开插件管理")
        self.btn_plugins.clicked.connect(self.plugin_manager_clicked.emit)
        layout.addWidget(self.btn_plugins, 0, Qt.AlignmentFlag.AlignVCenter)

        self.btn_audio = make_button("音频设置…", "white", self, icon="settings", angle=30.0)
        self.btn_audio.setObjectName("baTopAction")
        self.btn_audio.setAccessibleName("音频设置")
        self.btn_audio.setToolTip("打开音频设置")
        self.btn_audio.clicked.connect(self.audio_settings_clicked.emit)
        layout.addWidget(self.btn_audio, 0, Qt.AlignmentFlag.AlignVCenter)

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
        # BA 标志性短黄线：位于品牌标志下方、压在底缘细线上
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(QSS.YELLOW_LINE))
        p.drawRect(QRectF(22.0, h - 5.0, min(104.0, w * 0.12), 3.0))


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
        self._intro_done = False
        self._intro_group = None
        self._intro_end_pos = None

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._intro_done:
            return
        self._intro_done = True
        if not animations_enabled() or self.parentWidget() is None:
            return
        end_pos = self.pos()
        self._intro_end_pos = end_pos
        self.setWindowOpacity(0.0)
        self.move(end_pos + QPoint(0, 10))

        group = QParallelAnimationGroup(self)
        fade = QPropertyAnimation(self, b"windowOpacity", group)
        fade.setDuration(170)
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        slide = QPropertyAnimation(self, b"pos", group)
        slide.setDuration(170)
        slide.setStartValue(end_pos + QPoint(0, 10))
        slide.setEndValue(end_pos)
        slide.setEasingCurve(QEasingCurve.Type.OutCubic)
        group.addAnimation(fade)
        group.addAnimation(slide)
        group.finished.connect(self._finish_intro)
        self._intro_group = group
        group.start()

    def _finish_intro(self) -> None:
        self.setWindowOpacity(1.0)
        if self._intro_end_pos is not None and not self.isMaximized():
            self.move(self._intro_end_pos)
        self._intro_group = None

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
