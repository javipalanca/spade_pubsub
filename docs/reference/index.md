# API Reference

The reference of the public API of SPADE PubSub, generated from its docstrings. The [guides](../guides/concepts.md)
explain how to use it.

- **`PubSubMixin`**: add it to the base classes of your agent, before `Agent`. It creates `agent.pubsub` when the
  agent connects to the XMPP server.
- **`PubSubMixin.PubSubComponent`**: the class of `agent.pubsub`, with all the PubSub operations.

::: spade_pubsub.pubsub
