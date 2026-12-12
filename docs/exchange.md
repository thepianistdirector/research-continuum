# Exchange a proposal without MCP

Start with a [verified investigation](inquiry.md) in runs/valley. Export a
new folder, then send that folder through a channel you approve. Nothing is
uploaded. A reviewer can use a text editor or an agent on another computer.

```sh
python3 -m inquiry.exchange export runs/valley runs/share
```

The default includes the question, metric, rival predictions, possible
actions, current action and revision digest. The action can hint at the
outcome. Inspect the selection before sharing. Add `--evidence` to include
the source digest, descriptive interval, sample count, medians, verdict,
charges and failure count. Neither mode includes raw traces, SQLite files,
environment details, objections or the author's private rationale.

The reviewer edits only action and reason in proposal.json. For a deliberately
bad suggestion, set action to transfer and reason to "Generalize immediately
from these three seeds." Save the file and inspect the proposed difference.

```sh
python3 -m inquiry.exchange preview runs/valley runs/share/proposal.json
```

Inspect both the reason and action. Paste the returned token as TOKEN below.
Only the local operator should make this decision. The token binds parsed
content to the current head. It carries no authentication or permission.

```sh
python3 -m inquiry.exchange decide runs/valley runs/share/proposal.json reject --token "$TOKEN"
python3 -m inquiry.exchange current runs/valley
```

Rejection logs the proposal without changing the selected question. The old
return is now stale. Export a fresh selection to a different folder, edit
the reason and action yourself, preview, and use accept if appropriate.
To recover an earlier choice, use its revision number and the current head.

```sh
python3 -m inquiry.exchange restore runs/valley 0 --expected-head "$HEAD_DIGEST"
```

Recovery adds a new record. It does not erase the mistaken decision. Local
history is bounded to 1,000 revisions and checked against its parent hashes.
Retain head digests separately to detect truncation or a wholesale rewrite.
Keep active working directories private and trusted. Never give a remote
client shell access to make a decision. A decision alone cannot run code,
increase an allowance or grant publication rights.

Rejection advances the history head and invalidates old previews without
selecting a new action. Restoring revision zero returns control to the model.
Only numbered JSON files commit decisions. An interrupted write may leave a
hidden staging file. Its contents never participate in the review history.

Use the original study for decisions. A repeat is evidence for review.
When a transfer adds AppleDouble files such as `._000001.json`, history
validation stops. Keep the transferred directory intact. Make a clean copy
from the original and check its decision head against the separately saved
digest. Never discard an unexpected entry to make verification pass.
