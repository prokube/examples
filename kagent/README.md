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

These are optional topics, not a dependency chain. Example 07 runs Claude Code
on `anthropic-haiku`, the model from
[Your own Anthropic key](./01-basic-agent/README.md#your-own-anthropic-key) in
01, and Codex on an OpenAI model. Examples 08 and 09 use `simple-assistant`
from 01.

| Example | What it shows |
|---|---|
| [`07-harnesses`](./07-harnesses/) | Agents on Claude Code and Codex instead of the kagent runtime |
| [`08-a2a-client`](./08-a2a-client/) | Calling an agent from your code with an API key |
| [`09-tracing`](./09-tracing/) | Sending an agent's traces to MLflow or another tracing backend |

## Advanced: your own runtime

Run a container image as an agent: the prebuilt one, or one you build and
publish. This needs a model configuration, but none of the other examples
deployed.

| Example | What it shows |
|---|---|
| [`10-own-image`](./10-own-image/) | A LangGraph workflow in your own container image |

## Run the examples

The examples use `kubectl`, which we recommend: the manifests can be reviewed,
kept in version control and applied again. Most steps also work in the prokube
UI, on the [Agents page](/pkui/kagent); the examples say where, after the
`kubectl` steps.

The `kubectl` steps run from a prokube Lab terminal; from another
terminal, add `-n <workspace>` to each command. Run them from the example's
folder, for example `kagent/01-basic-agent`: they refer to its files by
relative paths.

## Run the examples from notebooks

In a prokube Lab, open a notebook from this folder. It applies the same
manifests with `kubectl`, sends each agent a message and checks the answer:

| Notebook | Examples | Also needs |
|---|---|---|
| [`01-06-fundamentals.ipynb`](./01-06-fundamentals.ipynb) | 01–06 | MCP servers enabled |
| [`07-09-integrations.ipynb`](./07-09-integrations.ipynb) | 07–09 | Secrets `anthropic-api-key` and `openai-api-key` |
| [`10-own-image.ipynb`](./10-own-image.ipynb) | 10 | Nothing else; set `KAGENT_OWN_IMAGE` to run your own image |

All three ask for a model configuration (**Models** on the
[Agents page](/pkui/kagent)), your prokube domain and an API key with
**Authorization: Bearer** and **All A2A agents** from the
[API Keys page](/pkui/ai-gateway/keys). Set `KAGENT_MODEL_CONFIG`,
`PROKUBE_DOMAIN` and `A2A_API_KEY` to skip the prompts.

The notebooks use the examples' resource names, so they update agents you
created from the same manifests. Their cleanup cells are commented out. The
agents call your models, which may cost money.

[CI](../ci/README.md#running-ci) runs the notebooks with `--include-kagent`.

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
