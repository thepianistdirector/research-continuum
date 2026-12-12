# Regenerate Figure 1

From a checkout of this branch on Linux or macOS with Python 3.12+, run one command. Use a new directory. Everything runs locally with the standard library.

```sh
python3 -m examples.rosenbrock --out runs/figure
```

![Three paired differences favor random search on the public Rosenbrock fixture. The median is +4.396305.](rosenbrock.svg)

This figure shows the **numerical comparison**. Always read the reproduction status in `runs/figure/receipt.json` before sharing it. A changed runtime can give **exit 1** even when all 24 traces agree. Exit 0 requires a formal match and a figure. Exit 2 signals invalid input or an operational error.

## Challenge the claim

The [0.5.0 study](../evidence/workbench/default-campaign/studies/rosenbrock/summary.json) predicted a lower confirmation median for coordinate refinement. The recorded medians are 4.655313 for refinement and 0.259008 for random search. These three public seeds contradict the prediction on this fixture. The paired bootstrap uses 2,000 resamples with seed 1729. Its interval describes these pairs only. It cannot establish a population effect.

1. The recipe verifies the [published manifest](../evidence/workbench/default-campaign/studies/rosenbrock/manifest.json) and pins the exact evidence SHA-256 from [99a5a9e](https://github.com/thepianistdirector/research-continuum/commit/99a5a9e53088983920538af16d08b9d96fb132aa). It binds a new ledger to that source, pauses after two trials and resumes.
2. Inspect `receipt.json`. Follow each reproduction comparison from the published attempt ID to the fresh one in `bundle/evidence.json`. For each confirmation seed, subtract the minimum random objective from the minimum refinement objective. Compare these differences with `summary.uncertainty` and the SVG. The summary also records failures and costs.
3. Inspect `reproduction.deviations`, both environments and all trace statuses. Point and value tolerance is 1e-12 (absolute and relative). A runtime-only difference gives INCONCLUSIVE. Any differing or unavailable trace, failed attempt or inconclusive study withholds the new figure. Keep the ledger and receipt.
4. A disposable copy changes the initial step from 0.5 to 0.6. Expect `bundle checksum/size mismatch: evidence.json`. Unexpected acceptance fails the recipe. The published source stays intact.

Each run schedules 24 trials of 128 evaluations, including reserved replays. A clean run charges 3,072 units. One retry per trial gives a 6,144 ceiling. Two controls and verification work are separate. These counts do not measure time.

## Stop between processes

```sh
python3 -m examples.rosenbrock --out runs/paused --pause
python3 -m examples.rosenbrock --out runs/paused --resume
python3 -m continuum verify --bundle runs/paused/bundle
cmp docs/rosenbrock.svg runs/paused/figure.svg
```

Resume with the same source and runtime. Completed output directories are never replaced. If interrupted during export, preserve partial artifacts and inspect the SQLite ledger with `python3 -m continuum inspect --db runs/paused/run.sqlite`. The figure is a local replay of a public synthetic fixture. Independent scientific review is pending.
