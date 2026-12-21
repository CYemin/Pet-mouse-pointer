# Mousecape 导出与回读

[编码器](../scripts/build_macos_theme.py)从编译目录的 manifest.json 和 frames 读取五档 PNG。正式源包使用 [三系统源素材入口](../scripts/prepare_platform_sources.py) 输出 32、48、64、96、128pt，每档具有 1× 和 2× 两种图像。2× 从相同的逻辑几何派生，保持点击位置一致。

- 17 个 Windows 状态映射为 13 组 macOS 角色、19 个原生条目。手写、候选、位置和人员选择没有一一对应的独立角色。
- 同时保留 Arrow、ArrowS 及 IBeam、IBeamS。每对键都应具有完全一致的像素、点击位置和时间。检查普通箭头与文本输入区是否回退为系统指针。
- Mousecape 使用等时帧，按原时间轴换算为最多 24 帧，验证总时长、眨眼极值与首尾连续性。1× 与 2× 的 PNG 条带须逐帧对应源图。
- [独立验证器](../scripts/verify_macos_theme.py)核验 SHA-256、原生键、热点、帧条、帧数和时长。它不会安装主题。

单独试编译时，以下命令默认只构建常用的 32pt 和 48pt。完整五档请按 [README](../README.md) 走正式源包流程。

```sh
python scripts/build_macos_theme.py output/sample --output output/mac-preview
python scripts/verify_macos_theme.py output/mac-preview --sources-root output
```

使用 [Mousecape](https://github.com/alexzielenski/Mousecape/releases) 导入单个 .cape 并应用。切换之前确认能恢复默认光标。记录实测的系统版本、显示倍率、应用和恢复结果。随包附上实际版本许可。
