# Research Continuum

**What should a lab investigate after its hypothesis fails?** Start with a published numerical comparison. Inspect every charged attempt, replay the result on a laptop and challenge a changed input.

Our goal is a persistent scientific collaborator. It should follow a question through years of experiments and use contradictory evidence to decide what to test next. Scientists control the direction, budget and public claims.

**Try the complete investigation on the [draft revision](https://github.com/thepianistdirector/research-continuum/blob/524492dfe69749578171c310684d4d835fa3594f/docs/rehearsal.md).** From that checkout, run `python3 -m inquiry.demo --out runs/walk --allow 4608` and open `runs/walk/index.html`. A local model ranks the next experiment. A scripted objection changes the recommendation. The repeat is local.

[Compare the drafts and Figure 1](docs/investigation.md) · [Read the proposed six demonstrations](ROADMAP.md#six-proposed-two-week-demonstrations)

From this checkout on Linux or macOS with Python 3.12+, verify the [published Rosenbrock study](evidence/workbench/default-campaign/studies/rosenbrock/summary.json) offline. No install, account or GPU is required.

```sh
python3 -m continuum verify --bundle evidence/workbench/default-campaign/studies/rosenbrock
```

Look for `BASELINE_LOWER` and `contradicted`. Verification checks the inventory, replays the observations and derives the summary. To run a **fresh experiment**, use a new database and record.

```sh
python3 -m continuum reproduce --bundle evidence/workbench/default-campaign/studies/rosenbrock --db runs/recheck.sqlite --record runs/recheck.json
```

A different runtime can give exit 1 and `INCONCLUSIVE` even if every trace matches. Inspect `deviations` and `comparisons` in the record. Exit 2 means an input or operational error. Keep the record and choose unused paths for another fresh local run.

## Read the result

The frozen hypothesis predicts a lower median for coordinate refinement. Lower is better. Each method gets 128 evaluations per seed.

| Published confirmation result | Median best objective | Charged evaluations |
| --- | ---: | ---: |
| Uniform random search | 0.259008 | 384 |
| Coordinate refinement | 4.655313 | 384 |

The median of three paired differences (coordinate minus random) is **+4.396305**. The descriptive bootstrap interval is **[+4.284605, +4.616655]**. This describes three public seeds on one synthetic surface. It says nothing about general superiority. The complete study charged 3,072 search evaluations, with zero failed attempts, a 6,144 reserve and two additional control calls. Equal evaluations do not imply equal time.

[Change one byte and test recovery](docs/challenge.md) · [Explore all nine studies](docs/workbench.md) · [Review the method](docs/decisions/003-numerical-workbench.md)

## Make a first contribution

Try [RC-Q50](docs/quests.md#rc-q50). Write a CLI test that simulates an unsupported platform and asks for a readable diagnostic. Check [the live claim and brief](https://tanduna.com/projects/research-continuum/quests/tsk_119e41f0e83dbf8aac3772f40be4cb10) first. [Contributing](CONTRIBUTING.md) explains the checks and independent review gates.

## What works and what comes next

- **Published 0.5.0** runs three built-in objectives and four strategies locally. It preserves failed attempts and supports interrupted runs. [Release](https://github.com/thepianistdirector/research-continuum/releases/tag/v0.5.0) · [Evidence](STATUS.md)
- **On main** the CLI also supports macOS and [compares verified campaign bundles](docs/workbench.md#compare-two-verified-bundles). Keep the original source and environment to resume a database.
- **Limits** include trusted code only, public fixtures, unsigned checksums and pending independent scientific and accessibility review. No hostile-code sandbox, secret holdout or external replication is claimed.
- **Targets** include independently regenerating a negative result, rejecting a modified reference and tracing a correction to the next experiment. The original extension, isolation and equal-cost research gates remain in place. [Roadmap](ROADMAP.md) · [Progress](PROGRESS.md) · [Blockers](BLOCKERS.md) · [Tanduna](https://tanduna.com/projects/research-continuum)

[Architecture](ARCHITECTURE.md) · [Experiments](EXPERIMENTS.md) · [Programme contracts](TASKS.md) · [Sources](SOURCES.md) · [Project artwork](docs/assets/tanduna/IMAGES.md)

Maintained by Lucas Santana · [AGPL-3.0-only](LICENSE)
