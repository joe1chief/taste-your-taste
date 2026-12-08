import json
from pathlib import Path
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET

from scripts.build_catalog import END, START, generate


ROOT = Path(__file__).resolve().parents[1]


class AlmanacAssetTests(unittest.TestCase):
    def test_radar_rebuild_refreshes_counts_and_preserves_masthead_markup(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("src/almanac-tokens.json", "docs/assets/taste-engraving.svg", "docs/assets/ex-libris.svg"):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            (root / "data").mkdir()
            path = root / "data/seen_repos.json"
            path.write_text(json.dumps({"demo/repo": {"status": "pending_review"}}), encoding="utf-8")
            masthead = '<img src="assets/almanac/masthead.svg" alt="Almanac">'
            (root / "README.md").write_text(f"{masthead}\n{START}\n{END}\n", encoding="utf-8")
            gallery = root / "docs/index.html"
            gallery.write_text("Hand-maintained Gallery", encoding="utf-8")
            generate(root)
            output = root / "assets/almanac/masthead.svg"
            assert "1 tracked projects" in output.read_text(encoding="utf-8")
            db = json.loads(path.read_text(encoding="utf-8"))
            db["demo/other"] = {"status": "curated"}
            path.write_text(json.dumps(db), encoding="utf-8")
            generate(root)
            generate(root, check=True)
            picture = output.read_text(encoding="utf-8")
            ET.fromstring(picture)
            assert "2 tracked projects, 1 curated, 1 Radar discoveries" in picture
            assert masthead in (root / "README.md").read_text(encoding="utf-8")
            assert gallery.read_text(encoding="utf-8") == "Hand-maintained Gallery"

    def test_gallery_css_and_print_assets_use_canonical_tokens(self):
        css = (ROOT / "docs/almanac-tokens.css").read_text(encoding="utf-8")
        tokens = json.loads((ROOT / "src/almanac-tokens.json").read_text(encoding="utf-8"))
        for key, value in tokens["palette"].items():
            assert f"--{key}: {value};" in css
        for key, value in tokens["layout"].items():
            assert f"--{key}: {value};" in css
        assert '"Noto Serif SC"' in tokens["fonts"]["serif"]
        assert '"Noto Sans SC"' in tokens["fonts"]["sans"]
        gallery = (ROOT / "docs/index.html").read_text(encoding="utf-8")
        assert 'rel="icon" type="image/svg+xml" href="assets/ex-libris.svg"' in gallery
        assert 'ARCHIVAL EDITION · REV 2026.12' in gallery
        stylesheet = (ROOT / "docs/gallery-almanac.css").read_text(encoding="utf-8")
        assert 'size: A4; margin: 16mm 18mm;' in stylesheet
        assert 'prefers-reduced-motion: reduce' in stylesheet
        for path in (ROOT / "assets/almanac").glob("*.svg"):
            raw = path.read_text(encoding="utf-8")
            ET.fromstring(raw)
            assert not any(kind in raw for kind in ("feDropShadow", "feGaussianBlur", "Gradient")), path
            if path.name == "masthead.svg":
                assert "TRAITÉ ÉLÉMENTAIRE DE CHIMIE, 1789" in raw
                assert "data:image/jpeg;base64," in raw
