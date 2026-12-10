# kagent examples

These examples introduce one capability at a time. Start with
[`01-basic-agent`](./01-basic-agent/), then follow the topics you need.

## Core capabilities

Examples 02–04 build on each other: run commands offline, allow selected hosts,
then inject credentials into requests.

| Example | What it shows |
|---|---|
| [`01-basic-agent`](./01-basic-agent/) | An agent with a model and instructions |
| [`02-run-code`](./02-run-code/) | Running commands in the agent's own shell |
| [`03-allowed-hosts`](./03-allowed-hosts/) | An agent that may reach two hosts and nothing else |
| [`04-injected-credentials`](./04-injected-credentials/) | Adding API credentials at egress instead of storing them in the agent |

## Tools and delegation

Example 05 uses the model from 01. Example 06 reuses the researcher from 05.

| Example | What it shows |
|---|---|
| [`05-agent-with-mcp`](./05-agent-with-mcp/) | Tools from the workspace's MCP servers |
| [`06-multi-agent`](./06-multi-agent/) | Handing web research to another agent |

## Runtimes, integration and tracing

These are optional topics, not a dependency chain. Example 07 uses the model
setup from 01; examples 08 and 09 use its `simple-assistant`.

| Example | What it shows |
|---|---|
| [`07-harnesses`](./07-harnesses/) | Agents on Claude Code and Codex instead of the kagent runtime |
| [`08-a2a-client`](./08-a2a-client/) | Calling an agent from your code with an API key |
| [`09-tracing`](./09-tracing/) | Sending an agent's traces to MLflow or any OTLP backend |

## Advanced: your own runtime

Build and publish a container image, then run it as an agent. This needs a
model configuration, but none of the other examples deployed.

| Example | What it shows |
|---|---|
| [`10-own-image`](./10-own-image/) | A LangGraph workflow in your own container image |

## Run the examples

Each example works on the [Agents page](/pkui/kagent) of the prokube UI or with
`kubectl`. The `kubectl` steps run from a prokube Lab terminal; from another
terminal, add `-n <workspace>` to each command.

Or run them from a notebook in a prokube Lab. The notebooks deploy the same
manifests and chat with the agents:

| Notebook | Examples |
|---|---|
| [`01-06-fundamentals.ipynb`](./01-06-fundamentals.ipynb) | 01–06 |
| [`07-09-integrations.ipynb`](./07-09-integrations.ipynb) | 07–09 |
| [`10-own-image.ipynb`](./10-own-image.ipynb) | 10, with an image you built |

## How agents are built

- **AgentTemplate**: what the agent does: model, instructions and tools.
- **Harness**: what it runs on. `default` is the kagent runtime; Claude Code,
  Codex and your own images are other harnesses.
- **EgressPolicy**: the hosts the agent may reach and the credentials the
  platform adds for them. Without one, an agent reaches only its model and
  tools.
- **Agent**: one template on one harness, with its egress policies. Every
  conversation runs in its own isolated sandbox, with a shell the agent can
  use.
- **ModelConfig**: a model. Models an administrator grants through the AI
  Gateway appear in every workspace with origin **AI Gateway** and need no key.
