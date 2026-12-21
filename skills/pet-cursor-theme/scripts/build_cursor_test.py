"""从明确选定的 17 状态主题生成 48px 离线试用页。"""
import argparse
import base64
from io import BytesIO
import json
from pathlib import Path
import re

from PIL import Image

ROLES = dict(zip(
    "Arrow Help AppStarting Wait Crosshair IBeam NWPen No SizeNS SizeWE SizeNWSE SizeNESW SizeAll UpArrow Hand Pin Person".split(),
    "normal help working wait cross text pen unavailable size-ns size-we size-nwse size-nesw move alternate link pin person".split(),
    strict=True,
))


def embedded(path, *, reference=False):
    with Image.open(path) as image:
        if image.format != "PNG" or (not reference and image.size != (48, 48)):
            raise ValueError("使用 PNG 格式，主题帧须为 48×48")
        # 只保留像素，去掉文件名、注释和定位等元数据。
        rgba = image.convert("RGBA")
        rgba.info.clear()
        if reference:
            rgba.thumbnail((800, 800), Image.Resampling.LANCZOS)
        out = BytesIO()
        rgba.save(out, format="PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode("ascii")


def prepare_pet(folder, metadata, base):
    data = json.loads((folder / "manifest.json").read_text(encoding="utf-8-sig"))
    states = {}
    for state in data["states"]:
        ident = state["id"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", ident):
            raise ValueError("状态名无效")
        role = ROLES[state["role"]]
        n = state["frame_count"]
        order = state.get("sequence", list(range(n)))
        ticks = state["ticks"]
        xy = state["hotspots"]["48"]
        if len(xy) != 2 or any(type(x) is not int or not 0 <= x < 48 for x in xy):
            raise ValueError("点击坐标越界")
        if not order or len(order) != len(ticks) or any(type(t) is not int or t < 1 for t in ticks):
            raise ValueError("动画顺序和时长无效")
        if any(type(i) is not int or not 0 <= i < n for i in order) or role in states:
            raise ValueError("帧序号无效或角色重复")
        pictures = {i: embedded(folder / "frames" / f"{ident}-48-{i}.png") for i in set(order)}
        states[role] = dict(label=state["label"], frames=[pictures[i] for i in order],
                            delays=[t * 1000 / 60 for t in ticks],
                            total=sum(ticks) * 1000 / 60, hotspot=xy)
    if set(states) != set(ROLES.values()):
        raise ValueError("请提供全部 17 种角色")
    refs = []
    for ref in metadata.get("references", []):
        path = (base / ref["file"]).resolve()
        if not path.is_relative_to(base.resolve()) or not ref["label"].strip():
            raise ValueError("为每张参考图填写用途，并放在说明文件的同级或子目录中")
        refs.append(dict(png=embedded(path, reference=True), label=ref["label"]))
    name = data["name"].split(" · ", 1)
    return dict(slug=folder.name, name=data["name"], breed=name[0],
                color=name[1] if len(name) > 1 else "原色", states=states,
                contact=metadata.get("contact", data.get("contact", "鼻尖")), references=refs)


def build(themes, output, details=None):
    options = json.loads(details.read_text(encoding="utf-8-sig")) if details else {}
    ids = [p.name for p in themes]
    if not ids or len(ids) != len(set(ids)) or set(options) - set(ids):
        raise ValueError("需要唯一的款式目录名，附加信息也必须对应选中的款式")
    pets = [prepare_pet(t, options.get(t.name, {}), details.parent if details else t) for t in themes]
    template = Path(__file__).with_name("cursor_test.html").read_text(encoding="utf-8")
    data = json.dumps(pets, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    page = template.replace("__DATA__", data)
    output.mkdir(parents=True, exist_ok=True)
    (output / "通用指针测试.html").write_text(page, encoding="utf-8")
    (output / "测试数据.json").write_text('{"version":1,"pets":' + data + "}", encoding="utf-8")
    (output / "使用说明.txt").write_text(
        "离线打开「通用指针测试.html」。单击头像选款，移入体验区使用 48px 指针。\n"
        "点「加载测试包」可以切换同格式 JSON。含参考图的测试数据请只在许可范围内分享。\n",
        encoding="utf-8-sig",
    )
    print("已生成离线试用页，共", len(pets), "款。缺少参考图的款数", sum(not p["references"] for p in pets))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("themes", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--details", type=Path, help="可选的参考图与点击部位 JSON")
    args = parser.parse_args()
    build(args.themes, args.output, args.details)
