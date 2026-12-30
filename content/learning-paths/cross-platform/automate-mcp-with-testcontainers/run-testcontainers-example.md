---
title: Run a basic Testcontainers example
weight: 4

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Understand Testcontainers for Python testing

Before writing full integration tests, see how Testcontainers manages containers programmatically. This section walks you through basic examples that demonstrate the core concepts.

## Run a simple container

Create a Python script called `basic_example.py` to see how Testcontainers works:

```python
from testcontainers.core.container import DockerContainer

# Start a container with a long-running process to keep it alive
with DockerContainer("alpine:latest").with_command("sleep infinity") as container:
    # Execute a command inside the running container
    exit_code, output = container.exec("echo 'Hello from Testcontainers on Arm!'")
    print(output.decode("utf-8"))
```

The `.with_command("sleep infinity")` keeps the container running so you can execute commands inside it. Without this, the container would exit immediately.

Run the script:

```bash
python basic_example.py
```

The output shows the message from inside the container:

```output
Hello from Testcontainers on Arm!
```

When the `with` block exits, Testcontainers automatically stops and removes the container.

## Verify Arm container architecture

Since you're running on an Arm machine, verify the container uses the correct architecture.

Create a file `verify_arch.py` with the code below:

```python
from testcontainers.core.container import DockerContainer

with DockerContainer("python:3.11-slim").with_command("sleep infinity") as container:
    exit_code, output = container.exec("uname -m")
    arch = output.decode("utf-8").strip()
    print(f"Container architecture: {arch}")
    assert arch in ("aarch64", "arm64"), f"Expected Arm architecture, got {arch}"
```

Run this script:

```bash
python verify_arch.py
```

The output confirms the container runs on Arm:

```output
Container architecture: aarch64
```

## Start the MCP server container

Now apply these concepts to the Arm MCP server. Create a script called `mcp_container_example.py`:

```python
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import LogMessageWaitStrategy

MCP_IMAGE = "arm-mcp:tutorial"

print("Starting MCP server container...")

with (
    DockerContainer(MCP_IMAGE)
    .with_kwargs(stdin_open=True, tty=False)
    .waiting_for(LogMessageWaitStrategy("Starting MCP server").with_startup_timeout(60))
) as container:
    print("MCP server is ready!")
    
    # Get container details
    container_id = container.get_wrapped_container().id[:12]
    print(f"Container ID: {container_id}")
    
    # The container is now ready for MCP communication
    print("Container started successfully. Exiting...")

print("Container automatically stopped and removed.")
```

Run the example:

```bash
python mcp_container_example.py
```

The output shows the container lifecycle:

```output
Starting MCP server container...
MCP server is ready!
Container ID: a1b2c3d4e5f6
Container started successfully. Exiting...
Container automatically stopped and removed.
```

## Understand the container lifecycle

The following diagram illustrates how Testcontainers manages the complete container lifecycle:

![Container lifecycle flowchart showing: Start Test leads to Create DockerContainer, which checks if Image exists. If No, it Pulls image then Creates container. If Yes, it directly Creates container. Then it Starts container, Waits for ready signal, Runs test code, Stops container, Removes container, and finally Test complete#center](container-lifecycle.png "Testcontainers container lifecycle")

With the log wait strategy configured, Testcontainers handles four phases.

| Phase | What happens |
|-------|--------------|
| Create | Pulls the image if needed, creates the container |
| Start | Starts the container with specified configuration |
| Wait | Blocks until the container is ready (log message appears) |
| Cleanup | Stops and removes the container when exiting the `with` block |

The log message signals startup. In the next section, you’ll verify readiness by sending an MCP initialization request.

## Configure Testcontainers options

Save this example as `options.py` and run it with `python options.py`. The container should report `running`.

```python
from testcontainers.core.container import DockerContainer

with (
    DockerContainer("arm-mcp:tutorial")
    .with_kwargs(stdin_open=True, tty=False, network_mode="none")
) as container:
    running = container.get_wrapped_container()
    running.reload()
    print(running.status)
```

The server can search the bundled knowledge base with networking disabled. These options control how Docker runs the test container.

- `network_mode="none"` isolates the running container from the network.
- `tty=False` keeps standard output separate from diagnostic logs.

For MCP testing, `stdin_open=True` enables communication over the stdio transport.

## Handle container startup failures

Save the following example as `startup.py` and run `python startup.py` to check the startup message. If Docker cannot find the image locally, it attempts to pull it. A missing image or a registry access error can prevent startup.

```python
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import LogMessageWaitStrategy
from docker.errors import APIError

MCP_IMAGE = "arm-mcp:tutorial"

try:
    with (
        DockerContainer(MCP_IMAGE)
        .with_kwargs(stdin_open=True, tty=False)
        .waiting_for(LogMessageWaitStrategy("Starting MCP server").with_startup_timeout(60))
    ) as container:
        print("MCP server started successfully")
except APIError as error:
    print(f"Docker could not start {MCP_IMAGE}: {error}")
    print("Check Docker and repeat the Dockerfile.local build from the setup page.")
    raise
except TimeoutError:
    print("Error: MCP server failed to start within 60 seconds.")
    print("Check the Docker logs for more details.")
    raise
```

## What you've learned and what's next

In this section:
- You ran basic Testcontainers examples to understand the container lifecycle
- You verified container architecture matches your Arm system
- You started the MCP server container and waited for it to initialize
- You learned how to configure containers and handle errors

In the next section, you'll write full integration tests that communicate with the MCP server using the JSON-RPC protocol.
