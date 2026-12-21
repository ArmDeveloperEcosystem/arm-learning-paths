---
title: Connect to Redis and verify data persistence
description: Connect to Redis on your Arm server with redis-cli, work with strings, hashes, and lists, set a key to expire, and verify that data survives a Redis restart.
weight: 6
layout: learningpathall
---

## Install redis-cli on the client

After opening an SSH tunnel to Redis, connect to Redis and verify that data survives a restart.

Open a separate local terminal. Install the Redis command-line client (`redis-cli`) and verify the installation:

{{< tabpane code=true >}}
  {{< tab header="Ubuntu and Debian" language="bash">}}
sudo apt-get update
sudo apt-get install -y redis-tools
redis-cli --version
  {{< /tab >}}
  {{< tab header="macOS" language="bash">}}
brew install redis
redis-cli --version
  {{< /tab >}}
{{< /tabpane >}}

The output is similar to:

```output
redis-cli 8.x.x
```

Your client version might differ.

## Connect to the server

Connect to the local end of the SSH tunnel. Replace `<appuser-password>` with the password that you saved for `appuser`:

```bash
export SERVER_IP=127.0.0.1
export REDISCLI_AUTH='<appuser-password>'
```

Send `PING` as `appuser` to check the connection:

```bash
redis-cli -h "$SERVER_IP" --user appuser PING
```

The expected output is:

```output
PONG
```

If the connection fails, check that the SSH tunnel is still running and that `SERVER_IP` is `127.0.0.1`. On the server, confirm that Redis listens on `127.0.0.1:6379`. For `NOAUTH` or `WRONGPASS`, verify that `REDISCLI_AUTH` contains the password for `appuser`.

Keep this terminal open for the remaining client commands and benchmarks.

## Work with strings, hashes, and lists

Start with a string. Use `SET` to store a greeting and `GET` to read it back:

```bash
redis-cli -h "$SERVER_IP" --user appuser SET greeting "hello from Arm"
redis-cli -h "$SERVER_IP" --user appuser GET greeting
```

The expected output is:

```output
OK
hello from Arm
```

A hash groups related fields under one key. Use `HSET` to store a name and role in a user record, then retrieve both fields with `HGETALL`:

```bash
redis-cli -h "$SERVER_IP" --user appuser HSET user:1 name Ada role engineer
redis-cli -h "$SERVER_IP" --user appuser HGETALL user:1
```

The expected output is:

```output
2
name
Ada
role
engineer
```

The first line shows how many fields `HSET` added. The remaining lines show each field followed by its value.

Use `LPUSH` to add three jobs to the front of a list. Read the entire list with `LRANGE`:

```bash
redis-cli -h "$SERVER_IP" --user appuser LPUSH jobs build-1 build-2 build-3
redis-cli -h "$SERVER_IP" --user appuser LRANGE jobs 0 -1
```

The expected output is:

```output
3
build-3
build-2
build-1
```

The jobs appear in reverse order because `LPUSH` adds each item to the front of the list.

## Set a key to expire

You can use an expiration time to remove temporary data automatically. Set a session key to expire after 30 seconds, then check its remaining time to live (TTL):

```bash
redis-cli -h "$SERVER_IP" --user appuser SET session:42 active EX 30
redis-cli -h "$SERVER_IP" --user appuser TTL session:42
```

The output is similar to:

```output
OK
30
```

Run the `TTL` command again after a few seconds. The result shows how many seconds remain. After the key expires, `TTL` returns `-2` to indicate that the key no longer exists.

## Verify that data survives a Redis restart

When Redis starts, it replays the writes in the append-only file (AOF). On your Arm server, restart the Redis service:

```bash
sudo systemctl restart redis-server
```

Return to your client terminal. Read the greeting and the user role, then check the length of the job list:

```bash
redis-cli -h "$SERVER_IP" --user appuser GET greeting
redis-cli -h "$SERVER_IP" --user appuser HGET user:1 role
redis-cli -h "$SERVER_IP" --user appuser LLEN jobs
```

The expected output is:

```output
hello from Arm
engineer
3
```

The greeting, the role, and the list length should match the values that you saw before the restart.

## What you've accomplished and what's next

You've connected to Redis as `appuser`, worked with strings, hashes, and lists, and set a key to expire. You also verified that Redis restored your data after a restart.

Next, you'll measure latency and throughput to establish a baseline for tuning Redis on your Arm server.
