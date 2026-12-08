# Progress

Live milestone tracker for **Research Continuum** (`github.com/thepianistdirector/research-continuum`).
For historical release evidence and the full 0.1.0 / 0.5.0 verification audit, see [STATUS.md](STATUS.md).
For the canonical 228-task programme and 12-month direction, see [ROADMAP.md](ROADMAP.md) and [Tracking Issue #1](https://github.com/thepianistdirector/research-continuum/issues/1).

## Completed milestones

- **v0.1.0 (published, immutable):** Narrow bounded Rosenbrock study loop, append-only SQLite coordinator, SIGKILL recovery, static HTML report, portable verification and fresh reproduction.
- **v0.5.0 (published, runtime verified):** Local research workbench with 3 numerical objectives, 4 policies, 9-study frozen campaigns (216 trials / 27,648 evaluations), matched ablations, descriptive paired-seed bootstrap intervals, offline HTML browser, and 76 passing automated tests.

## Active work (2026-12-08)

- **Contributor-readiness for Tanduna public launch:**
  - T1: GitHub Actions CI (`ubuntu-latest`, Python 3.12), `.github/review-models.json`, and `LICENSE` header normalization — merged ([PR #2](https://github.com/thepianistdirector/research-continuum/pull/2)).
  - T2: Strategic direction encoded in `plan/tasks.json` / `ROADMAP.md`, plus `AGENTS.md`, refreshed `README.md`, `CONTRIBUTING.md`, `PROGRESS.md`, and `BLOCKERS.md` — merged ([PR #13](https://github.com/thepianistdirector/research-continuum/pull/13)).
  - T3: Curated contributor quest catalog ([tanduna/quests.json](tanduna/quests.json)), schema tests, and 10 initial GitHub issues (`#3`–`#12`) labeled `quest` / `good first issue` — merged ([PR #14](https://github.com/thepianistdirector/research-continuum/pull/14)).
  - Ambition refresh: Full 4-quarter 12-month vision (`0.6` -> `1.0` open verifiable science standard) across `ROADMAP.md`, `README.md`, `AGENTS.md`, and 12 quests laddering across Q1–Q4 (`tanduna/quests.json`).
- **Next quarter planned and published (2026-12-08):** the next three months toward 0.6 are planned as 6 two-week waves and 55 new quests (RC-Q13–RC-Q67), published on [Tanduna](https://tanduna.com/projects/research-continuum/roadmap) as one reviewed quarter plan (`tpub_377d2ed9ab16ea4cf2493bde082d212e`); the 3 earlier wave-1 quests (RC-Q03, RC-Q04, RC-Q08) stay in their own plan, and their place in the six waves is recorded in [tanduna/quarter-plan.json](tanduna/quarter-plan.json) and listed in [ROADMAP.md](ROADMAP.md#next-3-months-waves-and-quests). The README and Tanduna page carry a plain-language description and a 3-month, 12-month, 3-year and 5-year roadmap. The machine-readable roadmap is [tanduna/roadmap.json](tanduna/roadmap.json). Project images and their alt text are in [docs/assets/tanduna](docs/assets/tanduna/IMAGES.md) ([images.json](docs/assets/tanduna/images.json)).
- **12-month engineering roadmap (autonomous delivery + contributor quests):**
  - **Q1 (`0.6` — Extensible & Portable Evidence Standard):** Native Linux + macOS CLI/CI support — merged ([PR #15](https://github.com/thepianistdirector/research-continuum/pull/15), closes [#7](https://github.com/thepianistdirector/research-continuum/issues/7)); deterministic `campaign-diff` across verified bundles — merged ([PR #19](https://github.com/thepianistdirector/research-continuum/pull/19), closes [#8](https://github.com/thepianistdirector/research-continuum/issues/8)); custom objective/policy adapters (T6, [#9](https://github.com/thepianistdirector/research-continuum/issues/9)) paused: a first attempt ([PR #20](https://github.com/thepianistdirector/research-continuum/pull/20), closed) changed the built-in evaluator identity, which needs an owner design decision (see [BLOCKERS.md](BLOCKERS.md)).
  - **Q2 (`0.7` · Waves 06–08 — Containment & Holdout Vaults):** Pinned autoresearch provenance protocol, OS-enforced untrusted-code sandbox, and scoped confirmation query leases.
  - **Q3 (`0.8` · Waves 09–14 — Auditable Training & Equal-Cost Agent Arena):** Lawful local training baseline adapter, immutable SHA-256 hypothesis/patch proposal ledger, equal-total-cost agent vs baseline benchmarks.
  - **Q4 (`1.0` · Waves 15–27 — Open Verifiable Science Network):** Multi-domain inference & retrieval capsules, cumulative cross-study evidence graph, independent third-party reproduction receipts.

## What contributors can pick up

Start from the published quests on the [Tanduna project page](https://tanduna.com/projects/research-continuum) (listed by wave in [ROADMAP.md](ROADMAP.md#next-3-months-waves-and-quests)). Older entry points: GitHub issues labeled [`quest`](https://github.com/thepianistdirector/research-continuum/issues?q=is%3Aissue+is%3Aopen+label%3Aquest) and [`good first issue`](https://github.com/thepianistdirector/research-continuum/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).
