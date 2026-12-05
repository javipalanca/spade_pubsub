# Quick start

This program has two agents: a **publisher**, which creates the node `news` and publishes two headlines in it, and a
**subscriber**, which subscribes to the node and prints every headline it is notified of.

```python title="examples/news.py"
--8<-- "examples/news.py"
```

Run it:

```bash
python examples/news.py
```

`spade.run(main(), embedded_xmpp_server=True)` starts the XMPP server of SPADE while the program runs, so you do not
need to install one: its PubSub service is `pubsub.localhost`. The output is similar to this (the item IDs are given
by the service, and the lines of both agents may appear in another order):

```text
[publisher] published 9b0f0c5e-...: SPADE PubSub 0.4 released
[subscriber] 9b0f0c5e-...: SPADE PubSub 0.4 released
[publisher] published 3f6d2a11-...: Agents love PubSub
[subscriber] 3f6d2a11-...: Agents love PubSub
```

## What happens

1. **`PubSubMixin`** gives both agents the `pubsub` attribute, with all the PubSub operations. It is created when the
   agent connects to the XMPP server, so it can already be used in `setup()`.
2. The publisher **creates the node** in its `setup()`. The agent that creates a node is its *owner*.
3. The subscriber **registers a callback** with `set_on_item_published()` and **subscribes** to the node.
4. The `PublishNews` behaviour **publishes** two items. `publish()` returns the ID of each item.
5. The service sends a **notification** with each item to every subscriber, and the callback of the subscriber prints
   it.
6. At the end, the publisher **deletes** the node.

```mermaid
sequenceDiagram
    participant P as Publisher
    participant S as PubSub service
    participant Sub as Subscriber
    P->>S: create("news")
    Sub->>S: subscribe("news")
    P->>S: publish("news", "SPADE PubSub 0.4 released")
    S-->>P: item ID
    S-)Sub: notification (item)
    Note over Sub: on_news(message)
    P->>S: delete("news")
```

!!! warning "The order of the base classes"
    `PubSubMixin` must be placed **before** `Agent` in the base classes of your agent: `class MyAgent(PubSubMixin,
    Agent)`.

## Next steps

- [How it works](../guides/concepts.md): nodes, items, roles and the PubSub service.
- [Managing nodes](../guides/nodes.md), [Publishing items](../guides/publishing.md) and
  [Subscribing and notifications](../guides/subscribing.md).
- The [API reference](../reference/index.md) of all the operations.
