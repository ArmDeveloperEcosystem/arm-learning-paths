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

Your output should look similar to the following.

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

Your output should look similar to the following.

```output
┌─name─────────────┬─value─────┬─changed─┐
│ log_queries      │ 1         │       0 │
│ max_memory_usage │ 0         │       0 │
│ max_threads      │ auto(136) │       0 │
└──────────────────┴───────────┴─────────┘
```

On the test system, `lscpu` reported 136 cores per socket, which matched the `136` in `auto(136)`. ClickHouse chooses this value based on the CPU resources available to it, so it can vary by instance. `max_threads` is an upper limit on query-processing threads for a single query. A query may use fewer threads depending on how much work it can do in parallel.

Leave `max_threads` on `auto` for the initial measurements to establish a baseline with the default configuration. Later, the agent query benchmark sets a per-query limit of one quarter of the logical CPUs reported by `nproc`, with a minimum of one thread. It holds that limit fixed across the 1, 2, 4, and 8 client runs so you can see how concurrency affects throughput and latency. Record each later settings change as a separate benchmark configuration.

Run a small analytical query to check that ClickHouse can aggregate a generated dataset.

```bash
clickhouse-client --query "SELECT sum(number) FROM numbers_mt(10000000)"
```

The expected output is shown below. It is the sum of the integers from 0 through 9,999,999.

```output
49999995000000
```

## What you've accomplished

You installed the official Arm64 packages, started ClickHouse, recorded its version, and reviewed its configuration locations and resource settings. Next, you will create a schema for agent telemetry.
