---
title: Write integration tests for MCP servers
weight: 5

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## MCP integration testing overview

In this section, you'll build an integration test suite for the Arm MCP server step by step. You'll create the test files yourself and understand each component as you go.

The Arm MCP repository already includes a complete test implementation in [mcp-local/tests/](https://github.com/arm/mcp/tree/main/mcp-local/tests). You can reference those files at any point, but this tutorial guides you through building a simplified version to understand the key concepts.

## Understand MCP communication

Before writing tests, you need to understand how MCP servers communicate. MCP uses JSON-RPC 2.0 over standard input/output (stdio transport).
The following diagram shows the communication flow between your test code, Testcontainers, and the MCP server:

![Testcontainers starts the server. Pytest initializes the session, lists tools, calls knowledge_base_search, and reads the arm-container-inspect skill before cleanup.#center](mcp-communication-flow.png "MCP JSON-RPC communication flow")

The communication follows this sequence:

| Step | Direction | Message Type |
|------|-----------|--------------|
| 1 | Client → Server | `initialize` request with protocol version |
| 2 | Server → Client | Response with server capabilities |
| 3 | Client → Server | `notifications/initialized` |
| 4 | Client → Server | `tools/list` to discover the search tool |
| 5 | Client → Server | `tools/call` to search the knowledge base |
| 6 | Client → Server | `resources/read` to retrieve skill instructions |

Each message is a JSON object followed by a newline character.

## Step 1: create the test directory

From the root of the cloned repository, create a directory for the tutorial tests.

```bash
mkdir -p my-mcp-tests
cd my-mcp-tests
```

## Step 2: define test constants

Create `constants.py` to hold the MCP request payloads.

First, define the Docker image name:

```python
MCP_DOCKER_IMAGE = "arm-mcp:tutorial"
```

Add the initialization request. This follows the MCP protocol specification:

```python
INIT_REQUEST = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {"name": "pytest", "version": "0.1"},
    },
}
```

Add requests to discover the tool, search for NGINX tuning guidance, and read the image inspection skill. Each request has a unique ID so you can match it to its response.

```python
LIST_REQUEST = {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
SEARCH_REQUEST = {
    "jsonrpc": "2.0",
    "id": 3,
    "method": "tools/call",
    "params": {
        "name": "knowledge_base_search",
        "arguments": {"query": "nginx performance tweaks"},
    },
}
SKILL_REQUEST = {
    "jsonrpc": "2.0",
    "id": 4,
    "method": "resources/read",
    "params": {"uri": "skill://arm-container-inspect/SKILL.md"},
}
```

## Step 3: create helper functions for JSON-RPC communication

The MCP server runs inside a Docker container that communicates over an attached socket. You need helper functions to encode and decode messages.

Create a new file called `helpers.py`:

Start with the imports and the message encoding function:

```python
import json
import time


def encode_mcp_message(payload: dict) -> bytes:
    """Encode an MCP message for stdio transport."""
    return (json.dumps(payload) + "\n").encode("utf-8")
```

This function converts a Python dictionary to a JSON string, adds a newline, and encodes it as bytes.

Add a function to read Docker's multiplexed stream format:

```python
def read_docker_frame(sock, timeout: float) -> bytes:
    """Read a Docker multiplexed frame from the socket."""
    deadline = time.time() + timeout
    header = b""
    
    # Read the 8-byte header
    while len(header) < 8:
        if time.time() > deadline:
            raise TimeoutError("Timed out waiting for docker frame header.")
        chunk = sock.recv(8 - len(header))
        if not chunk:
            time.sleep(0.01)
            continue
        header += chunk

    # Docker frame format:
    # byte 0: stream type (0x01 = stdout, 0x02 = stderr)
    # bytes 1-3: Reserved (\x00\x00\x00)
    # bytes 4-7: Payload size (big-endian uint32)
    if header[1:4] != b"\x00\x00\x00":
        return header  # Raw/unframed output

    size = int.from_bytes(header[4:8], "big")
    payload = b""
    while len(payload) < size:
        if time.time() > deadline:
            raise TimeoutError("Timed out waiting for docker frame payload.")
        chunk = sock.recv(size - len(payload))
        if not chunk:
            time.sleep(0.01)
            continue
        payload += chunk
    return payload
```

Add a function to parse MCP JSON-RPC messages:

```python
def read_mcp_message(sock, timeout: float = 10.0) -> dict:
    """Read and parse an MCP JSON-RPC message."""
    deadline = time.time() + timeout
    buffer = b""
    
    while True:
        if time.time() > deadline:
            raise TimeoutError("Timed out waiting for MCP response line.")
        
        frame = read_docker_frame(sock, timeout)
        buffer += frame
        
        while b"\n" in buffer:
            line, buffer = buffer.split(b"\n", 1)
            if not line:
                continue
            try:
                return json.loads(line.decode("utf-8"))
            except json.JSONDecodeError:
                # Try to find JSON object in the line
                idx = line.find(b"{")
                if idx != -1:
                    try:
                        return json.loads(line[idx:].decode("utf-8"))
                    except json.JSONDecodeError:
                        continue
```

Save `helpers.py`. You now have the communication utilities needed for testing.

**Understanding the code**: The Docker socket uses a multiplexed format where each frame has an 8-byte header. When you attach to a container's stdin/stdout, Docker wraps the data in frames that need to be parsed. The helper functions handle this low-level detail so your tests can focus on MCP logic.

## Step 4: write the test function

Create the main test file `test_mcp.py`:

Start with imports:

```python
import os
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import LogMessageWaitStrategy

import constants
from helpers import encode_mcp_message, read_mcp_message
```

Create the test function that starts the container:

```python
def test_mcp_server_initializes():
    """Test that the MCP server starts and responds to initialization."""
    image = os.getenv("MCP_IMAGE", constants.MCP_DOCKER_IMAGE)
    
    with (
        DockerContainer(image)
        .with_kwargs(stdin_open=True, tty=False)
        .waiting_for(LogMessageWaitStrategy("Starting MCP server").with_startup_timeout(60))
    ) as container:
        print("MCP server started successfully")
```

Continue in the same `with` block and attach to the container's stdio streams. The MCP protocol uses JSON-RPC 2.0 messages over stdin/stdout:

```python
        # Attach to container stdin/stdout
        socket_wrapper = container.get_wrapped_container().attach_socket(
            params={"stdin": 1, "stdout": 1, "stderr": 0, "stream": 1}
        )
        raw_socket = socket_wrapper._sock
        raw_socket.settimeout(60)

        # Send initialize request
        raw_socket.sendall(encode_mcp_message(constants.INIT_REQUEST))
        response = read_mcp_message(raw_socket, timeout=20)

        # Verify the response
        assert response.get("id") == 1, "Response ID should match request ID"
        assert "result" in response, "Response should contain result"
        assert "serverInfo" in response["result"], "Result should contain serverInfo"
        
        print(f"Server info: {response['result']['serverInfo']}")
```

Append this block inside the same `with` block to complete the initialization handshake.

```python
        # Send initialized notification
        raw_socket.sendall(
            encode_mcp_message({
                "jsonrpc": "2.0",
                "method": "notifications/initialized",
                "params": {}
            })
        )
        print("MCP session initialized successfully")
```

Save the file. The version in `serverInfo` can identify the MCP framework. Use the image tag to track the Arm MCP release. You now have a basic test that verifies the MCP server starts and initializes correctly.

## Step 5: run your test

Execute the test to verify your implementation:

```bash
python -m pytest -v test_mcp.py
```

If successful, you see output similar to:

```output
============================= test session starts ==============================
platform linux -- Python 3.11.0, pytest-8.0.0
collected 1 item

test_mcp.py::test_mcp_server_initializes PASSED                          [100%]

============================== 1 passed in 45.32s ==============================
```

Use the `-s` flag to see print statements:

```bash
python -m pytest -s test_mcp.py
```

## Step 6: verify search and skill delivery

Append this code inside the `with` block, immediately after the initialized notification. Skip server notifications while waiting for each response.

```python
        def request(payload):
            raw_socket.sendall(encode_mcp_message(payload))
            while True:
                reply = read_mcp_message(raw_socket, timeout=60)
                if reply.get("id") == payload["id"]:
                    assert "error" not in reply, reply
                    return reply["result"]

        tools = request(constants.LIST_REQUEST)["tools"]
        assert [tool["name"] for tool in tools] == ["knowledge_base_search"]

        search = request(constants.SEARCH_REQUEST)
        assert not search.get("isError"), search
        assert search["structuredContent"]["result"]

        skill = request(constants.SKILL_REQUEST)["contents"][0]
        assert skill["uri"] == constants.SKILL_REQUEST["params"]["uri"]
        assert "arm-container-inspect" in skill["text"]
```

Run `python -m pytest -v test_mcp.py` again. The test checks that a search returns results and that the server delivers the skill document. Reading the skill leaves command execution to the client.

To compare your local build with the unmodified release, override the image for one test run.

```bash
docker pull armlimited/arm-mcp:4.0.0
MCP_IMAGE=armlimited/arm-mcp:4.0.0 python -m pytest -v test_mcp.py
```

For a further challenge, compare the document with the response from `prompts/get` for `arm-container-inspect`. See the [Arm MCP integration test](https://github.com/arm/mcp/blob/main/mcp-local/tests/test_mcp.py) for an example.

## Troubleshooting

**Container fails to start**: Verify the Docker image exists by running `docker image inspect arm-mcp:tutorial`.

**Timeout errors**: Increase the timeout values. The MCP server can take 30-60 seconds to initialize on first run.

**Socket connection errors**: Ensure `stdin_open=True` is set in `with_kwargs()`.

## What you've learned and what's next

In this section:
- You built a test suite from scratch, understanding each component
- You learned how MCP servers communicate using JSON-RPC over stdio
- You created helper functions to handle Docker socket communication
- You wrote and ran integration tests using pytest

In the next section, you'll configure GitHub Actions to run these tests automatically in your CI/CD pipeline.
