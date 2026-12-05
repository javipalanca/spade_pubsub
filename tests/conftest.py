import asyncio
import contextlib
import socket

import pytest_asyncio
from loguru import logger
from pyjabber.server import Parameters, Server

HOST = "127.0.0.1"


def free_port() -> int:
    """A TCP port of the loopback interface that no one is using now."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


@pytest_asyncio.fixture(scope="session")
async def server():
    """An XMPP server (PyJabber, in-memory database) for the whole test session.

    It listens only on the loopback interface, on free ports: the tests do not
    collide with an XMPP server running on the machine (port 5222), nor with other
    test sessions. The agents connect to ``server.client_port``.

    The tests run in the session event loop (``asyncio_default_test_loop_scope``),
    so they can share it: starting a server per test leaves its ports in use.
    """
    logger.remove()  # Silent server
    parameters = Parameters(
        database_in_memory=True,
        bind_addresses=[HOST],
        client_port=free_port(),
        server_port=free_port(),
    )
    xmpp_server = Server(parameters)
    xmpp_server.client_port = parameters.client_port
    task = asyncio.create_task(xmpp_server.start())
    ready = asyncio.create_task(xmpp_server.ready.wait())
    await asyncio.wait({task, ready}, timeout=10, return_when=asyncio.FIRST_COMPLETED)
    if not ready.done():
        ready.cancel()
        task.cancel()
        raise RuntimeError("The XMPP server could not start")
    yield xmpp_server
    task.cancel()
    # bounded: a connection left open by a failed test must not hang the session
    with contextlib.suppress(asyncio.CancelledError, asyncio.TimeoutError):
        await asyncio.wait_for(task, 10)
