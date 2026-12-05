---
title: Home
hide:
  - navigation
description: SPADE PubSub, a SPADE plugin that gives agents publish-subscribe communication with the XMPP Publish-Subscribe extension (XEP-0060).
---

# SPADE PubSub { .hero-title }

<div class="hero-section" markdown>
<img src="assets/images/spade_logo.png" alt="SPADE" class="hero-logo">
<p class="hero-subtitle">
<strong>PubSub</strong>: publish-subscribe communication for SPADE agents. Agents publish items in nodes of an XMPP
PubSub service, and the agents subscribed to a node are notified of every new item.
</p>
<div class="hero-buttons">
<a href="getting-started/quickstart/" class="hero-button">🚀 Quick start</a>
<a href="getting-started/installation/" class="hero-button">📦 Installation</a>
<a href="https://github.com/javipalanca/spade_pubsub" class="hero-button" target="_blank">📂 GitHub</a>
</div>
</div>

## Key features

<div class="grid cards" markdown>

-   :material-bullhorn:{ .lg .middle } **One to many**

    ---

    A publisher does not need to know who listens: every agent subscribed to a node receives the items published in
    it, and agents subscribe and unsubscribe at any time.

-   :material-file-tree:{ .lg .middle } **Nodes**

    ---

    Create and delete nodes, list the nodes of a service and their subscribers, and purge their items.

-   :material-email-fast:{ .lg .middle } **Items**

    ---

    Publish text or any XML element, read the items stored in a node, and retract them.

-   :material-bell-ring:{ .lg .middle } **Notifications**

    ---

    Register a callback and your agent is notified as soon as an item is published or retracted.

-   :material-xml:{ .lg .middle } **Standard XMPP**

    ---

    Based on [XEP-0060](https://xmpp.org/extensions/xep-0060.html): it works with the XMPP server built into SPADE
    and with servers such as Prosody, ejabberd or Openfire.

-   :material-puzzle:{ .lg .middle } **A SPADE plugin**

    ---

    Add `PubSubMixin` to your agent class and use `self.pubsub`, from `setup()` or from any behaviour.

</div>

## In a nutshell

```python
from spade.agent import Agent
from spade_pubsub import PubSubMixin


class NewsAgent(PubSubMixin, Agent):
    async def setup(self):
        await self.pubsub.create("pubsub.localhost", "news")
        await self.pubsub.publish("pubsub.localhost", "news", "Hello, subscribers!")
```

The [quick start](getting-started/quickstart.md) shows a complete program with a publisher and a subscriber.
