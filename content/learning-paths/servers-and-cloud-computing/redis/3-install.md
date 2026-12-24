---
title: Install and verify Redis
description: Install Redis 8 on your Arm server from the official package repository and verify the service, version, and loaded modules.
weight: 4
layout: learningpathall
---

## Install Redis

After preparing your Arm server, install Redis. 

On your server, install the `redis` package:

```bash
sudo apt-get install -y redis
```

The package includes the Redis server and the `redis-cli` command-line client. It also includes built-in modules for search, JSON, and time series.

The package starts Redis as a `systemd` service and enables it at boot.

## Verify the installation

Check the Redis version and confirm that the service is running. Verify that the server responds to `PING`:

```bash
redis-server --version
systemctl is-active redis-server
redis-cli PING
```

The output is similar to:

```output
Redis server v=8.12.2 sha=00000000:1 malloc=jemalloc-5.3.0 bits=64 build=a496a9c7454ddd3a
active
PONG
```

Your build identifier and version number might differ. Check that the version starts with `8.`. The `active` status confirms that the service is running. `PONG` confirms that Redis responds to commands.

List the modules that Redis loaded. The `grep` commands filter the output to show only the module names:

```bash
redis-cli --raw MODULE LIST | grep -A1 "^name$" | grep -v -e "^name$" -e "^--$"
```

The output is similar to:

```output
ReJSON
vectorset
bf
search
timeseries
```

Check that the output includes `ReJSON`, `search`, and `timeseries`. These modules provide support for JSON documents, search, and time series data.

## Check where Redis listens

By default, Redis listens only on the IPv4 (`127.0.0.1`) and IPv6 (`::1`) loopback addresses. Use `ss` to check which addresses Redis listens on:

```bash
sudo ss -ltnp | grep 6379
```

The output is similar to:

```output
LISTEN 0      511        127.0.0.1:6379      0.0.0.0:*    users:(("redis-server",pid=4402,fd=20))
LISTEN 0      511            [::1]:6379         [::]:*    users:(("redis-server",pid=4402,fd=21))
```

Both entries show that Redis listens on port `6379`. Because both addresses are loopback addresses, only applications running on the server can connect to Redis.

## What you've accomplished and what's next

You've installed Redis 8 and verified that it responds to `PING`. You've checked the loaded modules and confirmed that Redis accepts only local connections.

Next, you'll configure Redis for remote access with authentication and persistence.
