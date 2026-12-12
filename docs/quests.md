# Review one contribution

Generated from `plan/tasks.json`. Check the linked brief for the current claim, revision, model policy, branch and manual checks. Stop on conflicts. A line target can be exceeded with a size justification. Keep accepted evidence, evaluator checks, retry limits and disjoint seeds intact. Retain failures. Use one failing test first for code, then a focused PR against main. Wait for Linux and macOS CI and both independent reviews on the current head.

## Parallel · Review the evidence offline

Open a bookmarked trial, reconcile two checksummed CSVs and check the baseline pin without executing upstream code.

### RC-Q03

[Export checksummed CSV tables for campaign summaries and ablation contrasts](https://tanduna.com/projects/research-continuum/quests/tsk_be19e0052875e8bb1cd1f8500fe65307) · 400 lines · revision 2

**First step** — Round-trip a quoted study title and an inconclusive row through csv.reader.

**Prerequisites** — none

**Allowed** — `continuum/campaign.py`, `continuum/workbench.py`, `tests/`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — Keep old manifests valid. No spreadsheet dependency.

- [ ] campaign-export writes campaign-summary.csv and ablation-contrasts.csv with deterministic row order and RFC-4180 escaping.
- [ ] Both CSV files are hashed into the campaign bundle manifest and verified by campaign-verify.
- [ ] Tampering with any CSV cell causes campaign-verify to fail closed.
- [ ] Campaign bundles exported before this change (without CSV files) still pass campaign-verify, proven by a test.
- [ ] Unit tests verify CSV headers, retained failed/inconclusive rows, and tampering rejection.

```sh
python3 tools/validate_plan.py --self-test && python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q04

[Persist search and filter state in offline HTML workbench URL hash](https://tanduna.com/projects/research-continuum/quests/tsk_8e60ad1e6b800cc214827a8eb233b039) · 400 lines · revision 2

**First step** — Reload a URL with a quoted search term and an existing trial selection.

**Prerequisites** — none

**Allowed** — `continuum/workbench.py`, `tests/test_workbench.py`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — Leave ledger totals, static links and protocol data untouched.

- [ ] Selecting an objective or verdict filter updates location.hash deterministically and restores cleanly on page reload.
- [ ] Free-text search input round-trips through the hash URL-encoded, is never injected as HTML when restored, and coexists with the existing selected trial IDs in the hash.
- [ ] Filtered views never alter frozen campaign totals, budgets, or ablation contrasts.
- [ ] Untrusted study text remains strictly HTML-escaped and the zero-JavaScript fallback links stay intact.
- [ ] Unit tests verify serialized markup, escaping invariants, and hash parameter structure.

```sh
python3 tools/validate_plan.py --self-test && python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q08

[Document pinned autoresearch operational contract and provenance checklist (RC-W06)](https://tanduna.com/projects/research-continuum/quests/tsk_f7f336cb1631f11716a3e7bf77daeb76) · 250 lines · revision 2

**First step** — Compare the September source manifest to the pin in docs/baselines and list unknowns.

**Prerequisites** — none

**Allowed** — `docs/baselines/`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/`

**Boundary** — No upstream execution, redistribution or hardware comparison.

- [ ] Records the exact pinned commit SHA and any observed drift separately from mutable branch names.
- [ ] Documents editable vs immutable files, accounting boundaries, val_bpb optimization direction, keep/discard/crash semantics, and unresolved license/redistribution status.
- [ ] Includes a machine-checkable checklist verified by tests or validate_plan.py with zero broken local links.
- [ ] Makes no execution, hardware-parity, or superiority claims.

```sh
python3 tools/validate_plan.py --self-test && python3 -m unittest discover -s tests -v
git diff --check
```

## Wave 1 · Check a laptop and an old result

Diagnose the environment, watch progress and reject a damaged bundle in CI. Submit decision 004 for maintainer review.

### RC-Q13

[Write the design note for keeping old evidence verifiable](https://tanduna.com/projects/research-continuum/quests/tsk_d4487852f778311a0cbb66fd40cb4fec) · 250 lines · revision 2

**First step** — Trace one retained evaluator_digest through validate_snapshot and document the byte order.

**Prerequisites** — none

**Allowed** — `docs/decisions/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — Proposal only. Only a maintainer can accept decision 004.

- [ ] The note's first line after the title is exactly `Status: Proposed`.
- [ ] docs/decisions/004-evaluator-identity.md exists and is at most about one page.
- [ ] It describes the current hashing mechanism accurately, naming _source_identity and the evaluator digest check.
- [ ] It compares at least two options with their effect on old bundles, tamper detection and migration cost.
- [ ] It ends with one recommendation and an ordered list of follow-up code changes.
- [ ] python3 tools/validate_plan.py --self-test passes (no broken local links).

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q50

[Add a doctor command that checks whether a machine can run the tool](https://tanduna.com/projects/research-continuum/quests/tsk_119e41f0e83dbf8aac3772f40be4cb10) · 250 lines · revision 2

**First step** — Patch the platform in a CLI test and require JSON diagnostics on failure.

**Prerequisites** — none

**Allowed** — `continuum/__main__.py`, `tests/test_cli.py`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — No installs or network probes.

- [ ] doctor prints JSON with python, sqlite, platform and per-check results.
- [ ] It exits non-zero on an unsupported platform (tested by patching the platform).
- [ ] docs/workbench.md documents it.
- [ ] Tests pass in CI.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q53

[Show progress while a campaign runs](https://tanduna.com/projects/research-continuum/quests/tsk_10f7e39c6a5295e3fa8ac023b8a77b3f) · 250 lines · revision 2

**First step** — Capture both streams for a two-trial pause with and without --quiet.

**Prerequisites** — none

**Allowed** — `continuum/__main__.py`, `continuum/campaign.py`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — Compare the same frozen execution. Never strip real timestamps or IDs.

- [ ] Progress lines go to stderr with trials, evaluations and failed attempts.
- [ ] --quiet suppresses them.
- [ ] Standard output and exported bundles are byte-identical with and without progress (tested).
- [ ] Tests pass in CI.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q70

[Give first-time contributors one check command, quest templates and a walkthrough](https://tanduna.com/projects/research-continuum/quests/tsk_0b66cf03193e9bcd951ab7f0d3eca1bc) · 500 lines · revision 2

**First step** — Make a disposable failing first check and prove the wrapper stops there.

**Prerequisites** — none

**Allowed** — `tools/check.sh`, `.github/workflows/ci.yml`, `CONTRIBUTING.md`, `.github/ISSUE_TEMPLATE/`, `.github/pull_request_template.md`, `docs/first-contribution.md`, `README.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — Keep both CI operating systems and every existing check.

- [ ] tools/check.sh runs the four checks in order and exits non-zero on the first failure.
- [ ] CI calls tools/check.sh and stays green on Linux and macOS.
- [ ] CONTRIBUTING.md tells contributors to run it before opening a PR.
- [ ] Both templates exist and render as Markdown.
- [ ] The PR template asks for quest id, commands run, output and the rules checklist.
- [ ] CONTRIBUTING.md links to them.
- [ ] docs/first-contribution.md covers setup to merged PR.
- [ ] README.md and CONTRIBUTING.md link to it.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q71

[Make every command's help text, documentation and exit codes dependable](https://tanduna.com/projects/research-continuum/quests/tsk_c2bbeb2a857b9e43a3b1bab600d09663) · 400 lines · revision 2

**First step** — Collect parser choices and find one undocumented command or exit path.

**Prerequisites** — none

**Allowed** — `continuum/__main__.py`, `tests/`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — Preserve codes and stdout contracts.

- [ ] The test enumerates subcommands from the parser, not a hard-coded list.
- [ ] Every subcommand has help text and appears in docs/workbench.md.
- [ ] docs/workbench.md has a complete exit-code table.
- [ ] A test triggers each listed exit code.
- [ ] No existing exit code changes meaning.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q88

[Verify sealed results in your own repository's CI with a ready-made GitHub Action](https://tanduna.com/projects/research-continuum/quests/tsk_5397979cc88e6238a363fc47d8d519c0) · 400 lines · revision 2

**First step** — Run the action against a valid local export and its one-byte-damaged twin.

**Prerequisites** — none

**Allowed** — `action.yml`, `.github/workflows/action-selftest.yml`, `docs/ci-action.md`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — No secrets, uploads or third-party actions outside the approved pair.

- [ ] action.yml defines the inputs bundle and mode and fails the job on any verdict other than a pass.
- [ ] The self-test workflow passes on a fresh bundle and proves that a bundle with one flipped byte fails the action.
- [ ] The verdict line appears in the job summary.
- [ ] docs/ci-action.md contains a copy-paste workflow that uses the action.
- [ ] The action uses no secrets and no third-party actions other than actions/checkout and actions/setup-python.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

## Wave 2 · Price a run and catch a changed byte

Preview the reserve without writes, isolate the broken export in a folder and verify a legacy fixture before accepting trusted inputs.

### RC-Q55

[Test that any single corrupted byte in a sealed result is caught](https://tanduna.com/projects/research-continuum/quests/tsk_a9e96bb331e67e6cdede2cb9cd8d5ab2) · 250 lines · revision 2

**First step** — Export a tiny study twice and sample unique offsets per file with a fixed seed.

**Prerequisites** — none

**Allowed** — `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — Mutate temporary copies only. Sample coverage cannot prove universal detection.

- [ ] The test corrupts at least 200 seeded positions across all bundle files.
- [ ] Every corrupted copy fails verification.
- [ ] The test is deterministic and passes in CI in under one minute.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q56

[Verify a whole folder of sealed results in one command](https://tanduna.com/projects/research-continuum/quests/tsk_cfe5d2dffab2d99d6abaa4f08d2af4be) · 250 lines · revision 2

**First step** — Put a study, a campaign and a damaged copy in one temporary directory.

**Prerequisites** — none

**Allowed** — `continuum/__main__.py`, `tests/`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — Inspect immediate children only. Never run imported code.

- [ ] verify-all reports one line per bundle.
- [ ] It exits non-zero when any bundle fails.
- [ ] Tampered bundles are reported by name.
- [ ] Tests pass in CI.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q57

[Preview a campaign's total cost before freezing it](https://tanduna.com/projects/research-continuum/quests/tsk_dbfc80b09ead195a72d1e919fc372682) · 250 lines · revision 2

**First step** — Compare a preview to an actual init for one study with disjoint seeds.

**Prerequisites** — none

**Allowed** — `continuum/__main__.py`, `continuum/campaign.py`, `tests/`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — Separate clean evaluations, retry reserves and controls. No ledger writes.

- [ ] campaign-init --dry-run prints studies, trials, total evaluations and seeds.
- [ ] It creates no files or directories (tested).
- [ ] Totals match those of a real init.
- [ ] Tests pass in CI.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q68

[Keep results sealed with 0.5.0 verifying through the evaluator identity change](https://tanduna.com/projects/research-continuum/quests/tsk_4a98a829689ae0b2cd87597db94357df) · 650 lines · revision 2

**First step** — After a maintainer accepts decision 004 on main, pin a tiny 0.5-compatible fixture and its generating commit.

**Prerequisites** — RC-Q13

**Allowed** — `tests/`, `continuum/`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — Stop while 004 is proposed. Never regenerate retained release evidence.

- [ ] A bundle fixture exported by the 0.5.0-identical code is committed under tests/fixtures/bundles/ and is under about 200 KB.
- [ ] tests/test_compat.py verifies the fixture successfully.
- [ ] A tampered temporary copy of the fixture fails verification in the same test.
- [ ] The fixture folder documents the generating command and commit.
- [ ] The full unit suite passes in CI on Linux and macOS.
- [ ] The PR implements the scheme accepted in docs/decisions/004 and maps its changes to the note's follow-up list.
- [ ] tests/test_compat.py (the 0.5.0 bundle) still passes.
- [ ] Existing evaluator-tampering tests still fail closed; none were weakened or removed.
- [ ] docs/workbench.md explains which versions verify which bundles.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q69

[Show which evaluator a result was sealed with and which releases can check it](https://tanduna.com/projects/research-continuum/quests/tsk_ff1213c697131b632209800f3086fa36) · 500 lines · revision 2

**First step** — Read both release digests from their own retained records and test a mismatched copy.

**Prerequisites** — RC-Q68

**Allowed** — `continuum/__main__.py`, `tests/test_cli.py`, `docs/workbench.md`, `docs/releases/`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — No trust decision based on a version string alone.

- [ ] python3 -m continuum identity prints JSON with the identity digest, version and covered files.
- [ ] With --bundle it reports the stored digest and a match flag; a tampered digest reports no match.
- [ ] continuum/numerical.py and continuum/study.py are unchanged.
- [ ] New CLI tests pass and docs/workbench.md documents the command.
- [ ] docs/releases/evaluator-identities.json lists 0.1.0 and 0.5.0 with 64-hex digests.
- [ ] A test checks each entry against the digest in that release's retained evidence, and does not compare against the running development code.
- [ ] Nothing under evidence/ was modified.
- [ ] docs/workbench.md explains how to use the table and when it gains entries.
- [ ] The unit suite passes in CI.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q72

[Load a researcher's own objective file safely and check it before any campaign runs](https://tanduna.com/projects/research-continuum/quests/tsk_735835dbfbb5f6fdf8340c8904485ed5) · 650 lines · revision 2

**First step** — Test a symlink and a constant-zero objective before loading a valid file.

**Prerequisites** — RC-Q68

**Allowed** — `continuum/adapters.py`, `tests/test_adapters.py`, `continuum/numerical.py`, `continuum/__main__.py`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/study.py`

**Boundary** — Explicitly trusted local inputs only. No containment claim.

- [ ] load_adapter refuses symlinks, empty files, files over 256 KiB and non-regular files.
- [ ] The returned object carries the SHA-256 of exactly the bytes compiled.
- [ ] Bad ids and a wrong expected_sha256 fail with clear errors.
- [ ] tests/test_adapters.py covers each rejection case and passes in CI.
- [ ] A valid custom objective passes all controls.
- [ ] control_value <= 0 is rejected, so a constant-zero objective fails.
- [ ] A function raising an exception produces a contract rejection, not an unhandled crash.
- [ ] Tests cover each control and pass in CI.
- [ ] adapter-check reports a pass for a valid objective file and lists every objective contract failure for a broken one, writing no files.
- [ ] The adapter-check subcommand has help text and is documented in docs/workbench.md.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

## Wave 3 · Prove which objective ran

Replay a trusted example, retain its crashes and detect a changed helper. Explain environment drift and the limits of local execution.

### RC-Q75

[Run campaigns with a researcher's own file and bind that file into the sealed result](https://tanduna.com/projects/research-continuum/quests/tsk_3530e26e4f904b2f52638c88e009bc09) · 1050 lines · revision 2

**First step** — Freeze one trusted fixture, edit one byte and run each command against the mismatch.

**Prerequisites** — RC-Q72

**Allowed** — `continuum/`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — Single study first. Never load code supplied by a bundle.

- [ ] Studies referencing custom:<id> use a new schema version; older versions refuse adapters.
- [ ] The evaluator identity covers the adapter file digest and continuum/adapters.py.
- [ ] The ledger records a source-custom-adapter record with the file's sha256.
- [ ] Editing the adapter file after freezing makes run, resume, verify and reproduce fail closed.
- [ ] tests/test_compat.py (the 0.5.0 bundle) still passes.
- [ ] --adapter is accepted by init, run, resume, inspect, evaluate, export, verify and reproduce.
- [ ] Verifying an adapter bundle without --adapter fails with a message naming the missing adapter.
- [ ] No code path loads adapter code from inside a bundle.
- [ ] CLI tests pass in CI.
- [ ] Reports for adapter studies show file name and fingerprint.
- [ ] Studies without an adapter are unchanged.
- [ ] Text is HTML-escaped (tested with a hostile file name).
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q76

[Keep every crash of a researcher's code as a readable failed attempt, counted per strategy](https://tanduna.com/projects/research-continuum/quests/tsk_32ef1665f5853ae969daf6db10bbba3b) · 650 lines · revision 2

**First step** — Inject the three published failures separately and reconcile charged attempts by policy.

**Prerequisites** — RC-Q75

**Allowed** — `continuum/`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — No retry forgiveness or discarded failures.

- [ ] Each of the three failure cases leaves an INVALID attempt in the ledger.
- [ ] inspect with validation succeeds on each failed campaign.
- [ ] No failed attempt is erased or rewritten.
- [ ] Tests cover all three cases and pass in CI.
- [ ] Reports show failed attempts per strategy, including zero.
- [ ] Counts match the ledger (tested).
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q77

[Write the custom-objective tutorial and prove it end to end in CI](https://tanduna.com/projects/research-continuum/quests/tsk_d66bd7a6064bd524451e921c066f553c) · 650 lines · revision 2

**First step** — Run the shifted bowl example in a clean temporary directory and then change one byte.

**Prerequisites** — RC-Q75, RC-Q76

**Allowed** — `examples/`, `docs/adapters.md`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — Use the reviewed local example only. No downloads.

- [ ] examples/adapters/shifted_bowl.py passes all objective controls.
- [ ] docs/adapters.md lists the commands end to end and includes the not-a-sandbox warning.
- [ ] A test executes the tutorial flow on the example and passes in CI.
- [ ] The test runs init, run, export, verify and reproduce through the CLI with --adapter.
- [ ] The reproduction record status is MATCH.
- [ ] After a one-byte edit to the adapter, verify and reproduce fail with an identity error.
- [ ] The test passes on Linux and macOS CI.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q73

[Tell users plainly that their own code is not sandboxed yet, and how to report security problems](https://tanduna.com/projects/research-continuum/quests/tsk_46c1111c9fdfb4fdb6580464d2e108f9) · 400 lines · revision 2

**First step** — Count stderr warnings with and without an explicit adapter across the tutorial commands.

**Prerequisites** — RC-Q72, RC-Q75, RC-Q77

**Allowed** — `SECURITY.md`, `README.md`, `CONTRIBUTING.md`, `docs/adapters.md`, `continuum/__main__.py`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — No persistent warning state or implied sandbox.

- [ ] SECURITY.md defines scope, private reporting and supported versions.
- [ ] README.md and CONTRIBUTING.md link to it.
- [ ] SECURITY.md and docs/adapters.md state the limit plainly.
- [ ] Each invocation that uses --adapter prints exactly one warning line to standard error; commands without --adapter print none (tested).
- [ ] No state is written to disk to track the warning.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q89

[Seal researcher code that spans several files, so editing any helper file is caught](https://tanduna.com/projects/research-continuum/quests/tsk_d53be93a0b2923e2555b8dc6024bc0c2) · 400 lines · revision 2

**First step** — Change one helper outside the entry file and require its path in the failure.

**Prerequisites** — RC-Q75, RC-Q77

**Allowed** — `continuum/`, `tests/`, `docs/adapters.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — Reject escaping links and keep single-file binding.

- [ ] --adapter accepts a directory with an adapter.py entry point; a single file still works unchanged.
- [ ] The adapter digest covers every .py file in sorted relative-path order and ignores __pycache__.
- [ ] Adding, removing or changing any file makes verify and reproduce fail closed and name the file (one test each).
- [ ] A symlink that resolves outside the directory is refused with a clear error (tested).
- [ ] docs/adapters.md documents multi-file adapters with an example.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q90

[Record the Python and package versions a researcher's code ran with, and explain rerun differences](https://tanduna.com/projects/research-continuum/quests/tsk_42a9d5edcfc723d882c8b55c9b106d02) · 400 lines · revision 2

**First step** — Simulate one package version change and inspect the recorded differences.

**Prerequisites** — RC-Q75

**Allowed** — `continuum/`, `tests/`, `docs/adapters.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — Preserve runtime drift rules. Additional package diagnostics alone cannot change the verdict.

- [ ] The evidence records Python version, platform and the version of each non-standard-library module the adapter imports, or unknown.
- [ ] reproduce prints every environment difference; with no difference it prints none.
- [ ] An environment difference alone never changes a verdict, and existing MATCH / MISMATCH / INCONCLUSIVE rules are unchanged (tested).
- [ ] Nothing is installed or downloaded.
- [ ] docs/adapters.md lists what is recorded.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q91

[Let researchers declare real, integer and choice parameters, searched correctly by every strategy](https://tanduna.com/projects/research-continuum/quests/tsk_402c57b6533541b479b91fa3b2004dd6) · 600 lines · revision 2

**First step** — Map one seeded proposal to a real, an integer and a choice and inspect the ledger.

**Prerequisites** — RC-Q72

**Allowed** — `continuum/`, `tests/`, `docs/adapters.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — No hidden rounding evaluations or changed built-in protocols.

- [ ] Adapters can declare real, integer and choice parameters; invalid declarations are refused with a clear message (tested).
- [ ] Every built-in strategy maps proposals onto the declared space with the documented deterministic mapping; the same seed gives the same points (tested).
- [ ] The ledger records typed parameter values by name, and budget accounting is unchanged.
- [ ] The 0.5.0 compatibility test still passes and built-in objectives behave exactly as before.
- [ ] docs/adapters.md documents the space declaration and the mapping.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

## Wave 4 · Compare strategies at equal cost

Run a seeded policy, account for repeated samples, recover an interrupted worker and mark unfinished evidence partial.

### RC-Q74

[Run a researcher's own search strategy under exactly the built-ins' budget](https://tanduna.com/projects/research-continuum/quests/tsk_8e4c698fc09d7c0b803383f3dd55ffc2) · 650 lines · revision 2

**First step** — Call propose twice before observe, then test the last allowed evaluation.

**Prerequisites** — RC-Q75

**Allowed** — `continuum/adapters.py`, `continuum/numerical.py`, `tests/`, `continuum/store.py`, `continuum/__main__.py`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/study.py`

**Boundary** — No untrusted policies or extra trials.

- [ ] A custom policy is limited to exactly the study's evaluation budget.
- [ ] Out-of-domain or wrongly typed proposals are rejected.
- [ ] propose twice without observe is rejected.
- [ ] Tests cover each case and pass in CI.
- [ ] Creating a campaign with an undeclared custom policy id fails before any database is written.
- [ ] The error names the missing id.
- [ ] adapter-check also lists every policy contract failure for a broken strategy and still writes no files.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q78

[Report honestly when a custom strategy is random or does not replay the same way](https://tanduna.com/projects/research-continuum/quests/tsk_fa0840a8b44f15ef4e71b0b038878799) · 500 lines · revision 2

**First step** — Make one policy diverge at a known step and assert both points are reported.

**Prerequisites** — RC-Q74, RC-Q75

**Allowed** — `continuum/evidence.py`, `tests/`, `continuum/analysis.py`, `continuum/adapters.py`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — Keep stochastic replay seeded. Never mask a mismatch with an interval.

- [ ] A non-deterministic custom policy fails verification.
- [ ] The error names the trial id, step index, recorded and replayed points.
- [ ] The test passes in CI.
- [ ] The stochastic flag defaults to false and rejects non-boolean values.
- [ ] Uncertainty for a stochastic custom policy is computed the same way as for built-in random search.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q79

[Add worked strategy examples, deterministic and random, to the tutorial](https://tanduna.com/projects/research-continuum/quests/tsk_abcb412c56f127fc13e8077e95efcb6f) · 500 lines · revision 2

**First step** — Replay compass and a seeded restart twice under identical limits.

**Prerequisites** — RC-Q74, RC-Q77, RC-Q78

**Allowed** — `examples/`, `docs/adapters.md`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — No timing comparison or unseeded randomness.

- [ ] examples/adapters/compass.py runs within budget and replays deterministically.
- [ ] docs/adapters.md shows the commands and how to read the result.
- [ ] The test passes in CI.
- [ ] The example declares stochastic true and replays identically per seed.
- [ ] It stays within budget.
- [ ] docs/adapters.md shows how to read its uncertainty.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q80

[Use researchers' own files in multi-study campaigns and show file changes in campaign-diff](https://tanduna.com/projects/research-continuum/quests/tsk_bfaa56bbcef231ed5c3b3637539edfe3) · 650 lines · revision 2

**First step** — Compare two verified campaign copies bound to different adapter digests.

**Prerequisites** — RC-Q74, RC-Q75

**Allowed** — `continuum/campaign.py`, `continuum/__main__.py`, `tests/`, `continuum/diff.py`, `tests/test_diff.py`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — Suppress incomparable deltas. No cross-objective ranking.

- [ ] A campaign plan records the adapter digest when any study uses custom:<id>.
- [ ] The campaign commands accept --adapter.
- [ ] A campaign with a custom study verifies and reproduces with MATCH.
- [ ] An edited adapter makes campaign-verify fail closed.
- [ ] campaign-diff output includes both adapter digests and an adapter_changed flag.
- [ ] Median deltas are null for studies whose adapter changed.
- [ ] Markdown output shows the change.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q92

[Run, verify, reproduce and compare campaigns from Python code and notebooks](https://tanduna.com/projects/research-continuum/quests/tsk_5b8866ad36a1d65d4f90cf6f13b49176) · 600 lines · revision 2

**First step** — Call the Python verifier on an altered file while capturing both streams.

**Prerequisites** — RC-Q75, RC-Q80

**Allowed** — `continuum/`, `tests/`, `docs/python-api.md`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — No notebook dependency or CLI output changes.

- [ ] continuum.api exposes run_campaign, export_bundle, verify_bundle, reproduce_bundle and diff_bundles, returning frozen dataclasses and printing nothing.
- [ ] A tampered bundle gives a failing verdict object from verify_bundle (tested).
- [ ] Every command's output and exit codes are unchanged (existing CLI tests pass).
- [ ] docs/python-api.md shows a complete example.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q93

[Compare noisy objectives honestly: repeated evaluations count, and noise can mean no winner](https://tanduna.com/projects/research-continuum/quests/tsk_f2f3abea14cc277957894f1bb45ab4bc) · 600 lines · revision 2

**First step** — Charge repeated measurements on a noisy toy point and test an inconclusive pair.

**Prerequisites** — RC-Q75, RC-Q78

**Allowed** — `continuum/`, `examples/`, `tests/`, `docs/adapters.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — No free repeats or cherry-picked seeds.

- [ ] noisy and repeats are validated; each point is evaluated k times with deterministic seeds.
- [ ] Every repeated evaluation counts against the budget and all values are kept in the ledger (tested).
- [ ] The analysis reports INCONCLUSIVE when noise hides the difference and a winner when it does not (one test each).
- [ ] reproduce compares per-evaluation values.
- [ ] An example noisy objective and its documentation exist.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q94

[Run campaigns on several cores with a sealed result identical to a one-core run](https://tanduna.com/projects/research-continuum/quests/tsk_5a562b2fee6c57d3c8ea0d0dd8131d77) · 600 lines · revision 2

**First step** — Compare one and three workers on a fixed identity fixture before testing worker death.

**Prerequisites** — RC-Q80

**Allowed** — `continuum/`, `tests/`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — Do not normalize real IDs or clocks. Resolve byte identity for independent executions before implementation.

- [ ] --jobs N runs studies in parallel worker processes on Linux and macOS.
- [ ] The exported bundle is byte-for-byte identical for --jobs 1 and --jobs 3 (tested).
- [ ] A SIGKILL of a worker is recorded as a process-death charge and the campaign resumes (tested).
- [ ] Budget ceilings and retry limits are unchanged.
- [ ] --jobs is documented in docs/workbench.md.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q95

[Seal an unfinished campaign honestly as partial instead of losing it](https://tanduna.com/projects/research-continuum/quests/tsk_05b333f703ee4b8e4fa40ee47e25aaf3) · 400 lines · revision 2

**First step** — Pause one member, try a normal export, then request a partial export.

**Prerequisites** — RC-Q80

**Allowed** — `continuum/`, `tests/`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — Never convert missing members to completed results.

- [ ] campaign export --partial seals an unfinished campaign with status PARTIAL and the list of unfinished studies.
- [ ] campaign-verify reports VERIFIED (PARTIAL) and lists the unfinished studies.
- [ ] Comparisons involving unfinished studies are INCONCLUSIVE (tested).
- [ ] Without --partial, exporting an unfinished campaign is still refused (tested).
- [ ] Tampering with the partial status makes verify fail closed (tested).
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

## Wave 5 · Challenge a paper table

Freeze a win rule, compare on harder fixtures and trace each accessible table row back to a verified bundle, including null results.

### RC-Q40

[Add a one-screen summary of any verified bundle](https://tanduna.com/projects/research-continuum/quests/tsk_2ee4e4bee01cc5230fb29cd7ff15054a) · 250 lines · revision 2

**First step** — Count summary lines on a verified study with zero failures, then tamper with it.

**Prerequisites** — RC-Q75

**Allowed** — `continuum/__main__.py`, `tests/test_cli.py`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — No summary on invalid evidence or implicit adapter import.

- [ ] summary verifies the bundle before printing and fails closed on tampering.
- [ ] Output fits in 25 lines for the default study.
- [ ] Failed attempts are always shown, even when zero.
- [ ] An adapter bundle needs --adapter; without it the command fails with a message naming the missing adapter.
- [ ] Tests pass in CI.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q41

[Explain verification failures in plain language](https://tanduna.com/projects/research-continuum/quests/tsk_7cdd020f1cac903d2fbd62e9ceb72bec) · 250 lines · revision 2

**First step** — Trigger one checksum failure and assert its remedy and unchanged exit code.

**Prerequisites** — RC-Q78

**Allowed** — `continuum/__main__.py`, `continuum/evidence.py`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — No automatic repairs or bypasses.

- [ ] verify --explain prints a cause and a suggested fix for each failure class.
- [ ] Exit codes are unchanged.
- [ ] Tests trigger each class and pass in CI.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q81

[Add three harder benchmarks: Himmelblau, Rastrigin and Ackley](https://tanduna.com/projects/research-continuum/quests/tsk_4b7ee6fb4689944f2f36dd5a44a4f41c) · 750 lines · revision 2

**First step** — Check four known Himmelblau minima independently before adding other controls.

**Prerequisites** — RC-Q68

**Allowed** — `continuum/`, `tests/`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — Keep the old evaluator verifiable. No default preset change.

- [ ] himmelblau-2d-v1 passes its known-minimum and control checks.
- [ ] All four known minima evaluate to below 1e-9 in a test.
- [ ] A study using it runs, exports, verifies and reproduces.
- [ ] tests/test_compat.py (0.5.0 bundle) still passes.
- [ ] rastrigin-2d-v1 passes its controls with exact expected values.
- [ ] A study using it verifies and reproduces.
- [ ] tests/test_compat.py still passes.
- [ ] ackley-2d-v1 passes its minimum and control checks.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q82

[Add Latin hypercube and Halton baselines that any claimed win must beat](https://tanduna.com/projects/research-continuum/quests/tsk_62822cb74bc416e00cb6f08395e255ed) · 500 lines · revision 2

**First step** — Count one sample per axis stratum and replay a Halton prefix.

**Prerequisites** — RC-Q68

**Allowed** — `continuum/`, `tests/`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — No shared mutable random state or new defaults.

- [ ] Each axis has exactly one sample per stratum.
- [ ] The same seed replays identically.
- [ ] A study using it verifies and reproduces.
- [ ] halton proposals stay inside the domain and replay identically per seed.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q83

[Make the harder benchmarks the default campaign and publish a generated catalogue](https://tanduna.com/projects/research-continuum/quests/tsk_80ffcf4d028349506b613cf75288f65b) · 650 lines · revision 2

**First step** — Capture the old plan as the legacy preset before switching the default.

**Prerequisites** — RC-Q80, RC-Q81, RC-Q82

**Allowed** — `continuum/campaign.py`, `continuum/__main__.py`, `tests/`, `docs/workbench.md`, `tools/render_benchmarks.py`, `docs/benchmarks.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — Do not overwrite the archived campaign or tune on confirmation.

- [ ] python3 -m continuum campaign prints the new default plan, which includes himmelblau-2d-v1, rastrigin-2d-v1, latin_hypercube and halton at one shared evaluation budget.
- [ ] python3 -m continuum campaign --preset legacy-0.5 prints the previous default plan byte-for-byte.
- [ ] The new default campaign runs, exports and verifies in CI in under two minutes.
- [ ] docs/workbench.md describes the new default and the legacy preset.
- [ ] docs/benchmarks.md lists every built-in objective and policy.
- [ ] tools/render_benchmarks.py --check fails when the page is stale.
- [ ] A test runs the check and passes in CI.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q84

[Show campaign comparisons as an accessible offline HTML page](https://tanduna.com/projects/research-continuum/quests/tsk_927fb520a901f76f7d33b08d1b552aab) · 650 lines · revision 2

**First step** — Render an escaped study title and a changed adapter in an offline comparison.

**Prerequisites** — RC-Q80

**Allowed** — `continuum/diff.py`, `continuum/__main__.py`, `tests/test_diff.py`, `docs/workbench.md`, `continuum/report.py`, `continuum/workbench.py`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — No web assets or delta across changed objectives.

- [ ] campaign-diff --format html writes one self-contained HTML file.
- [ ] Untrusted study text is HTML-escaped (tested with a hostile string).
- [ ] Objective changes still show n/a instead of a delta.
- [ ] Adapter changes from RC-Q80 are shown with both digests and n/a deltas.
- [ ] Tests check captions, headers, tabindex, alt text and contrast of the generated HTML.
- [ ] Any failing report markup is fixed.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q96

[Pre-register what counts as a win, and seal the verdict against that rule](https://tanduna.com/projects/research-continuum/quests/tsk_497e264f71d539da2d8d2735f5f12810) · 600 lines · revision 2

**First step** — Freeze a toy win rule before running, then alter the rule on a copy.

**Prerequisites** — RC-Q80, RC-Q40

**Allowed** — `continuum/`, `tests/`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — No post-hoc thresholds or claim for an unfinished comparison.

- [ ] --hypothesis is validated and frozen into the plan digest at init.
- [ ] The sealed result records CONFIRMED, NOT_CONFIRMED or INCONCLUSIVE with its numbers (one test each).
- [ ] Editing the hypothesis after the first attempt makes verify fail closed (tested).
- [ ] Report and summary show the hypothesis verdict first.
- [ ] Campaigns without a hypothesis are unchanged.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q97

[Print a results table for a paper that carries the sealed result's fingerprint and check command](https://tanduna.com/projects/research-continuum/quests/tsk_0be3ce7c498403efccca2027e20cbe47) · 400 lines · revision 2

**First step** — Create a golden table with a failed row, an underscore and a source digest.

**Prerequisites** — RC-Q80

**Allowed** — `continuum/`, `tests/`, `docs/workbench.md`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — Print nothing on failed verification. Keep all null outcomes.

- [ ] campaign-table verifies the bundle first and prints nothing for a tampered one (tested).
- [ ] Markdown, LaTeX and CSV output match golden files, keep failed and INCONCLUSIVE rows, and escape LaTeX special characters.
- [ ] The footer gives the bundle digest and the verify command.
- [ ] The command has help text and is documented in docs/workbench.md.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

## Wave 6 · Rehearse 0.6 across two systems

Install locally, rerun a Linux export on macOS, inspect deviations and rehearse a synthetic case study. Keep publication owner-controlled. RC-Q45 checks platform portability. Independent regeneration requires a second lab and a separate receipt.

### RC-Q42

[Publish JSON schemas for evidence, summary and manifest files](https://tanduna.com/projects/research-continuum/quests/tsk_35d6379b95c5a9c0665310d6d830689f) · 400 lines · revision 2

**First step** — Validate an export and remove one required key from a disposable copy.

**Prerequisites** — RC-Q75, RC-Q80

**Allowed** — `docs/schemas/`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — No dependencies or rejection of legitimate additional fields.

- [ ] docs/schemas/ has schemas for evidence, summary and manifest.
- [ ] A test validates a freshly exported bundle against all three.
- [ ] A deliberately malformed file fails validation in the test.
- [ ] Schemas allow additional properties; a file missing a required field or with a wrong type fails.
- [ ] No new dependency is added.
- [ ] Tests pass in CI.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q44

[Make the tool installable with pip](https://tanduna.com/projects/research-continuum/quests/tsk_372a6ee2e7690abe498f8373641b278e) · 250 lines · revision 2

**First step** — Install into a clean virtual environment and compare both version commands.

**Prerequisites** — RC-Q70

**Allowed** — `pyproject.toml`, `.github/workflows/ci.yml`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — No package publication or uploaded artifacts.

- [ ] pip install . in a fresh virtual environment provides a continuum command.
- [ ] continuum --version prints the package version.
- [ ] CI installs and runs a tiny study on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q45

[Prove in CI that a Linux bundle replays on macOS](https://tanduna.com/projects/research-continuum/quests/tsk_41d496a5cb9f2ed9609d3cc399eced9b) · 400 lines · revision 2

**First step** — Use a negative built-in comparison for the Linux export. Verify a clean replay and reject a copy with one changed reference byte. Keep the custom-adapter case.

**Prerequisites** — RC-Q44, RC-Q77

**Allowed** — `.github/workflows/cross-os-replay.yml`, `tools/`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — Reject numerical mismatch or unexplained drift. No paid runners. CI alone cannot establish laboratory independence.

- [ ] A CI job exports on ubuntu-latest and reproduces on macos-latest.
- [ ] The job fails unless the reproduction record is MATCH, or INCONCLUSIVE only because of recorded environment differences.
- [ ] It covers one built-in and one custom-adapter study.
- [ ] Only free GitHub-hosted runners are used.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q85

[Extend the release verifier for 0.6 and rehearse the release build](https://tanduna.com/projects/research-continuum/quests/tsk_52be8c023f47becb708c6cf138348f14) · 650 lines · revision 2

**First step** — Make one rehearsal check fail and require a failing process status.

**Prerequisites** — RC-Q44, RC-Q68, RC-Q77, RC-Q80, RC-Q84

**Allowed** — `tools/verify_release.py`, `docs/releases/`, `tests/`, `tools/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — No tag, release or committed archive.

- [ ] tools/verify_release.py runs three new checks (the 0.5.0 compatibility fixture verifies; a custom-adapter study verifies and reproduces with MATCH; campaign-diff runs on two bundles) plus the existing 0.5 checks.
- [ ] It exits non-zero if any check fails.
- [ ] Usage is documented in docs/releases/.
- [ ] docs/releases/0.6-rehearsal.md records the exact commands and outputs.
- [ ] No tag, release or build artifact is committed.
- [ ] Any build-script fix comes with a test.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q86

[Write the 0.6 release notes, the release checklist and a changelog of every release](https://tanduna.com/projects/research-continuum/quests/tsk_a0e19e7736ede99cf8ac41a35062f1eb) · 400 lines · revision 2

**First step** — Trace each candidate changelog entry to merged evidence and flag owner steps.

**Prerequisites** — RC-Q40, RC-Q41, RC-Q42, RC-Q44, RC-Q45, RC-Q77, RC-Q80, RC-Q83, RC-Q84, RC-Q85

**Allowed** — `docs/releases/`, `CHANGELOG.md`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — Keep unreleased changes separate. Never publish.

- [ ] docs/releases/0.6.md lists new features, compatibility and limits.
- [ ] docs/releases/0.6-checklist.md exists and lists every step to tag the release.
- [ ] The checklist marks owner-only steps explicitly.
- [ ] Nothing is tagged or published.
- [ ] CHANGELOG.md covers 0.1.0, 0.5.0 and Unreleased.
- [ ] A test checks its structure.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q87

[Write the five-minute quickstart and the upgrade guide from 0.5](https://tanduna.com/projects/research-continuum/quests/tsk_b5c82ae222ed5c8fb5033538b5336e14) · 500 lines · revision 2

**First step** — Execute each guide command in a fresh directory and repeat with an old bundle.

**Prerequisites** — RC-Q40, RC-Q41, RC-Q44, RC-Q56, RC-Q57, RC-Q68, RC-Q72, RC-Q75, RC-Q77, RC-Q79, RC-Q83

**Allowed** — `docs/quickstart.md`, `README.md`, `tests/`, `docs/releases/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`, `continuum/numerical.py`, `continuum/study.py`

**Boundary** — No in-place upgrades of accepted databases.

- [ ] docs/quickstart.md has at most about eight commands from install to reproduce.
- [ ] A test runs the commands in order and passes in CI.
- [ ] README.md links to it.
- [ ] The guide covers old results, new commands, changed defaults and adapter limits.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

### RC-Q98

[Publish a complete case study: tuning a small model from plain Python to a checkable result](https://tanduna.com/projects/research-continuum/quests/tsk_fb4cf482db790933c720a7543c9bbe1d) · 400 lines · revision 2

**First step** — Generate a tiny synthetic logistic regression dataset and freeze the rule before fitting.

**Prerequisites** — RC-Q77, RC-Q91, RC-Q93, RC-Q96, RC-Q97

**Allowed** — `examples/case-study-logreg/`, `docs/case-study.md`, `tests/`

**Protected** — `plan/lineage/`, `evidence/`, `LICENSE`

**Boundary** — No download, held-out data access or general performance claim.

- [ ] examples/case-study-logreg/ runs with the standard library only and downloads nothing.
- [ ] The example uses typed parameters, declared noise and a pre-registered hypothesis.
- [ ] docs/case-study.md shows every step with its real output.
- [ ] A CI test runs the full case study in under two minutes and checks verify and reproduce.
- [ ] python3 tools/validate_plan.py --self-test passes and CI is green on Linux and macOS.

```sh
python3 tools/validate_plan.py --self-test
python3 tools/render_plan.py --check
python3 -m unittest discover -s tests -v
git diff --check
```
