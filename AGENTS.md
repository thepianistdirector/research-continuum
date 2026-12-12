# AGENTS.md — Research Continuum

Operating guide for coding agents and human contributors working on `research-continuum`.

## Mission, 12-month vision, and owner decisions (2026-12-08)

Owner: **Lucas Santana** (`thepianistdirector`).

**Purpose:** End trust-me reproducibility in computational and ML research. Every experimental claim, ablation, training run, and agent-proposed patch should ship as a tamper-evident, self-verifying Research Continuum Evidence Capsule that any stranger on Linux or macOS can replay, diff, and challenge in one command — with OS-enforced hostile-code containment, zero-leakage holdout vaults, and equal-total-cost accounting so neither human p-hacking nor autonomous agents can fake a win or erase a failure.

- **12-month north star:** Become the open, zero-trust execution standard for human and autonomous ML/numerical research by advancing directly along the autoresearch roadmap (Waves 06–27): exact training provenance, OS-enforced untrusted-code containment, zero-leakage holdout vaults, equal-cost agent benchmarks, and a cumulative cross-study evidence graph (`owner: 2026-12-08-research-continuum-rc-north-star-12m-d0c905`, `2026-12-08-research-continuum-rc-ambition-12m-vision-7757f8`).
- **First users and contributors:** Independent ML/numerical researchers and benchmark engineers who want reproducible campaigns with an auditable ledger (`owner: 2026-12-08-research-continuum-rc-first-users-bf0b8f`).
- **Next release (0.6 / Q1) proof:** Extensibility without losing integrity — an external researcher adds a custom objective or policy with source-digest binding, runs a bounded campaign, diffs verified bundles deterministically, and reproduces across Linux and macOS (`owner: 2026-12-08-research-continuum-rc-next-release-proof-daa13c`).
- **Out of scope for now:** No paid GPUs, no LLM APIs, and no cloud/remote workers in core. Lightweight Python dependencies (e.g., `numpy`, `pytest`) are permitted in core when they add clarity and pass normal PR review (`owner: 2026-12-08-research-continuum-rc-out-of-scope-40d725`).

## Repository map

- `continuum/` — Python runtime: frozen study contracts (`study.py`), reviewed numerical objectives & policies (`numerical.py`), SQLite append-only coordinator (`store.py`), multi-study campaigns (`campaign.py`), portable bundle export/verify/reproduce (`evidence.py`), paired uncertainty (`analysis.py`), static & offline HTML reports (`report.py`, `workbench.py`), CLI (`__main__.py`).
- `plan/` — Canonical task ledger (`plan/tasks.json`), immutable historical lineage (`plan/lineage/`), generated exports (`plan/exports/`).
- `tanduna/` — Machine-readable contributor quest catalog (`tanduna/quests.json`) laddering directly to Q1–Q4 milestones.
- `tools/` — Plan/lineage validator (`validate_plan.py`), view renderer (`render_plan.py`), release packager (`build_release.py`), verification scripts (`verify.py`, `verify_release.py`).
- `tests/` — Automated unit, fault-injection, SIGKILL recovery, tampering, quest-schema, and CLI tests (`unittest`).
- `docs/` — Working goals, workbench guide, architecture decisions (`docs/decisions/`), release notes.
- `evidence/` — Retained verification evidence for 0.1.0 and 0.5.0 releases.

## Verification commands

Run heavy test suites on GitHub Actions CI (`ubuntu-latest` / `macos-latest`) or a Linux build box (never on the owner's Mac):

```bash
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

Note: `ROADMAP.md`, `TASKS.md`, `plan/exports/tanduna-plan.json`, and `plan/exports/tasks.csv` are generated from `plan/tasks.json`. Never hand-edit generated views; update `plan/tasks.json` (and `tools/render_plan.py` if needed) and run `python3 tools/render_plan.py`. `validate_plan.py` also checks all top-level `*.md` files for broken local links.

## Protected set and scientific invariants

- Never modify `plan/lineage/` or historical `evidence/` records for published 0.1.0 / 0.5.0 releases.
- Never weaken evaluator source-identity checks, budget/retry ceilings, holdout/seed separation, containment boundaries, or tampering falsifiers to make a test pass.
- Failed attempts, process-death charges, and `INCONCLUSIVE` / null findings are first-class ledger records and must never be erased or hidden.
- Keep third-party untrusted policy execution disabled until the full Wave 07 containment boundary is accepted.
- Do not change the `AGPL-3.0-only` license terms in `LICENSE`.
- Zero spend: no paid APIs, cloud purchases, or external publications without explicit owner approval.

## Pull requests and review workflow

- Before launching any audit, run `python3 -I tools/review_bound.py preflight PR AUTHOR@EFFORT REVIEWER@EFFORT REVIEWER@EFFORT` from trusted main with the actual identities and an existing owner GitHub CLI session. Stop on failure or a changed PR. Archived recovery never grants a new review round. The [receipt guide](docs/review-bound.md) explains the live consumer, model and evidence checks.
- Use exactly `gpt-6.3-astra` at high effort or higher for current OpenAI work. The [model map](.github/review-models.json) identifies families only. Keep original author and model credits. Independent review requires a different family and the current head SHA.
- One bounded task per branch, worktree, and PR; write a failing test before the fix/feature.
- Keep PRs small and self-contained; include exact commands run and observed before/after output in the PR body.
- Do not commit secrets, `.cache/`, local run databases, or untracked build artifacts.
- Keep `PROGRESS.md` current when milestones move and record owner-only blockers in `BLOCKERS.md`.
