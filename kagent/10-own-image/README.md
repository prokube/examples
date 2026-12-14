# Run your own agent image

This example runs a [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview)
workflow in your own container image instead of the built-in agent runtime.
The workflow is fixed code, not a model deciding what to do: it takes the URL
from your message, fetches the page, and asks the model for a one-sentence
summary.

## Prerequisites

- Agents are enabled for your workspace (the [Agents page](/pkui/kagent) is available).
- A model configuration in the workspace, for example one granted through the
  AI Gateway. Its name goes into `MODEL_CONFIG` below.

## How it works

- [`langgraph-researcher/agent.py`](./langgraph-researcher/agent.py) is the
  LangGraph graph. It reads the model from the configuration the platform
  passes in, so the API key never reaches the image.
- [`langgraph-researcher/server.py`](./langgraph-researcher/server.py) serves
  the graph the way the platform expects: it loads its configuration at
  startup, answers on gRPC, and stores tasks in the platform.
  It uses the `kagent-core` and `kagent-langgraph` packages;
  [`requirements.txt`](./langgraph-researcher/requirements.txt) pins them to
  the kagent release this example is tested with.
- [`harness.yaml`](./harness.yaml) runs the image, pinned by digest. It uses
  the prebuilt image of [`langgraph-researcher`](./langgraph-researcher/);
  [Build your own image](#build-your-own-image) replaces it.
  [`template.yaml`](./template.yaml) names the model.
- [`network.yaml`](./network.yaml) allows `https://prokube.ai`. The agent can
  reach its model and this host, nothing else.

## Deploy

Replace `MODEL_CONFIG` with the model's name:

```bash
sed 's/MODEL_CONFIG/<model-config>/' template.yaml | kubectl apply -f -
kubectl apply -f harness.yaml -f network.yaml -f agent.yaml
kubectl wait --for=condition=Ready agent.api.kagent.dev/langgraph-researcher --timeout=5m
```

If the agent stays not ready with `could not pull image`, your platform does
not provide the prebuilt image yet. Build your own as described below.

## Try it

Open `langgraph-researcher` on the [Agents page](/pkui/kagent), or go straight to
its chat at `https://<your-prokube-domain>/pkui/kagent/<workspace>/langgraph-researcher?tab=chat`,
and ask:

> Summarize https://prokube.ai

The answer is one sentence followed by `Source: https://prokube.ai`. Asking for
`https://example.com` fails: that host is not allowed.

## Change the workflow

### Test

After changing the workflow, run the tests in [`tests/`](./tests/). They use a
stand-in model and web page, so they need no cluster or API key:

```bash
pip install -r langgraph-researcher/requirements.txt pytest
PYTHONPATH=langgraph-researcher pytest tests
```

### Build your own image

Push the image to a public registry: agent workers pull images without
credentials.

```bash
export IMAGE=<registry>/langgraph-researcher:v1
docker login <registry>
```

For a quick test without an account, use [ttl.sh](https://ttl.sh). Its images
are public and expire after the time in the tag:

```bash
export IMAGE=ttl.sh/$(python3 -c 'import uuid; print(uuid.uuid4())')/langgraph-researcher:2h
```

Then build and push the image, and look up its digest. Labs use the
`pk-builder` remote BuildKit service; outside a Lab, leave out
`--builder pk-builder`:

```bash
docker buildx build --builder pk-builder --platform linux/amd64 --push -t "$IMAGE" langgraph-researcher
export IMAGE_REF=$(docker buildx imagetools inspect "$IMAGE" --format '{{.Name}}@{{.Manifest.Digest}}')
echo "$IMAGE_REF"
```

Run the agent on it, pinned by digest:

```bash
sed "s|image: .*|image: $IMAGE_REF|" harness.yaml | kubectl apply -f -
```

New conversations with `langgraph-researcher` run on your image.

## Clean up

```bash
kubectl delete -f agent.yaml -f network.yaml -f template.yaml -f harness.yaml
```
