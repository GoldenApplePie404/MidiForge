"""MidiForge Windows 打包脚本（PyInstaller onedir）。

用法（在仓库根目录执行，使用项目虚拟环境解释器）：
    .venv\\Scripts\\python scripts\\build_exe.py

流程：
    1. 调 PyInstaller 按 MidiForge.spec 构建 dist/MidiForge/（exe + _internal/）
    2. 白名单拷贝外部可写目录 plugins/、examples/ 到 exe 同级，
       剔除 __pycache__、*.pyc、practice2/sounds、synth/config.json 等运行时产物
    3. 写入发版默认配置（空绑定模板，不带个人配置）
    4. 后续步骤见对应阶段
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT / "dist"
APP_DIR = DIST_DIR / "MidiForge"
EXE_NAME = "MidiForge.exe"
EXE_PATH = APP_DIR / EXE_NAME
ZIP_PATH = DIST_DIR / "MidiForge-Windows-x64.zip"

# 外部目录拷贝时排除的目录名 / 运行时文件
EXCLUDED_DIR_NAMES = {"__pycache__", ".pytest_cache", "samples_backup"}
EMPTY_BINDINGS = '{"version": 1, "bindings": []}'


def remove_tree(path: Path) -> None:
    """逐文件删除目录（不经过回收站，只读文件先改权限）。"""
    if not path.exists():
        return
    for dirpath, dirnames, filenames in os.walk(path, topdown=False):
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            try:
                os.chmod(fp, stat.S_IWRITE)
                os.remove(fp)
            except FileNotFoundError:
                pass
        for dn in dirnames:
            try:
                os.rmdir(os.path.join(dirpath, dn))
            except OSError:
                pass
    try:
        os.rmdir(path)
    except OSError:
        shutil.rmtree(path, ignore_errors=True)


def _ignore_external(dirpath: str, names: list[str]) -> set[str]:
    """copytree 过滤：跳过缓存、运行时状态与可再生音色缓存。"""
    p = Path(dirpath)
    ignored = {n for n in names if n in EXCLUDED_DIR_NAMES or n.endswith(".pyc")}
    if p.name == "practice2" and "sounds" in names:
        ignored.add("sounds")
    if p.name == "synth" and "config.json" in names:
        ignored.add("config.json")
    return ignored


def copy_external(root: Path) -> None:
    """把可写外部目录白名单拷贝到 exe 同级。"""
    for src_name in ("plugins", "examples"):
        src = ROOT / src_name
        dst = root / src_name
        if dst.exists():
            remove_tree(dst)
        shutil.copytree(src, dst, ignore=_ignore_external)


def write_default_config(root: Path) -> None:
    """写入发版默认配置：仅空绑定模板；不带 plugins.json / audio.json / fl.json。

    plugins.json 缺失时宿主默认启用全部插件（8 个内置 + examples 示例插件）。
    """
    cfg = root / "config"
    cfg.mkdir(parents=True, exist_ok=True)
    for stale in ("plugins.json", "audio.json"):
        f = cfg / stale
        if f.exists():
            os.remove(f)
    (cfg / "bindings.json").write_text(EMPTY_BINDINGS, encoding="utf-8")


def run_pyinstaller() -> None:
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "MidiForge.spec"]
    print("[build] " + " ".join(cmd))
    res = subprocess.run(cmd, cwd=ROOT)
    if res.returncode != 0:
        raise SystemExit(f"[error] PyInstaller 失败，退出码 {res.returncode}")


def dir_stats(path: Path) -> tuple[int, int]:
    """返回 (文件数, 总字节数)。"""
    files = 0
    size = 0
    for dp, _dn, fns in os.walk(path):
        for fn in fns:
            files += 1
            try:
                size += os.path.getsize(os.path.join(dp, fn))
            except OSError:
                pass
    return files, size


def main() -> int:
    ap = argparse.ArgumentParser(description="构建 MidiForge Windows 便携包")
    ap.add_argument("--skip-build", action="store_true",
                    help="跳过 PyInstaller 重建，只重新组装外部目录与配置")
    args = ap.parse_args()

    t0 = time.time()
    if not args.skip_build:
        remove_tree(APP_DIR)
        run_pyinstaller()
    if not EXE_PATH.exists():
        raise SystemExit(f"[error] 未找到 {EXE_PATH}，请先完整构建")

    copy_external(APP_DIR)
    write_default_config(APP_DIR)

    files, size = dir_stats(APP_DIR)
    print(f"[ok] 组装完成: {APP_DIR} ({files} 个文件, {size / 1048576:.1f} MB, "
          f"耗时 {time.time() - t0:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
