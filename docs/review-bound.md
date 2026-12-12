# Binding reviews to a pull request

Before allocating review work, run the read-only check from a trusted checkout
of the default branch using an existing owner GitHub CLI session. Supply the actual PR number, builder and two independent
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
change to the subject or trusted consumer. Before accepting a green status,
preflight repeats the reader's live checks, including historical parent and CI
checks where applicable. It compares the exact ordered evidence fingerprint
with the status and rereads the status before returning.

## Where the evidence comes from

The default branch workflow runs after ordinary pull request CI and when a
repository owner creates, edits or deletes a PR comment. It reads the current
owner ID from GitHub, fetches comments from the API and checks the author of
each record. It also rechecks after an unprivileged PR edit notification. An ordinary PR description,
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

The PR needs exactly one `Built-by:` and one `Built-by-effort:` line with
verified literal values. These establish consistency only. For an undeclared
non-owner contributor, the first preflight argument after the PR number is
`external`. The ordinary author record then contains model `external` and
evidence only. External contributors cannot use historical recovery.
An unverifiable builder declaration blocks recovery. Preserve actual credits.

The ordinary receipt channel is a single unedited owner-authored PR comment beginning with
`review-bound/v1` on its own line, followed by a JSON object without Markdown
fences. Keep raw reports, identities of people and session URLs private.
Use separate full SHA-256 digests of the retained records for each `evidence`
field. GitHub authenticates the owner attestation. The reader cannot retrieve
private reports or certify that a model actually ran.

| Field | Required evidence |
| --- | --- |
| `version` | Integer 1 |
| `subject` | Exact preflight object with repository, pr, author_id, head, target, tip, merge_base and pr_body_sha256 |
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

## Withdrawals and target updates

Each terminal status for a PR with evidence records the last owner comment
ID and a fingerprint of the ordered evidence through that ID. A growing
packet must preserve each observed prefix. A deletion or edit notification
for an evidence comment also blocks reuse through its ID, even if the comment
has already disappeared from the API. A prior status can block reuse but
cannot supply a vote. Never delete withdrawals. Old records cannot become
valid again by dropping an objection. Missing or incomplete history blocks
verification. If GitHub neither delivers an event nor exposes the record
to the reader, the reader cannot reconstruct it.

A permissionless branch push notification wakes the default-branch reader
for open PRs targeting that branch. A scheduled check at minutes 17 and 47
UTC also reconciles stale green results on older branches without the
notifier. It leaves unchanged results alone. Notifications and schedules
can be delayed. Run preflight against the current target before integration.
If GitHub cannot accept a status write, the workflow fails and a previous
status can remain visible. Stop on any verification failure.

## Historical grouped reviews

This local Python adaptation follows [Build Commons at 83ac4e32](https://github.com/thepianistdirector/build-commons/blob/83ac4e327a241276479d77bacda5b25272d54f85/.github/review-bound.md).
The [archive](../.github/grouped-reviews.json) limits recovery to the listed
owner PRs at their exact candidate commits. The [earlier rounds](../.github/review-rounds.json)
further constrain corrected candidates. Neither file grants approval. PR 38
is excluded. An absent or empty archive cannot authorize any exception.

The trusted reader runs on owner PR comments and completed CI or metadata
notifications. It verifies the unique live open PR, reads its target tip from
the branch, computes the merge base, and checks the current default revision.
It rechecks the body, head, owner records and subject before success and emits
one terminal commit status. Keep ordinary CI and all integration gates in place.

Use only original, unedited owner comments in increasing ID order. Begin each
with the literal marker `<!-- review-bound v1 -->` followed by one fenced
`json` object. Do not mix ordinary and historical formats. Retain objections.
An extra, malformed, edited or intervening owner record blocks recovery,
including a withdrawal between reports. Verify all source records privately
before any attestation. A missing original or unknown result remains blocked.

All records bind `round`, `head_sha`, `base_sha` (merge base),
`author_model` (exactly `gpt-6.3-astra`), `author_effort` and
`pr_body_sha256` (SHA-256 of the trimmed UTF-8 description).
Each report pair binds its original description and reviewed head. The
final attestation binds the live description and candidate. For each pair
record Opus first, then supplementary Astra. Include the exact
`reviewer_model`, `effort`, `verdict`, `findings` array of stable IDs and
`review_id` matching the full provider hash for that round. The additional
Astra result never supplies a cross-family approval.

The final owner record omits reviewer fields. Include `repo`, `pull_number`,
`target_sha` (live tip), `mode` equal to `neon-quota-outage`, the complete
`quota_evidence_sha256` and PR-specific `evidence_sha256`. Use round 3.

- **Unchanged candidate.** The two reports must also include the same
  `evidence_sha256` and live body hash. Require `APPROVE` and `CLEAR` with
  empty findings. Finish with `kind` set to `grouped_review`, `verdict` set
  to `RECORDED`, and their numeric `technical` and `supplementary` comment IDs.
- **Corrected candidate.** Reference all six reports using three ordered
  `rounds` entries with `round`, `head_sha`, `base_sha`, `technical` and
  `supplementary`. Preserve every original outcome. The final parent must
  have Opus `APPROVE` and Astra `FINDINGS`. Use `kind` set to
  `builder_correction`, `verdict` set to `BUILDER_FIXED`, `reviewed_parent`,
  `checks` and `check_run_id` (the CI workflow run ID). The reader verifies
  the single parent, workflow identity and successful repository PR run for
  the exact corrected commit. Each distinct finding needs one entry in
  `fixes` with `id`, `finding`, `correction`, `test`, `before` and `after`.
  Start observed results with `FAIL` and `PASS` respectively followed by
  the actual observations. Unresolved findings cannot be certified.

[Historical fixtures](../tests/test_review_archive.py) use in-memory responses.
The consumer never executes supplied test strings or fetches private evidence.
