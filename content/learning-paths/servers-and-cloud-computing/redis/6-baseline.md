---
title: Measure baseline latency and throughput
description: Measure latency and throughput on your Arm server with redis-cli and memtier_benchmark to compare Redis performance before and after tuning.
weight: 7
layout: learningpathall
---

## Record a baseline before tuning Redis

After connecting to Redis, record a baseline latency and throughput. 

Start by measuring delays on the Arm server itself. Then, measure how long a Redis request takes from your client and how many operations Redis handles per second under load.

Save the output of each test with the server model or instance type, kernel version, and Redis version. Record the client location and SSH tunnel settings so that you can repeat the tests under the same conditions.

## Measure intrinsic latency on the server

Intrinsic latency reflects delays on the server, such as pauses when the operating system schedules another process. On your Arm server, run the following test for 10 seconds. The test measures delays in a loop without connecting to Redis:

```bash
redis-cli --intrinsic-latency 10
```

The output is similar to:

```output
Max latency so far: 2 microseconds.
Max latency so far: 3 microseconds.
Max latency so far: 4 microseconds.
Max latency so far: 13 microseconds.
Max latency so far: 18 microseconds.
Max latency so far: 72 microseconds.
Max latency so far: 191 microseconds.
Max latency so far: 397 microseconds.

10027130 total runs (avg latency: 0.9973 microseconds / 997.29 nanoseconds per run).
Worst run took 398x longer than the average latency.
```

In this example, the average latency is about 1 microsecond, and the maximum latency is 397 microseconds. The slowest iteration took 398 times as long as the average iteration. Other workloads or the hypervisor can cause these pauses even when Redis is idle.

## Measure round-trip latency from the client

Keep the SSH tunnel open. Use the client terminal where you set `SERVER_IP` and `REDISCLI_AUTH` for `appuser`. The `--latency` option sends repeated `PING` requests to Redis and measures how long each response takes:

```bash
redis-cli -h "$SERVER_IP" --user appuser --latency
```

The output is similar to:

```output
min: 127.091, max: 172.823, avg: 133.072 (58 samples)
```
Press **Ctrl+C** after about 10 seconds to stop the test.

In this example, the average round-trip time is 133 milliseconds. The slowest response takes about 173 milliseconds. These measurements include network latency, Redis processing time, and any overhead from SSH tunneling. Your results depend on the network path between your client and server.

## Install memtier_benchmark on the client

Use `memtier_benchmark` to simulate multiple clients reading and writing data at the same time. The tool reports throughput and latency under load.

On your local machine, install `memtier_benchmark` and check its version:

{{< tabpane code=true >}}
  {{< tab header="Ubuntu and Debian" language="bash">}}
sudo apt-get update
sudo apt-get install -y lsb-release curl gpg
curl -fsSL https://packages.redis.io/keys/deb | sudo gpg --dearmor --yes -o /usr/share/keyrings/redis-archive-keyring.gpg
sudo chmod 644 /usr/share/keyrings/redis-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list
sudo apt-get update
sudo apt-get install -y memtier-benchmark
memtier_benchmark --version
  {{< /tab >}}
  {{< tab header="macOS" language="bash">}}
brew install memtier_benchmark
memtier_benchmark --version
  {{< /tab >}}
{{< /tabpane >}}

The first line of the output is similar to:

```output
memtier_benchmark v=2.6.2 sha=00000000:0 bits=64 libevent=2.1.13-stable openssl=OpenSSL 4.1.1 1 Dec 2026 prometheus=yes
```

## Create a temporary benchmark user

The benchmark command passes a password on the command line. This is where other users on the client machine might see it in the process list. Use a temporary Redis account and delete it after the test.

Use an isolated test server and reserve the `memtier-` key prefix for this benchmark. The `bench` account can run `GET` and `SET` only on keys with that prefix. The `reset` rule clears any previous permissions and passwords for this account.

On the server, check that `ADMIN_PW` still contains the saved `admin` password. Use the `admin` account to create the temporary `bench` user:

```bash
export REDISCLI_AUTH="$ADMIN_PW"
BENCH_PW=$(openssl rand -base64 18 | tr -d '/+=')
redis-cli --user admin ACL SETUSER bench reset on ">$BENCH_PW" "~memtier-*" +get +set
echo "$BENCH_PW"
```

The expected output from `ACL SETUSER` is:

```output
OK
```

The final `echo` command prints the temporary password. Copy it to your client for the next step.

Before you start the benchmark, use `ACL DRYRUN` on the server to check permissions without running the commands:

```bash
redis-cli --user admin ACL DRYRUN bench SET memtier-1 test
redis-cli --user admin ACL DRYRUN bench GET memtier-1
redis-cli --user admin ACL DRYRUN bench GET greeting
redis-cli --user admin ACL DRYRUN bench FLUSHALL
```

The first two checks should return `OK`. Redis should deny access to `greeting` and reject `FLUSHALL`. If either of the last two checks returns `OK`, review the permissions before continuing.

## Measure throughput under a mixed workload

Populate the key range before you measure throughput so that read requests find existing values.

The `--pipeline 50` option lets each client send up to 50 writes before waiting for replies. This reduces the impact of network latency when loading the data. Wait for the command to finish before running the mixed workload.

On the client, replace `<bench-password>` with the temporary password and write 100,000 keys with 256-byte values:

```bash
BENCH_PW='<bench-password>'
memtier_benchmark -h "$SERVER_IP" -a bench:"$BENCH_PW" \
    --threads 2 --clients 10 --ratio 1:0 --data-size 256 \
    --key-pattern P:P --key-maximum 100000 -n allkeys \
    --pipeline 50 --hide-histogram
```

Run the benchmark for 30 seconds. The `--ratio 1:10` option specifies one write for every 10 reads. The `R:R` pattern selects keys at random for both operations:

```bash
memtier_benchmark -h "$SERVER_IP" -a bench:"$BENCH_PW" \
    --threads 2 --clients 25 --ratio 1:10 --data-size 256 \
    --key-pattern R:R --key-maximum 100000 --test-time 30 --hide-histogram
```

The output includes a summary table similar to:

```output
Type         Ops/sec     Hits/sec   Misses/sec    Avg. Latency     p50 Latency     p99 Latency   p99.9 Latency       KB/sec
Sets           34.91          ---          ---       133.95602       133.11900       157.69500       165.88700        10.29
Gets          338.33       338.33         0.00       132.80242       132.09500       164.86300       174.07900        98.10
Waits           0.00          ---          ---             ---             ---             ---             ---          ---
Totals        373.24       338.33         0.00       132.91032       132.09500       164.86300       173.05500       108.39
```

Check `Misses/sec` in the `Gets` row. A value of `0.00` means the reads found the keys that you populated.

In the `Totals` row, record `Ops/sec` for throughput and `p99 Latency` for the 99th percentile of response times. In this example, Redis handled about 373 operations per second, and 99% of requests finished within 165 milliseconds.

The average latency of 133 milliseconds closely matches the round-trip time that you measured earlier. This suggests that network latency is the main factor limiting throughput in this test.

To reduce the impact of internet latency, use a second instance in the same virtual private cloud (VPC) as the Redis server. Open the SSH tunnel from that instance to the Redis server.

For a fair comparison, keep the client location, network path, and workload the same before and after tuning. Change one Redis setting at a time.

## Remove the benchmark user

Return to the server terminal where you set `REDISCLI_AUTH` for `admin`. Delete the temporary `bench` account:

```bash
redis-cli --user admin ACL DELUSER bench
```

Redis returns the number of users that it deleted. The expected output is:

```output
(integer) 1
```

When you finish testing, close the tunnel by typing `exit` in the SSH session that you opened with `-L`.

## What you've accomplished 

You've measured intrinsic latency on your Arm server, round-trip latency from your client, and throughput under a mixed workload.

Use your saved results to compare performance before and after each change in [Tune Redis performance on Arm](/learning-paths/servers-and-cloud-computing/redis_tune/).
