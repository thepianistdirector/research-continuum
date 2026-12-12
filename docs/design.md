# Which experiment could change our minds?

From the [short study](inquiry.md), ask the local design assistant to rank
three follow-ups. Include [returned evidence](replication.md) when available.

```sh
python3 -m inquiry.design runs/first
python3 -m inquiry.design runs/first --returned runs/repeat
```

Both commands are read-only. The second rechecks both study bundles and the
receipt. Supply the returned directory explicitly. The assistant cannot
discover a withheld objection. An objection prioritizes adjudication, and
ineligible or failed evidence prioritizes an audit. Both reserve zero
evaluations. A recorded [human choice](exchange.md) otherwise takes priority
over the ranking. The source verdict stays separate.

## Model card

This is local Bayesian experimental design on a synthetic fixture. It needs
neither a language model nor a network. The hypotheses and probabilities
below are illustrative assumptions for planning, fixed in `inquiry/design.py`.
They are uncalibrated. They cannot turn three public seeds into independent
laboratory results. Check sensitivity before using this method elsewhere.

| Possible explanation | Original | Fixed step | Other surface | Fresh panel |
| --- | ---: | ---: | ---: | ---: |
| Step schedule hurts | .15 | .85 | .15 | .15 |
| Surface favors refinement | .85 | .85 | .15 | .85 |
| Surface hinders refinement | .15 | .15 | .70 | .15 |
| Stable advantage | .85 | .85 | .85 | .85 |
| Stable disadvantage | .15 | .15 | .15 | .15 |
| Little separation | .50 | .50 | .50 | .50 |

The recommendation records the exact table under `model.probabilities`,
keyed by explanation and intervention. Its entries are part of the approved
decision and child revision even if two different tables rank the options
identically.

Each cell gives the assumed probability of a lower coordinate objective for
one paired seed. Starting with equal weights, multiply each weight by
`p^wins × (1-p)^(3-wins)` from the original column and normalize. A tie is a
non-win for this planning model only. The evidence verdict compares medians.

For each possible experiment, enumerate all four future win counts using its
binomial likelihood. Compute the expected information in bits as the mean
log ratio of each model's predictive likelihood to the posterior mixture.
A separate test enumerates all eight binary sequences as a check. The model
approximates the three outcomes as independent, ignoring reuse of seeds and
deterministic traces. Treat the ordering as a suggestion.

Every candidate has the same ceiling of 1,536 search evaluations and two
separate controls. Compare expected bits per reserved search evaluation,
without interpreting them as observed scientific progress. A new decision
or a different returned receipt changes the proposal digest. Never authorize
work from a stale suggestion.

The proposal digest covers the complete proposed child study, including
the exact evaluator, policy, seed panels and budgets. Inspect `child_study`
before authorizing an experiment. Rejection invalidates prior proposals
but preserves the previous selection. With no explicit selection, the
ranking still comes from the local model.

Use the original study as the question. Supply at most one `--returned`
directory. If multiple returns exist, review them together before choosing
a course of action. Repeating this option stops the command. The ranking,
assumptions, decision history head and selected receipt all contribute to
the child revision. The final proposal digest also covers the child protocol.
