# Trace an agent

This example sends what an agent does in each conversation, its model calls,
tool calls, timings and errors, as OpenTelemetry traces to a backend. The
backend here is the platform's MLflow; Langfuse, Grafana Tempo or any other
backend that accepts OpenTelemetry traces over HTTP work the same way.

## Prerequisites

- `simple-assistant` from [`01-basic-agent`](../01-basic-agent/).
- Tracing is available: the prokube UI shows **Tracing** under **Monitoring**.

## How it works

- [`collector.yaml`](./collector.yaml) is the workspace's trace collector, an
  `OpenTelemetryCollector` named `otel`. It forwards every trace it receives
  to its destinations, here MLflow. It signs in with a token from the Secret
  `mlflow-tracing`; agents never see it. The collector is usually created in
  the UI under **Monitoring** > **Tracing**; the file shows what the UI
  creates.
- [`network.yaml`](./network.yaml) is the EgressPolicy `otel-collector`. It
  lets agents send traces to the collector; the platform signs them in, so
  they need no credentials.
- [`harness.yaml`](./harness.yaml) is the Harness `traced-example`: the
  kagent runtime with trace export turned on. Agents on it send their traces
  to the collector; agents on other harnesses send none.
- [`agent.yaml`](./agent.yaml) moves `simple-assistant` to that harness and
  gives it the EgressPolicy.

## Set up the collector

1. Open MLflow from the prokube UI sidebar, or at
   `https://<your-prokube-domain>/mlflow/`. Create an experiment and note its
   ID from the URL. Under **Permissions** > **Tokens**, create a token for a
   user with write access to the experiment.
2. Store the MLflow login in the Secret `mlflow-tracing` under the key `auth`.
   The login is the base64 of `<mlflow-user>:<token>`, without the line breaks
   `base64` adds to long values. In a terminal, paste the token when asked;
   it is not shown:

   ```bash
   read -rs TOKEN && AUTH=$(printf '%s:%s' '<mlflow-user>' "$TOKEN" | base64 | tr -d '\n'); unset TOKEN
   ```

   In the prokube UI, open the user menu, select **K8s Secrets**, then
   **Add Secret**, and add the key `auth` with the output of `echo "$AUTH"` as
   its value. Or from a Lab terminal, where the label makes the Secret
   selectable in the UI:

   ```bash
   kubectl create secret generic mlflow-tracing --from-literal=auth="$AUTH"
   kubectl label secret mlflow-tracing prokube.ai/user-secret=true
   ```

3. Create the collector. In the UI, open **Monitoring** > **Tracing**, select
   **Create collector** and add one destination:
   - name `mlflow`, endpoint `https://<your-prokube-domain>/mlflow`;
   - header `Authorization` from the Secret `mlflow-tracing`, key `auth`, with
     the prefix `Basic `;
   - header `x-mlflow-experiment-id` with the experiment ID.

   The page then creates the EgressPolicy. With `kubectl`:

   ```bash
   sed -e 's/PROKUBE_DOMAIN/<your-prokube-domain>/' -e 's/EXPERIMENT_ID/<experiment-id>/' collector.yaml | kubectl apply -f -
   kubectl apply -f network.yaml
   ```

## Turn on tracing for an agent

In the UI, edit `simple-assistant`, and under **Runs on** create a harness
with **Export traces** on.

With `kubectl`, replace `WORKSPACE` with your workspace's name:

```bash
sed 's/WORKSPACE/<workspace>/' harness.yaml | kubectl apply -f -
kubectl apply -f agent.yaml
kubectl wait --for=condition=Ready agent.api.kagent.dev/simple-assistant --timeout=5m
```

Prompts and answers are not recorded. To record them, turn on **Record
prompts and answers** on the harness, or set
`OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT` to `SPAN_ONLY` in
`harness.yaml`.

Applying `../01-basic-agent/agent.yaml` again moves the agent back to the
`default` harness, which turns tracing off.

## Try it

Chat with `simple-assistant` on the [Agents page](/pkui/kagent), then open the
experiment in MLflow and select **Traces**. Each answer is one trace:
`invoke_agent simple_assistant` with the model calls (`generate_content`) and
tool calls (`execute_tool`) below it.

## Clean up

Move the agent back to the `default` harness and delete `traced-example`:

```bash
kubectl apply -f ../01-basic-agent/agent.yaml
kubectl delete -f harness.yaml
```

The collector keeps running for other agents. To stop trace export for the
whole workspace, delete it under **Monitoring** > **Tracing**, or:

```bash
kubectl delete -f collector.yaml -f network.yaml
```

Traces already in MLflow stay.
