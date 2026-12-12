# Progress

Live milestone tracker for **Research Continuum** (`github.com/thepianistdirector/research-continuum`).
For historical release evidence and the full 0.1.0 / 0.5.0 verification audit, see [STATUS.md](STATUS.md).
For the canonical 228-task programme and 12-month direction, see [ROADMAP.md](ROADMAP.md) and [Tracking Issue #1](https://github.com/thepianistdirector/research-continuum/issues/1).

## Completed milestones

- **v0.1.0 (published, immutable):** Narrow bounded Rosenbrock study loop, append-only SQLite coordinator, SIGKILL recovery, static HTML report, portable verification and fresh reproduction.
- **v0.5.0 (published, runtime verified):** Local research workbench with 3 numerical objectives, 4 policies, 9-study frozen campaigns (216 trials / 27,648 evaluations), matched ablations, descriptive paired-seed bootstrap intervals, offline HTML browser, and 76 passing automated tests.

## Proposed investigation path

[Full rehearsal](https://github.com/thepianistdirector/research-continuum/blob/524492dfe69749578171c310684d4d835fa3594f/docs/rehearsal.md) assembles the proposed investigation, local analysis, repeat and objection in one command. [Draft #30](https://github.com/thepianistdirector/research-continuum/pull/30) tests the short question loop. [Draft #26](https://github.com/thepianistdirector/research-continuum/pull/26) addresses the published figure. A local rerun, a separate verifier and independent laboratory replication are distinct milestones. The latter remains open. [Try the drafts](docs/investigation.md).

## Contributor queue · 11 December 2026

The [public project](https://tanduna.com/projects/research-continuum) shows **45 open quests**, 12 available and 33 waiting, with no claims or completions at this snapshot. The six-wave replacement plan `tpub_5954684906706eed8d0794d1ec91d525` has 42. The original track `tpub_efcbd45e8760a385d3a27e8c002a0312` still owns RC-Q03, RC-Q04 and RC-Q08. The [earlier 55](https://github.com/thepianistdirector/research-continuum/blob/b82169ab80e0bab2c66e23eb3e68b7bdc01cf72c/tanduna/quarter-plan.json) are historical. Some short codes were reused. Match by Tanduna task ID.

- **On main** native macOS support ([#15](https://github.com/thepianistdirector/research-continuum/pull/15)) and verified campaign comparison ([#19](https://github.com/thepianistdirector/research-continuum/pull/19)) close GitHub catalog RC-Q05 and RC-Q06. Neither counts as a completed live quest.
- **Partly covered** RC-Q08 has a [source analysis](docs/baselines/autoresearch-2026-09-07.md) but still needs the checked contract. RC-Q04 has trial links but lacks full filter restoration. RC-Q03 still needs checksummed CSVs.
- **Consolidated** RC-Q01 and RC-Q02 now belong to RC-Q81 and RC-Q82. RC-Q07 spans the identity and adapter work. [PR #20](https://github.com/thepianistdirector/research-continuum/pull/20) closed without merging. Only maintainer acceptance of decision 004 after RC-Q13 unlocks RC-Q68.
- **Ordering** finish RC-Q77 before RC-Q73 despite their page order. Coordinate RC-Q91 with the ledger binding in RC-Q75. Review RC-Q94 before promising identical bytes across runs with distinct IDs and timestamps. Keep runtime drift inconclusive under RC-Q90. The partial export spelling should follow `campaign-export` (RC-Q95).

[Review cards](docs/quests.md) · [Machine-readable queue](tanduna/quarter-plan.json) · [Year targets](tanduna/roadmap.json) · [Open decisions](BLOCKERS.md)

## Launch history · 8 December 2026

- **Contributor-readiness for Tanduna public launch:**
  - T1: GitHub Actions CI (`ubuntu-latest`, Python 3.12), `.github/review-models.json`, and `LICENSE` header normalization — merged ([PR #2](https://github.com/thepianistdirector/research-continuum/pull/2)).
  - T2: Strategic direction encoded in `plan/tasks.json` / `ROADMAP.md`, plus `AGENTS.md`, refreshed `README.md`, `CONTRIBUTING.md`, `PROGRESS.md`, and `BLOCKERS.md` — merged ([PR #13](https://github.com/thepianistdirector/research-continuum/pull/13)).
  - T3: Curated contributor quest catalog ([tanduna/quests.json](tanduna/quests.json)), schema tests, and 10 initial GitHub issues (`#3`–`#12`) labeled `quest` / `good first issue` — merged ([PR #14](https://github.com/thepianistdirector/research-continuum/pull/14)).
  - Ambition refresh: Full 4-quarter 12-month vision (`0.6` -> `1.0` open verifiable science standard) across `ROADMAP.md`, `README.md`, `AGENTS.md`, and 12 quests laddering across Q1–Q4 (`tanduna/quests.json`).
