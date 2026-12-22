import os
import sys
import time
import traceback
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


def _setup_frozen_runtime() -> None:
    """冻结（无控制台）模式兜底：补齐标准流，未捕获异常写入 logs/crash.log。"""
    if not getattr(sys, "frozen", False):
        return
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")

    def _write_crash(header: str, exc_type, exc, tb) -> None:
        try:
            log_dir = APP_ROOT / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            with open(log_dir / "crash.log", "a", encoding="utf-8") as f:
                f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {header}\n")
                traceback.print_exception(exc_type, exc, tb, file=f)
        except Exception:
            pass  # 记录失败不能反过来影响退出

    def _excepthook(exc_type, exc, tb) -> None:
        _write_crash("未捕获异常", exc_type, exc, tb)

    def _thread_excepthook(args) -> None:
        _write_crash(f"线程 {getattr(args.thread, 'name', '?')} 未捕获异常",
                     args.exc_type, args.exc_value, args.exc_traceback)

    sys.excepthook = _excepthook
    import threading
    threading.excepthook = _thread_excepthook


def main() -> int:
    _setup_frozen_runtime()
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