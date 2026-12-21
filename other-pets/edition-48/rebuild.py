"""从透明动作帧重建 Windows ANI、Mousecape 和 Xcursor 原生文件。不会修改系统设置。"""
import argparse
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "source" / "scripts"))
from build_samples import ani_file
import build_kylin_theme as linux
import build_macos_theme as mac

SIZES = (32, 48, 64, 96, 128)


def cur(im, hot):
    """32 位 BGRA 位图，扫描线从下到上，透明蒙版按 32 位对齐。"""
    n = im.width
    rgba = np.asarray(im)[::-1]
    pixels = rgba[:, :, [2, 1, 0, 3]].tobytes()
    mask = np.packbits(np.pad(rgba[:, :, 3] == 0, ((0, 0), (0, (-n) % 32))), axis=1).tobytes()
    bmp = struct.pack("<IiiHHIIiiII", 40, n, n * 2, 1, 32, 0, len(pixels) + len(mask), 0, 0, 0, 0)
    payload = bmp + pixels + mask
    return struct.pack("<HHHBBBBHHII", 0, 2, 1, n, n, 0, 0, *hot, len(payload), 22) + payload


def timeline(column, state):
    """保留 120 个时间点，合并相邻相同帧，并允许直接编辑任一格。"""
    unique, seq, ticks = {}, [], []
    for frame in column:
        index = unique.setdefault(frame.tobytes(), len(unique))
        if seq and seq[-1] == index:
            ticks[-1] += 1
        else:
            seq.append(index)
            ticks.append(1)
    state.update(frame_count=len(unique), sequence=seq, ticks=ticks)
    return [Image.frombytes("RGBA", (48, 48), key) for key in unique]


def build(name, output, selected):
    src = HERE / "art" / name
    manifest = json.loads((src / "manifest.json").read_text("utf-8"))
    with Image.open(src / "frames.png") as image:
        if image.size != (816, 5760) or len(manifest["states"]) != 17:
            raise ValueError("需要 17 列、120 行，每格 48 像素的透明图")
        art = np.asarray(image.convert("RGBA")).copy().reshape(120, 48, 17, 48, 4)
    art[art[..., 3] < 128] = 0
    art[..., 3] = (art[..., 3] > 0) * 255
    slug = "free48-" + name
    win = output / "Windows" / slug
    xdir = output / "Linux" / ("pet-cursor-" + slug)
    if "Windows" in selected:
        win.mkdir(parents=True, exist_ok=True)
        for script in (HERE / "runtime").iterdir():
            if script.suffix in {".ps1", ".cs"}:
                shutil.copyfile(script, win / script.name)
    if "Linux" in selected:
        (xdir / "cursors").mkdir(parents=True, exist_ok=True)
        (xdir / "index.theme").write_bytes(("[Icon Theme]\nName=" + manifest["name"] + "\n").encode())
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        work = Path(tmp) / slug
        (work / "frames").mkdir(parents=True)
        for col, state in enumerate(manifest["states"]):
            sid = state["id"]
            if not sid.replace("-", "").isalnum():
                raise ValueError("无效状态名")
            images = timeline(art[:, :, col], state)
            xframes = []
            for n in SIZES:
                frames = [im.resize((n, n), Image.Resampling.NEAREST) for im in images]
                hot = state["hotspots"][str(n)]
                if len(hot) != 2 or not all(0 <= v < n for v in hot):
                    raise ValueError("点击位置超出画布")
                if "Windows" in selected:
                    data = ani_file([cur(im, hot) for im in frames], state["sequence"], state["ticks"])
                    (win / str(n)).mkdir(exist_ok=True)
                    (win / str(n) / (sid + ".ani")).write_bytes(data)
                    if n == 48:
                        (win / (sid + ".ani")).write_bytes(data)
                if "macOS" in selected and state["role"] in mac.ROLE_MAP:
                    for i, frame in enumerate(frames):
                        frame.save(work / "frames" / f"{sid}-{n}-{i}.png", compress_level=1)
                if "Linux" in selected:
                    elapsed = previous = 0
                    for i, hold in zip(state["sequence"], state["ticks"], strict=True):
                        elapsed += hold
                        end = round(elapsed * 1000 / 60)
                        xframes.append((n, tuple(hot), end - previous, frames[i].tobytes("raw", "BGRA")))
                        previous = end
            if "Linux" in selected:
                binary = linux.encode_cursor(xframes)
                linux.verify_cursor(binary, xframes)
                for alias in linux.CURSOR_NAMES[state["role"]]:
                    (xdir / "cursors" / alias).write_bytes(binary)
        data = json.dumps(manifest, ensure_ascii=False, indent=2).encode()
        if "Windows" in selected:
            (win / "manifest.json").write_bytes(data)
        if "macOS" in selected:
            (work / "manifest.json").write_bytes(data)
            mac.SIZES = SIZES
            mac.build_theme(work, output / "macOS" / slug)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("theme", choices=sorted(p.name for p in (HERE / "art").iterdir() if p.is_dir()))
    parser.add_argument("--output", type=Path, default=HERE / "output")
    parser.add_argument("--system", choices=["Windows", "macOS", "Linux"], action="append")
    args = parser.parse_args()
    build(args.theme, args.output, args.system or ["Windows", "macOS", "Linux"])
    print("已重建", args.theme, args.output)
