"""由原创徽章源图生成 MidiForge 应用图标（多尺寸 .ico + 256px 预览 PNG）。

用法：
    .venv\\Scripts\\python scripts\\make_icon.py

流程：
    1. 读取 ui/assets/ba/midiforge-source.png（白底圆形徽章原图）
    2. 从画布四边泛洪去掉连通白底，边缘像素按混白比例还原 alpha 与真彩，
       避免深色任务栏 / 深色标题栏下出现白边
    3. 按内容外接框裁成正方形（四周留 2% 空白）
    4. 逐级减半缩放生成 7 个尺寸，手写 ICO 容器并导出 256px 留档图
输出：
    ui/assets/ba/midiforge.ico      多尺寸应用图标（exe 与窗口共用）
    ui/assets/ba/midiforge-app.png  256px 预览图（仅作设计留档）
"""

from __future__ import annotations

import struct
from collections import deque
from pathlib import Path

import numpy as np
from PyQt6.QtCore import QBuffer, QIODevice, Qt
from PyQt6.QtGui import QImage

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "ui" / "assets" / "ba"
SRC_PATH = OUT_DIR / "midiforge-source.png"
ICO_PATH = OUT_DIR / "midiforge.ico"
PNG_PATH = OUT_DIR / "midiforge-app.png"
SIZES = (16, 24, 32, 48, 64, 128, 256)
MARGIN = 0.02          # 内容外接框四周留白比例
WHITE_MIN = 246        # 判定纯白背景的最低通道阈值
WHITE_DIFF = 10        # 白底允许的通道差（排除带色像素）
REF_MIN = 190          # 徽章边缘底色最低通道基准（#C2D0FD / #BAC6FC）


def load_rgba(path: Path) -> np.ndarray:
    """读取源图为 HxWx4 的 BGRA 字节数组。"""
    img = QImage(str(path)).convertToFormat(QImage.Format.Format_ARGB32)
    if img.isNull():
        raise SystemExit(f"[error] 无法读取源图: {path}")
    w, h = img.width(), img.height()
    ptr = img.bits()
    ptr.setsize(w * h * 4)
    return np.frombuffer(ptr, dtype=np.uint8).reshape(h, w, 4).copy()


def cutout_badge(arr: np.ndarray) -> np.ndarray:
    """泛洪去掉与画布四边连通的白色背景，边缘做反混合还原 alpha 与真彩。"""
    h, w, _ = arr.shape
    rgb = arr[..., :3].astype(np.float32)
    minc = rgb.min(axis=2)
    near_white = (minc >= WHITE_MIN) & ((rgb.max(axis=2) - minc) <= WHITE_DIFF)

    # 从画布四边泛洪：只吃掉外部白底，徽章内部的高光与白字不受影响
    bg = np.zeros((h, w), dtype=bool)
    dq: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            if near_white[y, x] and not bg[y, x]:
                bg[y, x] = True
                dq.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if near_white[y, x] and not bg[y, x]:
                bg[y, x] = True
                dq.append((y, x))
    while dq:
        y, x = dq.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and near_white[ny, nx] and not bg[ny, nx]:
                bg[ny, nx] = True
                dq.append((ny, nx))
    if bg.all():
        raise SystemExit("[error] 源图没有可识别的前景内容")

    # 紧贴背景的 2px 过渡带：按与白色混合的比例还原 alpha，并反算原始颜色
    grown = np.zeros_like(bg)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        shifted = np.zeros_like(bg)
        if dy == 1:
            shifted[1:, :] = bg[:-1, :]
        elif dy == -1:
            shifted[:-1, :] = bg[1:, :]
        elif dx == 1:
            shifted[:, 1:] = bg[:, :-1]
        else:
            shifted[:, :-1] = bg[:, 1:]
        grown |= shifted
    nxt = grown.copy()
    nxt[1:, :] |= grown[:-1, :]
    nxt[:-1, :] |= grown[1:, :]
    nxt[:, 1:] |= grown[:, :-1]
    nxt[:, :-1] |= grown[:, 1:]
    band = nxt & ~bg

    alpha = np.full((h, w), 255.0, dtype=np.float32)
    alpha[bg] = 0.0
    frac = np.clip((255.0 - minc) / (255.0 - REF_MIN), 0.0, 1.0)
    alpha[band] = frac[band] * 255.0

    out = arr.copy()
    band_idx = band & (frac > 0.04)
    f = frac[band_idx][:, None]
    orig = (rgb[band_idx] - (1.0 - f) * 255.0) / f
    out[band_idx, :3] = np.clip(orig, 0, 255).astype(np.uint8)
    out[..., 3] = np.clip(alpha, 0, 255).astype(np.uint8)
    return out


def square_crop(arr: np.ndarray) -> np.ndarray:
    """按非透明像素的外接框裁成正方形，四周留 MARGIN 空白。"""
    ys, xs = np.nonzero(arr[..., 3] > 8)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    side = int(round(max(x1 - x0, y1 - y0) * (1 + 2 * MARGIN)))
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    left, top = int(round(cx - side / 2.0)), int(round(cy - side / 2.0))
    canvas = np.zeros((side, side, 4), dtype=np.uint8)
    sx0, sy0 = max(0, -left), max(0, -top)
    dx0, dy0 = max(0, left), max(0, top)
    cw = min(arr.shape[1] - sx0, side - dx0)
    ch = min(arr.shape[0] - sy0, side - dy0)
    canvas[dy0:dy0 + ch, dx0:dx0 + cw] = arr[sy0:sy0 + ch, sx0:sx0 + cw]
    return canvas


def to_qimage(arr: np.ndarray) -> QImage:
    h, w, _ = arr.shape
    return QImage(arr.tobytes(), w, h, w * 4, QImage.Format.Format_ARGB32).copy()


def downscale(img: QImage, size: int) -> QImage:
    """逐级减半再收敛到目标尺寸，避免一次性大比例缩放的锯齿与振铃。"""
    cur = img
    while cur.width() >= size * 2:
        cur = cur.scaled(cur.width() // 2, cur.height() // 2,
                         Qt.AspectRatioMode.IgnoreAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
    return cur.scaled(size, size, Qt.AspectRatioMode.IgnoreAspectRatio,
                      Qt.TransformationMode.SmoothTransformation)


def png_bytes(img: QImage) -> bytes:
    """QImage → PNG 字节流（用于嵌入 ICO）。"""
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


def write_ico(images: dict[int, bytes], path: Path) -> None:
    """手写 ICO 容器：每个尺寸一条 PNG 记录（Vista+ 支持 PNG 压缩图标）。"""
    count = len(images)
    header = struct.pack("<HHH", 0, 1, count)
    entries = []
    offset = 6 + 16 * count
    for size in sorted(images):
        data = images[size]
        w = 0 if size >= 256 else size
        h = 0 if size >= 256 else size
        entries.append(struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(data), offset))
        offset += len(data)
    with open(path, "wb") as f:
        f.write(header)
        for e in entries:
            f.write(e)
        for size in sorted(images):
            f.write(images[size])


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not SRC_PATH.exists():
        raise SystemExit(f"[error] 未找到源图: {SRC_PATH}")
    master = to_qimage(square_crop(cutout_badge(load_rgba(SRC_PATH))))
    rendered = {size: downscale(master, size) for size in SIZES}
    write_ico({size: png_bytes(img) for size, img in rendered.items()}, ICO_PATH)
    rendered[256].save(str(PNG_PATH), "PNG")
    print(f"[ok] source {SRC_PATH.name} -> crop {master.width()}x{master.height()}")
    print(f"[ok] {ICO_PATH} ({ICO_PATH.stat().st_size} bytes, {len(SIZES)} sizes)")
    print(f"[ok] {PNG_PATH} ({PNG_PATH.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
