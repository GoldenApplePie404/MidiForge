# -*- mode: python ; coding: utf-8 -*-
"""MidiForge PyInstaller 打包配置（Windows / onedir / 无控制台）。

产物：dist/MidiForge/MidiForge.exe + _internal/。
可写目录 config/、plugins/、examples/ 不放进包内，由 scripts/build_exe.py
从仓库白名单拷贝到 exe 同级，供用户改插件与配置。
"""

from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve()
ASSET_DIR = ROOT / "ui" / "assets" / "ba"

# 动态加载 : 插件经 spec_from_file_location 从外部 plugins/ 加载，宿主静态分析看不到
# 插件依赖；mido 用 importlib 导后端，pyserial 的 serial_for_url 动态导 urlhandler。
hiddenimports = [
    "mido.backends.rtmidi",
    "rtmidi",
    "serial",
    "serial.tools.list_ports",
    "serial.tools.list_ports_windows",
    *collect_submodules("serial.urlhandler"),
    "numpy",
    "wave",  # 仅外部插件 practice2/_sound.py、pad_sentry/_synth.py 使用，需显式收集
    "struct",  # 仅外部插件 pad_sentry/_synth.py 使用
    "sounddevice",
    "pygame",
    "keyboard",
    "PyQt6.QtSvg",  # SVG 图标 / 勾选框所需的 imageformats、iconengines 插件
    "PyQt6.QtWebEngineWidgets",  # practice 插件五线谱（宿主源码无静态引用）
    "PyQt6.QtWebEngineCore",
    "PyQt6.QtWebChannel",
]

a = Analysis(
    ["app.py"],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[(str(ASSET_DIR), "ui/assets/ba")],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "_pytest", "pytestqt", "tkinter"],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MidiForge",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ASSET_DIR / "midiforge.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="MidiForge",
)
