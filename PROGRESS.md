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
  - T3: Curated contributor quest catalog ([tanduna/quests.json](tanduna/quests.json)), schema tests, and 10 matching GitHub issues (`#3`–`#12`) labeled `quest` / `good first issue` ([PR #14](https://github.com/thepianistdirector/research-continuum/pull/14)).
- **Next engineering milestones (autonomous delivery + contributor quests):**
  - **0.6 — Extensible & Portable Workbench:** Native Linux + macOS CLI/CI support (T4), deterministic `campaign-diff` across verified bundles (T5), declarative custom objective/policy contract with source-digest binding (T6).
  - **Wave 06 — Autoresearch Provenance Protocol:** Upstream revision pinning, license/redistribution audit, operational contract reconstruction, lawful training inputs, hardware envelope.
  - **Wave 07 — Untrusted Execution Containment:** Threat model and isolated subprocess/sandbox boundary with rlimits, clean env, and process-tree cancellation.
  - **Wave 08 — Holdout & Confirmation Isolation:** Separate evaluator identity, scoped confirmation query leases, and leakage quarantine tests.

## What contributors can pick up

See open GitHub issues labeled [`quest`](https://github.com/thepianistdirector/research-continuum/issues?q=is%3Aissue+is%3Aopen+label%3Aquest) and [`good first issue`](https://github.com/thepianistdirector/research-continuum/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22), or the [Tanduna project page](https://tanduna.com/projects/research-continuum).
