# 桌面烟花

跨年、过年、生日、任何想放烟花的时刻——双击就在你的桌面上炸开。

全屏播放，**鼠标穿透**，不挡你干活。想关掉，点右下角托盘图标 → 退出。

![demo](https://github.com/xt1168/fireworks/raw/main/preview.png)

## 怎么用

### 方法一：直接下载（最快）

下载右侧 **Releases** 里的 `Fireworks.exe`，双击运行即可。

- 不需要装 Python，不需要联网
- 支持 Windows 10 / 11
- 第一次启动约 2 秒（自解压），之后秒开
- 会有一个托盘小图标，右键可「再放一朵」或「退出」

### 方法二：一句话让豆包给你装到桌面

打开电脑版豆包，切到「豆包工作」，说这一句：

> 豆包，帮我把 GitHub 上的 xt1168/fireworks 部署到我的桌面

它会自己下载、放到桌面、帮你建好快捷方式。

## 为什么是烟花

桌上堆满图标的时候，桌面就是个文件夹。但一年总有那么几天，你想让它变成一个天空。

## 技术说明

PyQt5 实现真 alpha 透明窗口（`WA_TranslucentBackground` + `WindowTransparentForInput`），
用 QImage 缓冲 + `CompositionMode_DestinationIn` 逐帧衰减做余晖拖尾，
所以每朵烟花都有真实的下坠余烬和光带，不是一堆飘动的圆点。

- 帧率 33 fps
- 单屏粒子池上限 2600
- 色彩走 HSV 色相偏移，金 / 紫 / 蓝 / 青 / 红
- 三层光晕（外晕 / 中晕 / 芯 / 高光）模拟真实亮度衰减

源码在 `fireworks.pyw`，改参数直接跑，需要 Python 3 + PyQt5。

## License

MIT
