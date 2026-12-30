import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from scripts.build_catalog import END, START, generate, validate_analysis_receipt
from scripts.radar import TasteRadar, blob_sha, resolve_archive_dir


REPO = "example/tools"
RULE = "Run the focused test before merging a change to the command line.\n"
SECOND = "Verify the full command line suite on both Mac and Linux before merging.\n"
THIRD = "Review release notes with two maintainers before publishing a package.\n"
PROFILE = {
    "archetype": "Engineering Craft", "one_line_vibe": "Focused tests first.",
    "highlights": ["Focused tests"], "engineering_assessment": "Checks the CLI.",
    "key_directives": ["Run the focused test"],
}
EVOLUTION = {
    "evolution_summary": "The suite now covers both platforms.",
    "key_changes": ["Model text"], "vibe_shift": "Broader testing.",
}


def sha(text):
    return blob_sha(text.encode())


def completion(data):
    return {"choices": [{"message": {"content": json.dumps(data)}}]}


class BackfillTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.root = Path.cwd()
        Path("docs").mkdir()
        Path("README.md").write_text(f"{START}\n{END}\n")
        env = patch.dict(os.environ, {"OPENAI_API_KEY": "test-placeholder", "RADAR_MODEL": "deepseek-v4.1-flash"}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        post = patch("scripts.llm_client._post_json_with_retry")
        self.post = post.start()
        self.addCleanup(post.stop)
        self.api = Mock()
        self.api.get_repo.return_value = {"stargazers_count": 2500, "description": "CLI tools"}
        self.blobs = {sha(s): s for s in (RULE, SECOND, THIRD, "AGENTS.md")}
        self.api.get_file_content.side_effect = lambda repo, path, key: self.blobs[key]
        self.archive = resolve_archive_dir(REPO)
        self.candidate = {
            "repo": REPO, "files": ["CLAUDE.md", "AGENTS.md"],
            "file_shas": {"CLAUDE.md": sha("AGENTS.md"), "AGENTS.md": sha(RULE)},
        }

    def discover(self, response):
        self.post.return_value = response
        radar = TasteRadar(self.api)
        self.assertTrue(radar.process_candidate(self.candidate))
        self.post.reset_mock()
        return radar

    def test_new_failure_waits_until_next_run_and_success_is_never_billed_again(self):
        radar = TasteRadar(self.api)
        self.post.return_value = {"choices": [{"finish_reason": "length"}]}
        with patch.object(radar, "scan_trending", return_value=[self.candidate]):
            radar.run(max_new=1, retry_failed=12)
        self.post.assert_called_once()
        row = radar.db[REPO]
        self.assertEqual(row["analysis_reason"], "output_truncated")
        self.assertEqual(row["retry_source"], {"file": "AGENTS.md", "sha": sha(RULE)})
        self.post.return_value = completion(EVOLUTION)
        radar.check_and_handle_evolution(REPO, {"AGENTS.md": sha(SECOND)})
        history = radar.db[REPO]["evolution_history"]
        self.post.reset_mock()
        self.post.return_value = completion(PROFILE)
        receipt = TasteRadar(self.api).run(max_new=0, retry_failed=1)
        validate_analysis_receipt(receipt)
        self.post.assert_called_once()
        prompt = self.post.call_args.args[1]["messages"][1]["content"]
        self.assertIn(RULE, prompt)
        self.assertNotIn(SECOND, prompt)
        updated = TasteRadar(self.api).db[REPO]
        self.assertEqual(updated["discovered_at"], row["discovered_at"])
        self.assertEqual(updated["evolution_history"], history)
        self.assertTrue(updated["llm_powered"])
        self.assertNotIn("retry_source", updated)
        meta = json.loads((self.archive / "META.json").read_text())
        self.assertEqual(meta["assessment"], PROFILE["engineering_assessment"])
        self.assertEqual(meta["analysis_reason"], "model")
        self.assertEqual((self.archive / "AGENTS.md").read_text(), SECOND)
        self.assertEqual(generate(self.root)["projects"][0]["vibe"], PROFILE["one_line_vibe"])
        self.assertEqual(TasteRadar(self.api).run(max_new=0, retry_failed=12)["provider_requests"], 0)
        self.post.assert_called_once()

    def test_historical_diff_uses_both_original_blobs_and_keeps_later_events(self):
        radar = self.discover(completion(PROFILE))
        self.post.return_value = {}
        radar.check_and_handle_evolution(REPO, {"AGENTS.md": sha(SECOND)})
        self.post.return_value = completion(EVOLUTION)
        radar.check_and_handle_evolution(REPO, {"AGENTS.md": sha(THIRD)})
        before = radar.db[REPO]["evolution_history"]
        self.assertEqual([e["analysis_reason"] for e in before], ["request_error", "file_deleted", "model"])
        self.post.reset_mock()
        saved = (self.archive / "META.json").read_bytes()
        radar = TasteRadar(self.api)
        receipt = radar.run(max_new=0, retry_failed=12)
        self.assertEqual(receipt["model_completed"], 1)
        self.post.assert_called_once()
        prompt = self.post.call_args.args[1]["messages"][1]["content"]
        self.assertIn(RULE, prompt)
        self.assertIn(SECOND, prompt)
        self.assertNotIn(THIRD, prompt)
        history = TasteRadar(self.api).db[REPO]["evolution_history"]
        self.assertEqual(history[1:], before[1:])
        event = history[0]
        self.assertEqual(event["timestamp"], before[0]["timestamp"])
        self.assertEqual(event["summary"], EVOLUTION["evolution_summary"])
        self.assertEqual(event["key_changes"], before[0]["key_changes"])
        self.assertEqual(event["analysis_reason"], "model")
        self.assertEqual((self.archive / "META.json").read_bytes(), saved)

    def test_explicit_failure_allowlist_and_rotation_past_unavailable_input(self):
        radar = self.discover(completion(PROFILE))
        base = {"change": "modified", "old_sha": sha(RULE), "new_sha": sha(SECOND),
                "file": "AGENTS.md", "llm_powered": False, "timestamp": "2026-11-10T00:00:00Z"}
        skip = [dict(base, analysis_reason=r) for r in
                ("model", "trivial", "file_added", "file_deleted", "identical_prompt_slices",
                 "unknown", "not_configured", "http_invalid", None)]
        skip.extend([dict(base, llm_powered=True, analysis_reason="http_403"),
                     dict(base, change="added", analysis_reason="request_error")])
        pending = [dict(base, old_sha="d" * 40, analysis_reason="http_502", summary="Preserve me"),
                   dict(base, analysis_reason="provider_blocked")]
        radar.db[REPO]["evolution_history"] = skip + pending
        radar._save_db()
        self.api.get_file_content.side_effect = OSError("Unavailable")
        radar.run(max_new=0, retry_failed=1)
        self.post.assert_not_called()
        self.assertEqual(radar.db[REPO]["evolution_history"][-2]["summary"], "Preserve me")
        self.api.get_file_content.side_effect = lambda repo, path, key: self.blobs[key]
        self.post.return_value = completion(EVOLUTION)
        radar = TasteRadar(self.api)
        radar.run(max_new=0, retry_failed=1)
        self.post.assert_called_once()
        history = radar.db[REPO]["evolution_history"]
        self.assertEqual(history[:-2], skip)
        self.assertTrue(history[-1]["llm_powered"])

    def test_blocked_service_preserves_the_fallback_and_stops_the_batch(self):
        radar = self.discover({})
        self.post.return_value = {}
        radar.check_and_handle_evolution(REPO, {"AGENTS.md": sha(SECOND)})
        meta = (self.archive / "META.json").read_bytes()
        self.post.reset_mock()
        self.post.side_effect = HTTPError("https://example.invalid", 403, "Denied", {}, None)
        receipt = TasteRadar(self.api).run(max_new=0, retry_failed=12)
        validate_analysis_receipt(receipt)
        self.post.assert_called_once()
        self.assertEqual(receipt["blocked_http_status"], 403)
        self.assertEqual(meta, (self.archive / "META.json").read_bytes())
        self.assertFalse(TasteRadar(self.api).db[REPO]["llm_powered"])

    def test_disabled_and_preview_modes_do_not_call_or_mutate(self):
        self.discover({})
        self.api.reset_mock()
        before = Path("data/seen_repos.json").read_bytes()
        TasteRadar(self.api, dry_run=True).run(max_new=0, retry_failed=5)
        TasteRadar(self.api, save_tastes=False).run(max_new=0, retry_failed=5)
        TasteRadar(self.api).run(max_new=0)
        with patch.dict(os.environ, {}, clear=True):
            TasteRadar(self.api).run(max_new=0, retry_failed=5)
        self.post.assert_not_called()
        self.api.get_file_content.assert_not_called()
        self.assertEqual(Path("data/seen_repos.json").read_bytes(), before)

    def test_legacy_discovery_requires_intact_inputs_and_matching_metadata(self):
        radar = self.discover({})
        del radar.db[REPO]["retry_source"]
        radar._save_db()
        (self.archive / "AGENTS.md").write_text(THIRD)
        self.post.return_value = completion(PROFILE)
        radar.run(max_new=0, retry_failed=12)
        self.post.assert_not_called()
        self.assertEqual(radar.retry_stats["unavailable"], 1)
        (self.archive / "AGENTS.md").write_text(RULE)
        radar.run(max_new=0, retry_failed=12)
        self.post.assert_called_once()
        self.assertIn(RULE, self.post.call_args.args[1]["messages"][1]["content"])
        self.assertNotIn("last_retry_at", radar.db[REPO])

    def test_recovered_profile_rolls_back_if_index_cannot_be_saved(self):
        radar = self.discover({})
        original = (self.archive / "META.json").read_bytes()
        self.post.return_value = completion(PROFILE)
        with patch.object(radar, "_save_db", side_effect=OSError("Disk full")), self.assertRaises(OSError):
            radar.run(max_new=0, retry_failed=12)
        self.assertEqual((self.archive / "META.json").read_bytes(), original)
        self.assertEqual(TasteRadar(self.api).db, radar.db)
        self.assertFalse(radar.db[REPO]["llm_powered"])

    def test_legacy_formatting_change_is_reclassified_once_without_a_request(self):
        radar = self.discover(completion(PROFILE))
        self.blobs[sha(RULE + "\n")] = RULE + "\n"
        radar.db[REPO]["evolution_history"] = [{
            "old_sha": sha(RULE), "new_sha": sha(RULE + "\n"), "file": "AGENTS.md",
            "analysis_reason": "http_402", "llm_powered": False, "timestamp": "2026-11-10T00:00:00Z",
        }]
        radar._save_db()
        radar.run(max_new=0, retry_failed=1)
        self.post.assert_not_called()
        self.assertEqual(radar.retry_stats["deterministic"], 1)
        self.assertEqual(radar.retry_stats["remaining"], 0)
        self.assertEqual(TasteRadar(self.api).db[REPO]["evolution_history"][0]["analysis_reason"], "trivial")

    def test_only_an_explicit_failure_can_shift_the_sample_to_a_late_change(self):
        radar = self.discover(completion(PROFILE))
        shared = "Shared rule.\n" * 500
        old, new = shared + RULE, shared + SECOND
        self.blobs.update({sha(old): old, sha(new): new})
        event = {"old_sha": sha(old), "new_sha": sha(new), "file": "AGENTS.md", "llm_powered": False,
                 "analysis_reason": "provider_blocked", "timestamp": "2026-11-10T00:00:00Z"}
        skipped = dict(event, analysis_reason="identical_prompt_slices", timestamp="2026-11-11T00:00:00Z")
        radar.db[REPO]["evolution_history"] = [event, skipped]
        radar._save_db()
        self.post.return_value = completion(EVOLUTION)
        radar.run(max_new=0, retry_failed=12)
        self.post.assert_called_once()
        prompt = self.post.call_args.args[1]["messages"][1]["content"]
        self.assertIn(RULE, prompt)
        self.assertIn(SECOND, prompt)
        history = radar.db[REPO]["evolution_history"]
        self.assertEqual(history[1], skipped)
        self.assertTrue(history[0]["llm_powered"])
        self.assertTrue(any("full command line" in s for s in history[0]["key_changes"]))
