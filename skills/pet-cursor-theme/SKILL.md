---
name: pet-cursor-theme
description: 制作、修订或批量换色像素宠物鼠标指针，审核循环动画与热点，生成 48px 离线试用页，导出 Windows、macOS、银河麒麟与统信 UOS 主题，并校验跨系统安装包。适合从授权形象或已有透明帧开始制作。
---

# 像素宠物鼠标指针

先确认动物的身份特征、侧面朝向、点击部位和交付平台。已有明确要求时沿用。优先从一款代表配色和默认循环开始，确认关键帧后再扩状态和配色。全部命令在本 Skill 目录运行，使用 Python 3.11 及以上版本。

## 先做一只

1. 阅读[七个审核关口](references/production-gates.md)。在 32px、48px 检查耳型、口鼻比例、虹膜、高光与轮廓，明确接触点。犬类通常用鼻尖，其他动物可用爪尖、喙尖或手中物件的尖端。手写用笔尖。记录本次例外。
2. 按[像素动画](references/pixel-animation.md)画张眼、半闭、闭眼和恢复，以及耳摆极值。短毛犬只动耳朵和眼睛。长毛犬增加从发根向发梢传递的摆动，毛束自然抬起、弯曲、回落。鼻尖和头骨保持稳定。
3. 补过渡并首尾连播。依据[动作复查](references/motion-review.md)检查原速、慢放、每对相邻帧和深浅背景。默认循环存在晃动、裁切、糊边或毛束断裂时，先回到源帧修复。
4. 复用每一时刻的完整动物，只叠加状态图标。图标与眼睛、耳尖、胸毛之间留出可辨间隙。手写需要叼笔时，只改事先划定的嘴部区域。依照[状态和配置](references/configuration.md)编排 17 个角色，默认保持同一接触点，手写除外。
5. 按[配色衍生](references/coat-variants.md)先做一个变体，核对分区、轮廓、时间轴及热点。每档尺寸直接读取已确认的原画，避免往返缩放。像素图使用最近邻、二值透明和动作内统一的调色板。

## 编译与试用

使用 [README 中的命令](README.md)设置工作目录。先编译并检查原生输出，再做离线试用。编译、预览和单测均不要求启用系统指针。

- [Windows 编译器](scripts/build_complete_theme.py)生成五档 CUR / ANI。Windows 上执行 `python scripts/verify_complete_theme.py output/sample` 进行原生加载和绘制检查。另看 [Win7 与恢复说明](references/windows-customer-guide.md)。
- [通用试用页](references/normal-trial.md)按名称和配色平铺头像，单击切换，移入即体验。指针和头像均为 48px。只展示指定主题和允许展示的参考图。试用页不随安装包自动发布。
- [跨平台导出](references/release-packaging.md)覆盖 [Mousecape 五档与双倍率](references/macOS.md)和 [Xcursor](scripts/build_kylin_theme.py)。逐角色检查时长、热点和实际解码像素。源包、试用页和最终包必须来自同一版帧。

## 交付与发布

先阅读[统一打包与验收](references/normal-release.md)和[机器校验策略](references/normal-release-policy.json)。使用 `prepare_platform_sources.py` 整理三系统源包，核对后由 `package_normal_release.py` 统一打包、`verify_normal_release.py` 独立验收。只有获得明确发布授权时才可通过 `release_normal_release.py` 启动接入校验的传输脚本。文件、依赖、模板或报告发生变化须重新验收。

只提交明确批准的文件。排除未授权参考图、试用数据、草稿、本地路径、凭据与带绝对路径的验收报告。分别记录自动检查、人工视觉审查、真实桌面实装、用户确认和发布状态。
