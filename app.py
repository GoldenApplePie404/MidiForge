import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

import api
from ui import style_qss as QSS
from ui.main_window import MainWindow

def _app_root() -> Path:
    """应用根目录：冻结（PyInstaller）时取 exe 所在目录，源码运行时取仓库根。

    打包后 config/、plugins/、examples/ 与 exe 同级分发，保证可写、可增删插件。
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


APP_ROOT = _app_root()
BINDINGS_PATH = APP_ROOT / "config" / "bindings.json"
PLUGIN_DIRS = [
    APP_ROOT / "plugins",
    APP_ROOT / "examples",  # 内置示例插件
]


def create_binding_config_path(path: Path) -> None:
    """确保默认绑定配置文件存在（空配置）。"""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{"version": 1, "bindings": []}', encoding="utf-8")


def main() -> int:
    create_binding_config_path(BINDINGS_PATH)
    app = api.create_app(bindings_path=str(BINDINGS_PATH))
    # QtWebEngine 需要这个 flag 在 QApplication 之前设置
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    qapp = QApplication(sys.argv)
    qapp.setStyleSheet(QSS.GLOBAL_QSS)
    win = MainWindow(app=app, plugins_dirs=[str(p) for p in PLUGIN_DIRS])
    win.show()
    return qapp.exec()


if __name__ == "__main__":
    raise SystemExit(main())