"""A publisher agent publishes news in a node, and a subscriber agent receives them.

Run it with ``python examples/news.py``: SPADE starts its own XMPP server, whose
PubSub service is ``pubsub.localhost``.
"""

import asyncio

import spade
from spade.agent import Agent
from spade.behaviour import OneShotBehaviour

from spade_pubsub import PubSubMixin

PUBSUB = "pubsub.localhost"  # the PubSub service of the XMPP server
NODE = "news"


class PublisherAgent(PubSubMixin, Agent):
    class PublishNews(OneShotBehaviour):
        async def run(self):
            for headline in ["SPADE PubSub 0.4 released", "Agents love PubSub"]:
                item_id = await self.agent.pubsub.publish(PUBSUB, NODE, headline)
                print(f"[publisher] published {item_id}: {headline}")
                await asyncio.sleep(0.5)

    async def setup(self):
        await self.pubsub.create(PUBSUB, NODE)


class SubscriberAgent(PubSubMixin, Agent):
    def on_news(self, message):
        item = message["pubsub_event"]["items"]["item"]
        print(f"[subscriber] {item['id']}: {item['payload'].text}")

    async def setup(self):
        self.pubsub.set_on_item_published(self.on_news)
        await self.pubsub.subscribe(PUBSUB, NODE)


async def main():
    publisher = PublisherAgent("publisher@localhost", "secret")
    subscriber = SubscriberAgent("subscriber@localhost", "secret")
    await publisher.start()  # it creates the node
    await subscriber.start()  # it subscribes to the node

    behaviour = PublisherAgent.PublishNews()
    publisher.add_behaviour(behaviour)
    await behaviour.join()
    await asyncio.sleep(1)  # the last notification is on its way

    await publisher.pubsub.delete(PUBSUB, NODE)
    await subscriber.stop()
    await publisher.stop()


if __name__ == "__main__":
    spade.run(main(), embedded_xmpp_server=True)
