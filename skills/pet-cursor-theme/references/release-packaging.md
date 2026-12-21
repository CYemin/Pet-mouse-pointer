# 平台导出与透明预览

以同一套复查过的透明 PNG 和状态清单为源，保存每个状态的角色、尺寸、热点、播放次序和停留时间。以用户实际下载的包为单位验证。

| 目标 | 导出与验收 |
| --- | --- |
| Windows CUR / ANI | 静态角色查 CUR，动画角色查 ANI 的内嵌帧、热点和时序。用 [verify_complete_theme.py](../scripts/verify_complete_theme.py) 在 Windows 检查实际加载与绘制。安装、恢复和不同 DPI 下的操作手感需在相应环境另测。 |
| macOS Mousecape | 用 [build_macos_theme.py](../scripts/build_macos_theme.py) 从含 `manifest.json` 和 `frames/` 的主题目录导出，再用 [verify_macos_theme.py](../scripts/verify_macos_theme.py) 检查。核对 Arrow/ArrowS 和 IBeam/IBeamS。该导出器最多使用 24 个等时帧；遇到采样，检查短眨眼等关键姿势是否保留，并核对循环总时长。 |
| 麒麟 / 统信 Xcursor | 当目标包含 Xcursor 时，用 [build_kylin_theme.py](../scripts/build_kylin_theme.py)按角色写出各尺寸的像素、热点和毫秒帧延时，解包核对 `index.theme`、`cursors/` 及角色名称。统信 UOS V20、V25 的主题识别、动作播放和应用内切换仍需相应桌面实装验收。 |

**README 动图。** 从实际发布的 RGBA 帧按播放顺序取图，将透明像素映射到预留的 GIF 调色板索引，保留每帧时长和循环。以帧间清除背景的方式导出活动轮廓，解码后在深浅背景上比对透明边缘和帧间残留，再核对总时长。浅底预览看起来干净的 GIF，在深底上仍可能露出整块底色。

**图鉴与宣传图。** 从发布清单读取款式和预览，直接放入成品 PNG，以最近邻整数倍放大。背景、接触阴影与表面反光各用独立图层，文字避开宠物及操作符号。同款的展示名、预览和下载指向同一发布条目。
