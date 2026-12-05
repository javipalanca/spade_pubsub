<p align="center">
  <img src="https://raw.githubusercontent.com/javipalanca/spade/master/docs/assets/images/spade_logo.png" alt="SPADE" width="360">
</p>

<h1 align="center">SPADE PubSub</h1>

<p align="center">
  <b>Publish-subscribe communication for <a href="https://spadeagents.eu">SPADE</a> agents</b>, with the XMPP
  Publish-Subscribe extension (<a href="https://xmpp.org/extensions/xep-0060.html">XEP-0060</a>).
</p>

<p align="center">
  <a href="https://pypi.org/project/spade_pubsub/"><img src="https://img.shields.io/pypi/v/spade_pubsub.svg" alt="PyPI"></a>
  <a href="https://pypi.org/project/spade_pubsub/"><img src="https://img.shields.io/pypi/pyversions/spade_pubsub.svg" alt="Python versions"></a>
  <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/pypi/l/spade_pubsub" alt="MIT License"></a>
  <a href="https://pepy.tech/project/spade_pubsub"><img src="https://pepy.tech/badge/spade_pubsub" alt="Downloads"></a>
  <a href="https://github.com/javipalanca/spade_pubsub/actions/workflows/python-package.yml"><img src="https://github.com/javipalanca/spade_pubsub/actions/workflows/python-package.yml/badge.svg" alt="Continuous Integration"></a>
  <a href="https://coveralls.io/github/javipalanca/spade_pubsub?branch=master"><img src="https://coveralls.io/repos/github/javipalanca/spade_pubsub/badge.svg?branch=master" alt="Coverage"></a>
  <a href="https://spadeagents.eu/docs/spade_pubsub/"><img src="https://img.shields.io/badge/docs-spadeagents.eu-2f6bff" alt="Documentation"></a>
</p>

---

Agents publish items in **nodes** of an XMPP PubSub service, and the agents **subscribed** to a node are notified of
every new item. Publishers and subscribers do not need to know each other: a decoupled, one-to-many communication
for your multi-agent systems.

📖 **Documentation:** [stable](https://spadeagents.eu/docs/spade_pubsub/) ·
[develop](https://spadeagents.eu/docs/spade_pubsub/develop/)

## Features

- **Nodes**: create and delete nodes, list the nodes of a service and their subscribers, and purge their items.
- **Items**: publish text or any XML element, read the items stored in a node, and retract them.
- **Notifications**: register a callback, and your agent is notified as soon as an item is published or retracted.
- **Standard XMPP** ([XEP-0060](https://xmpp.org/extensions/xep-0060.html)): it works with the XMPP server built into
  SPADE and with servers such as Prosody, ejabberd or Openfire.

## Installation

```bash
pip install spade_pubsub
```

or, with [uv](https://docs.astral.sh/uv/):

```bash
uv add spade_pubsub
```

SPADE PubSub requires Python 3.11 or later and SPADE 4.1.4 or later.

## Example

Add `PubSubMixin` to the base classes of your agent (before `Agent`), and use `self.pubsub`:

```python
import asyncio

import spade
from spade.agent import Agent

from spade_pubsub import PubSubMixin

PUBSUB = "pubsub.localhost"  # the PubSub service of the XMPP server


class PublisherAgent(PubSubMixin, Agent):
    async def setup(self):
        await self.pubsub.create(PUBSUB, "news")


class SubscriberAgent(PubSubMixin, Agent):
    def on_news(self, message):
        item = message["pubsub_event"]["items"]["item"]
        print(f"News: {item['payload'].text}")

    async def setup(self):
        self.pubsub.set_on_item_published(self.on_news)
        await self.pubsub.subscribe(PUBSUB, "news")


async def main():
    publisher = PublisherAgent("publisher@localhost", "secret")
    subscriber = SubscriberAgent("subscriber@localhost", "secret")
    await publisher.start()
    await subscriber.start()

    await publisher.pubsub.publish(PUBSUB, "news", "SPADE PubSub 0.4 released")
    await asyncio.sleep(1)  # the notification is on its way

    await publisher.pubsub.delete(PUBSUB, "news")
    await subscriber.stop()
    await publisher.stop()


if __name__ == "__main__":
    spade.run(main(), embedded_xmpp_server=True)  # with the XMPP server of SPADE
```

See the [quick start](https://spadeagents.eu/docs/spade_pubsub/getting-started/quickstart/) and the
[guides](https://spadeagents.eu/docs/spade_pubsub/guides/concepts/).

## Contributing

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and the [history of changes](HISTORY.md).

## License and credits

SPADE PubSub is free software under the [MIT license](LICENSE), developed at the
[VRAIN](https://vrain.upv.es) institute of the Universitat Politècnica de València. See [AUTHORS.md](AUTHORS.md).
