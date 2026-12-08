# Taste CLI reference

[Back to the almanac](../README.md)

Run with Node.js 18 or newer. Use `npx taste-code --help` to see the installed version's commands.

## Assemble and install rules

```sh
npx taste-code init
npx taste-code list
npx taste-code add minimalist
npx taste-code blend --style antfu --tone karpathy
npx taste-code skill list
npx taste-code skill add karpathy-guidelines --agent claude
```

Use `--target` with `add` to choose the configuration format. Rule blocks use managed markers so the tool can update its own contribution without replacing hand-written rules outside those blocks.

| Target | Destination |
| :--- | :--- |
| `claude`, `dotclaude` | `CLAUDE.md`, `.claude/CLAUDE.md` |
| `agents`, `gemini` | `AGENTS.md`, `GEMINI.md` |
| `mdc`, `cursor` | `.cursor/rules/<name>.mdc`, `.cursorrules` |
| `copilot` | `.github/copilot-instructions.md` |
| `windsurf`, `windsurf-rules` | `.windsurfrules`, `.windsurf/rules/<name>.md` |
| `cline`, `agent` | `.clinerules`, `.agent/rules.md` |

See the [skill library](../skills/) for available playbooks.

## Compare and review

```sh
npx taste-code diff antfu karpathy
npx taste-code check AGENTS.md --min-score 75 --max-tokens 3500
npx taste-code roast AGENTS.md
npx taste-code prune AGENTS.md
```

Review the proposed edits before selecting `prune --write`. The quality gate returns a nonzero exit status when checks fail.

## Inspect and export

```sh
npx taste-code dna
npx taste-code dna --write --svg taste-dna.svg
npx taste-code tax CLAUDE.md --turns 150 --svg taste-tax.svg
npx taste-code card --user developer --output taste-card.svg
npx taste-code badge --type score --output taste-badge.svg
```

The default SVG theme is `almanac`. The CLI and supported embed routes also accept explicitly selected legacy themes such as `cyber`. DNA profiles are heuristic, and Slop Tax estimates depend on stated model pricing and usage assumptions.

Example SVGs: [Code DNA](../taste-dna.svg), [Slop Tax](../taste-tax.svg), [dossier](../taste-card.svg), [badge](../taste-badge.svg). The values in these illustrations are examples, not billing records or measurements of engineering quality.

The [card](https://taste-your-taste.vercel.app/api/card?user=developer&theme=almanac) and [badge](https://taste-your-taste.vercel.app/api/badge?type=score&score=96) endpoints accept parameters for the displayed identity and profile. See the [API handlers](../api/) for accepted parameters and defaults.

## Provider settings

Some review and compaction modes support an OpenAI-compatible provider. Set `OPENAI_API_KEY`, `OPENAI_BASE_URL`, and `LLM_MODEL` through your environment if you opt in. Do not put keys in rules or in a committed config, and review input before sending it to a remote provider.
