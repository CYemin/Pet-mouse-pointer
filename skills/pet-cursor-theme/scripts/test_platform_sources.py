"""用几何色块模拟源帧，在临时目录中验证编译、三平台导出和统一验收。"""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from PIL import Image, ImageDraw

import build_complete_theme as compiler
from build_cursor_test import ROLES
from prepare_platform_sources import compact_manifest, prepare
from package_normal_release import build
from verify_normal_release import require_release


def sample(root):
    art = Image.new("RGBA", (96, 48))
    pen = ImageDraw.Draw(art)
    for i in range(2):
        x = i * 48
        pen.rectangle((x + 6, 8, x + 40, 42), fill="#284032")
        pen.rectangle((x + 12, 15, x + 25, 20 + i * 7), fill="#aade96")
    art.save(root / "art.png")
    states = [dict(role=role, id=ident, source="art.png", grid=[2, 1], label=ident, idea="时序测试",
                   landmarks=[[24, 24], [24, 24]], landmark_units="pixels", sequence=[0, 1, 0], ticks=[6, 3, 3])
              for role, ident in ROLES.items()]
    config = root / "config.json"
    config.write_text(json.dumps(dict(name="小动物 · 绿色", author="示例作者", pixel_art=True, states=states)), "utf8")
    dest = root / "sample"
    with patch.multiple(compiler, ROOT=root, CONFIG=config, OUT=dest), redirect_stdout(StringIO()):
        compiler.build()
    return dest


class PlatformTests(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = sample(root)
            subprocess.run([sys.executable, str(Path(__file__).with_name("verify_pixel_quality.py")), str(original)],
                           check=True, stdout=subprocess.PIPE)
            tools = root / "tools"
            tools.mkdir()
            # 仅用于测试压缩结构，测试不下载、执行或分发第三方程序。
            with ZipFile(tools / "Mousecape_1813.zip", "w") as z:
                z.writestr("Mousecape.app/test-fixture", "mock")
            (tools / "Mousecape-LICENSE.txt").write_text("测试占位", "utf8")
            with redirect_stdout(StringIO()):
                spec = prepare(original, root / "materials", tools)
                report = require_release(build(spec, root / "release"))
            self.assertEqual(report["package_count"], 3)
            self.assertFalse(report["desktop_installation_tested"])
            with ZipFile(spec.parent / "macOS.zip") as z:
                names = [n for n in z.namelist() if n.endswith(".cape")]
                self.assertEqual(len(names), 5)
                for name in names:
                    self.assertEqual(plistlib.loads(z.read(name))["Author"], "示例作者")
                    cursors = plistlib.loads(z.read(name))["Cursors"]
                    for base in ["com.apple.coregraphics.Arrow", "com.apple.coregraphics.IBeam"]:
                        self.assertEqual(cursors[base], cursors[base + "S"])
            with ZipFile(spec.parent / "Xcursor.zip") as z:
                arrow = z.read("pet-cursor-sample/cursors/left_ptr")
                self.assertEqual(arrow[:4], b"Xcur")
                self.assertEqual(int.from_bytes(arrow[12:16], "little"), 15)
                self.assertEqual(arrow, z.read("pet-cursor-sample/cursors/default"))
            with ZipFile(spec.parent / "Windows.zip") as z:
                self.assertNotIn("sample/art.png", z.namelist())
                self.assertIn("sample/windows7-theme.ps1", z.namelist())
                self.assertNotIn(b'"source"', z.read("sample/manifest.json"))
            with self.assertRaises(ValueError):
                prepare(original, spec.parent, tools)

    def test_reject_paths_in_batch_fields(self):
        from normal_release_common import read_spec
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "in.json"
            for name, extras in (("../outside", []), ("样例", [{"target": "../outside"}])):
                path.write_text(json.dumps(dict(schema=1, name=name, themes=[{}], extras=extras)), "utf8")
                with self.assertRaises(ValueError):
                    read_spec(path)

    def test_only_runtime_fields(self):
        actual = compact_manifest({"name": "主题", "private": "unused",
                                   "states": [{"id": "normal", "source": "local.png", "landmarks": []}]})
        self.assertEqual(actual, {"name": "主题", "states": [{"id": "normal"}]})


if __name__ == "__main__":
    unittest.main()
