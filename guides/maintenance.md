# Maintain the Taste Almanac

[Back to the almanac](../README.md)

## Archives and publication

The [Radar workflow](../.github/workflows/radar.yml) uses [the scanner](../scripts/radar.py) to find repositories and check source rule files. Discovered snapshots live under `discovered/<owner>/<repo>/`; identity and revisions are tracked in `data/seen_repos.json`. The scanner does not overwrite maintainer-curated rules or playbooks.

Radar resolves the default branch once per repository, walks the pinned Git tree and downloads rule blobs by SHA. It searches nested agent files, skill playbooks, Copilot instructions and Cursor rules. Symlinks, submodules, dependency trees and Git metadata are skipped. The archive retains short references alongside substantive rules and records their targets in `META.json`. Example, fixture and vendor paths appear under `context_paths`.

The daily job revisits five known repositories before looking for new ones. To retry a named repository without scanning other sources, or to preview a rotation without adding discoveries, run:

```sh
python3 scripts/radar.py --refresh vllm-project/vllm-ascend --dry-run
python3 scripts/radar.py --recheck 5 --limit 0 --dry-run
```

Repeat `--refresh` for more repositories. New targets still need to meet the star threshold. Remove `--dry-run` to update local snapshots. Dry runs can use the configured model. Unset provider credentials to use deterministic analysis. `--no-save` updates the index only.

Each scan compares the full path set and checks local bytes against Git blob IDs. Missing or stale copies are repaired without inventing upstream changes. Only a complete tree can remove tracked rules. Truncated responses are retried by subtree. A failed read, invalid blob or budget overrun defers the entire repository and logs a retry command. Each repository has a limit of 64 tree requests, 256 distinct blob downloads and 1 MiB per file. Targeted runs exit nonzero for deferred snapshots. Batch scans continue with the other repositories and report deferrals.

When the latest change adds or deletes a rule file, the gallery shows **File added** or **File deleted**. The catalog records `file_added` or `file_deleted` in `analysis_reason` and sets `llm_powered` to `false`. Radar identifies these changes from the file paths without calling a model.

After a completed scan, the catalog generator refreshes the README masthead, activity ledger, and `docs/catalog.json`. The scan receipt advances even when no rule content changes. To rebuild locally without recording a scan:

```sh
python3 scripts/build_catalog.py
python3 scripts/build_catalog.py --check
node scripts/generate_editorial_previews.js --check
```

Reserve `--record-scan --run-url <workflow-run-url>` for a completed Radar run. The workflow calls [Publish Gallery](../.github/workflows/pages.yml) after committing its catalog. GitHub Pages must be configured to publish from Actions.

## Verify model access

Select `check_model` when running Taste Radar on `main` to check the configured model without scanning, committing, or publishing. For a local check, run `python3 -m scripts.check_model` with `OPENAI_API_KEY`, `OPENAI_BASE_URL` and `LLM_MODEL` set in the environment. The check sends one sample through the normal analysis client. It exits 0 only when the response passes the same validation as a new discovery.

Radar uses `RADAR_MODEL` for both discoveries and rule changes when set. Leave it empty to use `LLM_MODEL`. This override does not affect Roast. To test a replacement on the same service, set `RADAR_MODEL` locally and run the check. Before changing the repository's `RADAR_MODEL` Actions secret, verify that the sample passes. Run `check_model` again on GitHub after the change. Remove the override to restore the previous selection.

With an override, the check requires the model to appear in `/models` before sending the sample. For the original model, it only looks up the catalog after HTTP 403. A listed model may still deny generation. Treat `denial_hint` as a clue from the error response. Neither the provider response nor the model list is printed. Regular scans continue archiving on model failure. In `data/radar_status.json`, check that `analysis.state` is `healthy`, `model_completed` is positive and `provider_failures` is zero to verify a live scan.

For `deepseek-v4.1-flash`, Radar disables thinking so the response budget goes to the JSON analysis. The limits remain 1,000 tokens for a discovery and 800 for a rule change. If the service reports `finish_reason=length`, Radar records `output_truncated` and uses deterministic analysis even if the partial JSON parses.

## Visual assets and tests

The masthead and badges are generated from [the almanac template](../scripts/almanac_assets.py), [shared tokens](../src/almanac-tokens.json), and the catalog. Planche VI is from Lavoisier’s `Traité élémentaire de chimie` (1789). The scan is credited to Internet Archive Book Images and the Countway Library of Medicine. It has no known copyright restrictions, as documented in the [Wikimedia record](https://commons.wikimedia.org/wiki/Special:PermanentLink/900301104).

```sh
python3 -m unittest discover -s test -p 'test_*.py'
node --test test/gallery.test.js
npm test
```

See [gallery engraving reproduction](../docs/assets/ENGRAVING.md) for the GitHub Pages WebP derivative.
