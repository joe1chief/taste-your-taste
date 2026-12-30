"""Offline coverage of LLM failures, honest accounting, and safe recovery."""
import contextlib
from http.client import IncompleteRead
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from urllib.error import HTTPError
from unittest.mock import Mock, patch

from scripts.build_catalog import validate_analysis_receipt, generate, GITHUB, START, END
from scripts.check_model import main as check_model
from scripts.llm_client import LLMTasteClient, _post_json_with_retry
from scripts.radar import TasteRadar, write_archive


def denied(code=403, error_code="unsupported_country_region_territory"):
    # Deliberately untrusted body/URL/message. None may leak into receipt or logs.
    body = json.dumps({"error": {"code": error_code, "message": "PRIVATE-SENTINEL"}}).encode()
    return HTTPError("https://example.invalid/?private=SENSITIVE-URL", code, "PRIVATE-ERROR", {}, io.BytesIO(body))


def response(payload):
    return {"choices": [{"message": {"content": json.dumps(payload)}}]}


VALID_TASTE = {
    "archetype": "Engineering Craft",
    "one_line_vibe": "Test every assumption.",
    "highlights": ["Run the complete test suite."],
    "engineering_assessment": "The repository defines a clear testing rule.",
    "key_directives": ["Run the complete test suite."],
}
VALID_EVOLUTION = {
    "evolution_summary": "Test policy changed.",
    "key_changes": ["A model-proposed line."],
    "vibe_shift": "Tighter test policy.",
}
OLD = "Old rule: always document the design.\n"
NEW = "New rule: run the complete tests before commit.\n"


class ModelHealthTest(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.client = LLMTasteClient(api_key="test-placeholder", base_url="https://example.invalid/v1")
        self.stdout = io.StringIO()
        self.quiet = contextlib.redirect_stdout(self.stdout)
        self.quiet.__enter__()
        self.addCleanup(self.quiet.__exit__, None, None, None)

    def taste(self, client=None):
        return (client or self.client).analyze_taste("alice/repo", 2000, "Sample", "AGENTS.md", NEW)

    def evolution(self, client=None, old=OLD, new=NEW):
        return (client or self.client).analyze_evolution("alice/repo", "AGENTS.md", old, new)

    def test_403_circuit_covers_evolution_and_intake_and_new_scan_recovers(self):
        with patch("scripts.llm_client._post_json_with_retry", side_effect=denied()) as post:
            self.assertFalse(self.evolution()["llm_powered"])
            self.assertEqual(self.taste()["analysis_reason"], "provider_blocked")
            self.assertEqual(self.evolution()["analysis_reason"], "provider_blocked")
            post.assert_called_once()
        receipt = self.client.analysis_receipt()
        validate_analysis_receipt(receipt)
        self.assertEqual(receipt["state"], "degraded")
        self.assertEqual(receipt["provider_requests"], 1)
        self.assertEqual(receipt["provider_failures"], 1)
        self.assertEqual(receipt["model_completed"], 0)
        self.assertEqual(receipt["deterministic"], 3)
        self.assertEqual(receipt["blocked_http_status"], 403)
        self.assertEqual(receipt["blocked_error_code"], "unsupported_country_region_territory")
        self.assertEqual(receipt["reasons"], {"http_403": 1, "provider_blocked": 2})
        self.assertNotIn("PRIVATE", self.stdout.getvalue())
        self.assertNotIn("SENSITIVE", json.dumps(receipt))
        fresh = LLMTasteClient(api_key="test-placeholder", base_url="https://example.invalid/v1")
        with patch("scripts.llm_client._post_json_with_retry", return_value=response(VALID_TASTE)) as post:
            self.assertTrue(self.taste(fresh)["llm_powered"])
            post.assert_called_once()
        self.assertEqual(fresh.analysis_receipt()["state"], "healthy")
        validate_analysis_receipt(fresh.analysis_receipt())

    def test_actual_http_retry_logic_does_not_retry_403(self):
        with patch("scripts.llm_client.urllib.request.urlopen", side_effect=denied()) as opened, patch("scripts.llm_client.time.sleep") as sleep:
            with self.assertRaises(HTTPError):
                _post_json_with_retry("https://example.invalid/v1/chat/completions", {}, {})
            opened.assert_called_once()
            sleep.assert_not_called()

    def test_check_requires_a_valid_analysis_and_keeps_the_result_private(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "PRIVATE-KEY"}), \
                patch("scripts.llm_client._post_json_with_retry", side_effect=[response(VALID_TASTE), response({})]), \
                patch("urllib.request.urlopen") as catalog:
            self.assertEqual(check_model(), 0)
            self.assertEqual(check_model(), 1)
            catalog.assert_not_called()
        self.assertEqual(check_model(), 1)
        output = self.stdout.getvalue()
        self.assertIn('"model_completed": 1', output)
        self.assertNotIn(VALID_TASTE["one_line_vibe"], output)
        self.assertNotIn("PRIVATE", output)

    def test_flash_preserves_output_budget_for_intake_and_evolution(self):
        flash = LLMTasteClient(api_key="test-placeholder", model="deepseek-v4.1-flash")
        with patch("scripts.llm_client._post_json_with_retry",
                   side_effect=[response(VALID_TASTE), response(VALID_EVOLUTION), response(VALID_TASTE)]) as post:
            self.assertTrue(self.taste(flash)["llm_powered"])
            self.assertTrue(self.evolution(flash)["llm_powered"])
            self.assertTrue(self.taste()["llm_powered"])
            intake, evolution, generic = (c.args[1] for c in post.call_args_list)
            self.assertEqual(intake["thinking"], {"type": "disabled"})
            self.assertEqual(evolution["thinking"], {"type": "disabled"})
            self.assertEqual((intake["max_tokens"], evolution["max_tokens"]), (1000, 800))
            self.assertNotIn("thinking", generic)
        validate_analysis_receipt(flash.analysis_receipt())

    def test_length_cutoff_is_reported_even_if_the_partial_object_parses(self):
        cut = response(VALID_TASTE)
        cut["choices"][0]["finish_reason"] = "length"
        partial = {"choices": [{"finish_reason": "length", "message": {"content": '{"summary":"PRIVATE'}}]}
        with patch("scripts.llm_client._post_json_with_retry",
                   side_effect=[cut, partial, response(VALID_EVOLUTION)]):
            self.assertEqual(self.taste()["analysis_reason"], "output_truncated")
            self.assertEqual(self.evolution()["analysis_reason"], "output_truncated")
            self.assertTrue(self.evolution()["llm_powered"])
        receipt = self.client.analysis_receipt()
        validate_analysis_receipt(receipt)
        self.assertEqual(receipt["reasons"], {"output_truncated": 2, "model": 1})
        self.assertEqual(receipt["provider_failures"], 2)
        self.assertEqual(receipt["state"], "degraded")
        self.assertNotIn("PRIVATE", self.stdout.getvalue())

    def test_check_distinguishes_denial_from_missing_model_without_leaking_details(self):
        for body, hint in [
            (b'{"error":{"message":"No access to model PRIVATE"}}', "model_access"),
            (b'{"message":"IP address not allowed PRIVATE"}', "network_policy"),
            (b'{"error":{"type":"insufficient_quota","message":"PRIVATE"}}', "quota"),
            (b'{"error":{"code":"PRIVATE","message":"PRIVATE"}}', "unclassified_json"),
            (b'<html>PRIVATE</html>', "html"),
        ]:
            exc = HTTPError("https://example.invalid/PRIVATE", 403, "PRIVATE", {}, io.BytesIO(body))
            with self.subTest(hint=hint), patch.dict(os.environ, {
                "OPENAI_API_KEY": "PRIVATE-KEY", "LLM_MODEL": "PRIVATE-MODEL",
                "OPENAI_BASE_URL": "https://example.invalid/PRIVATE",
            }), patch("scripts.llm_client._post_json_with_retry", side_effect=exc), \
                    patch("urllib.request.urlopen", return_value=io.BytesIO(b'{"data":[{"id":"PRIVATE-OTHER"}]}')):
                self.assertEqual(check_model(), 1)
                self.assertIn("denial_hint=" + hint, self.stdout.getvalue())
                self.assertIn("catalog=not_listed", self.stdout.getvalue())
                self.assertNotIn("PRIVATE", self.stdout.getvalue())

    def test_radar_candidate_must_be_listed_and_return_a_valid_analysis(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "PRIVATE-KEY", "LLM_MODEL": "original",
                                     "RADAR_MODEL": "candidate", "OPENAI_BASE_URL": "https://example.invalid/v1"}), \
                patch("urllib.request.urlopen", side_effect=[
                    io.BytesIO(b'{"data":[{"id":"original"}]}'),
                    io.BytesIO(b'{"data":[{"id":"candidate"}]}'),
                    io.BytesIO(b'{"data":[{"id":"candidate"}]}'),
                ]) as catalog, patch("scripts.llm_client._post_json_with_retry",
                                      side_effect=[response({}), response(VALID_TASTE)]) as post:
            self.assertEqual(check_model(), 1)
            post.assert_not_called()
            self.assertEqual(check_model(), 1)
            self.assertEqual(check_model(), 0)
            self.assertEqual(catalog.call_args.args[0].full_url, "https://example.invalid/v1/models")
            self.assertEqual(post.call_args.args[0], "https://example.invalid/v1/chat/completions")
            self.assertEqual(post.call_args.args[1]["model"], "candidate")
            self.assertEqual(LLMTasteClient().model, "original")
            self.assertNotIn("candidate", self.stdout.getvalue())

    def test_check_reports_only_membership_or_status_of_the_configured_catalog(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "PRIVATE", "LLM_MODEL": "PRIVATE-MODEL"}), \
                patch("scripts.llm_client._post_json_with_retry", side_effect=[denied(), denied()]), \
                patch("urllib.request.urlopen", side_effect=[io.BytesIO(b'{"data":[{"id":"PRIVATE-MODEL"}]}'), denied()]):
            self.assertEqual(check_model(), 1)
            self.assertEqual(check_model(), 1)
        output = self.stdout.getvalue()
        self.assertIn("catalog=listed", output)
        self.assertIn("catalog=http_403", output)
        self.assertNotIn("PRIVATE", output)

    def test_radar_override_covers_intake_and_evolution_and_can_be_removed(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, {
            "OPENAI_API_KEY": "test-placeholder", "OPENAI_BASE_URL": "https://example.invalid/v1",
            "LLM_MODEL": "original", "RADAR_MODEL": "verified",
        }), patch("scripts.llm_client._post_json_with_retry",
                  side_effect=[response(VALID_TASTE), response(VALID_EVOLUTION), response(VALID_TASTE)]) as post:
            db = str(Path(root) / "seen.json")
            client = TasteRadar(Mock(), db_path=db).llm
            self.assertTrue(self.taste(client)["llm_powered"])
            self.assertTrue(self.evolution(client)["llm_powered"])
            self.assertEqual(client.analysis_receipt()["model_completed"], 2)
            os.environ["RADAR_MODEL"] = ""
            self.assertTrue(self.taste(TasteRadar(Mock(), db_path=db).llm)["llm_powered"])
            self.assertEqual([c.args[1]["model"] for c in post.call_args_list],
                             ["verified", "verified", "original"])
            self.assertTrue(all(c.args[0] == "https://example.invalid/v1/chat/completions"
                                for c in post.call_args_list))

    def test_actual_http_retry_policy_retains_transient_retries(self):
        for code in (429, 500):
            with self.subTest(code=code):
                ok = Mock()
                ok.__enter__ = Mock(return_value=io.BytesIO(b'{"ok": true}'))
                ok.__exit__ = Mock(return_value=False)
                with patch("scripts.llm_client.urllib.request.urlopen", side_effect=[denied(code), ok]) as opened, patch("scripts.llm_client.time.sleep") as sleep:
                    self.assertEqual(_post_json_with_retry("https://example.invalid/v1/chat/completions", {}, {}), {"ok": True})
                    self.assertEqual(opened.call_count, 2)
                    sleep.assert_called_once()

    def test_untrusted_body_and_invalid_json_do_not_leak_or_count_as_success(self):
        with patch("scripts.llm_client._post_json_with_retry", side_effect=denied(error_code="PRIVATE-SENTINEL")):
            self.taste()
        self.assertIsNone(self.client.analysis_receipt()["blocked_error_code"])
        self.assertNotIn("PRIVATE", self.stdout.getvalue())
        other = LLMTasteClient(api_key="test-placeholder")
        with patch("scripts.llm_client._post_json_with_retry", return_value=response({})):
            self.assertFalse(self.taste(other)["llm_powered"])
        self.assertEqual(other.analysis_receipt()["state"], "degraded")
        self.assertEqual(other.analysis_receipt()["provider_failures"], 1)
        self.assertIsNone(other.analysis_receipt()["blocked_http_status"])

    def test_interrupted_denial_body_does_not_interrupt_archive_fallback(self):
        exc = denied()
        exc.read = Mock(side_effect=IncompleteRead(b"", 10))
        with patch("scripts.llm_client._post_json_with_retry", side_effect=exc):
            self.assertEqual(self.taste()["analysis_reason"], "http_403")
        receipt = self.client.analysis_receipt()
        validate_analysis_receipt(receipt)
        self.assertEqual(receipt["state"], "degraded")
        self.assertIsNone(receipt["blocked_error_code"])

    def test_rate_limit_and_malformed_response_do_not_open_auth_circuit(self):
        with patch("scripts.llm_client._post_json_with_retry", side_effect=[denied(429), response(VALID_TASTE)]) as post:
            self.assertFalse(self.taste()["llm_powered"])
            self.assertTrue(self.taste()["llm_powered"])
            self.assertEqual(post.call_count, 2)
        receipt = self.client.analysis_receipt()
        validate_analysis_receipt(receipt)
        self.assertEqual(receipt["state"], "degraded")
        self.assertEqual(receipt["model_completed"], 1)
        self.assertIsNone(receipt["blocked_http_status"])

    def test_full_diff_with_identical_samples_does_not_call_provider(self):
        shared = "A shared instruction line.\n" * 300
        old = shared + "- Always pin prior tool versions in CI.\n"
        new = shared + "- Always verify the final artifact before release.\n"
        with patch("scripts.llm_client._post_json_with_retry") as post:
            result = self.evolution(old=old, new=new)
            self.assertFalse(result["llm_powered"])
            self.assertFalse(result["trivial"])
            self.assertEqual(result["analysis_reason"], "identical_prompt_slices")
            self.assertTrue(any("Added" in x and "final artifact" in x for x in result["key_changes"]))
            self.assertTrue(any("Removed" in x and "prior tool" in x for x in result["key_changes"]))
            self.assertTrue(self.evolution(old=old, new=old)["trivial"])
            self.assertTrue(self.evolution(old=old, new=old.replace("\n", "  \n"))["trivial"])
            post.assert_not_called()
        self.assertEqual(self.client.analysis_receipt()["state"], "not_exercised")
        validate_analysis_receipt(self.client.analysis_receipt())

    def test_model_evolution_preserves_signed_actual_diff(self):
        with patch("scripts.llm_client._post_json_with_retry", return_value=response(VALID_EVOLUTION)) as post:
            result = self.evolution()
            self.assertTrue(result["llm_powered"])
            self.assertEqual(result["evolution_summary"], "Test policy changed.")
            self.assertNotIn("A model-proposed line.", result["key_changes"])
            self.assertTrue(any("Added" in x and "complete tests" in x for x in result["key_changes"]))
            self.assertTrue(any("Removed" in x and "document the design" in x for x in result["key_changes"]))
            post.assert_called_once()

    def test_absent_api_key_is_not_healthy(self):
        client = LLMTasteClient()
        with patch("scripts.llm_client._post_json_with_retry") as post:
            result = self.taste(client)
            self.assertEqual(result["analysis_reason"], "not_configured")
            post.assert_not_called()
        self.assertEqual(client.analysis_receipt()["state"], "not_configured")

    def test_radar_run_archives_without_model_and_publishes_only_safe_receipt(self):
        api = Mock()
        api.get_repo.return_value = {"stargazers_count": 2000, "language": "Python", "html_url": "https://github.com/alice/first"}
        api.get_file_content.return_value = NEW * 3
        with tempfile.TemporaryDirectory() as temp:
            prior = Path.cwd()
            try:
                os.chdir(temp)
                radar = TasteRadar(api)
                radar.llm = self.client
                candidates = [{"repo": f"alice/{name}", "files": ["AGENTS.md"], "file_shas": {"AGENTS.md": "safe"}}
                              for name in ("first", "second")]
                radar.db["alice/updated"] = {"status": "discovered", "files": ["AGENTS.md"],
                                             "file_shas": {"AGENTS.md": "old"}}
                write_archive("alice/updated", {"AGENTS.md": OLD}, {"stars": 2000})
                def scan():
                    self.assertTrue(radar.check_and_handle_evolution("alice/updated", {"AGENTS.md": "new"}))
                    return candidates
                with patch.object(radar, "scan_trending", side_effect=scan), patch("scripts.llm_client._post_json_with_retry", side_effect=denied()) as post:
                    receipt = radar.run(max_new=2)
                    post.assert_called_once()
                root = Path(temp)
                self.assertEqual(receipt["state"], "degraded")
                self.assertEqual(receipt["analyses"], 3)
                self.assertEqual(receipt["provider_requests"], 1)
                self.assertEqual(receipt["model_completed"], 0)
                history = radar.db["alice/updated"]["evolution_history"]
                self.assertEqual(history[-1]["analysis_reason"], "http_403")
                self.assertFalse(history[-1]["llm_powered"])
                self.assertEqual((root / "discovered/alice/updated/AGENTS.md").read_text(), NEW * 3)
                self.assertEqual(radar.db["alice/first"]["analysis_reason"], "provider_blocked")
                self.assertFalse(radar.db["alice/second"]["llm_powered"])
                for name in ("first", "second"):
                    self.assertEqual((root / f"discovered/alice/{name}/AGENTS.md").read_text(), NEW * 3)
                    self.assertFalse(json.loads((root / f"discovered/alice/{name}/META.json").read_text())["llm_powered"])
                (root / "README.md").write_text(f"{START}\nold\n{END}\n")
                catalog = generate(root, record_scan=True, run_url=f"{GITHUB}/actions/runs/123", analysis_receipt=receipt)
                self.assertEqual(catalog["last_scan"]["analysis"], receipt)
                self.assertEqual(catalog["counts"]["total"], 3)
                self.assertEqual(catalog["projects"][0]["llm_powered"], False)
                self.assertEqual(generate(root, check=True), catalog)
                self.assertNotIn("PRIVATE", json.dumps(catalog["last_scan"]["analysis"]))
                self.assertNotIn("SENSITIVE", json.dumps(catalog["last_scan"]["analysis"]))
                bad = {**receipt, "provider_requests": 0}
                with self.assertRaises(ValueError):
                    validate_analysis_receipt(bad)
                bad = {**receipt, "blocked_error_code": "PRIVATE-SENTINEL"}
                with self.assertRaises(ValueError):
                    validate_analysis_receipt(bad)
                with self.assertRaises(ValueError):
                    validate_analysis_receipt({**receipt, "secret": "PRIVATE-SENTINEL"})
            finally:
                os.chdir(prior)


if __name__ == "__main__":
    unittest.main()
