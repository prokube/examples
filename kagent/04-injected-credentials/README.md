# Use a password the agent never sees

An agent often needs to log in to an API. With prokube the password stays in a
Kubernetes Secret: the egress gateway adds it to the agent's requests on the
way out, so neither the model nor the agent's shell ever sees it. This example
gives `analyst` from [`03-allowed-hosts`](../03-allowed-hosts/) a login for
[httpbin.org](https://httpbin.org), a public test service.

## Prerequisites

- `analyst` with its allowed hosts from
  [`03-allowed-hosts`](../03-allowed-hosts/), deployed.

## How it works

- The login is in the Secret `demo-api-login`, labelled
  `prokube.ai/sandbox-credential=true`. Only labelled Secrets of the workspace
  can be used as credentials.
- [`network.yaml`](./network.yaml) adds `httpbin.org` with that Secret to the
  agent's EgressPolicy:

  ```yaml
  - origin: https://httpbin.org
    authentication:
      header: Authorization
      prefix: "Basic "
      secretKeyRef:
        name: demo-api-login
        key: credentials
  ```

- The agent sends `Authorization: Basic placeholder`.
  [`template.yaml`](./template.yaml) tells it to. The gateway replaces the
  placeholder with the real value; requests without the header are passed on
  unchanged.

The same works for tokens, for example `prefix: "Bearer "` with a GitHub token
for `https://api.github.com`.

## Deploy

A Basic login is the base64 of `user:password`, without the line breaks
`base64` adds to long values. The commands can run again, for example after
you change the login:

```bash
CREDENTIALS=$(printf 'demo:s3cret' | base64 | tr -d '\n')
kubectl create secret generic demo-api-login --from-literal=credentials="$CREDENTIALS" --dry-run=client -o yaml | kubectl apply -f -
kubectl label secret demo-api-login prokube.ai/sandbox-credential=true --overwrite
sed 's/MODEL_CONFIG/<model-config>/' template.yaml | kubectl apply -f -
kubectl apply -f network.yaml
kubectl wait --for=condition=Ready agent.api.kagent.dev/analyst --timeout=5m
```

Or in the UI: add the host under **Network and credentials** on the agent and
pick the Secret.

## Try it

Start a new chat with `analyst` on the [Agents page](/pkui/kagent), or go straight to
its chat at `https://<your-prokube-domain>/pkui/kagent/<workspace>/analyst?tab=chat`,
and ask:

```text
Call https://httpbin.org/headers. Decode the Basic Authorization header that
arrived at the server and print the user name.
```

httpbin echoes the request: the agent sent `Basic placeholder`, the server
received `Basic ZGVtbzpzM2NyZXQ=`, and the decoded user name is `demo`.

## Clean up

```bash
kubectl delete -f ../03-allowed-hosts/agent.yaml -f network.yaml -f template.yaml
kubectl delete secret demo-api-login
```
