# Research Continuum

![A sealed glass capsule holding a rising result curve, linked by light to smaller identical capsules around it.](docs/assets/tanduna/cover.png)

**Research Continuum lets anyone check the result of a computer experiment with one command, instead of taking the author's word for it.**

**What it is:** a free, open-source command-line tool (AGPL-3.0). It runs your experiment, records every attempt including the failures, gives every method exactly the same computing budget, and seals the result in a folder. Anyone can check that the folder was not changed and rerun the whole experiment to see whether it gives the same answer, on Linux with release 0.5 and also on macOS with the current `main` branch.

**Who it is for:** researchers and engineers who compare optimisation or machine-learning methods and want their results believed, and reviewers who want to check a claim instead of trusting a table.

**What changes for you:** no more trust-me tables or failed runs that quietly disappear. Today (release 0.5, plus native macOS support on `main`) this works for small numerical experiments on built-in test functions, with no internet, no account and no paid computing. By March 2027 (version 0.6) you can plug in your own function or search strategy and get a sealed, rerunnable result tied to the exact file you used. Later in 2027: a sandbox for code you do not trust, sealed test data, small training experiments, and reruns signed by independent strangers.

**How to help today:** pick a Wave 1 quest on the [Tanduna project page](https://tanduna.com/projects/research-continuum/roadmap). Each one is a single small pull request with clear steps, the files you may touch and the checks that must pass, sized so one person or one coding agent can finish it in one sitting.

Created and maintained by **Lucas Santana** ([thepianistdirector](https://github.com/thepianistdirector)).
[Tanduna project](https://tanduna.com/projects/research-continuum) ·
[Source repository](https://github.com/thepianistdirector/research-continuum) ·
[Roadmap](ROADMAP.md) ·
[Progress](PROGRESS.md).

Already on `main` since 0.5.0 (unreleased): native macOS support and `campaign-diff` for comparing two verified bundles (see [docs/workbench.md](docs/workbench.md#compare-two-verified-bundles)). The shipped 0.5.0 evidence: [included workbench](evidence/workbench/default-campaign/index.html), [verification record](evidence/workbench/packaged-preflight.json), [public 0.5.0 release](https://github.com/thepianistdirector/research-continuum/releases/tag/v0.5.0).

## Roadmap

This section and the plain-words roadmap in [ROADMAP.md](ROADMAP.md) say the same thing; ROADMAP.md also lists every quest planned for the next three months. The same roadmap in machine-readable form is [tanduna/roadmap.json](tanduna/roadmap.json), and the six-wave quest grouping is [tanduna/quarter-plan.json](tanduna/quarter-plan.json).

### Next 3 months

**Month 1 (December 2026)** (Wave 1 · Dec 8–21: Old results stay checkable; Wave 2 · Dec 22–Jan 4: A safe base for your own code). We start by protecting what already exists. An automatic test proves that results made with version 0.5 still check out, a new command shows exactly which code a result is tied to, and newcomers get a doctor command, clear error codes and a first-contribution guide. Then we remove a weakness: today any change to the tool's core can make older sealed results fail their check. By early January that is designed away, a researcher's own file can be loaded and checked safely, and a security policy explains how to report a way to fake a result.

**Month 2 (January 2027)** (Wave 3 · Jan 5–18: Bring your own function; Wave 4 · Jan 19–Feb 1: Bring your own search strategy). Researchers bring their own work. First you point the tool at a file with your own function to minimise; it checks the function behaves sensibly, records exactly which version of the file was used, keeps every crash on the record, and refuses to check the result if the file later changes. Then you do the same with your own search strategy and compare it with the built-in ones under exactly the same budget, in single experiments and in larger groups of experiments.

**Month 3 (February 2027)** (Wave 5 · Feb 2–15: Harder tests and readable results; Wave 6 · Feb 16–Mar 1: Release 0.6). We make claims harder to fake and results easier to read. New test functions full of traps and stronger baseline strategies raise the bar a new method has to clear. Comparisons, one-screen summaries and failure messages become readable pages and plain sentences. The quarter ends with version 0.6: installable with pip, checked end to end by one script, and proven on every release to rerun from Linux on macOS.

### Next 12 months

**Quarter 1 (December to February), version 0.6.** By the end of February you can test your own function or search strategy, get a sealed result tied to the exact code you used, compare two sealed results side by side, and hand them to someone on a different operating system who can rerun them. Today you can only use the built-in test functions and strategies.

**Quarter 2 (March to May), version 0.7.** By the end of May you can run code you do not trust, such as a stranger's search strategy or a change proposed by an AI coding agent, on your own machine inside a locked-down sandbox that blocks the network, limits memory and time, and cannot touch your files. Final test data stays sealed until the very end, so a method that tunes itself cannot peek at it. Today the tool refuses to run untrusted code at all.

**Quarter 3 (June to August), version 0.8.** By the end of August you can run small machine-learning training experiments on an ordinary computer and pit an automated research agent against a human-designed baseline with exactly the same total computing time and retries, keeping every attempt the agent made, including the crashes and the ideas that did not work. Today the tool only handles small numerical problems.

**Quarter 4 (September to November), version 1.0.** By the end of November a stranger on different hardware can rerun your published result and sign a receipt saying whether it matched, and results from many studies link together so a finding and the evidence against it stay side by side. The same approach covers speed-versus-quality tests of trained models and fair tests of search over documents. Today no one outside your own machine can vouch for your result.

### In 3 years

In three years, attaching a sealed, rerunnable result to a machine-learning paper or benchmark entry is as normal as attaching the code. Conference reviewers, benchmark maintainers and journal editors check a central claim with one command instead of asking for code by email. AI research agents run inside Research Continuum by default, so every claim they make arrives with its full history of attempts, failures and computing cost. A public, searchable record of rerun results, including negative ones, lets researchers see what has already been tried before they spend a week repeating it.

### In 5 years

In five years, no result in computational research has to be taken on trust. Checking a paper's main claim takes minutes on a laptop, and repeating someone else's study is cheap and routine instead of a heroic project. The shared record of results has become the field's memory: it keeps the failures and contradictions that papers leave out, so people and AI agents stop repeating dead ends and can see which findings have actually held up across independent machines. Labs and funders use it to audit large automated research campaigns, and anyone, anywhere, can challenge a claim with evidence rather than opinion.

<p><img src="docs/assets/tanduna/ledger.png" width="32%" alt="A row of glass tiles inside a fixed frame, with grey tiles for failed attempts kept in place among the teal ones."> <img src="docs/assets/tanduna/replay.png" width="32%" alt="A laptop and a desktop computer showing the same curve, joined by an amber thread through an opened glass capsule."> <img src="docs/assets/tanduna/vault.png" width="32%" alt="A sealed frosted safe behind a partition, while small abstract drones work inside a separate glass sandbox room."></p>

Images: see [docs/assets/tanduna/IMAGES.md](docs/assets/tanduna/IMAGES.md) for how they were made.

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

1. **Pick a scoped quest:** Browse the published tasks on [Tanduna](https://tanduna.com/projects/research-continuum); each one lists its goal, allowed files, required commands and acceptance checks, and the next three months of them are listed by wave in [ROADMAP.md](ROADMAP.md#next-3-months-waves-and-quests). Older GitHub issues labeled [`quest`](https://github.com/thepianistdirector/research-continuum/issues?q=is%3Aissue+is%3Aopen+label%3Aquest) and the catalog in [tanduna/quests.json](tanduna/quests.json) remain available.
2. **Read the project rules:** Review [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md), and [ROADMAP.md](ROADMAP.md).
3. **Open a focused PR:** Write a failing test first, run the verification commands above, and open a pull request on GitHub against `main`.

## Scientific limits and honesty

- Verdicts (`CANDIDATE_LOWER`, `BASELINE_LOWER`, `TIE`, `INCONCLUSIVE`) compare confirmation medians at equal charged costs with complete original trials and matching reserved replay. Failed attempts and null findings remain in the ledger.
- Paired-seed bootstrap intervals are **descriptive resampling intervals**, not population significance guarantees; deterministic comparisons receive no sampling interval; different objective scales are never pooled.
- Current built-ins execute in one trusted local process (not yet an adversarial sandbox; untrusted execution containment is Wave 07). Independent human accessibility and scientific review remain open gates in [BLOCKERS.md](BLOCKERS.md).

## Programme and license

[Architecture](ARCHITECTURE.md) · [Experiment contracts](EXPERIMENTS.md) · [Task contracts](TASKS.md) · [0.1.0 release docs](docs/releases/0.1.0.md) · [Sources](SOURCES.md) · [Blockers](BLOCKERS.md).

Original material is licensed under **AGPL-3.0-only** — see [LICENSE](LICENSE). No third-party runtime binaries, weights, or datasets are bundled.
