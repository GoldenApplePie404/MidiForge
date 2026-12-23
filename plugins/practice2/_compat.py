"""宿主兼容层：宿主缺 ui.style_qss 或缺个别颜色常量时回退内置 BA 色板。

插件要求可整目录拷贝到其他 MidiForge 使用，因此对宿主 UI 模块
只做"能用就用、不能用就内置"的弱依赖，不作为加载前提。
"""
from types import SimpleNamespace

try:
    from ui import style_qss as _qss
except Exception:
    _qss = None

QSS = SimpleNamespace(
    BG=getattr(_qss, "BG", "#D9EEFB"),
    PANEL=getattr(_qss, "PANEL", "#FFFFFF"),
    CARD=getattr(_qss, "CARD", "#FFFFFF"),
    PRIMARY=getattr(_qss, "PRIMARY", "#72DAFF"),
    ACCENT=getattr(_qss, "ACCENT", "#FFD340"),
    TEXT=getattr(_qss, "TEXT", "#2D4664"),
    MUTED=getattr(_qss, "MUTED", "#4C5866"),
    ERROR=getattr(_qss, "ERROR", "#9B3A3A"),
    BORDER=getattr(_qss, "BORDER", "#C8DFF0"),
    INK=getattr(_qss, "INK", "#2D4664"),
    NAVY=getattr(_qss, "NAVY", "#2D4C72"),
    CYAN=getattr(_qss, "CYAN", "#72DAFF"),
    PALE=getattr(_qss, "PALE", "#EAF4FF"),
    WHITE=getattr(_qss, "WHITE", "#FFFFFF"),
    YELLOW=getattr(_qss, "YELLOW", "#FFD340"),
    FIELD=getattr(_qss, "FIELD", "#F3F8FC"),
    ICON=getattr(_qss, "ICON", "#466397"),
)
