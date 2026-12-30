import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.build_catalog import build_catalog, raw_file_entries
from scripts.radar import GitHubAPI, TasteRadar, resolve_archive_dir, write_archive


REPO = "alice/repo"
BASE = "/repos/" + REPO
RULE = "Run all tests before publishing a new version of the package.\n"
COMMIT = "a" * 40
ROOT = "b" * 40
CHILD = "c" * 40


def blob(content):
    data = content.encode()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def item(path, content=RULE, mode="100644"):
    return {"path": path, "type": "blob", "mode": mode, "sha": blob(content)}


def tree(entries, sha=ROOT, truncated=False):
    return {"tree": entries, "sha": sha, "truncated": truncated}


class SnapshotTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        with patch.object(GitHubAPI, "_detect_token", return_value=None), patch("scripts.radar.LLMTasteClient"):
            self.radar = TasteRadar(GitHubAPI())
        self.radar.llm.analyze_taste.return_value = {}
        self.radar.llm.analyze_evolution.return_value = {"evolution_summary": "Updated"}
        self.archive = resolve_archive_dir(REPO)
        self.responses = {
            BASE: {"stargazers_count": 5000},
            BASE + "/commits/HEAD": {"sha": COMMIT, "commit": {"tree": {"sha": ROOT}}},
        }
        self.requests = []
        self.radar.api.request = self.request

    def request(self, url, params=None, **kwargs):
        key = url + ("?recursive=1" if params and params.get("recursive") else "")
        self.requests.append(key)
        if key not in self.responses:
            raise OSError("Missing response: " + key)
        return self.responses[key]

    def setup_tree(self, entries):
        self.responses[BASE + "/git/trees/" + ROOT + "?recursive=1"] = tree(entries)

    def serve(self, *contents):
        for content in contents:
            self.responses[BASE + "/git/blobs/" + blob(content)] = content

    def seed(self, files):
        data = {"files": list(files), "file_shas": {p: blob(c) for p, c in files.items()}}
        write_archive(REPO, files, data)
        self.radar.db[REPO] = {"status": "discovered", **data}
        self.radar._save_db()

    def scan(self):
        with patch("scripts.radar.fetch_trending_repos", return_value=[REPO]):
            return self.radar.scan_trending()

    def test_recursive_intake_uses_pinned_blobs_once_and_keeps_short_references(self):
        paths = ["AGENTS.md", "pkg/core/AGENTS.md", "skills/horizon/SKILL.md",
                 ".agents/skills/debug/SKILL.md", ".cursor/rules/python/base.mdc",
                 ".github/copilot-instructions.md", "examples/tools/SKILL.md", "CLAUDE.md"]
        link = "@AGENTS.md\n"
        self.setup_tree([item(p) for p in paths[:-1]] + [
            item(paths[-1], link), item("nested/CLAUDE.md", mode="120000"),
            item("pkg/README.md"), item("node_modules/x/AGENTS.md")])
        self.serve(RULE, link)
        candidates = self.scan()
        self.assertEqual(len(candidates), 1)
        self.assertTrue(self.radar.process_candidate(candidates[0]))
        meta = json.loads((self.archive / "META.json").read_text())
        self.assertEqual(set(meta["files"]), set(paths))
        self.assertEqual(meta["references"], {"CLAUDE.md": "AGENTS.md"})
        self.assertEqual(meta["source_commit"], COMMIT)
        self.assertEqual(meta["context_paths"], ["examples/tools/SKILL.md"])
        self.assertEqual((self.archive / "CLAUDE.md").read_text(), link)
        self.assertEqual(len([p for p in self.requests if "/git/blobs/" in p]), 2)
        self.assertEqual(len(raw_file_entries(self.archive, Path("."))), len(paths))

    def test_updates_every_path_and_replays_without_downloading_or_duplicating(self):
        self.seed({"AGENTS.md": "old", "CLAUDE.md": "old", ".cursorrules": "keep", "GEMINI.md": "remove"})
        (self.archive / "local.txt").write_text("unrelated")
        new = {"AGENTS.md": "first", "CLAUDE.md": "second", ".cursorrules": "keep", "skills/a/SKILL.md": RULE}
        self.serve("first", "second", RULE)
        snapshot = {p: blob(c) for p, c in new.items()}
        self.assertTrue(self.radar.check_and_handle_evolution(REPO, snapshot))
        for path, text in new.items():
            self.assertEqual((self.archive / path).read_text(), text)
        self.assertFalse((self.archive / "GEMINI.md").exists())
        self.assertEqual((self.archive / "local.txt").read_text(), "unrelated")
        meta = json.loads((self.archive / "META.json").read_text())
        row = json.loads(self.radar.db_path.read_text())[REPO]
        self.assertEqual(meta["file_shas"], snapshot)
        self.assertEqual(meta["files"], row["files"])
        self.assertEqual(set(row["files"]), set(new))
        self.assertCountEqual([e["change"] for e in row["evolution_history"]], ["modified", "modified", "added", "deleted"])
        self.assertEqual(self.radar.llm.analyze_evolution.call_count, 2)
        self.assertEqual(len(self.requests), 3)
        self.assertFalse(self.radar.check_and_handle_evolution(REPO, snapshot))
        self.assertEqual(len(self.requests), 3)
        self.assertEqual(json.loads(self.radar.db_path.read_text())[REPO], row)

    def test_incomplete_read_or_bad_blob_never_advances_any_file(self):
        self.seed({"AGENTS.md": "old", "GEMINI.md": "remove"})
        before = self.radar.db_path.read_bytes(), (self.archive / "META.json").read_bytes()
        self.serve(RULE)
        snapshot = {"AGENTS.md": blob(RULE), "CLAUDE.md": blob("wanted")}
        for bad in (None, "wrong"):
            self.responses[BASE + "/git/blobs/" + blob("wanted")] = bad
            self.assertFalse(self.radar.check_and_handle_evolution(REPO, snapshot))
            self.assertEqual(before, (self.radar.db_path.read_bytes(), (self.archive / "META.json").read_bytes()))
            self.assertEqual((self.archive / "AGENTS.md").read_text(), "old")
            self.assertTrue((self.archive / "GEMINI.md").exists())
        self.serve("wanted")
        self.assertTrue(self.radar.check_and_handle_evolution(REPO, snapshot))
        self.assertEqual((self.archive / "CLAUDE.md").read_text(), "wanted")

    def test_failed_index_write_restores_original_archive_and_history(self):
        self.seed({"AGENTS.md": "before", "GEMINI.md": "remove"})
        old = self.radar.db_path.read_bytes()
        self.serve(RULE)
        with patch.object(self.radar, "_save_db", side_effect=OSError("no space")):
            with self.assertRaises(OSError):
                self.radar.check_and_handle_evolution(REPO, {"AGENTS.md": blob(RULE)})
        self.assertEqual((self.archive / "AGENTS.md").read_text(), "before")
        self.assertEqual((self.archive / "GEMINI.md").read_text(), "remove")
        self.assertEqual(self.radar.db_path.read_bytes(), old)
        self.assertEqual(self.radar.db, json.loads(old))

    def test_curated_file_list_stays_bound_to_curated_directory(self):
        directory = Path("curated/alice")
        directory.mkdir(parents=True)
        (directory / "rules.md").write_text("edited")
        self.radar.db[REPO] = {"status": "curated", "dir": str(directory), "files": ["rules.md"]}
        self.setup_tree([item("skills/tool/SKILL.md")])
        self.serve(RULE)
        self.scan()
        self.assertEqual(self.radar.db[REPO]["files"], ["rules.md"])
        self.assertEqual((directory / "rules.md").read_text(), "edited")
        meta = json.loads((self.archive / "META.json").read_text())
        self.assertEqual(meta["files"], ["skills/tool/SKILL.md"])
        self.assertEqual(self.radar.db[REPO]["file_shas"], meta["file_shas"])
        self.assertEqual(self.radar.db[REPO]["source_commit"], COMMIT)

    def test_recheck_and_targeted_run_do_not_depend_on_discovery_rank(self):
        self.seed({"AGENTS.md": "old"})
        self.setup_tree([item("AGENTS.md")])
        self.serve(RULE)
        self.radar.llm.analysis_receipt.return_value = {}
        with patch("scripts.radar.fetch_trending_repos", side_effect=AssertionError("unexpected discovery")):
            self.radar.run(max_new=0, recheck=5)
            self.assertEqual((self.archive / "AGENTS.md").read_text(), RULE)
            self.requests.clear()
            self.radar.run(refresh=[REPO.upper(), REPO])
        self.assertEqual(self.requests.count(BASE + "/commits/HEAD"), 1)
        self.assertFalse(any("/git/blobs/" in u for u in self.requests))
        self.assertEqual(list(self.radar.db), [REPO])

    def test_budget_and_unknown_modes_cannot_turn_into_deletions(self):
        self.seed({"AGENTS.md": RULE})
        self.setup_tree([item("AGENTS.md", mode="000000")])
        self.scan()
        self.assertEqual(self.radar.db[REPO]["files"], ["AGENTS.md"])
        self.setup_tree([item("other/AGENTS.md", "other")])
        with patch("scripts.radar.MAX_BLOBS", 0):
            self.scan()
        self.assertTrue((self.archive / "AGENTS.md").is_file())
        self.assertIn(REPO, self.radar.failed)

    def test_matching_index_does_not_hide_missing_or_stale_files(self):
        self.seed({"AGENTS.md": RULE, "CLAUDE.md": RULE})
        (self.archive / "AGENTS.md").write_text("stale")
        (self.archive / "CLAUDE.md").unlink()
        self.serve(RULE)
        self.assertTrue(self.radar.check_and_handle_evolution(REPO, self.radar.db[REPO]["file_shas"]))
        for path in ("CLAUDE.md", "AGENTS.md"):
            self.assertEqual((self.archive / path).read_text(), RULE)
        self.assertNotIn("evolution_history", self.radar.db[REPO])
        self.assertEqual(len(self.requests), 1)

    def test_truncated_tree_restarts_from_pinned_root_or_preserves_state(self):
        self.seed({"AGENTS.md": RULE})
        key = BASE + "/git/trees/" + ROOT
        self.responses[key + "?recursive=1"] = tree([item("false/AGENTS.md")], truncated=True)
        self.responses[key] = tree([{"path": "src", "mode": "040000", "type": "tree", "sha": CHILD}])
        self.scan()
        self.assertEqual(self.radar.db[REPO]["files"], ["AGENTS.md"])
        self.responses[BASE + "/git/trees/" + CHILD + "?recursive=1"] = tree([item("AGENTS.md")], CHILD)
        self.serve(RULE)
        self.scan()
        self.assertEqual(self.radar.db[REPO]["files"], ["src/AGENTS.md"])
        self.assertFalse((self.archive / "AGENTS.md").exists())

    def test_only_a_complete_empty_tree_deletes_the_last_file(self):
        self.seed({"AGENTS.md": RULE})
        self.responses[BASE + "/git/trees/" + ROOT + "?recursive=1"] = {"sha": ROOT, "tree": []}
        self.scan()
        self.assertEqual(self.radar.db[REPO]["files"], ["AGENTS.md"])
        self.setup_tree([])
        self.scan()
        self.assertEqual(self.radar.db[REPO]["files"], [])
        self.assertFalse((self.archive / "AGENTS.md").exists())
        self.assertEqual(self.radar.db[REPO]["evolution_history"][0]["change"], "deleted")
        project = build_catalog(Path.cwd())["projects"][0]
        self.assertEqual(project["analysis_reason"], "file_deleted")
        self.assertEqual(project["latest_change"], "File deleted")
        self.assertIs(project["llm_powered"], False)
        self.radar.llm.analyze_evolution.assert_not_called()
        self.radar.llm.analyze_taste.assert_not_called()

    def test_baseline_dry_run_and_addition_only(self):
        self.radar.db[REPO] = {"status": "discovered"}
        self.serve(RULE)
        snapshot = {"AGENTS.md": blob(RULE)}
        self.radar.dry_run = True
        self.radar.check_and_handle_evolution(REPO, snapshot)
        self.assertEqual(self.radar.db[REPO], {"status": "discovered"})
        self.assertFalse(self.radar.db_path.exists())
        self.radar.dry_run = False
        self.radar.check_and_handle_evolution(REPO, snapshot)
        self.assertEqual((self.archive / "AGENTS.md").read_text(), RULE)
        self.assertNotIn("evolution_history", self.radar.db[REPO])
        self.serve("new")
        self.radar.check_and_handle_evolution(REPO, {**snapshot, "nested/SKILL.md": blob("new")})
        self.assertEqual(self.radar.db[REPO]["evolution_history"][0]["change"], "added")
        project = build_catalog(Path.cwd())["projects"][0]
        self.assertEqual(project["analysis_reason"], "file_added")
        self.assertEqual(project["latest_change"], "File added")
        self.assertIs(project["llm_powered"], False)
        self.radar.llm.analyze_evolution.assert_not_called()
        self.radar.llm.analyze_taste.assert_not_called()

    def test_code_search_expands_the_whole_tree_and_rejects_partial_intake(self):
        self.setup_tree([item("skills/a/SKILL.md"), item("AGENTS.md", "other")])
        self.serve(RULE)
        with patch.object(self.radar.api, "search_code", return_value=[
            {"repository": {"full_name": REPO}, "path": "skills/a/SKILL.md"}]):
            candidate = self.radar.scan_code_search(max_results=1)[0]
        self.assertEqual(set(candidate["files"]), {"AGENTS.md", "skills/a/SKILL.md"})
        self.assertFalse(self.radar.process_candidate(candidate))
        self.assertFalse(self.archive.exists())
        self.assertNotIn(REPO, self.radar.db)
