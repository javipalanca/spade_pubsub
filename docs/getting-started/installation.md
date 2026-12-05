# Installation

SPADE PubSub requires **Python 3.11 or later** (3.11 to 3.14 are supported) and [SPADE](https://spadeagents.eu) 4.1.4
or later, which is installed with it. It works on Linux, macOS and Windows.

## Stable release

=== "uv (recommended)"

    [uv](https://docs.astral.sh/uv/) manages your Python projects and their dependencies. If you don't have it, see the
    [uv installation guide](https://docs.astral.sh/uv/getting-started/installation/). Add SPADE PubSub to your
    project:

    ```bash
    uv add spade_pubsub
    ```

=== "pip"

    In a [virtual environment](https://docs.python.org/3/library/venv.html):

    ```bash
    pip install spade_pubsub
    ```

## From the source code

The source code is on [GitHub](https://github.com/javipalanca/spade_pubsub). Clone the repository:

```bash
git clone https://github.com/javipalanca/spade_pubsub.git
cd spade_pubsub
```

and install it with `pip install .`, or create its development environment with `uv sync --extra dev` (see
[Contributing](../about/contributing.md)).

## An XMPP server with PubSub

Your agents need an XMPP server with a PubSub service:

- The **XMPP server of SPADE** ([PyJabber](https://github.com/javipalanca/PyJabber)) has one, at
  `pubsub.<domain>` (`pubsub.localhost` by default). Start it with `spade run`, or run your program with
  `spade.run(main(), embedded_xmpp_server=True)`, as the [quick start](quickstart.md) does.
- Other XMPP servers (Prosody, ejabberd, Openfire...) usually have one too, but they may need some configuration: see
  [XMPP servers and errors](../guides/servers.md).
