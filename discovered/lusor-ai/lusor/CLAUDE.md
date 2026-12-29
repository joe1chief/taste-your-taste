# Contributor guide for Claude Code

Read [`AGENTS.md`](AGENTS.md) and [`CONTRIBUTING.md`](CONTRIBUTING.md) before making changes in `github.com/lusor-ai/lusor`.

## Core rules

- **Repository layout:** `packages/local`, `packages/cli`, `packages/sdk`, `packages/sdk-python`, `packages/format`, `packages/pi`, `apps/agent-service`, `crates/`, `skills/`, and `skills-unverified/`.
- **Local phone control:** Covers Android over Wi-Fi (`adb connect` and Wireless Debugging), USB `adb`, and Android Emulators, and iPhone through WebDriverAgent over an isolated tunnel (`--wda-url`), USB `iproxy`, and iOS Simulators (never describe local control as limited to wired USB).
- **Small PRs and checks:** Keep each PR to one clear change and run the matching package tests, typechecks, and linters from `.github/workflows/ci.yml` before pushing.
- **Legal and sign-off:** Sign off every commit with `git commit -s` (DCO) and sign the Lusor CLA v1.0 at `https://lusor.ai/cla`.
- **Clean prose:** Never use em dashes or en dashes in docs or copy, and avoid double hyphens (`--`) in `SKILL.md` files.
- **Honest AI disclosure:** Disclose AI tool usage in the pull request description and confirm you reviewed and tested every line.
- **App evaluations and skills:** Follow the App Evaluation + Skill + Proof bar in [`TARGET-APPS.md`](TARGET-APPS.md#what-to-submit) and [`skills/README.md`](skills/README.md) (3 to 5 realistic multi-step `phone-cli` tasks, battle-tested `SKILL.md` plus optional sanitized and strict-validated `app-map.json`, and redacted before-versus-after proof distinguishing real phone from emulator or simulator).
