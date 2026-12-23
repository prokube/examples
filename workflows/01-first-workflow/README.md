# Your first workflow

This example checks a stock, waits and places an order. It keeps going when a
step fails and when you stop the program that runs it.

## Prerequisites

A Lab with access to Temporal and the libraries, see
[Run the examples](../README.md#run-the-examples).

## How it works

[`workflows.py`](./workflows.py) is the process:

```python
stock = await workflow.execute_activity(check_stock, item, ...)
await asyncio.sleep(30)  # can be weeks, no program has to run meanwhile
return await workflow.execute_activity(place_order, Order(item, 10 - stock), ...)
```

[`activities.py`](./activities.py) holds the two steps. `place_order` fails on
its first attempt on purpose; Temporal tries again.

## Try it

Start the worker in one terminal:

```bash
python worker.py
```

Start a run in a second one:

```bash
python start.py screws
```

While it waits, stop the worker with Ctrl+C and start it again. The run still
finishes after about 30 seconds, and the stock is not checked twice:

```text
started reorder-screws
ordered 7 x screws
```

The worker prints the failed first attempt of `place_order` as an error. Open
the run in the [Temporal UI](../README.md#run-the-examples) to see it there,
too.

## Clean up

Stop the worker with Ctrl+C.
