# 透明帧、角色和点击坐标

编译器读取 UTF-8 JSON。顶层包含 `name`、`pixel_art`、`states`。可选 `author` 是用于 macOS 成品的公开署名。名称采用「种类 · 配色」，将 `pixel_art` 设为 true。可选 `native_pixel_size`、`pixel_alpha_threshold` 和 `pixel_palette_colors` 用于指定像素网格、透明阈值与调色板上限。若为不同尺寸绘制了独立图标，可在状态里提供 `native_frame_data_by_size`，键为尺寸字符串，值为按帧顺序排列的方形 PNG data URL 数组，所有尺寸帧数一致、透明度仅取 0 或 255。

| role | 推荐 id | 动作 |
|---|---|---|
| Arrow | normal | 正常选择 |
| Help | help | 帮助 |
| AppStarting | working | 后台运行 |
| Wait | wait | 忙碌 |
| Crosshair | cross | 精确选择 |
| IBeam | text | 文本选择 |
| NWPen | pen | 手写 |
| No | unavailable | 不可用 |
| SizeNS | size-ns | 垂直调整 |
| SizeWE | size-we | 水平调整 |
| SizeNWSE | size-nwse | 左上至右下 |
| SizeNESW | size-nesw | 右上至左下 |
| SizeAll | move | 移动 |
| UpArrow | alternate | 候选 |
| Hand | link | 链接 |
| Pin | pin | 位置 |
| Person | person | 人员 |

每个 role 出现一次。id 使用小写字母、数字和短横线。下面是 states 数组中的一项，示例坐标需按自己的源图重新测量。

```json
{
  "id": "help",
  "role": "Help",
  "label": "帮助选择",
  "idea": "完整复用本帧动物，在耳朵外侧加问号",
  "source": "help.png",
  "grid": [2, 1],
  "landmark_units": "pixels",
  "landmarks": [[5, 17], [5, 17]],
  "sequence": [0, 1, 0],
  "ticks": [90, 6, 24]
}
```

- source 相对 `--root` 解析。grid 依次为列数、行数，帧从左到右再从上到下编号。source_frames 可选择格子。间距不均时用 source_rects 逐格指定左、上、右、下边界。
- landmarks 是相对于每个实际裁切框左上角的接触点。统一用像素或归一化坐标。点击点默认与已确认形象一致，只有手写改用笔尖。保持每帧接触点可见。必要时用 hotspot_overrides 指定个别尺寸的整数坐标，逐帧验证处于有效像素。
- sequence 是从 0 起算的原画编号，允许重复。ticks 按播放顺序描述每一步的时长，单位为 1/60 秒，两者长度相等。示例循环总时长 2 秒。
- 逐帧比较最终尺寸下的主体轮廓和热点。编译器会依据接触点和非空像素求共享范围。新增图标改变边界时，回到母版与合成坐标核对缩放。使用 `python scripts/verify_pixel_quality.py output/sample` 检查像素输出。
- 六种方向符号可复用 [operation-marks-v1](../assets/operation-marks-v1/)。启用 operation_mark 前先看 [operation_marks.py](../scripts/operation_marks.py) 的参数与 [回归样例](../scripts/test_operation_marks.py)。保留符号孔洞和与动物之间的留白。
