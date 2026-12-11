# Challenge the Rosenbrock result

Start at the [repository root](../README.md). The reference is the Rosenbrock member of the [0.5.0 campaign](../evidence/workbench/default-campaign/campaign.json). It was committed in [99a5a9e](https://github.com/thepianistdirector/research-continuum/commit/99a5a9e53088983920538af16d08b9d96fb132aa). These commands work offline in one POSIX shell.

## Follow a number back to an observation

1. Read the [manifest](../evidence/workbench/default-campaign/studies/rosenbrock/manifest.json). Its study and evaluator digests bind the protocol and implementation. Compare the raw evidence SHA-256 to the reproduction record's `source_evidence_digest`.
2. In [evidence.json](../evidence/workbench/default-campaign/studies/rosenbrock/evidence.json), follow the trial ID `confirmation-uniform_random-202` to its completed attempt. Check the minimum observed objective against the trial row. Control calls are separate.
3. Compare the [summary](../evidence/workbench/default-campaign/studies/rosenbrock/summary.json) confirmation groups for seeds 101, 202 and 303. The verdict compares group medians. The interval resamples **paired differences** 2,000 times with seed 1729. These estimands can differ. Deterministic repeats add no independent samples.
4. Follow the [records](../evidence/workbench/default-campaign/studies/rosenbrock/records.json) back to sources and attempts. Checksums alone cannot establish authorship.

## Reject a damaged copy

```sh
scratch=$(mktemp -d)
cp -R evidence/workbench/default-campaign/studies/rosenbrock "$scratch/changed"
python3 -c 'import pathlib,sys; p=pathlib.Path(sys.argv[1]); b=p.read_bytes(); assert b.count(b"\"initial_step\": 0.5")==1; p.write_bytes(b.replace(b"\"initial_step\": 0.5", b"\"initial_step\": 0.6"))' "$scratch/changed/evidence.json"
python3 -m continuum verify --bundle "$scratch/changed"
```

Expect exit 2 and `bundle checksum/size mismatch: evidence.json`. Keep the original untouched. Obtain a clean copy from the pinned source and verify it before rerunning. Changing a protocol intentionally requires a new study.

## Stop and resume a disposable study

Use the same scratch directory. This creates a separate built-in run. Use the README reproduction command for a fresh execution bound to the published source.

```sh
python3 -m continuum study --objective rosenbrock-2d-v1 --out "$scratch/study.json"
python3 -m continuum init --study "$scratch/study.json" --db "$scratch/run.sqlite"
python3 -m continuum run --db "$scratch/run.sqlite" --pause-after 2
python3 -m continuum inspect --db "$scratch/run.sqlite"
python3 -m continuum resume --db "$scratch/run.sqlite"
python3 -m continuum export --db "$scratch/run.sqlite" --out "$scratch/result"
python3 -m continuum verify --bundle "$scratch/result"
```

Check that the first two attempts keep their IDs and charges. A clean pause finishes a trial. Process death can consume a full allowance and a retry. Keep the ledger and any inconclusive outcome. [Recovery rules](workbench.md#recovery-and-frozen-state) explain the difference.
