---
title: Understand the Redis deployment
description: Identify the server and client roles and how SSH tunneling, authentication, and restricted permissions protect your Redis deployment on Arm.
aliases:
    - /learning-paths/servers-and-cloud-computing/redis/install_redis/
weight: 2
layout: learningpathall
---

## What Redis is

Redis is an open-source, in-memory data store. Applications use Redis as a cache, session store, message broker, or database. It supports data types such as strings, hashes, lists, and sorted sets. Redis keeps its working data in memory, so reads and writes typically finish in less than a millisecond.

## Server and client setup

You'll use two machines:

| Machine | Role |
|---|---|
| Server | An Arm-based cloud instance or on-premises Arm server running Ubuntu 26.04 and Redis 8 |
| Client | Your local Linux or macOS system that connects to Redis and runs benchmarks |

On the server, you'll check the hardware and install Redis from the official Redis package repository. Redis listens only on loopback addresses. Configure it to require authentication and save data to disk so that your data survives a restart.

From the client, you'll connect with `redis-cli` and try several Redis data types. You'll confirm that your data survives a server restart. You'll finish by measuring baseline latency and throughput with `redis-cli` and `memtier_benchmark`. Use these results as a baseline for the Learning Path [Tune Redis performance on Arm](/learning-paths/servers-and-cloud-computing/redis_tune/) to measure the impact of tuning.

## How Redis access is secured

Redis is designed to run on a trusted network and doesn't encrypt connections by default. Exposing an unprotected Redis server to the internet puts your data at risk of unauthorized access or deletion.

Your deployment uses three layers of protection:

- Network access: A Secure Shell (SSH) tunnel forwards connections from your client to Redis on the server. Keep port `6379` closed to inbound network traffic.
- Authentication: You disable the built-in `default` user and create two password-protected users, `admin` and `appuser`.
- Restricted permissions: The `appuser` account can't run commands that Redis classifies as dangerous, such as `CONFIG` and `FLUSHALL`.

SSH encrypts the traffic between your client and the Arm server. Redis itself uses an unencrypted connection over loopback. For more information, see the [Redis security documentation](https://redis.io/docs/latest/operate/oss_and_stack/management/security/).

## What you've learned and what's next

You've learned what the Redis deployment looks like and how the three security layers protect it.

Next, you'll verify the Arm architecture and kernel page size of your server, then add the official Redis package repository.
