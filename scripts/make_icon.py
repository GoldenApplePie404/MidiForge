"""生成 MidiForge 应用图标（多尺寸 .ico + 256px 预览 PNG）。

用法：
    .venv\\Scripts\\python scripts\\make_icon.py

图形语言沿用标题标志里的四角星 + 轨道环，配 BA 藏青底板、青蓝渐变、短黄线，
保证 16px 小尺寸仍可辨认。输出：
    ui/assets/ba/midiforge.ico      多尺寸应用图标（exe 与窗口共用）
    ui/assets/ba/midiforge-app.png  256px 预览图（仅作设计留档）
"""

from __future__ import annotations

import math
import struct
from pathlib import Path

from PyQt6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "ui" / "assets" / "ba"
ICO_PATH = OUT_DIR / "midiforge.ico"
PNG_PATH = OUT_DIR / "midiforge-app.png"
SIZES = (16, 24, 32, 48, 64, 128, 256)


def star_polygon(cx: float, cy: float, r: float, waist: float) -> QPolygonF:
    """四角星：上下左右四尖 + 四个内凹腰点。"""
    return QPolygonF([
        QPointF(cx, cy - r), QPointF(cx + waist, cy - waist),
        QPointF(cx + r, cy), QPointF(cx + waist, cy + waist),
        QPointF(cx, cy + r), QPointF(cx - waist, cy + waist),
        QPointF(cx - r, cy), QPointF(cx - waist, cy - waist),
    ])


def render_icon(size: int) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    s = float(size)

    # 藏青圆角底板（斜向渐变 + 高光边）
    m = s * 0.045
    plate = QRectF(m, m, s - 2 * m, s - 2 * m)
    path = QPainterPath()
    path.addRoundedRect(plate, s * 0.21, s * 0.21)
    grad = QLinearGradient(plate.topLeft(), plate.bottomRight())
    grad.setColorAt(0.0, QColor("#3B6CA6"))
    grad.setColorAt(0.55, QColor("#2D4C72"))
    grad.setColorAt(1.0, QColor("#243D5C"))
    p.fillPath(path, grad)
    p.setPen(QPen(QColor(114, 218, 255, 200), max(1.0, s * 0.022)))
    p.drawPath(path)

    # 轨道环（倾斜椭圆）
    p.save()
    p.translate(s * 0.5, s * 0.48)
    p.rotate(-24)
    ring = QRectF(-s * 0.35, -s * 0.155, s * 0.70, s * 0.31)
    ring_pen = QPen(QColor(255, 255, 255, 215), max(1.2, s * 0.045))
    p.setPen(ring_pen)
    p.drawEllipse(ring)
    p.restore()

    # 四角星主徽：白到青蓝渐变
    star = star_polygon(s * 0.5, s * 0.48, s * 0.285, s * 0.062)
    sg = QLinearGradient(s * 0.3, s * 0.2, s * 0.7, s * 0.78)
    sg.setColorAt(0.0, QColor("#FFFFFF"))
    sg.setColorAt(0.5, QColor("#B9F0FF"))
    sg.setColorAt(1.0, QColor("#4FC8F5"))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(sg)
    p.drawPolygon(star)

    # 左下短黄线 + 右下浅蓝小三角（BA 版面记号）
    y_bar = QRectF(s * 0.20, s * 0.783, s * 0.19, s * 0.038)
    p.setBrush(QColor("#FFD340"))
    p.drawRoundedRect(y_bar, s * 0.012, s * 0.012)
    tri = QPolygonF([
        QPointF(s * 0.735, s * 0.822),
        QPointF(s * 0.822, s * 0.735),
        QPointF(s * 0.822, s * 0.822),
    ])
    p.setBrush(QColor(234, 244, 255, 210))
    p.drawPolygon(tri)
    p.end()
    return img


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
    rendered = {size: render_icon(size) for size in SIZES}
    write_ico({size: png_bytes(img) for size, img in rendered.items()}, ICO_PATH)
    rendered[256].save(str(PNG_PATH), "PNG")
    print(f"[ok] {ICO_PATH} ({ICO_PATH.stat().st_size} bytes, {len(SIZES)} sizes)")
    print(f"[ok] {PNG_PATH} ({PNG_PATH.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
