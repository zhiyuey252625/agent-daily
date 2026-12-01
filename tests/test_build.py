import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build


class StaticBuildTests(unittest.TestCase):
    def test_public_export_omits_private_read_status_and_escapes_script_boundaries(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            record = {"title": "Example </script>", "url": "https://huggingface.co/blog/example", "recommended_on": "2026-11-30", "read": True, "private_note": "never publish", "score": 100}
            data = root / "data"
            data.mkdir()
            (data / "history.json").write_text(json.dumps({"history": [record]}), encoding="utf-8")
            result = build.build(root / "site", data, refresh=False)
            article = result["history"][0]
            self.assertNotIn("read", article)
            self.assertNotIn("private_note", article)
            self.assertNotIn("score", article)
            self.assertNotIn("</script>", (root / "site" / "bootstrap.js").read_text(encoding="utf-8"))
            self.assertEqual(json.loads((root / "site" / "daily.json").read_text(encoding="utf-8"))["history"][0]["title"], record["title"])

    def test_icons_are_png_with_correct_dimensions(self):
        import struct
        for size in (192, 512):
            png = build.icon_png(size)
            self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II", png[16:24]), (size, size))

    def test_all_precache_files_exist_for_nested_project_site(self):
        import re
        site = build.ROOT / "site"
        worker = (site / "sw.js").read_text(encoding="utf-8")
        shell = re.search(r"const SHELL = \[(.*?)\];", worker, re.S).group(1)
        for name in re.findall(r"['\"]\./([^'\"]*)['\"]", shell):
            self.assertTrue((site / (name or "index.html")).exists(), name)
        manifest = json.loads((site / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(manifest["start_url"], "./")
        self.assertEqual(manifest["scope"], "./")

    def test_unreachable_sources_fail_build_and_keep_public_history(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with patch.object(build.core, 'fetch', side_effect=TimeoutError('offline')):
                with self.assertRaisesRegex(RuntimeError, 'All article sources'):
                    build.build(root / 'site', root / 'data')
            data = json.loads((root / 'site' / 'daily.json').read_text(encoding='utf-8'))
            self.assertIsNone(data['article'])
            self.assertEqual(data['history'], [])


if __name__ == "__main__":
    unittest.main()
