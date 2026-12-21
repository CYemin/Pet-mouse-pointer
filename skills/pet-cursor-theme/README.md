# 制作自己的像素宠物指针

[开始使用 Skill](SKILL.md) · [七个审核关口](references/production-gates.md) · [动作与配色](references/pixel-animation.md) · [离线试用](references/normal-trial.md) · [正式发布](references/normal-release.md)

可以把本目录完整复制到支持 Skills 的工具中，也可以直接从本目录运行脚本。保留 scripts、references 和 assets 的相对位置。Python 3.11 起可用。普通制作依赖 Pillow 与 NumPy。Windows 专用的安装逻辑测试还需要 Windows PowerShell 和 PowerShell 7。

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s scripts -p "test_*.py" -v
```

想先试一遍编译和打包，可使用随附的几何色块夹具。测试在临时目录内生成 17 个角色、三份源包和交付样本，不需要下载工具，不改系统设置。测试里的模拟工具仅用于结构验证。

```sh
python -m unittest discover -s scripts -p "test_platform_sources.py" -v
```

## 从透明帧开始

准备 `art/theme.json` 和透明帧表，按[配置说明](references/configuration.md)填入 17 个状态、每帧接触点与时序。下文 sample 是自选的英文主题目录名。每次修改使用新的输出目录。

```sh
python scripts/build_complete_theme.py --config art/theme.json --root art --output output/sample
python scripts/verify_cursor_motion.py output/sample
python scripts/build_cursor_test.py --output output/trial output/sample
```

双击 `output/trial/通用指针测试.html`，试点饼干、选择文字、绘画、拖放和缩放。多款并排或添加参考图的做法见[测试页规范](references/normal-trial.md)。在 Windows 上还应执行 `python scripts/verify_complete_theme.py output/sample`。此步骤验证原生加载和绘制，实际安装与恢复需另在目标桌面确认。

## 生成三系统交付包

先核对[平台差异](references/release-packaging.md)。自行准备 [Mousecape](https://github.com/alexzielenski/Mousecape/releases) 对应版本，在 tools 目录放置 `Mousecape_1813.zip` 和该版本原始许可 `Mousecape-LICENSE.txt`，确认允许当前分发用途。仓库未将第三方工具改为 MIT 许可。

```sh
python scripts/prepare_platform_sources.py output/sample --tools tools --output output/sources
```

核对 sources 中的 Windows.zip、macOS.zip、Xcursor.zip 和 input.json。每款的中文名称按「种类 · 配色」填写。批量制作时合并已审核的 themes 数组，把相对路径改成相对于合并后清单的位置，保留对应的真实摘要。

```sh
python scripts/package_normal_release.py --spec output/sources/input.json --output output/delivery
python scripts/verify_normal_release.py --require-report output/delivery/release-report.json
python scripts/release_normal_release.py --report output/delivery/release-report.json
```

最后一行只重新核验和打印摘要。正式对外发布还要指定经授权、接入门禁的传输脚本。最终交付使用 single 下的单款、systems 下的系统合集或按品种和系统双视图整理的总包。Mac 单款不附应用程序，分发时请说明如何另取 Mousecape 及许可。清单和报告留作本地验收依据。

[源码许可](LICENSE) · [六个操作图标的许可](assets/operation-marks-v1/LICENSE)
