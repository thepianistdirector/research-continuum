# Binding reviews to a pull request

Before allocating review work, run the read-only check from a trusted checkout
of the default branch. Supply the actual PR number, builder and two independent
reviewers. This example illustrates the argument order.

```sh
python3 -I tools/review_bound.py preflight 123 gpt-6.3-astra@high claude-opus-5-5@high gemini-4-neon@high
```

Stop if the command fails. A successful preflight returns the subject to review.
It checks the deployed workflow, consumer and model map against the local bytes,
the live head, target branch tip, computed merge base, an unlocked comment
channel and a completed consumer run on current main. A failure status for a
missing owner receipt proves that the reader ran and still blocks integration.
An absent, stale or malformed status blocks preflight. Run it again after any
change to the subject or trusted consumer.

## Where the evidence comes from

The default branch workflow runs after ordinary pull request CI and when a
repository owner creates, edits or deletes a PR comment. It reads the current
owner ID from GitHub, fetches comments from the API and checks the author of
each record. Only one owner record is allowed. An ordinary PR description,
a native review, an artifact or a change to a candidate model map grants no
authority. The workflow checks out only its trusted event revision. Write
permission is limited to commit statuses. Existing CI remains required.

The owner must independently establish the exact author, runtime models,
effort and private evidence before recording anything. Keep the original
credits, including historical `gpt-6.2-astra` credits. Never substitute a current
model for an old or unknown identity. The map identifies families. The reader
accepts the exact supported IDs at high effort, plus `xhigh` for
`gpt-6.3-astra`. A medium model or an invented effort suffix is ineligible.
Tanduna contracts are separate.

The receipt channel is a single owner-authored PR comment beginning with
`review-bound/v1` on its own line, followed by a JSON object without Markdown
fences. Keep raw reports, identities of people and session URLs private.
Use separate full SHA-256 digests of the retained records for each `evidence`
field. GitHub authenticates the owner attestation. The reader cannot retrieve
private reports or certify that a model actually ran.

| Field | Required evidence |
| --- | --- |
| `version` | Integer 1 |
| `subject` | Exact preflight object with repository, pr, author_id, head, target, tip and merge_base |
| `author` | Actual model, effort and evidence |
| `route` | `APPROVED` or `BUILDER_FIXED` |
| `approvals` | Two records, each with model, effort, evidence, verdict `APPROVE`, head and merge_base. All three families must differ. |

## Final corrections after three rounds

For `BUILDER_FIXED`, include both additional fields below. A correction records
a builder result. It cannot convert a supplementary opinion into independent
approval or transfer an old verdict onto a changed head.

- `rounds` contains exactly three entries in order. Each has round, head,
  merge_base, technical and supplementary. Both reports have model, effort,
  evidence, verdict and findings. Preserve the original Opus verdict
  (`APPROVE` or `CHANGES`) and Astra outcome (`CLEAR` or `FINDINGS`).
  Use stable finding IDs. Negative results require a nonempty list.
  Unverified or disputed evidence stays blocked.
- `correction` contains reviewed (round three head), head (corrected commit),
  evidence, summary, addressed (the complete set of finding IDs), and tests.
  Each test contains command, before and after. Each observation contains
  head, result and evidence. The same test must fail on the reviewed commit
  and pass on the corrected commit, recorded as `FAIL` and `PASS`.
  The reader checks ancestry and treats command strings as data.

[Offline fixtures](../tests/test_review_bound.py) show both record shapes.
They use invented identities and digests and have no standing on GitHub.
The consumer publishes only `review-bound` on the live PR head. Check the
binding again immediately before integration, particularly on stacked
branches. A target-only update can change the comparison without changing
the head. A proposed workflow cannot authorize its own installation.
