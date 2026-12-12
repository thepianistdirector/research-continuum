# Repeat or contest a short inquiry

Use [the original experiment](inquiry.md). Send only its plan.json and
bundle directory to the second operator. Convey the original source_digest
through a separate trusted channel. A digest from an untrusted copy cannot
authenticate that copy. Use a reviewed source checkout on each machine.

For a local rehearsal, run the following in one shell. A second operator
should set PIN to the value received separately.

```sh
python3 -m inquiry start runs/first --allow 1536
PIN=$(python3 -c 'import json; print(json.load(open("runs/first/result.json"))["source_digest"])')
python3 -m inquiry.replication repeat runs/first runs/repeat --expect "$PIN" --allow 1536
python3 -m inquiry.replication review runs/first runs/repeat --expect "$PIN"
python3 -m inquiry.replication contest runs/first runs/repeat --expect "$PIN" --reason "The result describes only three public pairs."
python3 -m inquiry.replication review runs/first runs/repeat --expect "$PIN"
```

The repeat requires its own allowance plus two controls. A process interrupted
after ledger creation can use the same repeat command with `--recover`. The
original study, reference digest and environment must still match. Never
overwrite an existing receipt.

Return the second plan.json, bundle, receipt.json and objection.json if
present. Keep both databases private. Review reconstructs the comparison
from the two verified bundles and rejects unrelated executions. Exit 1
retains a MISMATCH or INCONCLUSIVE receipt, including recorded runtime drift.
Exit 2 indicates a validation or operational error. Exit 0 means the requested
operation succeeded. A reported objection redirects the next question to
adjudication while leaving the numerical comparison intact.

The operator must preserve objections separately and verify attribution.
An unsigned file can be removed or replaced. A different run ID, successful
CI, or even a different computer cannot prove that the reviewers are
independent. No data leaves this computer automatically.

The repeat notebook defers to the verified receipt and any later objection.
A local comparison can require audit even when all completed traces agree.
Objection publication and follow-up admission share the source decision
lock. If the coordinator is busy, recheck the receipt after it finishes
and submit the objection again. An unrecorded objection has no effect.

A repeat can be inspected on its own for its measurements. It cannot serve
as a new original. Review it with the pinned source and the receipt. Use
a writable working copy of the source for decisions and the same local
return directory for each reviewer. Decisions lock that directory too,
so a copied source cannot bypass a concurrent decision. Separate copies
of the return on different machines do not share a lock. Reconcile them
before proceeding. Use output paths without `..` components.

If recovery rebuilds a missing receipt, the saved comparison stays separate
from any objection. The command returns the verified review, including
`adjudicate` when a matching objection is present. A conflicting objection
stops review. Preserve both files for inspection.
