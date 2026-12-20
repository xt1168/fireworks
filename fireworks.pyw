# -*- coding: utf-8 -*-
"""
桌面烟花 · Qt 真透明 + 余晖拖尾版
全屏 / 无边框 / 置顶 / 鼠标穿透（不挡点图标）
退出：托盘图标右键 → 退出
演示：fireworks_qt.pyw 6   （6 秒自动退出）
"""
import sys
import math
import random
import colorsys

from PyQt5.QtCore import Qt, QTimer, QPointF, QRectF
from PyQt5.QtGui import (QPainter, QColor, QIcon, QPixmap, QBrush,
                         QPen, QImage)
from PyQt5.QtWidgets import (QApplication, QWidget, QSystemTrayIcon,
                             QMenu, QAction)

FPS = 33
POOL_LIMIT = 2600
DECAY = 224          # 每帧残留强度，越小尾巴越短


def hsv(h, s, v, a=255):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)),
                                  max(0.0, min(1.0, v)))
    return QColor(int(r * 255), int(g * 255), int(b * 255), int(a))


class P(object):
    __slots__ = ('x', 'y', 'vx', 'vy', 'life', 'maxlife',
                 'h', 's', 'v', 'size', 'grav', 'drag', 'tw')

    def __init__(self, x, y, vx, vy, h, s, v, life, size,
                 grav=0.075, drag=0.972, tw=0.0):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.h, self.s, self.v = h, s, v
        self.life, self.maxlife = life, life
        self.size = size
        self.grav, self.drag = grav, drag
        self.tw = tw


PALETTE = [0.00, 0.03, 0.07, 0.11, 0.50, 0.58, 0.72, 0.83, 0.95]


class Sky(QWidget):
    def __init__(self, w, h):
        super().__init__()
        self.W, self.H = w, h
        self.parts = []
        self.flashes = []
        self.pending = []
        self.frame = 0
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                            | Qt.Tool | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setGeometry(0, 0, w, h)
        self.showFullScreen()
        self.dpr = self.devicePixelRatioF() or 1.0
        self.buf = QImage(int(w * self.dpr), int(h * self.dpr),
                          QImage.Format_ARGB32_Premultiplied)
        self.buf.setDevicePixelRatio(self.dpr)
        self.buf.fill(Qt.transparent)

    # ---------- 生成 ----------
    def explode(self, x, y, scale=1.0, pi=None):
        base = PALETTE[pi] if pi is not None else random.choice(PALETTE)
        n = int(random.randint(260, 340) * scale)
        sp0 = random.uniform(8.5, 11.5) * scale * (self.H / 1000.0)
        kind = random.random()
        for _ in range(n):
            u = random.uniform(-1, 1)
            th = random.uniform(0, math.tau)
            rxy = math.sqrt(max(0.0, 1 - u * u))
            dx, dy = rxy * math.cos(th), rxy * math.sin(th) * 0.92
            if kind < 0.62:
                sp = sp0 * (0.45 + 0.55 * random.random())
            elif kind < 0.85:
                sp = sp0 * (1.0 if random.random() < 0.72 else 0.45)
            else:
                sp = sp0 * random.uniform(0.22, 0.65)
            self.parts.append(P(
                x, y, dx * sp, dy * sp,
                (base + random.uniform(-0.045, 0.045)) % 1.0,
                random.uniform(0.32, 0.95), random.uniform(0.92, 1.0),
                random.randint(64, 104), random.uniform(2.0, 3.6),
                grav=0.098 if kind >= 0.85 else 0.078,
                drag=0.963 if kind >= 0.85 else 0.970,
                tw=random.random() if random.random() < 0.3 else 0.0))
        for _ in range(int(12 * scale)):
            a = random.uniform(0, math.tau)
            sp = sp0 * random.uniform(0.04, 0.18)
            self.parts.append(P(x, y, math.cos(a) * sp, math.sin(a) * sp,
                                base, 0.04, 1.0, random.randint(14, 24),
                                random.uniform(1.2, 2.2), grav=0.04, drag=0.95))
        self.flashes.append([x, y, 1.6, 6, 6, hsv(base, 0.06, 1.0)])

    def launch(self, x=None, y=None, scale=1.0):
        if x is None:
            x = random.uniform(self.W * 0.12, self.W * 0.88)
        ty = y if y is not None else random.uniform(self.H * 0.13, self.H * 0.45)
        self.pending.append([x, self.H + 20, ty, scale])

    # ---------- 步进 ----------
    def step(self):
        self.frame += 1

        keep = []
        for s in self.pending:
            s[1] -= 22 * (self.H / 1000.0)
            if s[1] <= s[2]:
                self.explode(s[0], s[1], s[3])
                self.flashes.append([s[0], s[1], 1.2, 5, 5, QColor(255, 252, 240)])
            else:
                keep.append(s)
        self.pending[:] = keep

        alive = []
        for p in self.parts:
            p.vy += p.grav
            p.vx *= p.drag
            p.vy *= p.drag
            p.x += p.vx
            p.y += p.vy
            p.life -= 1
            if p.life > 0 and -300 < p.x < self.W + 300 and -300 < p.y < self.H + 300:
                alive.append(p)
        self.parts[:] = alive[:POOL_LIMIT]

        for f in self.flashes:
            f[3] -= 1
        self.flashes[:] = [f for f in self.flashes if f[3] > 0]

        # 余晖衰减
        q = QPainter(self.buf)
        q.setCompositionMode(QPainter.CompositionMode_DestinationIn)
        q.fillRect(QRectF(0, 0, self.W, self.H), QColor(0, 0, 0, DECAY))
        q.end()

        # 画新粒子
        q = QPainter(self.buf)
        q.setRenderHint(QPainter.Antialiasing, True)
        q.setPen(Qt.NoPen)
        for p in self.parts:
            t = p.life / float(p.maxlife)
            if t <= 0:
                continue
            v = p.v * (0.30 + 0.70 * t)
            if p.tw:
                v *= (0.55 + 0.75 * abs(math.sin(self.frame * 0.5 + p.tw * 21)))
            a = int(255 * (0.30 + 0.70 * t))
            r = p.size * (0.35 + 0.65 * t)
            q.setBrush(QBrush(hsv(p.h, p.s * 0.5, v, int(a * 0.10))))
            q.drawEllipse(QPointF(p.x, p.y), r * 2.6, r * 2.6)
            q.setBrush(QBrush(hsv(p.h, p.s * 0.75, v, int(a * 0.40))))
            q.drawEllipse(QPointF(p.x, p.y), r * 1.5, r * 1.5)
            q.setBrush(QBrush(hsv(p.h, p.s, v, a)))
            q.drawEllipse(QPointF(p.x, p.y), r, r)
            q.setBrush(QBrush(QColor(255, 255, 255, int(a * 0.30))))
            q.drawEllipse(QPointF(p.x, p.y), r * 0.40, r * 0.40)

        for f in self.flashes:
            t = f[3] / float(f[4])
            rr = f[2] * (1 - t) + 3
            c = QColor(f[5])
            c.setAlpha(int(180 * t))
            q.setBrush(QBrush(c))
            q.drawEllipse(QPointF(f[0], f[1]), rr, rr)
        q.end()

        self.update()

    def paintEvent(self, ev):
        q = QPainter(self)
        q.drawImage(0, 0, self.buf)


class App(object):
    def __init__(self, demo=0):
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        scr = self.app.primaryScreen().geometry()
        self.sky = Sky(scr.width(), scr.height())
        self.sky.launch(scale=1.0)
        self.sky.launch(scale=0.9)

        self.t1 = QTimer()
        self.t1.timeout.connect(self.sky.step)
        self.t1.start(int(1000 / FPS))

        self.t2 = QTimer()
        self.t2.timeout.connect(self.auto)
        self.t2.start(360)

        self.t3 = QTimer()
        self.t3.timeout.connect(self.quick)
        self.t3.start(900)

        self.tray = self.make_tray()
        if demo:
            QTimer.singleShot(demo * 1000, self.app.quit)

    def auto(self):
        self.sky.launch(scale=random.uniform(0.95, 1.25))
        self.t2.start(random.randint(360, 760))

    def quick(self):
        if random.random() < 0.5:
            self.sky.explode(random.uniform(self.sky.W * 0.12, self.sky.W * 0.88),
                             random.uniform(self.sky.H * 0.15, self.sky.H * 0.48),
                             random.uniform(0.62, 0.9))

    def make_tray(self):
        pm = QPixmap(64, 64)
        pm.fill(Qt.transparent)
        q = QPainter(pm)
        q.setRenderHint(QPainter.Antialiasing)
        q.setPen(Qt.NoPen)
        for dx, dy, rr, cc in [(32, 16, 7, 0.09), (16, 36, 5, 0.55),
                               (48, 36, 5, 0.95), (32, 48, 4, 0.02)]:
            q.setBrush(QBrush(hsv(cc, 0.9, 1.0)))
            q.drawEllipse(QPointF(dx, dy), rr, rr)
        q.end()
        tray = QSystemTrayIcon(QIcon(pm))
        tray.setToolTip('桌面烟花 · 右键退出')
        m = QMenu()
        a1 = QAction('再放一朵', m)
        a1.triggered.connect(lambda: self.sky.launch(scale=1.25))
        a2 = QAction('退出', m)
        a2.triggered.connect(self.app.quit)
        m.addAction(a1)
        m.addSeparator()
        m.addAction(a2)
        tray.setContextMenu(m)
        tray.show()
        return tray

    def run(self):
        return self.app.exec_()


if __name__ == '__main__':
    demo = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    sys.exit(App(demo).run())
