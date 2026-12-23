"""内置静态资源定位：兼容源码运行与 PyInstaller 冻结包。

冻结后内置资源位于 sys._MEIPASS（onedir 下即 exe 旁的 _internal/），
由 spec 的 datas 映射 ui/assets/ba 保持相对结构；
源码运行时则是仓库的 ui/assets/ba。
外部可写目录（config/plugins/examples）由 app.py 的 _app_root() 负责。
"""

import sys
from pathlib import Path


def _bundle_root() -> Path:
    """冻结包取解包根目录；源码运行取仓库根目录（ui 的上一级）。"""
    if getattr(sys, "frozen", False) and getattr(sys, "_MEIPASS", None):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


UI_DIR = _bundle_root() / "ui"
BA_ASSETS_DIR = UI_DIR / "assets" / "ba"
