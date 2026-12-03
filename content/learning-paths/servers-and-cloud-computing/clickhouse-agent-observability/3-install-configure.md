---
title: Install and inspect ClickHouse
description: Install the official Arm64 ClickHouse packages and inspect the server configuration used for the workload.
weight: 4
layout: learningpathall
---

## Install and inspect ClickHouse

Add the official ClickHouse signing key and stable APT repository:

```bash
curl -fsSL https://packages.clickhouse.com/rpm/lts/repodata/repomd.xml.key \
  | sudo gpg --dearmor -o /usr/share/keyrings/clickhouse-keyring.gpg

AGI_DEB_ARCH=$(dpkg --print-architecture)
echo "deb [signed-by=/usr/share/keyrings/clickhouse-keyring.gpg arch=${AGI_DEB_ARCH}] https://packages.clickhouse.com/deb stable main" \
  | sudo tee /etc/apt/sources.list.d/clickhouse.list
sudo apt-get update
```

Install the ClickHouse server and client without an interactive password prompt:

```bash
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y clickhouse-server clickhouse-client
sudo systemctl enable --now clickhouse-server
```

Check the service and query the server version:

```bash
systemctl is-active clickhouse-server
clickhouse-client --query "SELECT version()"
```

The service check should return `active`. The version number depends on the stable repository when you run the command.

Save the exact package and server versions with your benchmark results:

```bash
{
  dpkg-query -W 'clickhouse-*'
  clickhouse-client --query "SELECT version()"
} | tee ~/clickhouse-agent-lab/results/clickhouse-version.txt
```

### Inspect the default configuration

The package stores the main server configuration in `/etc/clickhouse-server/config.xml`. Add server overrides under `config.d` and user or profile overrides under `users.d` rather than editing the main files.

List the configuration directories and the main storage paths:

```bash
sudo ls -la /etc/clickhouse-server/config.d /etc/clickhouse-server/users.d
sudo du -sh /var/lib/clickhouse
sudo ls -ld /var/log/clickhouse-server
```

Inspect the query-level thread and memory settings selected for the current session:

```bash
clickhouse-client --query "
SELECT name, value, changed
FROM system.settings
WHERE name IN ('max_threads', 'max_memory_usage', 'log_queries')
ORDER BY name
FORMAT PrettyCompact"
```

Keep the default settings for the initial measurements. ClickHouse derives several defaults from available hardware, and an untuned run gives you a useful baseline. Record every later change as a separate benchmark configuration.

Run a small analytical query to confirm that the server uses multiple threads correctly:

```bash
clickhouse-client --query "SELECT sum(number) FROM numbers_mt(10000000)"
```

## What you've accomplished

You installed the official Arm64 packages, started ClickHouse, recorded its version, and reviewed its configuration locations and resource settings. Next, you will create a schema for agent telemetry.
