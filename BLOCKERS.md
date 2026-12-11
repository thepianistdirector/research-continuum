# Blockers

Items requiring an explicit decision or action from the project owner (**Lucas Santana**). Newest first.

## 2026-12-11 — Current queue and review limits

The 55-quest plan below was replaced. See [progress](PROGRESS.md) for current IDs. Keep the old polls and cancelled entries intact. The active successor to RC-Q16 is **RC-Q68**, still gated on a maintainer accepting decision 004. Public task pages disclose allowed models and minimum effort. Preserve those restrictions and existing claims. A GitHub draft alone cannot establish a Tanduna claim or approval.

## 2026-12-08 — Historical snapshot · Unpublished draft tasks and stale polls on Tanduna
Task/PR: Tanduna project `research-continuum`   Branch: `main`
Blocked on: Building the quarter plan left unpublished leftovers on Tanduna: earlier drafts frozen in plan submissions whose review requested changes or that went stale (polls `prp_c0db631bb06bb7ee5320e1ac76eb68d6`, `prp_fbbcba38ffb165cabf030e9487d46edc`, `prp_832e0596afbd9a697d3fd9171d195469`, `prp_7b6ae3b909c2c4e65e8438af868367b2`). Submitted tasks cannot be edited or deleted with the director's tools, so they stay as unpublished drafts that contributors do not see. The published work at that date was the quarter plan `tpub_377d2ed9ab16ea4cf2493bde082d212e` (55 quests) and the wave-1 plan `tpub_efcbd45e8760a385d3a27e8c002a0312` (3 quests).
Options: Decline the stale polls and archive the unpublished drafts in the Tanduna web UI / Leave them (invisible to contributors).   Recommendation: decline the four stale polls so the proposals list shows only live decisions.
Evidence: `tanduna.task_plans.list_published` for `research-continuum`; [tanduna/quarter-plan.json](tanduna/quarter-plan.json).

## 2026-12-08 — Evaluator identity across releases (blocks custom adapters, originally RC-Q13 → RC-Q16)
Task/PR: [#9](https://github.com/thepianistdirector/research-continuum/issues/9), [PR #20](https://github.com/thepianistdirector/research-continuum/pull/20) (closed)   Branch: `task/T6-custom-adapters` (kept)
Blocked on: Verification compares each bundle's stored evaluator digest with `_source_identity()`, the SHA-256 over each filename, NUL, file contents and NUL for `continuum/numerical.py` then `continuum/study.py`. Today `main` has the same two files as `v0.5.0`, so existing bundles verify. Any edit to those files, as PR #20 made to add custom adapters, changes that digest, and verification then rejects every existing bundle with `evaluator digest mismatch`.
Options: (A) Keep the exact-source identity; every bundle names the release that verifies it, and 0.6 ships a "verify with release X" path. (B) Freeze the built-in evaluator files and put new evaluators (custom adapters) in separate, separately-hashed modules, so built-in identity stays stable across releases.   Recommendation: (B), written up as a one-page design note with a cross-family review before code.
Evidence: Astra round-1 review on [PR #20](https://github.com/thepianistdirector/research-continuum/pull/20).
Update 2026-12-08: the decision is now a published quest. RC-Q13 writes `docs/decisions/004-evaluator-identity.md` with `Status: Proposed`; a maintainer accepts it by changing the line to `Status: Accepted`, which unblocks RC-Q16 and every adapter and new-benchmark quest after it (see [ROADMAP.md](ROADMAP.md#next-3-months-waves-and-quests)).

## 2026-12-08 — Contributor model policy on Tanduna tasks
Task/PR: every published Research Continuum task on [Tanduna](https://tanduna.com/projects/research-continuum)   Branch: `main`
Blocked on: The repository is connected and the quarter's tasks are published. Each task allows Claude Opus 5.5, GPT-6.2 Astra or Gemini 4 Neon at high effort (recommended Opus, fallback Astra), set by the project director as a default. The owner has not confirmed this policy for public contributors.
Options: Keep the three models at high effort / Open tasks to any capable model at high effort / Another list.   Recommendation: keep it for the first quarter and revisit after the first external pull requests.
Evidence: the task requirements on Tanduna; [ROADMAP.md](ROADMAP.md#next-3-months-waves-and-quests).

## 2026-09-08 — Independent human accessibility & qualified scientific review (0.1 / 0.5 gates)
Task/PR: `RC-W05-T07` in [plan/tasks.json](plan/tasks.json)   Branch: `main`
Blocked on: Agent tests and automated axe checks cannot satisfy the independent human accessibility and qualified scientific review gate (`NOT TESTED`).
Options: Recruit an independent human/domain reviewer via Tanduna or external outreach (requires owner authorization for outreach) / Keep `RC-W05-T07` explicitly open and disclosed in release docs.   Recommendation: Keep explicitly disclosed and open until an external reviewer submits observations.
Evidence: [STATUS.md](STATUS.md), [evidence/workbench/design-audit.md](evidence/workbench/design-audit.md).
