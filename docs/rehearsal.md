# What changed after the objection?

A researcher asks whether coordinate refinement beats uniform random search
on the Rosenbrock valley. Follow the negative result into a second experiment,
then see what happens when someone challenges the interpretation.

From this revision on Linux or macOS with Python 3.12+, choose a **new**
directory without `..` components. Invalid paths are refused before the
first study. The entire exercise runs offline with the standard library.

```sh
python3 -m inquiry.demo --out runs/walk --allow 4608
```

Open `runs/walk/index.html` locally. The command reserves up to 4,608 search
calls, plus six controls and separate verification work. A clean run charges
2,304 search calls. This limit covers the three searches and their retries.
It does not cap wall time, storage or verification. A smaller allowance or an
existing destination gives exit 2. Keep incomplete output for diagnosis and
use a fresh path to try again.

## Read the evidence in order

1. **Falsify a prediction.** Read the two citations and rival predictions
   in `first/plan.json`. The [short study](inquiry.md) pauses after two
   attempts and checks that both survive resumption. Compare the median
   best objectives in `first/result.json`. Read the three paired differences
   at `uncertainty.differences` in `first/bundle/summary.json`. These are
   three public confirmation pairs at 32 calls per policy and seed. Keep
   them separate from the published 128-call experiment.
2. **Challenge the record.** On a temporary copy, the command changes the
   initial step from 0.5 to 0.6. Look for
   `bundle checksum/size mismatch: evidence.json` in `record.json`. This
   checks integrity against the inventory. It cannot authenticate an author.
3. **Change course.** Inspect the [local ranking](design.md) in
   `ranking.json` and the [portable exchange](exchange.md) in `handoff/`.
   The exercise rejects a suggestion to generalize to another surface,
   refuses its stale resubmission and authorizes a [second test](followup.md)
   with the current proposal digest. Inspect `child/comparison.json`.
4. **Reconsider a conclusion.** The [fresh repeat](replication.md) compares
   traces locally. A match can coexist with a failed attempt and a successful
   retry. Check `failed_across_runs` and `before_objection` in `record.json`.
   A later objection does not resolve an outstanding audit.
   Compare `before.json` and `after.json` in the [correction graph](corrections.md).
   The question requires adjudication and the dependent study says
   `REVISIT`. The original measurements remain available.

The computation is real. The suggestion, rejection, approval and objection
are scripted for this example. A separate lab must still acquire a trusted
reference, run its own study and return its evidence. To inspect what the
assistant would recommend now, run the [read-only API](local-api.md).

```sh
python3 -m inquiry.api call next.propose --study runs/walk/first --returned runs/walk/repeat
```

Expect `adjudicate`. For a decision of your own, start a fresh study and
follow the [review and recovery steps](exchange.md) with its own export.
