from __future__ import annotations

from xml.etree.ElementTree import Element

from loguru import logger
from slixmpp import ClientXMPP
from slixmpp.exceptions import IqError, IqTimeout
from slixmpp.plugins.xep_0004.stanza.form import Form
from slixmpp.plugins.xep_0060 import XEP_0060
from slixmpp.stanza import Iq

PAYLOAD_NAMESPACE = "spade.pubsub"
"""Namespace of the ``<payload/>`` element that wraps the text payloads."""

# Errors of a request: the server answered with an error, or did not answer in time.
REQUEST_ERRORS = (IqError, IqTimeout)


class PubSubMixin:
    """
    This mixin provides PubSub support to SPADE agents.
    It must be used as superclass of a spade.Agent subclass.
    """

    async def _hook_plugin_after_connection(self, *args, **kwargs):
        # SPADE 4.1 calls the hook but does not define it in Agent (4.0 and 4.2 do).
        hook = getattr(super(), "_hook_plugin_after_connection", None)
        if hook is not None:
            await hook(*args, **kwargs)
        self.pubsub = self.PubSubComponent(self.client)

    class PubSubComponent:
        """PubSub (XEP-0060) operations of an agent, available as ``agent.pubsub``.

        The operations are coroutines. When the server answers with an error, or does
        not answer in time, the error is logged and the operation returns ``None`` (or
        an empty list, for the operations that return lists).
        """

        def __init__(self, client):
            self.client: ClientXMPP = client
            self.client.register_plugin("xep_0060")
            self.pubsub: XEP_0060 = self.client.plugin["xep_0060"]  # Pubsub XEP
            self.client.register_plugin("xep_0004")  # Dataforms XEP

        # OWNER USE CASES
        async def create(
            self,
            target_jid: str,
            target_node: str | None = None,
            config_form: Form | None = None,
        ) -> str | None:
            """
            Create a new node at a service.

            Args:
                target_jid (str): Address of the PubSub service.
                target_node (str or None): Name of the PubSub node to create (None to
                    create an instant node, named by the service).
                config_form (Slixmpp Form): Dataform to configure the node to create.

            Returns:
                The name of the node created, or None on error.
            """
            try:
                res = await self.pubsub.create_node(
                    target_jid, target_node, config=config_form
                )
                if res["pubsub"]["create"]["node"]:
                    return res["pubsub"]["create"]["node"]
                return target_node
            except REQUEST_ERRORS as e:
                logger.error(f"Error creating node <{target_node}>: {e}")

        async def delete(
            self,
            target_jid: str,
            target_node: str | None,
        ):
            """
            Delete an existing node.

            Args:
                target_jid (str): Address of the PubSub service.
                target_node (str or None): Name of the PubSub node to delete.
            """
            try:
                return await self.pubsub.delete_node(target_jid, target_node)
            except REQUEST_ERRORS as e:
                logger.error(f"Error deleting node <{target_node}>: {e}")

        async def get_node_subscriptions(
            self, target_jid: str, target_node: str | None
        ) -> list[str]:
            """
            Return the JIDs subscribed to a node (only the owner of the node can ask).

            Args:
                target_jid (str): Address of the PubSub service.
                target_node (str): Name of the node to query.

            Returns:
                The bare JIDs subscribed to the node (an empty list on error).
            """
            try:
                data: Iq = await self.pubsub.get_node_subscriptions(
                    target_jid, target_node
                )
            except REQUEST_ERRORS as e:
                logger.error(
                    f"Error retrieving owner subscriptions from node <{target_node}>: {e}"
                )
                return []
            jids = (
                str(sub["jid"])
                for sub in data["pubsub_owner"]["subscriptions"]
                if sub["subscription"] in ("subscribed", "")
            )
            return list(dict.fromkeys(jids))

        async def purge(self, target_jid: str, target_node: str | None):
            """
            Delete all items from a node.

            Args:
                target_jid (str): JID of the PubSub service
                target_node (str): Name of the PubSub node
            """
            try:
                return await self.pubsub.purge(target_jid, target_node)
            except REQUEST_ERRORS as e:
                logger.error(f"Error purging node <{target_node}>: {e}")

        async def get_nodes(
            self, target_jid: str, target_node: str | None = None
        ) -> list[dict]:
            """
            Request all nodes at a service or collection node.

            Args:
                target_jid (str): Address of the PubSub service.
                target_node (str or None): Name of the collection node to query

            Returns:
                A list of dicts with the keys ``jid``, ``node`` and ``name`` (an empty
                list on error).
            """
            try:
                nodes = await self.pubsub.get_nodes(target_jid, target_node)
            except REQUEST_ERRORS as e:
                logger.error(f"Error retrieving nodes: {e}")
                return []
            return [
                {"jid": i[0], "node": i[1], "name": i[2]}
                for i in nodes["disco_items"]["items"]
            ]

        async def get_items(
            self, target_jid: str, target_node: str | None
        ) -> list[tuple[str, Element]]:
            """
            Request all items of a node.

            Args:
                target_jid (str): Address of the PubSub service.
                target_node (str or None): Name of the PubSub node.

            Returns:
                A list of tuples ``(id, payload)``, where ``payload`` is the XML element
                published (``payload.text`` is the text of a text payload). An empty
                list if the node has no items, or on error.
            """
            try:
                data: Iq = await self.pubsub.get_items(target_jid, target_node)
            except REQUEST_ERRORS as e:
                logger.error(f"Error retrieving items from node <{target_node}>: {e}")
                return []
            return [(item["id"], item["payload"]) for item in data["pubsub"]["items"]]

        # SUBSCRIBER USE CASES

        async def subscribe(
            self,
            target_jid: str,
            target_node: str | None = None,
            subscription_jid: str | None = None,
            config=None,
        ) -> str | None:
            """
            Subscribe to a node.

            Args:
                target_jid (str): Address of the PubSub service.
                target_node (str): Name of the PubSub node to subscribe to.
                subscription_jid (str): The address to subscribe to the service.
                config (Data): Optional configuration of the subscription

            Returns:
                The subscription ID given by the service (None if it gives none, or on
                error).
            """
            try:
                sub = await self.pubsub.subscribe(
                    target_jid, target_node, subscribee=subscription_jid, options=config
                )
                return sub["pubsub"]["subscription"]["subid"] or None
            except REQUEST_ERRORS as e:
                logger.error(f"Error subscribing to node <{target_node}>: {e}")

        async def unsubscribe(
            self,
            target_jid: str,
            target_node: str | None = None,
            subscription_jid: str | None = None,
            subid=None,
        ):
            """
            Unsubscribe from a node.

            Args:
                target_jid (str): Address of the PubSub service.
                target_node (str): Name of the PubSub node to unsubscribe from.
                subscription_jid (str): The address to subscribe from the service.
                subid (str): Unique ID of the subscription to remove.
            """
            try:
                return await self.pubsub.unsubscribe(
                    target_jid,
                    target_node,
                    subscribee=subscription_jid,
                    subid=subid,
                )
            except REQUEST_ERRORS as e:
                logger.error(f"Error unsubscribing to node <{target_node}>: {e}")

        def set_on_item_published(self, callback):
            """
            Call ``callback(message)`` when an item is published to a node the agent is
            subscribed to.

            The item is ``message["pubsub_event"]["items"]["item"]``: its ``"id"`` and its
            ``"payload"`` (the XML element published).
            """
            self.client.add_event_handler("pubsub_publish", callback)

        def set_on_item_retracted(self, callback):
            """
            Call ``callback(message)`` when an item is retracted (with ``notify=True``)
            from a node the agent is subscribed to.

            The ID of the item is ``message["pubsub_event"]["items"]["retract"]["id"]``.
            """
            self.client.add_event_handler("pubsub_retract", callback)

        # PUBLISHER USE CASES

        async def notify(self, target_jid: str, target_node: str):
            """
            Notify all subscribers of a node without publishing an item.
            “Publish” to the node at jid without any item. This merely fans out a notification.

            Only transient, notification-only nodes accept publishing without an item
            (XEP-0060 §7.1.3.6): other nodes answer with an ``item-required`` error.

            Args:
                target_jid (str): Address of the PubSub service.
                target_node (str): Name of the PubSub node to send a notify from.
            """
            try:
                await self.pubsub.publish(target_jid, target_node)
            except REQUEST_ERRORS as e:
                logger.error(f"Error notifying to node <{target_node}>: {e}")

        async def publish(
            self,
            target_jid: str,
            target_node: str,
            payload: Element | str,
            item_id: str | None = None,
            ifrom: str | None = None,
        ) -> str | None:
            """
            Publish an item to a node.

            Args:
                target_jid (str): Address of the PubSub service.
                target_node (str): Name of the PubSub node to publish to.
                payload (Element | str): Payload to publish. A text is sent inside a
                    ``<payload xmlns="spade.pubsub"/>`` element; an XML element is sent
                    as it is.
                item_id (str or None): Item ID to use for the item (None to let the
                    service give one).

            Returns:
                The ID of the item published, or None on error.
            """
            if isinstance(payload, Element):
                payload_stanza = payload
            else:
                payload_stanza = Element(f"{{{PAYLOAD_NAMESPACE}}}payload")
                payload_stanza.text = payload
            try:
                res = await self.pubsub.publish(
                    target_jid, target_node, item_id, payload_stanza, ifrom=ifrom
                )
            except REQUEST_ERRORS as e:
                logger.error(
                    f"Error publishing item <{item_id or 'undefined'}> to node <{target_node}>: {e}"
                )
                return None
            return res["pubsub"]["publish"]["item"]["id"] or item_id

        async def retract(
            self, target_jid: str, target_node: str, item_id: str, notify=False
        ):
            """
            Retract a previously published item from a node.

            Args:
                target_jid (str): Address of the PubSub service.
                target_node (str): Name of the PubSub node to send a notify from.
                item_id (str): The ID of the item to retract.
                notify (bool): Flag indicating whether subscribers shall be notified about the retraction.
            """
            try:
                return await self.pubsub.retract(
                    target_jid, target_node, item_id, notify
                )
            except REQUEST_ERRORS as e:
                logger.error(
                    f"Error retracting item <{item_id}> to node <{target_node}>: {e}"
                )
