# An investigation that learns from disagreement

A useful research assistant should tell a scientist what evidence would change
its recommendation. A new collaborator should be able to challenge the
reference, restore a rejected suggestion and inspect every charge without a
private chat transcript.

## Follow a refutation through two experiments

Check out the [full rehearsal](https://github.com/thepianistdirector/research-continuum/blob/524492dfe69749578171c310684d4d835fa3594f/docs/rehearsal.md) at
`524492dfe69749578171c310684d4d835fa3594f`. With Python 3.12+ on Linux or macOS, run the
following in that checkout with a fresh destination.

```sh
python3 -m inquiry.demo --out runs/walk --allow 4608
```

Read `runs/walk/index.html`. A local Bayesian model ranks three candidate
tests using explicit assumptions. The demonstration rejects bad advice,
tests the step schedule and compares a fresh local repeat. A scripted
objection then pauses further work. Inspect the evidence and the unchanged
verdict alongside the revised recommendation. The proposed model is
uncalibrated. No independent lab has validated the result.

The same revision includes [selective export and recovery](https://github.com/thepianistdirector/research-continuum/blob/524492dfe69749578171c310684d4d835fa3594f/docs/exchange.md)
and [five read-only operations](https://github.com/thepianistdirector/research-continuum/blob/524492dfe69749578171c310684d4d835fa3594f/docs/local-api.md)
shared across Python, CLI and stdio MCP. A disconnected reviewer can edit a
proposal without a client. Execution stays under local operator control.

## Try the smaller examples separately

- The [short investigation](https://github.com/thepianistdirector/research-continuum/blob/9e050843ed4e0f5e9bcb402723a4a3cb80c62c46/docs/inquiry.md)
  runs with `python3 -m inquiry start runs/question --allow 1536` on the linked
  revision. Inspect `runs/question/notebook.md`. The reading list gives
  context for two rival predictions. The assistant uses explicit rules and
  makes no model calls. It cannot authorize a second experiment.
- [Figure 1](https://github.com/thepianistdirector/research-continuum/blob/f1e12f65d75448eebfdeb26cc38597ba472b6193/docs/figure.md)
  uses `python3 -m examples.rosenbrock --out runs/figure` on its linked
  revision. This replays the published 128-call study. The short run uses 32
  calls per policy and seed. Keep these results separate.
- On the base checkout, [challenge an altered reference](challenge.md).
  Preserve disagreements, costs and an inconclusive receipt when a runtime
  changes. The two CI platforms test portability. An independent laboratory
  still needs to record its own source digest, hardware, observations,
  mismatches and failures.

All three examples use public numerical fixtures and trusted local code.

## One workflow, several interfaces

The target is the same domain operations through a local assistant, a callable
Python API, CLI, API transport and MCP. Map a cited question, compare rival
explanations, price and freeze a study, inspect its evidence and suggest a
next test. A client can propose a change. Only an explicitly authorized
operator can admit new work, replace a decision or make a public claim.

For Codex, Claude Code, Antigravity, T3 Code and compatible clients, test
protocol behavior before claiming client support. Keep each sign-in local.
Use on-device analysis by default. A hosted assistant needs a supported
provider, an explicit cost limit and separate consent. Never relay a consumer
token, assume an API entitlement or silently change provider.

A disconnected reviewer should receive selected versioned JSON, Markdown
and an editable proposal. Preview the diff against the exact source revision,
refuse stale or out-of-scope changes and preserve manual edits. Define an
explicit recovery path. The product must work without a federation, external
compute service, context service or MCP client.

## What would count as progress

Count a result once per preregistered question after a second team has
independently replicated the declared effect. Report replicated findings per
total charged unit alongside a fixed search baseline under the same cost rule.
Include setup, analysis, retries and failed admissions in a separate cost
ledger when the unit is broader than objective calls. Never infer elapsed
time from evaluations. Publish denominators and unresolved cases.

Track refutations among eligible tests and time from a recorded disagreement
to a reviewed resolution. Show unresolved ages and infrastructure failures
separately. Attribute challenges, negative replications, methods and domain
adapters to their contributors. A correction should link to a prior result
and change an explicitly dependent decision without rewriting history.
