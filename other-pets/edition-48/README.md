# 从像素帧重建 48 款宠物指针

[普通款与圣诞款成品](../../README.md#animals) · [源图目录](art/) · [MIT 许可](../LICENSE)

每个款式有一张透明帧表和一份 JSON。普通款以动物名称命名，例如 [cat](art/cat/)。圣诞款加上 xmas-，例如 [xmas-cat](art/xmas-cat/)。喜乐蒂属于单独的犬类系列，未计入这 48 款。

## 重建一只

请保留仓库中的 other-pets 目录结构，包括相邻 source/scripts 下的编码器和 source/downloads/macOS 中的安装指南。使用 Python 3.11 或更高版本，在仓库根目录运行以下命令。

```sh
python -m pip install Pillow numpy
python other-pets/edition-48/rebuild.py xmas-cat --system Windows
python other-pets/edition-48/rebuild.py cat --system macOS
python other-pets/edition-48/rebuild.py xmas-capybara --system Linux
```

省略 --system 即导出三个平台，也可以重复传入该选项。--output 可指定输出目录，默认写入脚本旁的 output 目录。所有操作只生成文件，不安装主题。每个款式导出全部平台时建议预留 2 GB 空间。

- Windows 生成 ANI 文件、五档尺寸、运行脚本和 manifest.json。
- macOS 生成五档 Mousecape 文件和动画预览。系统映射 13 种动作，2 秒内等时采样 24 帧。
- Linux 生成用于银河麒麟、统信 UOS 等桌面的 Xcursor 主题，保留不同应用使用的指针别名。

## 编辑一帧

用支持透明图层的像素编辑器打开 [圣诞橘猫的帧表](art/xmas-cat/frames.png)。每格 48 × 48 像素，17 列对应 [manifest.json](art/xmas-cat/manifest.json) 里 states 的顺序，120 行按时间从上往下排列。左上角是正常选择的第 1 帧，左边第 7 列是手写。每行持续 1/60 秒，循环共 2 秒。

编辑后保持 816 × 5760 像素的透明画布。脚本从原图直接以最近邻方式导出 32、48、64、96、128 五档，透明度阈值为 128。相邻重复帧会合并，保留停留时间。修改点击点时，同时核对对应状态 hotspots 中每档坐标。坐标原点为左上角，手写使用笔尖，等待圆环保留透明中心。

runtime 中是 Windows 运行时源码。此脚本生成原生主题素材，带安装入口的成品请从首页下载。
