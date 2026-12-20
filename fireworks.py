# -*- coding: utf-8 -*-
"""
桌面烟花 · 全屏透明置顶
直接双击运行；ESC 退出；鼠标左键点击可在该处放一朵。
"""
import tkinter as tk
import random
import math
import colorsys
import sys

KEY = '#010101'          # 透明键控色（不会出现在画面里）
POOL_SIZE = 1400
FPS_MS = 24

root = tk.Tk()
SW = root.winfo_screenwidth()
SH = root.winfo_screenheight()
root.overrideredirect(True)
root.attributes('-topmost', True)
try:
    root.attributes('-transparentcolor', KEY)
except Exception:
    pass
root.geometry('%dx%d+0+0' % (SW, SH))
root.configure(bg=KEY)

canvas = tk.Canvas(root, bg=KEY, highlightthickness=0, bd=0, width=SW, height=SH)
canvas.pack(fill='both', expand=True)

items = []
for _ in range(POOL_SIZE):
    items.append(canvas.create_oval(0, 0, 0, 0, fill=KEY, outline='', state='hidden'))
_used = 0


def hx(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, min(1.0, max(0.0, s)), min(1.0, max(0.0, v)))
    r, g, b = int(r * 255), int(g * 255), int(b * 255)
    if r + g + b < 12:      # 避开透明键
        r, g, b = 14, 14, 18
    return '#%02x%02x%02x' % (r, g, b)


class P(object):
    __slots__ = ('x', 'y', 'vx', 'vy', 'life', 'maxlife', 'h', 's', 'v', 'size', 'grav', 'drag')

    def __init__(self, x, y, vx, vy, h, s, v, life, size, grav=0.048, drag=0.986):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.h, self.s, self.v = h, s, v
        self.life = life
        self.maxlife = life
        self.size = size
        self.grav = grav
        self.drag = drag


parts = []
flashes = []     # (x, y, r, life, maxlife, color)
PALETTE = [0.00, 0.06, 0.10, 0.33, 0.50, 0.58, 0.72, 0.85]  # 红/橙/金/青/蓝/紫/粉


def explode(x, y, scale=1.0, palette_idx=None):
    """一次爆炸"""
    base_h = PALETTE[palette_idx] if palette_idx is not None else random.choice(PALETTE)
    n = int(random.randint(70, 110) * scale)
    kind = random.random()
    speed0 = random.uniform(3.4, 5.2) * scale
    for i in range(n):
        a = (i / float(n)) * math.tau + random.uniform(-0.05, 0.05)
        if kind < 0.72:                      # 球形：速度基本一致
            sp = speed0 * random.uniform(0.82, 1.0)
        elif kind < 0.90:                    # 环形
            sp = speed0 * (1.0 if i % 2 == 0 else 0.55)
        else:                                # 柳树：慢、下垂
            sp = speed0 * random.uniform(0.35, 0.75)
        vx = math.cos(a) * sp
        vy = math.sin(a) * sp
        h = (base_h + random.uniform(-0.035, 0.035)) % 1.0
        s = random.uniform(0.42, 0.95)
        v = random.uniform(0.85, 1.0)
        life = random.randint(46, 78)
        size = random.uniform(1.6, 3.1)
        grav = 0.052 if kind >= 0.90 else 0.048
        parts.append(P(x, y, vx, vy, h, s, v, life, size, grav=grav))
    flashes.append([x, y, 4.0, 10, 10, hx(base_h, 0.15, 1.0)])


def launch(x=None, y=None, scale=1.0):
    """从底部升空，到高点炸开"""
    if x is None:
        x = random.uniform(SW * 0.14, SW * 0.86)
    target_y = y if y is not None else random.uniform(SH * 0.16, SH * 0.48)
    start_y = SH + 10
    dist = start_y - target_y
    vy = -math.sqrt(2 * 0.20 * dist) - random.uniform(1.0, 3.0)
    parts.append(P(x, start_y, random.uniform(-0.5, 0.5), vy, 0.11, 0.15, 1.0,
                   60, 2.4, grav=0.20, drag=1.0))
    pending.append([x, start_y, vy, target_y])


pending = []


def tick():
    global _used
    # 物理
    alive = []
    for p in parts:
        p.vy += p.grav
        p.vx *= p.drag
        p.vy *= p.drag
        p.x += p.vx
        p.y += p.vy
        p.life -= 1
        if p.life > 0 and -60 < p.x < SW + 60 and -60 < p.y < SH + 60:
            alive.append(p)
    parts[:] = alive

    # 升空弹到达顶点 -> 爆炸
    still = []
    for s in pending:
        x, sy, vy, ty = s
        # 找到对应粒子近似位置：用解析法判断（简单用时间推断不可靠）
        cur = sy + vy * 1.0
        # 用速度衰减到接近 0 判定
        still.append(s)
    # 简化：按时间判定在 run 里处理（见下方 pending 计时）

    # 计时升空弹
    new_pending = []
    for s in pending:
        s[1] += s[2]
        s[2] += 0.20
        s[3] -= 1
        if s[2] >= -0.5:
            explode(s[0], s[1], scale=random.uniform(0.9, 1.15))
        else:
            new_pending.append(s)
    pending[:] = new_pending

    # 绘制
    idx = 0
    for p in parts:
        if idx >= POOL_SIZE:
            break
        t = p.life / float(p.maxlife)
        r = p.size * (0.35 + 0.65 * t)
        v = p.v * (0.35 + 0.65 * t)
        col = hx(p.h, p.s * (0.5 + 0.5 * t), v)
        canvas.coords(items[idx], p.x - r, p.y - r, p.x + r, p.y + r)
        canvas.itemconfig(items[idx], fill=col, state='normal')
        idx += 1

    for f in flashes:
        if idx >= POOL_SIZE:
            break
        f[3] -= 1
        t = f[3] / float(f[4])
        if f[3] <= 0:
            continue
        r = f[2] + (1 - t) * 26
        canvas.coords(items[idx], f[0] - r, f[1] - r, f[0] + r, f[1] + r)
        canvas.itemconfig(items[idx], fill=f[5], state='normal')
        idx += 1
    flashes[:] = [f for f in flashes if f[3] > 0]

    while _used > idx:
        _used -= 1
        canvas.itemconfig(items[_used], state='hidden')
    _used = idx

    root.after(FPS_MS, tick)


def auto():
    launch()
    root.after(random.randint(620, 1150), auto)


def on_click(e):
    explode(e.x, e.y, scale=1.0)


canvas.bind('<Button-1>', on_click)
root.bind('<Escape>', lambda e: root.destroy())
root.bind('<space>', lambda e: launch())

root.focus_force()
launch()
launch(scale=0.9)
root.after(500, auto)
root.after(FPS_MS, tick)
root.mainloop()
