# 004 · Keep published evaluators verifiable
Status: Proposed

## Why an innocent edit matters

In [numerical.py](../../continuum/numerical.py), `_source_identity()` feeds SHA-256 the ASCII filename, a NUL byte, the exact file bytes and another NUL byte, first for `numerical.py`, then for `study.py`. The imported identity guards against source changes during execution. [validate_snapshot](../../continuum/evidence.py) compares the stored `evaluator_digest` with `evaluator_identity()` and rejects a mismatch before accepting the evidence. A comment can break legacy verification as surely as a changed formula. The [0.5.0 example](../../evidence/workbench/default-campaign/studies/rosenbrock/manifest.json) still verifies on the current base. Its runtime fingerprint separately covers every top-level Python module in the package. Runtime drift can make a fresh reproduction inconclusive even when all traces agree.

## A · Match each result to its original release

Keep exact hashing and route a reviewer to a separately obtained, audited release by digest. A changed evaluator still fails. Older results remain checkable where the original runtime is available. A new checkout cannot necessarily verify them. This has the lowest immediate code cost, but maintaining old environments and matching release tables shifts work to every reviewer. Never execute a verifier from an imported bundle.

## B · Freeze the built-ins and version the extension boundary

Keep the two 0.5 files at their current names and bytes. Preserve the existing verification path for old schemas. Bind extensions in a new schema to a domain-separated digest covering the built-in identity, adapter implementation, execution semantics and exact user source. Reject unknown versions, missing code and changed digests. Require trusted, explicitly supplied local files. No old digest can authorize different behavior. Source binding provides no sandbox.

This costs an additional dispatcher, schema tests and a compatibility matrix. A bug fix to an old evaluator needs a distinct version. Earlier evidence must remain bound to its original semantics, including defects. Keep 0.1 on its own release unless separately proven compatible.

## Recommendation and sequence

Choose B. It lets a reader check a retained 0.5 result while extension code evolves. A maintainer must separately accept this proposal on main before RC-Q68 begins.

The identifiers below refer to the current Tanduna publication. The earlier quarter plan used different numbers.

1. Capture a small pinned fixture and a negative copy test before changing dispatch ([RC-Q68](https://tanduna.com/projects/research-continuum/quests/tsk_4a98a829689ae0b2cd87597db94357df)).
2. Preserve the legacy digest and replay path and add explicit schema routing that rejects unknown identities ([RC-Q68](https://tanduna.com/projects/research-continuum/quests/tsk_4a98a829689ae0b2cd87597db94357df)).
3. Expose identities and the release matrix from retained evidence ([RC-Q69](https://tanduna.com/projects/research-continuum/quests/tsk_ff1213c697131b632209800f3086fa36)).
4. Validate trusted external source bytes ([RC-Q72](https://tanduna.com/projects/research-continuum/quests/tsk_735835dbfbb5f6fdf8340c8904485ed5)), then bind those exact bytes and the adapter implementation through run, resume, export and replay ([RC-Q75](https://tanduna.com/projects/research-continuum/quests/tsk_3530e26e4f904b2f52638c88e009bc09)). Re-run legacy and tamper tests at each step.
