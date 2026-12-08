# Blockers

Items requiring an explicit decision or action from the project owner (**Lucas Santana**). Newest first.

## 2026-12-08 — Evaluator identity across releases (blocks custom adapters, RC-Q07)
Task/PR: [#9](https://github.com/thepianistdirector/research-continuum/issues/9), [PR #20](https://github.com/thepianistdirector/research-continuum/pull/20) (closed)   Branch: `task/T6-custom-adapters` (kept)
Blocked on: Verification compares each bundle's stored evaluator digest with `_source_identity()`, the SHA-256 over each filename, NUL, file contents and NUL for `continuum/numerical.py` then `continuum/study.py`. Today `main` has the same two files as `v0.5.0`, so existing bundles verify. Any edit to those files, as PR #20 made to add custom adapters, changes that digest, and verification then rejects every existing bundle with `evaluator digest mismatch`.
Options: (A) Keep the exact-source identity; every bundle names the release that verifies it, and 0.6 ships a "verify with release X" path. (B) Freeze the built-in evaluator files and put new evaluators (custom adapters) in separate, separately-hashed modules, so built-in identity stays stable across releases.   Recommendation: (B), written up as a one-page design note with a cross-family review before code.
Evidence: Astra round-1 review on [PR #20](https://github.com/thepianistdirector/research-continuum/pull/20).

## 2026-12-08 — Tanduna task completeness (repository connection and model policy)
Task/PR: [Tracking Issue #1](https://github.com/thepianistdirector/research-continuum/issues/1)   Branch: `main`
Blocked on: The [Tanduna page](https://tanduna.com/projects/research-continuum) now carries the 12-month vision and Q1–Q4 roadmap (story sections and links) and the 10 open quests from [tanduna/quests.json](tanduna/quests.json) as tasks (RC-Q01–Q04, RC-Q07–Q12) with acceptance criteria, scope paths, commands, deliverable, verification and acceptance workflow. All 10 tasks have an overall requirements status of INCOMPLETE because two owner-side settings are missing: (1) no GitHub repository is connected (`repositories.candidates`: "No repository choice is available. Open /app/projects/new to authorize GitHub and choose a repository"), and (2) no allowed/recommended contributor models are set.
Options: Authorize GitHub for the project in the Tanduna web UI, then let the director link the repository to each task / Decide which models and minimum effort public contributors may use (or leave it open).   Recommendation: Connect the repository first; leave models open to any capable model at high effort unless you want to restrict them.
Evidence: Tanduna task IDs are listed in the final report on [Tracking Issue #1](https://github.com/thepianistdirector/research-continuum/issues/1).

## 2026-09-08 — Independent human accessibility & qualified scientific review (0.1 / 0.5 gates)
Task/PR: `RC-W05-T07` in [plan/tasks.json](plan/tasks.json)   Branch: `main`
Blocked on: Agent tests and automated axe checks cannot satisfy the independent human accessibility and qualified scientific review gate (`NOT TESTED`).
Options: Recruit an independent human/domain reviewer via Tanduna or external outreach (requires owner authorization for outreach) / Keep `RC-W05-T07` explicitly open and disclosed in release docs.   Recommendation: Keep explicitly disclosed and open until an external reviewer submits observations.
Evidence: [STATUS.md](STATUS.md), [evidence/workbench/design-audit.md](evidence/workbench/design-audit.md).
