"""MidiForge Windows 打包脚本（PyInstaller onedir）。

用法（在仓库根目录执行，使用项目虚拟环境解释器）：
    .venv\\Scripts\\python scripts\\build_exe.py

流程：
    1. 调 PyInstaller 按 MidiForge.spec 构建 dist/MidiForge/（exe + _internal/）
    2. 白名单拷贝外部可写目录 plugins/、examples/ 到 exe 同级，
       剔除 __pycache__、*.pyc、practice2/sounds、synth/config.json 等运行时产物
    3. 写入发版默认配置（空绑定模板，不带个人配置）
    4. 离屏自检（--smoke-json），校验冻结根、内置资源、全部插件面板与关键依赖
    5. 打 zip 并写 SHA256 校验文件
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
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
    if p.name == "sysex_editor" and "data" in names:
        ignored.add("data")  # 抓包配置属运行时生成（gitignore），不带默认值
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


def run_smoke(root: Path, timeout: int = 300) -> dict:
    """离屏启动冻结程序做自检，任一插件面板失败或依赖探针异常即抛错。"""
    report = Path(tempfile.gettempdir()) / f"midiforge_smoke_{os.getpid()}.json"
    if report.exists():
        report.unlink()
    env = dict(os.environ)
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu --no-sandbox"
    t0 = time.time()
    print("[smoke] 离屏启动自检中 ...")
    try:
        res = subprocess.run([str(root / EXE_NAME), "--smoke-json", str(report)],
                             env=env, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise SystemExit(f"[error] 自检超时（{timeout}s）")
    if res.returncode != 0:
        raise SystemExit(f"[error] 自检进程退出码 {res.returncode}")
    if not report.exists():
        raise SystemExit("[error] 自检未产出报告文件（程序可能崩溃，检查 logs/crash.log）")
    data = json.loads(report.read_text(encoding="utf-8"))
    report.unlink(missing_ok=True)

    problems = []
    if not data.get("frozen"):
        problems.append("未处于冻结模式")
    if not data.get("title_logo"):
        problems.append("内置标题 logo 缺失")
    if data.get("icons", 0) < 19:
        problems.append(f"内置图标不足: {data.get('icons')}")
    for mod, val in data.get("probes", {}).items():
        if isinstance(val, str) and val != "ok":
            problems.append(f"依赖探针 {mod}: {val}")
    plugins = data.get("plugins", [])
    for p in plugins:
        if not p.get("panel_ok"):
            problems.append(f"插件 {p.get('name')}: enabled={p.get('enabled')} error={p.get('error')}")

    print(f"[smoke] 插件 {len(plugins)} 个: " + ", ".join(
        f"{p['name']}:{'OK' if p['panel_ok'] else 'FAIL'}" for p in plugins))
    print(f"[smoke] 依赖探针: " + ", ".join(
        f"{k}={'ok' if v == 'ok' else ('list' if isinstance(v, list) else v)}"
        for k, v in data.get("probes", {}).items()))
    print(f"[smoke] 耗时 {time.time() - t0:.1f}s")
    if problems:
        crash = root / "logs" / "crash.log"
        if crash.exists():
            problems.append("crash.log:\n" + crash.read_text(encoding="utf-8", errors="replace")[-2000:])
        raise SystemExit("[error] 自检未通过:\n  - " + "\n  - ".join(problems))
    return data


def make_zip(root: Path, zip_path: Path) -> None:
    """把 dist/MidiForge 打成 zip（顶层目录名固定 MidiForge，解压即得便携目录）。"""
    if zip_path.exists():
        os.remove(zip_path)
    print(f"[zip] 压缩 {root.name} → {zip_path.name} ...")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for dp, dirnames, fns in os.walk(root):
            dirnames[:] = [d for d in dirnames
                           if d not in ("__pycache__", "logs", "sounds", "samples_backup")]
            for fn in fns:
                if fn.endswith(".pyc") or fn == "crash.log":
                    continue
                fp = Path(dp) / fn
                arcname = Path(root.name) / fp.relative_to(root)
                zf.write(fp, arcname.as_posix())


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description="构建 MidiForge Windows 便携包")
    ap.add_argument("--skip-build", action="store_true",
                    help="跳过 PyInstaller 重建，只重新组装外部目录与配置")
    ap.add_argument("--no-smoke", action="store_true", help="跳过离屏自检")
    ap.add_argument("--no-zip", action="store_true", help="不生成 zip 与校验文件")
    args = ap.parse_args()

    t0 = time.time()
    if not args.skip_build:
        remove_tree(APP_DIR)
        run_pyinstaller()
    if not EXE_PATH.exists():
        raise SystemExit(f"[error] 未找到 {EXE_PATH}，请先完整构建")

    copy_external(APP_DIR)
    write_default_config(APP_DIR)

    if not args.no_smoke:
        run_smoke(APP_DIR)
        # 自检运行会改写插件运行时配置（如 synth/config.json、serial_bridge 状态），
        # 重新组装一次，保证 dist 与 zip 都是干净的发版初始状态
        copy_external(APP_DIR)
        write_default_config(APP_DIR)

    files, size = dir_stats(APP_DIR)
    print(f"[ok] 组装完成: {APP_DIR} ({files} 个文件, {size / 1048576:.1f} MB, "
          f"耗时 {time.time() - t0:.1f}s)")

    if not args.no_zip:
        make_zip(APP_DIR, ZIP_PATH)
        digest = sha256_file(ZIP_PATH)
        checksum = ZIP_PATH.with_name(ZIP_PATH.name + ".sha256")
        checksum.write_text(f"{digest}  {ZIP_PATH.name}\n", encoding="utf-8")
        zip_mb = ZIP_PATH.stat().st_size / 1048576
        print(f"[ok] zip: {ZIP_PATH} ({zip_mb:.1f} MB)")
        print(f"[ok] SHA256: {digest}")
        print(f"[ok] 校验文件: {checksum}")
    print(f"[done] 总耗时 {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
