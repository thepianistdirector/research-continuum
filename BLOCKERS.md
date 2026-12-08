# Blockers

Items requiring an explicit decision or action from the project owner (**Lucas Santana**). Newest first.

## 2026-12-08 — Evaluator identity across releases (blocks custom adapters, RC-Q07)
Task/PR: [#9](https://github.com/thepianistdirector/research-continuum/issues/9), [PR #20](https://github.com/thepianistdirector/research-continuum/pull/20) (closed)   Branch: `task/T6-custom-adapters` (kept)
Blocked on: Verification compares each bundle's stored evaluator digest with `_source_identity()`, the SHA-256 over each filename, NUL, file contents and NUL for `continuum/numerical.py` then `continuum/study.py`. Today `main` has the same two files as `v0.5.0`, so existing bundles verify. Any edit to those files, as PR #20 made to add custom adapters, changes that digest, and verification then rejects every existing bundle with `evaluator digest mismatch`.
Options: (A) Keep the exact-source identity; every bundle names the release that verifies it, and 0.6 ships a "verify with release X" path. (B) Freeze the built-in evaluator files and put new evaluators (custom adapters) in separate, separately-hashed modules, so built-in identity stays stable across releases.   Recommendation: (B), written up as a one-page design note with a cross-family review before code.
Evidence: Astra round-1 review on [PR #20](https://github.com/thepianistdirector/research-continuum/pull/20).

## 2026-12-08 — Native Tanduna project & quest publication
Task/PR: [Tracking Issue #1](https://github.com/thepianistdirector/research-continuum/issues/1) (T3)   Branch: `main`
Blocked on: Native publication of the refreshed project summary, roadmap, and contributor quest catalog to `tanduna.com/projects/research-continuum` is pending platform publication access. Update 2026-12-08 14:19Z: the `tanduna` MCP tools return Cloudflare error 1102 (Worker exceeded resource limits, marked not retryable) on `projects.search` and `projects.get`, so it is unknown whether the project exists there; nothing was published. `tanduna/quests.json` is current and ready to load.
Options: Publish once native Tanduna platform integration is active / Import the quest catalog manually via the Tanduna web UI.   Recommendation: Coordinate contributors through GitHub issues labeled `quest` and `good first issue` now, then sync the catalog to `tanduna.com` once native publication is enabled.
Evidence: [STATUS.md](STATUS.md) (recorded native publication state) and [Tracking Issue #1](https://github.com/thepianistdirector/research-continuum/issues/1).

## 2026-09-08 — Independent human accessibility & qualified scientific review (0.1 / 0.5 gates)
Task/PR: `RC-W05-T07` in [plan/tasks.json](plan/tasks.json)   Branch: `main`
Blocked on: Agent tests and automated axe checks cannot satisfy the independent human accessibility and qualified scientific review gate (`NOT TESTED`).
Options: Recruit an independent human/domain reviewer via Tanduna or external outreach (requires owner authorization for outreach) / Keep `RC-W05-T07` explicitly open and disclosed in release docs.   Recommendation: Keep explicitly disclosed and open until an external reviewer submits observations.
Evidence: [STATUS.md](STATUS.md), [evidence/workbench/design-audit.md](evidence/workbench/design-audit.md).
