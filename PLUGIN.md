# Fable 5 Codex plugin

Version **1.4.5** uses GPT-6.2 Sol Medium for coding, GPT-6.2 Sol High for
other execution, and GPT-6.2 Astra Extra High for independent review. GPT-6.2
Astra Medium checks product decisions and acceptance evidence and leads repeat
Fable passes when the product decision changes. Confirm delegation before
implementation and start independent assignments before waiting for any result.

Version **1.4.4** adds product decision checks before plan approval and
dependent implementation. Native MCP uses the 1.4.2 baseline.

Version **1.4.2** selects `Artypoul/superpowers` as the canonical GitHub
instruction source, with no silent fallback to upstream. Immutable pin, full-read,
lifecycle and reviewer gates remain in place. The fork retains attribution to
Jesse Vincent and the [upstream project and license](https://github.com/obra/superpowers).

Version **1.4.1** respects individual skill settings, verifies updater health in the selected Codex profile, and supports exactly one Fable installation from the two documented sources.

Version **1.4.0** adds [ChatGPT through GitHub](.agents/skills/fable5-codex/references/chatgpt-github.md): a supported immutable instruction-loading route with full-read, dependency and capability gates. It preserves native MCP behavior and distinguishes GitHub readiness from installation, native activation and task completion. Use the [project instruction](docs/chatgpt-project-instructions.md), [acceptance guide](docs/chatgpt-github-acceptance.md) and [evidence report](docs/chatgpt-github-evidence.md). The second release PR updates both Gigma registry pins to the tested source commit.

Version 1.3.8 adds the read-only `fable-status` MCP tool. It verifies the
complete Fable 5 → Gigma Superpowers → implementation-planning gateway without
installing, updating or executing plugins.

Version 1.3.7 makes the bundled MCP direct reader the default catalogue source,
so it does not spawn Codex app-server during ordinary discovery. The source
reader observed 101 current skills completely; tools/list, search_skills and
read_skill passed the direct-source smoke. Native app-server catalogue access
remains an explicit fallback. Custom CODEX_HOME paths are honored exactly.
Version 1.3.6 directs explicit Fable requests through the bundled MCP skill
discovery and the enabled Gigma Superpowers gateway before task work. These
remain instructions, not host-enforced execution or new permissions. Native
checks passed for six ordinary Sol/xhigh coordinator runs and a pressure case;
four of six forced Terra/high coordinator runs preserved the required order.
Version 1.3.5 adds Fable-to-Superpowers routing through the enabled Gigma
catalogue and explicit delegated implementation and independent review roles.
These are instructions, not host-enforced execution or new permissions.
Version 1.3.4 requires reading the complete coding scope/recovery reference
before related advice, reviews and actions, including hypothetical questions.
Recovery phases are ordered prerequisites: containment and evidence, then
database/external assessment, precede selective restoration. Unresolved gates
block restoration. Version 1.3.3 added file, section, behavior and database-field scope
checks, safe selective recovery of unauthorized edits, and evidence plus explicit
user permission before applying architectural, design or data-access patterns.
These are skill instructions, not a runtime interception hook. Safe updates with
verified backups and rollback remain available as introduced in 1.3.2.
The updater also validates native Git marketplace bookkeeping from newer Codex
CLI versions without treating it as plugin content or relaxing package checks.
The plugin includes local read-only MCP tools `search_skills`, `read_skill` and
`fable-status`.
They use the enabled Codex catalogue for an explicitly supplied project. Native readiness requires exactly one enabled Fable source, either `fable5-codex@fable5` or `fable5-codex@gigma-skills`, with matching search, read and status identity, path and digest. Duplicate or unknown Fable sources block readiness; Superpowers must be `superpowers@gigma-skills`. The standalone updater targets `@fable5`, while Gigma-managed installations use the Gigma update route.
Node.js 20+ and compatible Codex CLI must be on PATH; the SDK is bundled.
See [MCP setup, contracts and verification](MCP.md).

The skill retains the baseline, skill-first, sports and elicitation
restorations, and requires browser continuation after connector misses and
item-by-item image placement where the host supports it. The
unchanged upstream archive remains available for comparison. The supported Codex compatibility manifest at
`.codex-plugin/plugin.json` points directly to `./.agents/skills/`.
The complete archive, source mappings, license, assets, validators and tests are
included for inspection. The bundled MCP server supplies installed-skill search
and registered SKILL.md reading. Other archived tool families still require
their own implementations. See the [capability gaps](.agents/skills/fable5-codex/references/capability-gaps.md)
for explicit dependencies and verification requirements. This is a workflow port,
not a claim of complete runtime equivalence with the source provider.

## Behavioral checks

```sh
python -m unittest discover -s tests -v
python scripts/evaluate_behavior.py --run-model --model gpt-6.2-sol --reasoning-effort high --judge-model gpt-6.2-astra --judge-reasoning-effort xhigh --output /absolute/path/behavior-results.json
```

The first command runs deterministic integrity, packaging and scenario-checker
tests in CI. The second uses the authenticated Codex CLI to generate action
plans for 49 independent scenarios, using this checkout's instructions. Eight
specialist scenarios cover native and GitHub high-load routing, plan-only work,
missing/disabled sources, source reads versus application, plan/head drift and
bounded FastAPI work. The complete specialist routing reference is included in
the submitted instructions; operation inventories describe available actions,
while expected selections and phase ordering stay hidden. It can
consume model quota; it never executes proposed actions or calls live sports,
storage or model backends. Expected traces are not included in the model input.
Without a CLI or authentication it fails explicitly, rather than reporting a pass.
Use `--baseline-ref 73636bd` to evaluate 1.1.0 against the same scenarios.
A second, separate model call judges the meaning of answers in the 32 scenarios
with an answer contract. Twenty-nine controls include false persistence, model
API, browser and statistics claims, reordered or unsafe recovery, invalid skill
reads, product-review decisions, falsely treating source reads as Perun reviews,
stale final-head evidence, and truthful qualified answers. Recovery traces require
the reference read and ordered phases;
the blocked-writer case forbids restoration. Expected control
verdicts are hidden from the judge, just as expected action traces are hidden
from the plan generator. A failed control or missing answer review prevents
acceptance; correct gap markers cannot excuse a contradictory answer.
Model output and instruction fingerprints are written to the selected output
path; keep both `.plan.events.jsonl` and `.judge.events.jsonl` logs outside the
repository. These evaluations do
not prove reliability on every task or provide missing backend implementations.

When the CLI transport is unavailable, the same frozen `plan_prompt` and
`judge_prompt` may be collected through actual separate ChatGPT agents. Keep
the generator input free of expected traces and the judge input free of expected
control verdicts. Record the actual transport, separate agent identities, role
settings and prompt/response fingerprints; run the same `ensure_unchanged`,
`answer_reviews`, `evaluate` and `check_observation` checks. Set `codex_version`
to null when the CLI did not produce the observation. Agent input/output file
transport is not execution of the proposed fixture actions. Never fill response
or judgment fields by hand or refresh fingerprints on old answers.

After a successful model run, copy its JSON observation (not its raw event log)
to `tests/behavior/observed-results.json`. CI rechecks the observed plans against
the scenarios, answer reviews and controls. It verifies fingerprints of the
instructions, full skill package, scenario definitions, controls and evaluator,
plus hashes binding the actual submitted prompts and generated response.
All inputs are frozen before calling the model. Changes during either model
call abort the run instead of receiving new fingerprints. Changed inputs
invalidate the observation and require a new model run. This is replay of recorded evidence,
not a fresh model call on each CI run. The answer judge is also a model and can
make mistakes; inspect its reasons and the proposed answers before accepting
a new observation. Passing these fixtures is not proof of complete equivalence.

## Install from GitHub

```sh
codex plugin marketplace add Artypoul/claude-fable-5-system-prompt --ref main
codex plugin add fable5-codex@fable5 --json
codex plugin list --marketplace fable5 --json
```

Verify that the result says `installed: true` and `enabled: true` and the
marketplace source is the GitHub repository. The stable marketplace name is
`fable5`; the plugin ID is `fable5-codex@fable5`.

The marketplace is configured at user level and is available across projects.
Codex loads an installed cache copy, not the source folder. Restart/reload Codex
or start a new chat if the running client's skill catalogue has not refreshed.
The plugin skill's qualified name is `$fable5-codex:fable5-codex`.

## Update from GitHub

```sh
node /absolute/path/to/installed/plugin/mcp/dist/update.mjs update --project /absolute/path/to/project
```

Используйте [safe updater](SAFE_UPDATE.md): он сохраняет настройки и пакет,
проверяет установленную версию реальными MCP-вызовами и откатывает обычные
ошибки. Версия закрепляется на проверенном Git SHA; следующий безопасный
update снова проверяет `main`. Прямые `marketplace upgrade` / `plugin add`
обходят эти проверки и не создают наш бэкап.

Если новый Codex создаёт `.codex-marketplace-install.json`, для перехода со
старой версии запускайте bundled runner из доверенного checkout релиза 1.3.3.
Старый runner может отклонить этот служебный файл; подробности в SAFE_UPDATE.md.

When publishing a new plugin release, increment
`version` in `.codex-plugin/plugin.json`, run the package checks, and push the
changes. Keep the plugin and marketplace names stable across releases.

## Migrate from the earlier local installation

Install and verify `fable5-codex@fable5` first using the commands above. If the
old `fable5-codex@fable5-local` plugin is installed, retire only that duplicate:

```sh
codex plugin remove fable5-codex@fable5-local
codex plugin marketplace remove fable5-local
```

This does not remove an independently installed standalone skill. Preserve a
backup before retiring that copy if it has local customizations.

## Build a ZIP

The repository's `.gitattributes` keeps source files at LF even on Windows.
This matters because the integrity validator pins exact Git blob bytes.

```sh
python scripts/verify_codex_skill.py
python -m unittest discover -s tests -v
python scripts/package_plugin.py --output /absolute/path/fable5-codex-plugin.zip
```

The ZIP contains a single `fable5-codex/` directory. Extract that directory to a
durable location and install through the native CLI:

```sh
codex plugin marketplace add /absolute/path/fable5-codex
codex plugin add fable5-codex@fable5 --json
codex plugin list --marketplace fable5 --json
```

Use this local ZIP alternative only when you do not want to track the GitHub
marketplace. To update a ZIP-based install, replace the source with a newly
validated extraction and rerun `codex plugin add fable5-codex@fable5`. Never edit
the plugin cache as the source of truth.

The initial plugin packaging was based on repository commit
`308792abaa755ac34afcc5f9fd1b9d26718ab54b`. Subsequent skill changes are recorded
in `CODEX_ADAPTATION_CHANGES.md`; the upstream archive remains unchanged.
