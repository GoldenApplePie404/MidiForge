import os
import sys
import time
import traceback
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

import api
from ui import style_qss as QSS
from ui.main_window import MainWindow
from ui.resources import BA_ASSETS_DIR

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


def _smoke_json_path() -> str | None:
    """诊断开关：命令行带 --smoke-json <路径> 时写自检结果并自动退出。"""
    argv = sys.argv
    if "--smoke-json" in argv:
        idx = argv.index("--smoke-json")
        if idx + 1 < len(argv):
            return argv[idx + 1]
    return None


def _smoke_report(win) -> dict:
    """收集插件加载状态与关键依赖/资源探针，供打包后冒烟验证。"""
    import importlib

    from PyQt6.QtWidgets import QLabel

    from ui.resources import BA_ASSETS_DIR

    plugins = []
    for item in win.plugin_host.items:
        name = item["name"]
        widget = win.plugin_tabs._name_widget.get(name)
        text = widget.text() if isinstance(widget, QLabel) else ""
        error = item.get("error") or (text if "加载失败" in text else None)
        plugins.append({
            "name": name,
            "enabled": bool(item.get("enabled")),
            "error": error,
            "widget": type(widget).__name__ if widget is not None else None,
            "panel_ok": bool(item.get("enabled")) and error is None
                        and win.plugin_tabs.indexOf(widget) >= 0,
        })

    probes = {}
    for mod in ("mido", "rtmidi", "keyboard", "pygame", "numpy", "sounddevice",
                "serial", "serial.tools.list_ports",
                "PyQt6.QtWebEngineWidgets"):
        try:
            importlib.import_module(mod)
            probes[mod] = "ok"
        except Exception as exc:
            probes[mod] = f"{type(exc).__name__}: {exc}"
    try:
        probes["midi_inputs"] = win.app.engine.list_inputs()
        probes["midi_outputs"] = win.app.engine.list_outputs()
    except Exception as exc:
        probes["midi_ports"] = f"{type(exc).__name__}: {exc}"

    return {
        "frozen": bool(getattr(sys, "frozen", False)),
        "executable": sys.executable,
        "app_root": str(APP_ROOT),
        "title_logo": (BA_ASSETS_DIR / "midiforge-title.png").exists(),
        "icons": len(list((BA_ASSETS_DIR / "icons").glob("*.svg"))),
        "plugins": plugins,
        "probes": probes,
    }


def _write_smoke_report(win, out_path: str) -> None:
    import json

    try:
        data = _smoke_report(win)
    except Exception as exc:
        data = {"error": f"{type(exc).__name__}: {exc}"}
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    _setup_frozen_runtime()
    create_binding_config_path(BINDINGS_PATH)
    app = api.create_app(bindings_path=str(BINDINGS_PATH))
    # QtWebEngine 需要这个 flag 在 QApplication 之前设置
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    qapp = QApplication(sys.argv)
    qapp.setStyleSheet(QSS.GLOBAL_QSS)
    app_icon = BA_ASSETS_DIR / "midiforge.ico"
    if app_icon.exists():
        qapp.setWindowIcon(QIcon(str(app_icon)))
    win = MainWindow(app=app, plugins_dirs=[str(p) for p in PLUGIN_DIRS])
    win.show()
    smoke_out = _smoke_json_path()
    if smoke_out:
        # 等插件面板与 WebEngine 初始化完成后写自检结果并退出（打包冒烟专用）
        def _finish_smoke() -> None:
            _write_smoke_report(win, smoke_out)
            qapp.quit()

        QTimer.singleShot(3000, _finish_smoke)
    return qapp.exec()


if __name__ == "__main__":
    raise SystemExit(main())