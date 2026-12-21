import json
from pathlib import Path
import tempfile
import unittest

from build_cursor_test import build
from test_platform_sources import sample


class PageTests(unittest.TestCase):
    def test_real_sequence_and_inline_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            theme = sample(root)
            info = root / "ref.json"
            info.write_text(json.dumps({"sample": {"contact": "爪尖", "references": [
                {"file": "art.png", "label": "形象</script>示例"}]}}), "utf8")
            build([theme], root / "test", info)
            pet = json.loads((root / "test/测试数据.json").read_text("utf8"))["pets"][0]
            self.assertEqual(pet["contact"], "爪尖")
            self.assertEqual(len(pet["states"]), 17)
            state = pet["states"]["normal"]
            self.assertEqual(state["delays"], [100, 50, 50])
            self.assertEqual(state["frames"][0], state["frames"][2])
            self.assertNotEqual(state["frames"][0], state["frames"][1])
            html = (root / "test/通用指针测试.html").read_text("utf8")
            self.assertNotIn("形象</script>", html)
            self.assertNotIn("__DATA__", html)
            self.assertNotIn(str(root), html)
            self.assertNotIn("<select", html)
            self.assertTrue(pet["references"][0]["png"].startswith("data:image/png;base64,"))
            with self.assertRaises(ValueError):
                build([theme, theme], root / "test")
            manifest = theme / "manifest.json"
            data = json.loads(manifest.read_text("utf8"))
            data["states"][0]["sequence"] = [0, 3, 0]
            manifest.write_text(json.dumps(data), "utf8")
            with self.assertRaises(ValueError):
                build([theme], root / "test")


if __name__ == "__main__":
    unittest.main()
