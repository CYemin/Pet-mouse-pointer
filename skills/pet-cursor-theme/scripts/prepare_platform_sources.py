"""将已审核的编译结果整理成三份源素材，成品仍须经统一打包和独立验收。"""
import argparse
import json
from pathlib import Path
import os
import re
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from build_macos_theme import build_theme
from verify_macos_theme import verify_theme
from build_kylin_theme import build as build_xcursor
from normal_release_common import policy, sha


def compact_manifest(manifest):
    """只保留运行所需字段，排除工作路径、绘图输入、测量记录与参考资料。"""
    fields = ("name", "sizes", "version", "pixel_art", "asset_revision", "scheme_order")
    result = {k: manifest[k] for k in fields if k in manifest}
    fields = ("id", "role", "label", "file", "variants", "hotspots", "frame_count",
              "sequence", "ticks", "animated", "pixel_art")
    result["states"] = [{k: s[k] for k in fields if k in s} for s in manifest["states"]]
    if re.search(r"[a-zA-Z]:[\\/]|file://|/(?:Users|home)/", json.dumps(result, ensure_ascii=False)):
        raise ValueError("请清除主题元数据中的本地路径")
    return result


def safe_file(root, rel):
    path = root / rel
    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root):
        raise ValueError(f"主题目录中缺少有效文件 {rel}")
    return path


def prepare(theme, output, tools):
    theme, output, tools = (Path(p).resolve() for p in (theme, output, tools))
    cfg = policy()
    sizes = tuple(cfg["sizes"])
    slug = theme.name
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,100}", slug):
        raise ValueError("请使用小写字母、数字、短横线或下划线作为主题目录名")
    if output.exists() and any(output.iterdir()):
        raise ValueError("请使用新的输出目录，以免混入旧素材")
    if output.is_relative_to(theme) or output.is_relative_to(tools):
        raise ValueError("输出目录应独立于主题和工具目录")
    manifest = compact_manifest(json.loads(safe_file(theme, "manifest.json").read_text("utf-8-sig")))
    if manifest["sizes"] != list(sizes):
        raise ValueError("源主题需包含五档尺寸")
    states = manifest["states"]
    if len(states) != 17 or {s["role"] for s in states} != set(cfg["windows_roles"]):
        raise ValueError("需要 17 种不同角色")
    if len({s["id"] for s in states}) != len(states):
        raise ValueError("状态名重复")
    breed, color = manifest["name"].split(" · ", 1)
    files = set(cfg["windows_runtime"])
    for state in states:
        ident = state["id"]
        filename = state["file"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", ident):
            raise ValueError("状态名无效")
        if filename not in (ident + ".cur", ident + ".ani"):
            raise ValueError("状态文件名与清单不一致")
        if state["variants"] != {str(n): f"{n}/{filename}" for n in sizes}:
            raise ValueError("各尺寸的文件路径必须与状态对应")
        files.add(filename)
        files.update(state["variants"].values())
    output.mkdir(parents=True, exist_ok=True)

    def record(path):
        return dict(path=Path(os.path.relpath(path, output)).as_posix(), sha256=sha(path))

    tool_info = {n: record(safe_file(tools, n)) for n in cfg["mac_tools"]}
    with ZipFile(tools / cfg["mac_tools"][0]) as tool_zip:
        if tool_zip.testzip() or not any("Mousecape.app/" in n for n in tool_zip.namelist()):
            raise ValueError("需要完整的 Mousecape 应用压缩包")
    win, mac, linux = (output / n for n in ("Windows.zip", "macOS.zip", "Xcursor.zip"))
    with ZipFile(win, "x", ZIP_DEFLATED) as archive:
        archive.writestr(f"{slug}/manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2).encode())
        for name in sorted(files):
            archive.write(safe_file(theme, name), f"{slug}/{name}")
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        target = Path(tmp) / slug
        build_theme(theme, target, sizes=sizes)
        verify_theme(target, theme, sizes=sizes)
        with ZipFile(mac, "x", ZIP_DEFLATED) as archive:
            for name in [f"{slug}-{n}pt.cape" for n in sizes] + ["preview.html"]:
                archive.write(target / name, f"{slug}/{name}")
        # 供 Xcursor 读取原始 PNG，静态 CUR 和动画 ANI 均走同一套像素与时间轴。
        frames = Path(tmp) / "frames.zip"
        with ZipFile(frames, "x") as archive:
            archive.writestr(f"{slug}/manifest.json", json.dumps(manifest, ensure_ascii=False).encode())
            for state in states:
                for size in sizes:
                    for k in sorted(set(state["sequence"])):
                        name = f'frames/{state["id"]}-{size}-{k}.png'
                        archive.write(safe_file(theme, name), f"{slug}/{name}")
        build_xcursor(frames, linux)
    packages = {s: record(p) for s, p in zip(cfg["systems"], (win, mac, linux), strict=True)}
    item = dict(slug=slug, breed=breed, color=color, name=manifest["name"], packages=packages)
    batch = dict(schema=1, id=slug, name=breed + "-" + color + "-三系统", themes=[item], tools=tool_info)
    spec = output / "input.json"
    spec.write_text(json.dumps(batch, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return spec


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("theme", type=Path)
    parser.add_argument("--tools", type=Path, required=True, help="含 Mousecape 压缩包和配套许可的目录")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print("请核对源包与清单后使用统一打包器", prepare(args.theme, args.output, args.tools))
