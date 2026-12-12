# Trace the consequences of a late objection

An experiment can be correctly recorded and still depend on a disputed
premise. This read-only view checks the parent, repeat and follow-up from
their original evidence. It leaves every verdict intact.

Use a parent and child from [the follow-up](followup.md). Ask a second
operator to [repeat](replication.md) that parent. Set PIN and PROPOSAL to
the previously retained source and approved proposal digests.

```sh
python3 -m inquiry.trace --source runs/parent "$PIN" --child runs/child "$PROPOSAL" --returned runs/second
```

Keep the first graph. After a reasoned objection has been recorded on the
returned study, repeat the same command. The parent now needs ADJUDICATE
and its child needs REVISIT. The original verdict remains visible next to
the reason. An unrelated question added with another --source keeps its
own state. A repeat with runtime drift instead prompts AUDIT. A changed
human decision also flags an earlier child for review. An unchanged study
can remain OBSERVED without being scientifically validated.

The digest covers a deterministic projection of the selected nodes and
verified edges. Only the existence and digest of a reported objection are
included, never the free text. The graph refuses duplicate execution IDs,
orphan returns, missing parents and mismatched digests. It totals search
charges once per selected execution with controls separate.

This first graph accepts at most 16 records and one generation of
follow-ups per question. It cannot discover omitted records, authenticate
an unsigned objection, infer a dependency from a title or certify independent
review. Provide all applicable returns and preserve prior graphs separately.

For a repeat, `state` reports trace comparison and `original_verdict`
reports the verified scientific result. A rejected proposal changes
the history head but leaves the effective selection intact. Only a
different effective selection adds `DECISION_CHANGED`.
