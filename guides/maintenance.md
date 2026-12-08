# Maintain the Taste Almanac

[Back to the almanac](../README.md)

## Archives and publication

The [Radar workflow](../.github/workflows/radar.yml) uses [the scanner](../scripts/radar.py) to find repositories and check source rule files. Discovered snapshots live under `discovered/<owner>/<repo>/`; identity and revisions are tracked in `data/seen_repos.json`. The scanner does not overwrite maintainer-curated rules or playbooks.

After a completed scan, the catalog generator refreshes the README masthead, activity ledger, and `docs/catalog.json`. The scan receipt advances even when no rule content changes. To rebuild locally without recording a scan:

```sh
python3 scripts/build_catalog.py
python3 scripts/build_catalog.py --check
node scripts/generate_editorial_previews.js --check
```

Reserve `--record-scan --run-url <workflow-run-url>` for a completed Radar run. The workflow calls [Publish Gallery](../.github/workflows/pages.yml) after committing its catalog. GitHub Pages must be configured to publish from Actions.

## Visual assets and tests

The masthead and badges are generated from [the almanac template](../scripts/almanac_assets.py), [shared tokens](../src/almanac-tokens.json), and the catalog. Planche VI is from Lavoisier’s `Traité élémentaire de chimie` (1789). The scan is credited to Internet Archive Book Images and the Countway Library of Medicine. It has no known copyright restrictions, as documented in the [Wikimedia record](https://commons.wikimedia.org/wiki/Special:PermanentLink/900301104).

```sh
python3 -m unittest discover -s test -p 'test_*.py'
node --test test/gallery.test.js
npm test
```

See [gallery engraving reproduction](../docs/assets/ENGRAVING.md) for the GitHub Pages WebP derivative.
