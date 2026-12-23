# Create a basic agent

This example creates a simple agent without tools.

## How it works

[`template.yaml`](./template.yaml) is an AgentTemplate: it names a model
configuration and sets the instructions.
[`agent.yaml`](./agent.yaml) runs that template on the workspace's `default`
harness, the kagent runtime.
[`harness.yaml`](./harness.yaml) creates this harness. The prokube UI does the
same when you create a workspace's first agent there.

## Choose a model

Use a model from your administrator or your own Anthropic key. The later
examples give the agent tools, so the model must support tool calling. For a
model you deploy on the **LLM Serving** page, turn it on as described in
[Enable Tool Calling for Agents](https://prokube.ai/docs/development/agentops/llm_serving.html#enable-tool-calling-for-agents).

### A model from your administrator

On the [Agents page](/pkui/kagent), open **Models**. Models granted by your
administrator are listed with origin **AI Gateway** and need no API key. Note
the name of the one you want to use and continue with [Deploy](#deploy).

### Your own Anthropic key

1. Store the key in the Secret `anthropic-api-key`. In the prokube UI, open the
   user menu, select **K8s Secrets**, then **Add Secret**, and add the key
   `ANTHROPIC_API_KEY` with your API key as its value. Or from a Lab terminal:

   ```bash
   read -rs KEY && kubectl create secret generic anthropic-api-key --from-literal=ANTHROPIC_API_KEY="$KEY"; unset KEY
   ```

2. Label the Secret. Agents and sandboxes can use a Secret of the workspace as
   a credential only if it has this label; the platform ignores all others:

   ```bash
   kubectl label secret anthropic-api-key prokube.ai/sandbox-credential=true --overwrite
   ```

3. Create the ModelConfig, which refers to the Secret by name. Its name,
   `anthropic-haiku`, is the model name for the next steps:

   ```bash
   kubectl apply -f anthropic-model.yaml
   ```

The agent never sees the key: the platform adds it to the model requests on
their way out.

## Deploy

Create the `default` harness. All agents of the workspace can share it, so you
need this only once per workspace; applying it again does no harm:

```bash
kubectl apply -f harness.yaml
```

Replace `MODEL_CONFIG` with the model's name:

```bash
sed 's/MODEL_CONFIG/<model-config>/' template.yaml | kubectl apply -f -
kubectl apply -f agent.yaml
kubectl wait --for=condition=Ready agent.api.kagent.dev/simple-assistant --timeout=5m
```

Or in the UI: select **Create agent**, enter the name and instructions, and
pick the model.

## Try it

Chat with `simple-assistant` on the [Agents page](/pkui/kagent), or go straight to
its chat at `https://<your-prokube-domain>/pkui/kagent/<workspace>/simple-assistant?tab=chat`.
To call it from code, see [`08-a2a-client`](../08-a2a-client/).

## Clean up

```bash
kubectl delete -f agent.yaml -f template.yaml
```

The next examples reuse your model configuration and the `default` harness.
