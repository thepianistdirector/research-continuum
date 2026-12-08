# Research Continuum

**End trust-me reproducibility. Ship every experiment as a self-verifying evidence capsule.**

Computational and ML research runs on cherry-picked tables, vanished failed runs, untracked retries, and holdouts silently overfitted by adaptive search and autonomous agents. **Research Continuum** is an open-source, zero-trust local research workbench and execution standard: today (`0.5.0`) it freezes bounded numerical campaigns with finite budgets, interruption-safe SQLite ledgers, controlled ablations, descriptive paired-seed uncertainty, an offline evidence browser, and one-command fresh reproduction — and over the next 12 months (`0.6` → `1.0`) it is building toward tamper-evident evidence capsules covering custom adapters, bundle diffing, hostile-code containment, zero-leakage holdout vaults, lawful training runs, and immutable agent-proposed patches.

Created and maintained by **Lucas Santana** ([thepianistdirector](https://github.com/thepianistdirector)).
[Tanduna project](https://tanduna.com/projects/research-continuum) ·
[Source repository](https://github.com/thepianistdirector/research-continuum) ·
[Roadmap](ROADMAP.md) ·
[Progress](PROGRESS.md).

## 12-month vision and status

- **Shipped (`0.5.0`, verified):** Local numerical research workbench with 3 reviewed objectives, 4 policies, 9-study default campaign (216 trials, 27,648 evaluations), fresh `MATCH` reproduction, real `SIGKILL` recovery, offline HTML evidence browser, and 76+ automated tests. [Open the included workbench](evidence/workbench/default-campaign/index.html) or inspect the [verification record](evidence/workbench/packaged-preflight.json) and [public 0.5.0 release](https://github.com/thepianistdirector/research-continuum/releases/tag/v0.5.0).
- **On `main` since 0.5.0 (unreleased):** native macOS support, `campaign-diff` for verified bundles, and source-bound custom objective/policy adapters (`--adapter`, see [docs/workbench.md](docs/workbench.md#custom-objectives-and-policies)).
- **Q1 (`0.6` — Extensible & Portable Evidence Standard):** Drop in custom numerical/ML objectives and policies with SHA-256 source binding, compare verified bundles deterministically (`campaign-diff`), export checksummed CSV tables, and reproduce cleanly across native Linux and macOS.
- **Q2 (`0.7` · Waves 06–08 — Hostile-Code Containment & Zero-Leakage Holdout Vaults):** Pin the upstream autoresearch provenance contract, enforce OS-level containment (stripped env, CPU/memory/FD `rlimits`, filesystem/network denials, process-tree kill), and seal confirmation seeds behind scoped, replay-proof evaluation leases.
- **Q3 (`0.8` · Waves 09–14 — Auditable Training & Equal-Cost Agent Arena):** Run lawful local training baselines and pit human/classical baselines against autonomous hypothesis-and-patch agents at strictly equal total compute/retry cost, with immutable patch ledgers, automated ablations, and multiple-testing accounting.
- **Q4 (`1.0` · Waves 15–27 — The Open Verifiable Science Network):** Extend one shared evidence-capsule standard to inference quality-vs-latency and leak-free retrieval/data selection, enable third-party independent reproduction receipts on separate hardware, and link findings into a cumulative, contradiction-preserving open evidence graph. See the full quarterly roadmap and what must be true in [ROADMAP.md](ROADMAP.md), and retained 0.1/0.5 verification evidence in [STATUS.md](STATUS.md).

## Quickstart: run a campaign

Verified on **Linux and macOS with Python 3.12+** (Windows is not supported). No network access, account, model service, or paid compute is required.

```bash
python3 -m continuum --version
python3 -m continuum campaign --out my-campaign.json
python3 -m continuum campaign-init --plan my-campaign.json --dir runs/my-campaign
python3 -m continuum campaign-run --dir runs/my-campaign --pause-after 2
python3 -m continuum campaign-inspect --dir runs/my-campaign
python3 -m continuum campaign-resume --dir runs/my-campaign
python3 -m continuum campaign-export --dir runs/my-campaign --out evidence/my-campaign
python3 -m continuum campaign-verify --bundle evidence/my-campaign
```

Open `evidence/my-campaign/index.html` directly in any browser (no web server or remote assets). To execute a fresh, source-bound reproduction:

```bash
python3 -m continuum campaign-reproduce \
  --bundle evidence/my-campaign \
  --dir runs/fresh-reproduction \
  --record evidence/campaign-reproduction.json
```

If reproduction is interrupted, repeat the command with the same directory and an unused record path. Keep every source-bound database and bundle with its original unchanged release (use `0.1.0` to inspect or resume `0.1` evidence).

See the [complete workbench guide](docs/workbench.md) for single-study commands, recovery semantics, exit codes, and [Decision 003](docs/decisions/003-numerical-workbench.md) for formulas, ablations, and resampling rules.

## Verify locally

```bash
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
python3 tools/build_release.py --out .build/research-continuum-0.5.0.tar.gz
```

## Contribute via GitHub PR or Tanduna

Contributions from researchers, benchmark engineers, and Python/HTML developers are welcome!

1. **Pick a scoped quest:** Browse open GitHub issues labeled [`quest`](https://github.com/thepianistdirector/research-continuum/issues?q=is%3Aissue+is%3Aopen+label%3Aquest) or [`good first issue`](https://github.com/thepianistdirector/research-continuum/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22), or inspect the machine-readable quest catalog in [tanduna/quests.json](tanduna/quests.json). Native quest publication on [Tanduna](https://tanduna.com/projects/research-continuum) is pending platform sync (see [BLOCKERS.md](BLOCKERS.md)).
2. **Read the project rules:** Review [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md), and [ROADMAP.md](ROADMAP.md).
3. **Open a focused PR:** Write a failing test first, run the verification commands above, and open a pull request on GitHub against `main`.

## Scientific limits and honesty

- Verdicts (`CANDIDATE_LOWER`, `BASELINE_LOWER`, `TIE`, `INCONCLUSIVE`) compare confirmation medians at equal charged costs with complete original trials and matching reserved replay. Failed attempts and null findings remain in the ledger.
- Paired-seed bootstrap intervals are **descriptive resampling intervals**, not population significance guarantees; deterministic comparisons receive no sampling interval; different objective scales are never pooled.
- Current built-ins execute in one trusted local process (not yet an adversarial sandbox; untrusted execution containment is Wave 07). Independent human accessibility and scientific review remain open gates in [BLOCKERS.md](BLOCKERS.md).

## Programme and license

[Architecture](ARCHITECTURE.md) · [Experiment contracts](EXPERIMENTS.md) · [Task contracts](TASKS.md) · [0.1.0 release docs](docs/releases/0.1.0.md) · [Sources](SOURCES.md) · [Blockers](BLOCKERS.md).

Original material is licensed under **AGPL-3.0-only** — see [LICENSE](LICENSE). No third-party runtime binaries, weights, or datasets are bundled.
