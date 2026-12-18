---
title: Install and inspect ClickHouse
description: Install the official 64-bit Arm ClickHouse packages and inspect the server configuration used for the workload.
weight: 4
layout: learningpathall
---

## Install ClickHouse

After preparing your system and capturing its configuration, install the official 64-bit Arm packages on your Ubuntu system. Then, verify that ClickHouse answers queries. Review the default settings that you'll use for the initial measurements.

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

The expected output is:

```output
active
26.11.13.2
```

The ClickHouse version number depends on the stable repository when you run the command.

Save the exact package and server versions with your benchmark results:

```bash
{
  dpkg-query -W 'clickhouse-*'
  clickhouse-client --query "SELECT version()"
} | tee ~/clickhouse-agent-lab/results/clickhouse-version.txt
```

## Inspect the default configuration

The package stores the main server configuration in `/etc/clickhouse-server/config.xml`. Add server overrides under `config.d` and user or profile overrides under `users.d` rather than editing the main files.

List the configuration directories and the main storage paths:

```bash
sudo ls -la /etc/clickhouse-server/config.d /etc/clickhouse-server/users.d
sudo du -sh /var/lib/clickhouse
sudo ls -ld /var/log/clickhouse-server
```

Inspect the query-level thread and memory settings that are selected for the current session:

```bash
clickhouse-client --query "
SELECT name, value, changed
FROM system.settings
WHERE name IN ('max_threads', 'max_memory_usage', 'log_queries')
ORDER BY name
FORMAT PrettyCompact"
```

The output is similar to:

```output
┌─name─────────────┬─value─────┬─changed─┐
│ log_queries      │ 1         │       0 │
│ max_memory_usage │ 0         │       0 │
│ max_threads      │ auto(136) │       0 │
└──────────────────┴───────────┴─────────┘
```

Keep `max_threads` on `auto` for the initial baseline with the default ClickHouse configuration. On the test system, ClickHouse reported `auto(136)`, which matched the 136 cores per socket reported by `lscpu`. The automatic limit depends on the CPU resources that are available to ClickHouse and can vary by instance.

`max_threads` sets a ceiling on how many threads a single query can use for processing. ClickHouse can run queries with only a fraction of the available CPU resources. How many threads a query uses depends on how much work it can do in parallel.

Later, the agent query benchmark overrides `max_threads` for its own queries. It uses one quarter of the logical CPUs reported by `nproc`, with a minimum of one thread. Keeping that limit fixed across the four concurrency runs lets you see how adding clients affects throughput and latency. Record any later change to the limit as a separate benchmark configuration.

Run a small analytical query to check that ClickHouse can aggregate a generated dataset:

```bash
clickhouse-client --query "SELECT sum(number) FROM numbers_mt(10000000)"
```

The expected output is: 

```output
49999995000000
```

It's the sum of the integers from 0 through 9,999,999.

## What you've accomplished and what's next

You've installed the official 64-bit Arm packages and started ClickHouse. You've recorded its version and reviewed its configuration locations and resource settings.

Next, you'll create a schema for agent telemetry.
