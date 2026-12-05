"""End-to-end tests of `spade_pubsub` against a PyJabber server."""

import asyncio
from uuid import uuid4
from xml.etree.ElementTree import Element

import pyjabber
import pytest
from packaging.version import Version
from spade.behaviour import OneShotBehaviour

from spade_pubsub.pubsub import PAYLOAD_NAMESPACE

from .factories import PubSubAgentFactory

XMPP_SERVER = "localhost"
OWNER_JID = f"pubsub_owner@{XMPP_SERVER}"
SUBSCRIBER_JID = f"pubsub_subscriber@{XMPP_SERVER}"
PUBSUB_JID = f"pubsub.{XMPP_SERVER}"
TEST_PAYLOAD = "Testing"
TEST_PAYLOAD2 = "Testing2"
EVENT_TIMEOUT = 5

# Creating a node with a configuration form (<create/> with <configure/>, XEP-0060
# §8.1.3) is accepted by PyJabber since 0.5.1.
PYJABBER_CREATE_AND_CONFIGURE = Version(pyjabber.__version__) >= Version("0.5.1")


@pytest.fixture
async def owner(server):
    agent = PubSubAgentFactory(jid=OWNER_JID)
    await agent.start(auto_register=True)
    yield agent
    await agent.stop()


@pytest.fixture
async def subscriber(server):
    agent = PubSubAgentFactory(jid=SUBSCRIBER_JID)
    await agent.start(auto_register=True)
    yield agent
    await agent.stop()


@pytest.fixture
async def node(owner):
    """A node created by the owner, deleted at the end of the test."""
    name = await owner.pubsub.create(PUBSUB_JID, f"node-{uuid4()}")
    assert name is not None
    yield name
    await owner.pubsub.delete(PUBSUB_JID, name)


def config_form(agent):
    form = agent.client.plugin["xep_0004"].make_form(ftype="submit")
    form.addField(
        "FORM_TYPE",
        ftype="hidden",
        value="http://jabber.org/protocol/pubsub#node_config",
    )
    form.addField("pubsub#persist_items", value=True)
    return form


async def node_names(agent):
    return [n["node"] for n in await agent.pubsub.get_nodes(PUBSUB_JID)]


# OWNER USE CASES


async def test_create_node(owner):
    name = f"node-{uuid4()}"
    try:
        assert await owner.pubsub.create(PUBSUB_JID, name) == name

        nodes = await owner.pubsub.get_nodes(PUBSUB_JID)
        created = next(n for n in nodes if n["node"] == name)
        assert created["jid"] == PUBSUB_JID
    finally:
        await owner.pubsub.delete(PUBSUB_JID, name)


@pytest.mark.skipif(
    not PYJABBER_CREATE_AND_CONFIGURE,
    reason="PyJabber < 0.5.1 rejects <create/> with <configure/>",
)
async def test_create_node_with_config(owner):
    name = f"node-{uuid4()}"
    try:
        assert await owner.pubsub.create(PUBSUB_JID, name, config_form(owner)) == name
        assert name in await node_names(owner)
    finally:
        await owner.pubsub.delete(PUBSUB_JID, name)


async def test_delete_node(owner):
    name = await owner.pubsub.create(PUBSUB_JID, f"node-{uuid4()}")
    assert name in await node_names(owner)

    await owner.pubsub.delete(PUBSUB_JID, name)

    assert name not in await node_names(owner)


async def test_purge_node(owner, node):
    await owner.pubsub.publish(PUBSUB_JID, node, TEST_PAYLOAD)
    await owner.pubsub.publish(PUBSUB_JID, node, TEST_PAYLOAD2)
    before = await owner.pubsub.get_items(PUBSUB_JID, node)

    await owner.pubsub.purge(PUBSUB_JID, node)

    assert sorted(payload.text for _, payload in before) == [
        TEST_PAYLOAD,
        TEST_PAYLOAD2,
    ]
    assert await owner.pubsub.get_items(PUBSUB_JID, node) == []


async def test_owner_gets_the_subscriptions_of_other_agents(owner, subscriber, node):
    assert await owner.pubsub.get_node_subscriptions(PUBSUB_JID, node) == []

    await subscriber.pubsub.subscribe(PUBSUB_JID, node)

    assert await owner.pubsub.get_node_subscriptions(PUBSUB_JID, node) == [
        SUBSCRIBER_JID
    ]


# SUBSCRIBER USE CASES


async def test_subscribe_to_node(owner, node):
    await owner.pubsub.subscribe(PUBSUB_JID, node)

    assert await owner.pubsub.get_node_subscriptions(PUBSUB_JID, node) == [OWNER_JID]


async def test_unsubscribe_from_node(owner, subscriber, node):
    subid = await subscriber.pubsub.subscribe(PUBSUB_JID, node)
    await subscriber.pubsub.unsubscribe(PUBSUB_JID, node, SUBSCRIBER_JID, subid)

    assert await owner.pubsub.get_node_subscriptions(PUBSUB_JID, node) == []


async def test_subscriber_is_notified_of_published_items(owner, subscriber, node):
    notified = asyncio.get_running_loop().create_future()

    def on_published(message):
        item = message["pubsub_event"]["items"]["item"]
        if not notified.done():
            notified.set_result((item["id"], item["payload"]))

    subscriber.pubsub.set_on_item_published(on_published)
    await subscriber.pubsub.subscribe(PUBSUB_JID, node)

    item_id = await owner.pubsub.publish(PUBSUB_JID, node, TEST_PAYLOAD)

    notified_id, payload = await asyncio.wait_for(notified, EVENT_TIMEOUT)
    assert notified_id == item_id
    assert payload.tag == f"{{{PAYLOAD_NAMESPACE}}}payload"
    assert payload.text == TEST_PAYLOAD


async def test_subscriber_is_notified_of_retracted_items(owner, subscriber, node):
    retracted = asyncio.get_running_loop().create_future()

    def on_retracted(message):
        if not retracted.done():
            retracted.set_result(message["pubsub_event"]["items"]["retract"]["id"])

    subscriber.pubsub.set_on_item_retracted(on_retracted)
    await subscriber.pubsub.subscribe(PUBSUB_JID, node)
    item_id = await owner.pubsub.publish(PUBSUB_JID, node, TEST_PAYLOAD)

    await owner.pubsub.retract(PUBSUB_JID, node, item_id, notify=True)

    assert await asyncio.wait_for(retracted, EVENT_TIMEOUT) == item_id


# PUBLISHER USE CASES


async def test_publish_item(owner, node):
    item_id = await owner.pubsub.publish(PUBSUB_JID, node, TEST_PAYLOAD)

    items = await owner.pubsub.get_items(PUBSUB_JID, node)

    assert item_id
    assert [(i, payload.text) for i, payload in items] == [(item_id, TEST_PAYLOAD)]


async def test_publish_item_with_id(owner, node):
    item_id = str(uuid4())

    assert (
        await owner.pubsub.publish(PUBSUB_JID, node, TEST_PAYLOAD, item_id) == item_id
    )
    assert [i for i, _ in await owner.pubsub.get_items(PUBSUB_JID, node)] == [item_id]


async def test_publish_xml_payload(owner, node):
    entry = Element("{http://www.w3.org/2005/Atom}entry")
    title = Element("{http://www.w3.org/2005/Atom}title")
    title.text = TEST_PAYLOAD
    entry.append(title)

    await owner.pubsub.publish(PUBSUB_JID, node, entry)

    [(_, payload)] = await owner.pubsub.get_items(PUBSUB_JID, node)
    assert payload.tag == entry.tag
    assert payload.find("{http://www.w3.org/2005/Atom}title").text == TEST_PAYLOAD


async def test_retract_item(owner, node):
    item_id = await owner.pubsub.publish(PUBSUB_JID, node, TEST_PAYLOAD)
    await owner.pubsub.publish(PUBSUB_JID, node, TEST_PAYLOAD2)

    await owner.pubsub.retract(PUBSUB_JID, node, item_id)

    items = await owner.pubsub.get_items(PUBSUB_JID, node)
    assert [payload.text for _, payload in items] == [TEST_PAYLOAD2]


async def test_from_a_behaviour(owner, node):
    class PublishBehaviour(OneShotBehaviour):
        async def run(self):
            await self.agent.pubsub.publish(PUBSUB_JID, node, TEST_PAYLOAD)
            self.kill(exit_code=await self.agent.pubsub.get_items(PUBSUB_JID, node))

    behaviour = PublishBehaviour()
    owner.add_behaviour(behaviour)
    await behaviour.join()

    assert [payload.text for _, payload in behaviour.exit_code] == [TEST_PAYLOAD]


# ERRORS: logged, and the operation returns None or an empty list


async def test_errors_return_none_or_empty_lists(owner, subscriber, node):
    missing = f"missing-{uuid4()}"

    # the node exists and belongs to another agent (conflict)
    assert await subscriber.pubsub.create(PUBSUB_JID, node) is None
    assert await owner.pubsub.delete(PUBSUB_JID, missing) is None
    assert await owner.pubsub.get_items(PUBSUB_JID, missing) == []
    assert await owner.pubsub.get_node_subscriptions(PUBSUB_JID, missing) == []
    assert await owner.pubsub.publish(PUBSUB_JID, missing, TEST_PAYLOAD) is None
    assert await subscriber.pubsub.subscribe(PUBSUB_JID, missing) is None
    # only the owner of a node gets its subscriptions
    assert await subscriber.pubsub.get_node_subscriptions(PUBSUB_JID, node) == []
