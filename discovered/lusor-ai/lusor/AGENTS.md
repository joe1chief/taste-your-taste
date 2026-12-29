# Contributor guide for coding agents

Follow these rules when contributing to `github.com/lusor-ai/lusor`. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for full details.

## Repository layout

- `packages/local/`: Local Android and iPhone drivers, screen targeting, and local crawl/scrape engine (`@lusor/local`).
- `packages/cli/`: Local and cloud CLI (`lusor-ai`).
- `packages/sdk/`: TypeScript SDK (`@lusor/sdk`).
- `packages/sdk-python/`: Python SDK (`lusor`).
- `packages/format/`: Screen-tree formatter (`@lusor/format`).
- `packages/pi/`: Pi phone-control extension (`@lusor/pi-phone-use`).
- `apps/agent-service/`: Local mobile agent runner and tools.
- `crates/`: Native Rust crates (`lusor-format`, `lusor-drivers`, `lusor-cli`, `lusor-ios-runner`).
- `skills/`: Verified app skills loaded by Lusor's agent.
- `skills-unverified/`: Community app skill drafts awaiting review and real-phone verification.

## Local phone control accuracy

Local phone control supports multiple connection methods beyond wired USB:

- Android over Wi-Fi (`adb connect` and Wireless Debugging), USB `adb`, and Android Emulators.
- iPhone through a Mac with Xcode running WebDriverAgent over an isolated tunnel (`--wda-url`), USB `iproxy`, and iOS Simulators.

## Pull request rules

- **Small, focused PRs.** Keep each pull request to one clear change. Avoid mixing unrelated refactors, formatting churn, or multiple fixes in one PR.
- **Run package checks first.** Run the typecheck, lint, build, and test commands for every package you touch before pushing (matching `.github/workflows/ci.yml`).
- **DCO sign-off.** Sign off every commit with `git commit -s` (`Signed-off-by:`).
- **CLA v1.0.** Sign the Lusor Contributor License Agreement at `https://lusor.ai/cla` before a PR can be merged or adopted.
- **Plain punctuation.** Never use em dashes or en dashes in docs, PR descriptions, changelogs, or user-facing copy. In `SKILL.md` files, also avoid double hyphens (`--`).
- **Honest AI disclosure.** AI coding tools are welcome when you understand, review, and test every line you submit. Disclose AI assistance honestly in the pull request description.
- **Safety and privacy.** Never commit secrets, credentials, personal data, or security bypasses (no CAPTCHA solving, 2FA/SMS interception, or rate-limit evasion).

## App evaluations and skills

For new or updated app skills under `skills-unverified/<app>/SKILL.md` or `skills/<app>/SKILL.md`, follow [`TARGET-APPS.md`](TARGET-APPS.md#what-to-submit) and [`skills/README.md`](skills/README.md):

- Focus on Tier 1 missing apps ([`TARGET-APPS.md#tier-1-high-demand-missing-apps`](TARGET-APPS.md#tier-1-high-demand-missing-apps)) or Tier 2 core-app stress evaluations ([`TARGET-APPS.md#tier-2-core-app-stress-evaluations`](TARGET-APPS.md#tier-2-core-app-stress-evaluations)). Low-priority offline utilities ([`TARGET-APPS.md#low-priority-apps`](TARGET-APPS.md#low-priority-apps)) are deprioritized unless the PR reproduces and fixes a real `phone-cli` bug.
- Ship the full **App Evaluation + Skill + Proof** package: 3 to 5 realistic multi-step `phone-cli` tasks (commands, pass/fail, steps/latency, and bugs or app quirks found), a battle-tested `SKILL.md` (plus optional sanitized `app-map.json` checked with `phone map sanitize` and `phone map validate <path> --strict`), and redacted before-versus-after proof stating real phone versus emulator or simulator.
- Keep ask-before-acting permission gates intact, include valid YAML frontmatter, and see [`TARGET-APPS.md#verification-cla-and-credits`](TARGET-APPS.md#verification-cla-and-credits) for real-phone verification and credit rules.
