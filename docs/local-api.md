# Use the same investigation from a CLI, Python or an MCP client

Start from a trusted checkout with Python 3.12+. Run the commands from the
root. The API is in process. The MCP transport uses newline-delimited JSON
on standard input and output, with a 64 KiB limit per request. There is no
network listener or model call.

```sh
python3 -m inquiry.api call experiment.plan --fixture sphere
python3 -m inquiry.api call run.inspect --study runs/first
python3 -m inquiry.api call next.propose --study runs/first --returned runs/repeat
```

For study examples, first [run and repeat the study](replication.md).
The same calls in Python use the same verifier and local design model.

```python
from inquiry.api import Operations

reader = Operations(study="runs/first", returned="runs/repeat")
for tool in reader.tools():
    print(tool["name"], reader.call(tool["name"]))
```

## Read-only client scope

The operator chooses the working directory, executable and arguments. For
a local client supporting stdio MCP, use the interpreter from the trusted
checkout environment, set the working directory to the checkout root and
use the following command as the server process.

```sh
python3 -m inquiry.api mcp --fixture rosenbrock
```

The client initializes the protocol, sends notifications/initialized,
lists tools, then calls a tool with an empty arguments object.

```json
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"question.map","arguments":{}}}
```

| Operation | Visible data |
| --- | --- |
| question.map | Selected public question, citations and intended use |
| hypothesis.compare | Competing predictions and falsifier |
| experiment.plan | Proposed contract, public seeds and allowance |
| run.inspect | Verified summary, costs, digests and original suggestion |
| next.propose | Current design ranking or a decision to pause for review |

The final two require a host-selected `--study` instead of `--fixture`.
Pass `--returned` with the study to account for another operator's receipt.
A client cannot supply a path or call execution, write, proposal acceptance,
restoration or publishing tools. A client with independent shell or file
access has separate authority outside this interface. Check its permissions
and data handling before enabling access.

This protocol test does not certify a specific editor or grant any provider
entitlement. No sign-in is relayed. The local server is separate from
Tanduna's service. For a narrower selection use [offline exchange](exchange.md).

The 64 KiB request limit excludes the line ending. An explicitly empty
directory is invalid. Supply at most one `--returned` directory. A session
checks the fixture against the plan digest in the study result before
offering any tools. It rechecks the verified plan for fixture operations
and pins the evidence digests of both the study and its selected repeat. A new objection on that repeat remains visible. Start
a new session to select different evidence, even at the same path.
