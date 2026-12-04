---
title: Save and resume a release handoff
description: Download the Python release assistant, save a temporary handoff in a Redis hash with a TTL, and resume it in a new process.
weight: 4
layout: learningpathall
---

## Hand off a pending release test

This scenario simulates a distributed team preparing `build-240` for release while waiting for the `arm64-release-test` result. One engineer finishes their workday before the test completes, and a teammate in another time zone takes over.

You'll use `agent.py`, a Python command-line agent that implements the memory layer for release workflows. Each time you run `agent.py`, it performs one action, such as saving or resuming a handoff, and prints the result as JSON.

You'll play the role of both engineers. To simulate the first engineer wrapping up, you run `agent.py` to save `build-240` and `arm64-release-test` in Redis with conversation ID `session-one`. That process exits. 

To simulate the second engineer coming online in another time zone, you start a new `agent.py` process to reopen `session-one`. The agent recovers the pending check from Redis and reads the simulated test result from `fixtures.json`.

## Download the release assistant files

Move into the working directory you created earlier and activate the Python virtual environment if it isn't already active:

```bash
cd ~/redis-agent-memory
source .venv/bin/activate
```

Download all five files for the Learning Path in one step:

```bash
BASE_URL=https://learn.arm.com/learning-paths/servers-and-cloud-computing/redis-agent-memory/code
for FILE in fixtures.json memory.py agent.py replay.py bench_recall.py; do
  curl -fsSL "$BASE_URL/$FILE" -o "$FILE" || break
done
ls -1
```

Confirm that all five files are present in your directory. Each file plays a specific role:

| File | Role |
|---|---|
| `fixtures.json` | Sample repository names, build status, and approval rules |
| `memory.py` | Shared helpers for Redis connections, Ollama embeddings, and vector search |
| `agent.py` | Short-lived CLI assistant with `handoff`, `resume`, `init`, `save`, `replace`, and `recall` commands |
| `replay.py` | Automated end-to-end check that runs each step in a separate subprocess |
| `bench_recall.py` | Optional benchmark comparing Ollama embedding latency with Redis vector search |

## Understand how the assistant stores a handoff

Every time you run `python agent.py <command>`, a new process starts, performs one action, prints a JSON trace, and exits. Each command represents one step an agent would take in a real workflow. This design is intentional: by keeping each run stateless, the assistant relies entirely on Redis to carry information forward rather than holding it in memory between steps.

For temporary conversation state, `agent.py` builds a Redis hash key using the pattern `<namespace>:thread:<repo>:<thread>`. By default, `agent.py` prefixes keys with the `redis-memory-lab` namespace and uses the `primary` profile from `fixtures.json`, which maps to the `release-agent` repository.

For this handoff, the Redis key is `redis-memory-lab:thread:release-agent:session-one`. The key identifies the repository and conversation, so the next run can look up that exact handoff. The hash at that key holds two fields, `release_id` and `pending_check`. Redis expires the entire hash when the handoff window ends.

`agent.py` is already in your directory. This section of the file shows how saving and resuming a handoff works:

```output
key = f"{namespace}:thread:{repo}:{args.thread}"
trace.update(thread=args.thread, thread_key=key)
if args.action == "handoff":
    with client.pipeline() as pipe:
        pipe.hset(key, mapping={"release_id": args.release_id, "pending_check": args.check})
        pipe.expire(key, args.ttl)
        pipe.ttl(key)
        _, _, ttl = pipe.execute()
    return {**trace, "release_id": args.release_id, "pending_check": args.check, "ttl_seconds": ttl}

with client.pipeline() as pipe:
    pipe.hgetall(key)
    pipe.ttl(key)
    state, ttl = pipe.execute()
state = {name.decode(): value.decode() for name, value in state.items()}
trace.update(
    release_id=state.get("release_id"),
    pending_check=state.get("pending_check"),
    ttl_seconds=ttl,
)
if args.action == "resume":
    status = FIXTURES["build_status"].get(repo, {}).get(trace["release_id"], {})
    return {**trace, "fixture_status": status.get(trace["pending_check"])}
```

`HSET` saves the build ID and pending check in the hash, `EXPIRE` sets when Redis will delete the hash, and `TTL` reports how many seconds remain.

The pipeline sends these commands to Redis in one round trip. By default, `redis-py` runs them as a transaction, so another client can't interrupt the sequence.

When you later run `resume`, `agent.py` reads the hash with `HGETALL` and checks the remaining `TTL` without resetting the expiration clock. It then looks up the build and check status in `fixtures.json`, simulating a build-system status lookup.

## Save the pending handoff

The `handoff` command takes a conversation ID, a release ID, a check name, and an optional TTL in seconds:

```output
python agent.py handoff <thread> <release_id> <check> [--ttl seconds]
```

This is the command signature for reference, not a command to run. 

Save the pending `arm64-release-test` check for `build-240` in the `session-one` conversation with an 1800-second (30-minute) TTL:

```bash
python agent.py handoff session-one build-240 arm64-release-test --ttl 1800
```

The output is similar to:

```output
{"action": "handoff", "repo": "release-agent", "worker_pid": 3107, "thread": "session-one", "thread_key": "redis-memory-lab:thread:release-agent:session-one", "release_id": "build-240", "pending_check": "arm64-release-test", "ttl_seconds": 1800}
```

Check the JSON output and note the `worker_pid` value. You should see `thread_key` set to `redis-memory-lab:thread:release-agent:session-one`, `release_id` set to `build-240`, `pending_check` set to `arm64-release-test`, and `ttl_seconds` at `1800`.

Inspect the same key directly in Redis to see the stored hash fields and live countdown:

```bash
redis-cli HGETALL redis-memory-lab:thread:release-agent:session-one
redis-cli TTL redis-memory-lab:thread:release-agent:session-one
```

The output is similar to:

```output
1) "release_id"
2) "build-240"
3) "pending_check"
4) "arm64-release-test"
(integer) 1750
```

`HGETALL` returns the `release_id` and `pending_check` pairs, and `TTL` shows the remaining seconds before Redis deletes the key automatically. Your `TTL` value is lower than `1800` by the number of seconds that passed since you saved the handoff.

This countdown is the key property. When it reaches zero, Redis deletes the hash automatically. The handoff belongs to this build window, not to future ones, so it can't accidentally surface in tomorrow's work.

## Resume the handoff in a new process

{{% notice Note %}}
The handoff expires 30 minutes after you save it. Running `resume` doesn't reset the timer. If `resume` reports `ttl_seconds: -2` (Redis's way of reporting that a key no longer exists), run the `handoff` command again, then retry `resume`.
{{% /notice %}}

Simulate a teammate in another time zone taking over by starting a fresh run of the assistant and reopening `session-one`:

```bash
python agent.py resume session-one
```

The output is similar to:

```output
{"action": "resume", "repo": "release-agent", "worker_pid": 3116, "thread": "session-one", "thread_key": "redis-memory-lab:thread:release-agent:session-one", "release_id": "build-240", "pending_check": "arm64-release-test", "ttl_seconds": 1692, "fixture_status": "passed"}
```

The new `worker_pid` shows that a different process handled `resume`. The matching `thread_key`, `release_id`, and `pending_check` show that it recovered the same handoff from Redis. The assistant then used the build ID and check name to look up `passed` in `fixtures.json`. The remaining `ttl_seconds` shows that the original countdown is still running.

That difference in `worker_pid` with identical state is what Redis-backed memory looks like in practice. The second process had no knowledge of the first. It asked Redis, got the answer, and picked up exactly where the handoff left off.

Keep this `session-one` handoff in Redis as you move forward. You'll confirm later that a separate conversation doesn't inherit it and watch it expire.

## What you've accomplished and what's next

You've downloaded the release assistant scripts, saved a temporary handoff in a Redis hash with a TTL, inspected the live key with `redis-cli`, and resumed the work from a new Python process.

Next, you'll create a Redis vector index, save team approval rules for two repositories, and look up who signs off on the pre-release test from a new conversation.
