# Test a second explanation

Run [a short investigation](inquiry.md) and review the [local design](design.md).
A proposal is read-only. Supply a new allowance and the exact reviewed
proposal_digest to authorize a single intervention. Keep each output path
separate from the other runs.

```sh
python3 -m inquiry start runs/parent --allow 1536
python3 -m inquiry.design runs/parent
```

Set PROPOSAL to the digest you just reviewed. If a second lab returned a
receipt, include `--returned PATH` both when planning and executing. A
known objection or failed repeat takes priority over a new experiment.
The CLI cannot detect evidence you omit. Keep and reconcile every return.

```sh
python3 -m inquiry.followup execute runs/parent runs/child --expected "$PROPOSAL" --allow 1536
python3 -m inquiry.followup verify runs/parent runs/child --expected "$PROPOSAL"
```

A changed choice, receipt or source invalidates the authorization. For
recovery after ledger creation, repeat execute with `--recover` and the same
inputs. Verify uses the approved historical digest even if the next choice
has since changed. A validation or operational error returns 2.

The ablation disables step halving, transfer swaps only the surface while
retaining start and domain, and repeat uses a different disjoint public
panel. All three retain the random comparator and 32-call allowance. The
child revision binds every decision field, including the model assumptions.
The outer proposal digest then binds the decision and the derived protocol. No loaded
proposal can supply code, an evaluator, a metric, or a larger budget.

Compare ordering only. A failed attempt suppresses the ordering comparison.
The combined ledger totals cover the original and child, excluding any
additional repeat and verification overhead. Each has separate control calls.
A stable order on two fixtures cannot establish a general effect.

The approved proposal includes the complete `child_study`. Admission
recomputes the protocol and checks the selected receipt while holding both
the source lock and the shared return directory lock used for objections. An objection published first invalidates
the proposal. If admission holds the lock, a concurrent objection returns
a busy error. Recheck after execution and record any outstanding objection
against the original evidence. Execution accepts only one return. If more
than one is relevant, stop and reconcile them before authorizing new work.
Separate copies of a return do not coordinate with each other.
