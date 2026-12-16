import json
from pathlib import Path
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET

from scripts.almanac_assets import COVER_END, COVER_START, DESKTOP_COVER, MOBILE_COVER
from scripts.build_catalog import END, START, generate


ROOT = Path(__file__).resolve().parents[1]


class AlmanacAssetTests(unittest.TestCase):
    def test_radar_rebuild_updates_both_first_image_variants_and_their_cache_keys(self):
        from hashlib import sha256

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("src/almanac-tokens.json", "docs/assets/taste-engraving.svg"):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            (root / "data").mkdir()
            state = root / "data/seen_repos.json"
            state.write_text(json.dumps({"demo/repo": {"status": "curated"}}), encoding="utf-8")
            readme = root / "README.md"
            readme.write_text(f"{COVER_START}\n{COVER_END}\nBeyond cover\n{START}\n{END}\n", encoding="utf-8")
            gallery = root / "docs/index.html"
            gallery.write_text("Hand-maintained Gallery", encoding="utf-8")

            def receipt(counts):
                markdown = readme.read_text(encoding="utf-8")
                head = markdown.split(COVER_END)[0]
                assert head.count("<picture>") == 1 and markdown.count("Beyond cover") == 1
                assert "masthead-compact.svg" in head
                assert counts in head
                cover = {}
                for path in (DESKTOP_COVER, MOBILE_COVER):
                    raw = (root / path).read_bytes()
                    svg = ET.fromstring(raw)
                    digest = sha256(raw).hexdigest()[:16]
                    assert f"{path}?v={digest}" in head
                    assert counts in svg.find("{http://www.w3.org/2000/svg}desc").text
                    cover[path] = raw
                return cover

            generate(root)
            first = receipt("1 tracked project, 1 curated, 0 radar discoveries, 0 skill playbooks")
            db = json.loads(state.read_text(encoding="utf-8"))
            db["demo/other"] = {"status": "discovered"}
            state.write_text(json.dumps(db), encoding="utf-8")
            skill = root / "skills/sample/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("# Sample", encoding="utf-8")
            run = "https://github.com/joe1chief/taste-your-taste/actions/runs/1234"
            catalog = generate(root, record_scan=True, run_url=run)
            after = receipt("2 tracked projects, 1 curated, 1 Radar discovery, 1 skill playbook")
            assert all(after[k] != first[k] for k in after)
            assert catalog["counts"] == {"total": 2, "curated": 1, "discovered": 1}
            assert len(catalog["skills"]) == 1
            generate(root)
            assert receipt("2 tracked projects, 1 curated, 1 Radar discovery, 1 skill playbook") == after
            generate(root, check=True)
            assert gallery.read_text(encoding="utf-8") == "Hand-maintained Gallery"
            generated = readme.read_text(encoding="utf-8")
            assert run in generated
            ledger = generated.split(START)[1].split(END)[0]
            assert "2 tracked projects" not in ledger
            assert "Beyond cover" in generated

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
        assert "ex-libris.svg" not in gallery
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

    def test_masthead_keeps_original_scan_and_flush_lining_figures(self):
        from base64 import b64decode
        from hashlib import sha256

        ns = {"s": "http://www.w3.org/2000/svg"}
        for path in (DESKTOP_COVER, MOBILE_COVER, "docs/assets/taste-engraving.svg"):
            raw = (ROOT / path).read_text(encoding="utf-8")
            svg = ET.fromstring(raw)
            rasters = svg.findall(".//s:image", ns)
            assert len(rasters) == 1, path
            href = rasters[0].get("href")
            assert href.startswith("data:image/jpeg;base64,")
            assert sha256(b64decode(href.split(",", 1)[1], validate=True)).hexdigest() == (
                "42387198d9119a25e74dca613ab995ed4d2f24f1724155b86c5821ad24e5b1d0"
            )
            assert any(crop.get("viewBox") == "28 16 904 571" for crop in svg.findall(".//s:svg", ns))
            assert "ex-libris" not in raw.lower()
            alpha = svg.find(".//s:feFuncA", ns)
            assert alpha.get("tableValues").split()[:3] == ["0", ".002", ".035"]
            assert rasters[0].get("filter") == "url(#taste-plate-ink)"
            assert svg.find('.//s:g[@clip-path="url(#taste-plate-crop)"]', ns) is not None
            for channel, low, high in zip("RGB", bytes.fromhex("1b4d89"), bytes.fromhex("6b9bb3")):
                stops = svg.find(f".//s:feFunc{channel}", ns).get("tableValues").split()
                assert round(255 * float(stops[0])) == low
                assert round(255 * float(stops[-1])) == high
            if path.endswith("masthead.svg"):
                figures = [node for node in svg.findall(".//s:text", ns) if node.get("class") == "figure"]
                assert len(figures) == 4 and len({figure.get("y") for figure in figures}) == 1
                assert 'lining-nums tabular-nums' in raw
                assert '.name { font:400 66px' in raw
                assert '.deck { font:italic 18px' in raw and 'fill:#4a4e54' in raw
                assert svg.find("s:rect", ns).get("stroke") == "#ddd9d0"

    def test_mounted_previews_and_readme_hygiene(self):
        import re

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("⭐", readme)
        self.assertNotRegex(readme, r"\x60\d{4}-\d{2}-\d{2} \d{2}:")
        assets = list((ROOT / "assets/almanac").glob("*.svg")) + list(ROOT.glob("taste-*.svg"))
        self.assertEqual(len(assets), 10)
        for path in assets:
            with self.subTest(path=path.name):
                raw = path.read_text(encoding="utf-8")
                svg = ET.fromstring(raw)
                self.assertRegex(svg.tag, r"}svg$")
                self.assertNotRegex(raw, r"(?i)#(?:141b34|4f6b9b|8b2635|14171f|eef2f8|e8edf5|dddad0)|ex[- ]libris|reticle")
                relative = path.relative_to(ROOT).as_posix()
                if path.stem in ("web", "masthead", "masthead-compact"):
                    self.assertIn(relative, readme)
                else:
                    self.assertNotIn(relative, readme)
                if path.name.startswith("taste-"):
                    cli = (ROOT / "guides/cli.md").read_text(encoding="utf-8")
                    self.assertIn(f"../{path.name}", cli)
                self.assertTrue(any(node.get("stroke") == "#ddd9d0" and node.get("rx") == "2"
                                    for node in svg.findall("{*}rect")))
                if path.stem in ("web", "license", "radar", "npm", "taste-badge"):
                    self.assertIn("#eaf1f8" if path.name == "taste-badge.svg" else "#dde8f5", raw)
                    self.assertRegex(raw, r'<text[^>]+fill="#181619"')
                if path.stem.startswith("masthead"):
                    self.assertRegex(raw, r"\.meta \{ font:500 11px [^}]+fill:#626971")
                    self.assertIn("feComponentTransfer", raw)

    def test_readme_has_one_gallery_cta_and_intrinsic_dimensions(self):
        import re

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        groups = re.findall(r'<p align="center">([\s\S]*?)</p>', readme.split("## Quick start")[0])
        badge_rows = [group for group in groups if 'assets/almanac/web.svg' in group]
        self.assertEqual(len(badge_rows), 1)
        tags = re.findall(r'<a href="[^"]+"><img src="(assets/almanac/[^"]+)" width="(\d+)" height="(\d+)" alt="[^"]+"></a>', badge_rows[0])
        self.assertEqual([Path(path).stem for path, _, _ in tags], ["web"])
        for path, width, height in tags:
            svg = ET.parse(ROOT / path).getroot()
            self.assertEqual((svg.get("width"), svg.get("height")), (width, height))
        self.assertNotIn("ARCHIVAL EDITION", readme)
        self.assertNotRegex(readme, r"`{3}mermaid")
        self.assertEqual(readme.count("Open the Taste Gallery"), 1)
        self.assertLessEqual(len(readme.splitlines()), 80)
        self.assertEqual(readme.count("<!-- TASTE:LATEST:START -->"), 1)
        self.assertNotRegex(readme.split(START)[1].split(END)[0], r"\d+ tracked projects")
        self.assertIn('width="820"', readme)

    def test_gallery_engraving_matches_its_source_manifest(self):
        from hashlib import sha256

        manifest = (ROOT / "scripts/gallery-engraving.sha256").read_text().splitlines()
        paths = ["docs/assets/taste-engraving.svg", "docs/assets/taste-engraving.webp"]
        self.assertEqual([f"{sha256((ROOT / path).read_bytes()).hexdigest()}  {path}" for path in paths], manifest)
        webp = (ROOT / paths[1]).read_bytes()
        self.assertEqual((webp[:4], webp[8:12]), (b"RIFF", b"WEBP"))

    def test_readme_ledger_limits_rows_without_altering_catalog(self):
        from scripts.build_catalog import render_readme

        day = "2026-12-07T10:43:44Z"
        items = [{"repo": f"example/repo-{n}", "archive_url": f"https://github.com/example/{n}",
                  "source_url": "https://github.com/example", "latest_change": "Rules updated",
                  "updated_at": day} for n in range(8)]
        scan = {"completed_at": day, "run_url": "https://github.com/example/actions/runs/1"}
        ledger = render_readme({"last_scan": scan, "latest_update": day, "projects": items})
        assert ledger.count(day) == 1
        assert ledger.count("[Archive]") == 5
        assert "`example/repo-0`" in ledger and "example/repo-5" not in ledger
        assert len(items) == 8
        ledger = render_readme({"last_scan": scan, "latest_update": "2026-12-06T10:00:00Z", "projects": []})
        assert "Last completed scan:" in ledger and "Last archive change:" in ledger
        assert "No discoveries or rule changes recorded yet." in ledger and "[Archive]" not in ledger
