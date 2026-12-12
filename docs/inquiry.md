# From a cited question to the next experiment

For a single command with a scripted correction and local report, try the [full rehearsal](rehearsal.md).

Run from the repository root on Linux or macOS with Python 3.12+. The first
command previews the full contract. The second authorizes one bounded local
study. Use an unused directory without `..` components. No installation, network or model is needed.

```sh
python3 -m inquiry plan
python3 -m inquiry start runs/valley --allow 1536
python3 -m inquiry inspect runs/valley
```

Open `runs/valley/notebook.md`. The two curated bibliography entries motivate
the fixture and comparator. They contain no downloaded text and carry no
weight as observations. The fixture selector chooses the question. Untrusted
code, web pages and arbitrary formulas are outside this workflow.

The strict rival predictions compare confirmation median best objectives at
32 evaluations per policy per seed. A tie supports neither strict prediction.
The estimate and paired interval describe three public seeds. A positive
paired difference favors the random baseline. Changing the fixture to
`--fixture sphere` runs a distinct question. Do not pool raw scales.
This small study uses a different allowance from the published 128-call study.

The six original seeds and two policies give 12 trials plus 12 reserved
replays. A clean run costs 768 search calls. The 1,536 ceiling includes one
retry per trial. Two control calls, validation and verification are separate.
A larger allowance never expands the plan. Changed citations or a mismatched
ledger fail before resume. Rehearse recovery with a clean pause.

```sh
python3 -m inquiry start runs/paused --pause --allow 1536
python3 -m inquiry resume runs/paused
python3 -m continuum verify --bundle runs/paused/bundle
```

The ledger retains previous attempts and charges. A successful retry of a
reserved replay can preserve the numerical verdict. Any retained failure
still sends the next decision to audit. A process death may consume
a full attempt. Keep the original directory if the runtime changes. If a
write failed before ledger creation, keep the partial files and start in a
new directory. Exit 2 signals an operational or validation error. Exit 0
means the command succeeded, including a pause or an inconclusive study.

## Use from Python

`inquiry.question_map`, `compare_hypotheses` and `experiment_plan` expose the
reading list, rival predictions and execution contract. `start(directory,
allow=1536)` and `resume(directory)` perform local writes. `inspect(directory)`
verifies the bundle and reconstructs the result before accepting it.
`propose(verdict)` selects an ablation, transfer, repeat or audit using a
fixed rule. It cannot authorize work or establish independent replication.
The Markdown notebook is a reading aid. Trust the verified bundle and
reconstructed decision over an edited summary.

Local recovery requires the original `admission.json`. It records the accepted
execution ID, study digest, search allowance and reserve. The two controls
are separate. Never reconstruct this file from a replacement database.
Portable inspection still works without the database or admission record.

A stop between ledger creation and the admission record can leave a database
with no charged trials. Preserve the incomplete directory for diagnosis and
start in a fresh location. Resume requires both records. The writer checks
the execution ID again on the open database before reconciling any attempts.
