# Contributing to Research Continuum

Thank you for contributing to Research Continuum! Whether you join via [Tanduna](https://tanduna.com/projects/research-continuum) or directly through a GitHub pull request, this guide explains how to pick up a task and land a clean change.

## Start here

1. Read [README.md](README.md), [ROADMAP.md](ROADMAP.md), [AGENTS.md](AGENTS.md), and [PROGRESS.md](PROGRESS.md).
2. Read a [review card](docs/quests.md) and check its live project, task ID, revision, dependencies, model requirements and claim. Claim through Tanduna before submitting quest work. The [GitHub catalog](tanduna/quests.json) retains older issue references. Follow successor links to avoid duplicate work.
3. Start with a failing test. Stay inside the published file boundaries and line target. Explain necessary overages. Use one worktree, branch and draft PR against current main for each outcome.
4. Record commands, before and after output and limits. Require green Linux and macOS CI and two independent approvals on the current head SHA before merge. Each reviewer must come from a different model family, both distinct from the author’s family. For OpenAI-authored changes, obtain Opus 5.5 and Gemini 4 Neon approvals. Follow the applicable model and effort requirements for each role. Verify the merged result against every criterion before reporting completion.

## Local verification

Run these checks before opening or updating a pull request (CI runs them on Linux and macOS with Python 3.12):

```bash
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

Tests store temporary runs under `.cache/tests/` and clean up after themselves. If you update `plan/tasks.json`, regenerate derived views with `python3 tools/render_plan.py` rather than hand-editing `ROADMAP.md` or `TASKS.md`.

## Dependencies and scope boundaries

- Core currently runs on Python's standard library (Python 3.12+).
- Lightweight Python dependencies (such as `numpy` or `pytest`) are permitted in core when they add clear value and pass normal PR review (exact version, license compatibility, and offline behavior documented in the PR).
- Paid GPUs, LLM APIs, cloud/remote workers, and external network calls are **out of scope** for the core runtime. Do not add paid services, credentials, or third-party datasets/weights.

## Scientific and ledger integrity rules

- Protocols, objectives, and policies are frozen before outcomes. Do not tune parameters after seeing confirmation seeds.
- Preserve all failed attempts, retry charges, runtime deviations, and `INCONCLUSIVE` verdicts. Never weaken an evaluator check, holdout boundary, or negative falsifier test to go green.
- Keep `plan/lineage/` and published release evidence (`v0.1.0`, `v0.5.0`) immutable.
- Domain expansion must reject harmful biological design, surveillance/profiling, and other prohibited tasks rather than treating software simulation as an exception.

## Pull request checklist

- Explain the problem and solution concisely, referencing the quest or issue ID.
- Include the exact verification commands run and their real before/after output.
- Confirm no secrets, local SQLite runs, or `.cache/` artifacts are committed.
- Note any honest limitations or follow-up work explicitly.

## Security and licensing

Do not post sensitive vulnerabilities, personal data, or credentials publicly; contact the maintainer (**Lucas Santana**, `thepianistdirector`) through a private channel when needed.

All original contributions must be compatible with **AGPL-3.0-only** ([LICENSE](LICENSE)). Preserve third-party attributions and do not copy paper text or datasets without explicit rights.
