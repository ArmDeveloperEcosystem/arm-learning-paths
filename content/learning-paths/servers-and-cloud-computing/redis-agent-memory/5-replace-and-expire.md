---
title: Update a rule and watch the handoff expire
description: Replace an approval rule in place in Redis, verify that it survives after the temporary handoff expires, and run an automated end-to-end replay.
weight: 6
layout: learningpathall
---

## Why updates and expiration need different rules

Team ownership changes over time. Earlier, you saw why updating agent memory needs care. If an assistant appends a new approval rule alongside the old one, both records stay in the vector index. Future searches can return the outdated approver or alternate between old and new guidance.

At the same time, the temporary `session-one` handoff belongs only to `build-240`. When its expiration window closes, Redis should remove that hash automatically while leaving the team approval rules intact for future releases.

## Understand how the assistant replaces a rule in place

You already downloaded `agent.py` into your working directory. The following section of the file handles both `save` and `replace`:

```python
if args.action in ("save", "replace"):
    fixture = FIXTURES["decisions"][args.decision]
    if fixture["profile"] != args.profile:
        raise ValueError(f"Decision {args.decision} belongs to the {fixture['profile']} profile")
    record = {name: fixture[name] for name in ("memory_id", "source_id", "topic", "answer")}
    key = f"{decision_prefix}{repo}:{record['memory_id']}"
    condition = "NX" if args.action == "save" else "XX"
    written = client.json().set(
        key, "$", {**record, "repo": repo, "embedding": embed(record["topic"])},
        nx=condition == "NX", xx=condition == "XX",
    )
    if not written:
        hint = "use replace" if condition == "NX" else "save the original first"
        raise ValueError(f"{key} rejected {args.action}: {hint}")
    return {**trace, **record, "memory_key": key}
```

Both commands build the exact same Redis key from `<namespace>:decision:<repo>:<memory_id>`. The difference is the Redis write flag. `save` sets `nx=True`, which creates the key only if it doesn't already exist. `replace` sets `xx=True`, which updates the key only if it already exists.

Reusing the same `memory_key` prevents stale duplicates from accumulating in the index. With the default namespace, the key is `redis-memory-lab:decision:release-agent:release-approver`. When `replace` overwrites the JSON document with the new text and embedding, Redis Search updates the index automatically so that `REL-237` is gone immediately.

## Replace the approval rule

Suppose approval ownership for `release-agent` moves from Release Engineering (`REL-237`) to the Platform QA lead (`REL-241`). Make sure that you're in `~/redis-agent-memory` with `.venv` active. If you set `LAB_NAMESPACE`, keep using that value. Replace the saved rule:

```bash
python agent.py replace replacement
```

The output is similar to:

```output
{"action": "replace", "repo": "release-agent", "worker_pid": 3173, "memory_id": "release-approver", "source_id": "REL-241", "topic": "The Platform QA lead approves the AArch64 pre-release test before publication.", "answer": "The Platform QA lead signs off.", "memory_key": "redis-memory-lab:decision:release-agent:release-approver"}
```

Confirm that `memory_key` matches `decision.memory_key` from the earlier `REL-237` lookup. The key stays the same, while `source_id` changes to `REL-241`. The `answer` is now `"The Platform QA lead signs off."`

Ask the same question again in `session-two` to verify that vector search returns the updated decision:

```bash
QUESTION='Who signs off on the Arm pre-release test?'
python agent.py recall session-two "$QUESTION"
```

The output is similar to:

```output
{"action": "recall", "repo": "release-agent", "worker_pid": 3174, "thread": "session-two", "thread_key": "redis-memory-lab:thread:release-agent:session-two", "release_id": null, "pending_check": null, "ttl_seconds": -2, "decision": {"memory_id": "release-approver", "source_id": "REL-241", "answer": "The Platform QA lead signs off.", "memory_key": "redis-memory-lab:decision:release-agent:release-approver", "distance": 0.505403220654}, "embedding_ms": 68.24995400006628, "lookup_ms": 0.4917599999316735}
```

Check that `decision.memory_key` matches the original key. The new `decision.source_id` value of `REL-241` and the answer naming the Platform QA lead show that the search now returns the updated rule from that same key.

## Watch the handoff expire while the rule survives

Instead of waiting out the full 30-minute TTL on `session-one`, shorten its expiration to five seconds. Wait until Redis deletes the key:

```bash
THREAD_KEY="${LAB_NAMESPACE:-redis-memory-lab}:thread:release-agent:session-one"
redis-cli EXPIRE "$THREAD_KEY" 5
for attempt in {1..15}; do
  ttl=$(redis-cli TTL "$THREAD_KEY") || break
  printf '%s\n' "$ttl"
  [ "$ttl" = "-2" ] && break
  sleep 1
done
```

`redis-cli EXPIRE` prints `1` when it updates an active key. If it prints `0`, `session-one` has already expired. To see the countdown, rerun the `handoff` command from [Save and resume a release handoff](/learning-paths/servers-and-cloud-computing/redis-agent-memory/3-handoff/). Then, run this block again. The loop prints the remaining seconds every second. A final `-2` confirms that the key is gone.

Now, try resuming `session-one`. Then, ask the approval question again in `session-two`:

```bash
python agent.py resume session-one
python agent.py recall session-two "$QUESTION"
```

The output is similar to:

```output
{"action": "resume", "repo": "release-agent", "worker_pid": 3188, "thread": "session-one", "thread_key": "redis-memory-lab:thread:release-agent:session-one", "release_id": null, "pending_check": null, "ttl_seconds": -2, "fixture_status": null}
{"action": "recall", "repo": "release-agent", "worker_pid": 3189, "thread": "session-two", "thread_key": "redis-memory-lab:thread:release-agent:session-two", "release_id": null, "pending_check": null, "ttl_seconds": -2, "decision": {"memory_id": "release-approver", "source_id": "REL-241", "answer": "The Platform QA lead signs off.", "memory_key": "redis-memory-lab:decision:release-agent:release-approver", "distance": 0.505403220654}, "embedding_ms": 78.10674400002426, "lookup_ms": 1.4899499999501131}
```

Compare the two traces. In the `resume` output, `release_id`, `pending_check`, and `fixture_status` are all `null`, and `ttl_seconds` is `-2`. The temporary handoff expired cleanly. In the `recall` output, Redis still returns `REL-241` and the Platform QA lead. This is because approval rules have no time to live (TTL) and live independently of individual conversations.

## Verify the full lifecycle with the automated replay

You can verify every behavior from the Learning Path in one automated run with `replay.py`. Rather than touching your keys, `replay.py` generates a fresh random namespace (`replay-<id>`). It saves the handoff with a 15-second TTL and launches a separate Python subprocess for every command. `replay.py` checks that worker PIDs change, `session-two` stays isolated from `session-one`, and `release-tools` has a closer raw distance than `release-agent`. It then confirms that `replace` preserves the exact `memory_key` and `REL-241` remains searchable after `session-one` expires.

Run the replay script:

```bash
python replay.py
```

The output is similar to:

```output
Namespace: replay-b083fd3ddb13
{"action": "init", "repo": "release-agent", "worker_pid": 3194, "index": "replay-b083fd3ddb13:decisions"}
{"action": "save", "repo": "release-agent", "worker_pid": 3195, "memory_id": "release-approver", "source_id": "REL-237", "topic": "Release Engineering approves the AArch64 pre-release test before publication.", "answer": "Release Engineering signs off.", "memory_key": "replay-b083fd3ddb13:decision:release-agent:release-approver"}
...
{"action": "resume", "repo": "release-agent", "worker_pid": 3229, "thread": "session-one", "thread_key": "replay-b083fd3ddb13:thread:release-agent:session-one", "release_id": null, "pending_check": null, "ttl_seconds": -2, "fixture_status": null}
{"action": "recall", "repo": "release-agent", "worker_pid": 3230, "thread": "session-two", "thread_key": "replay-b083fd3ddb13:thread:release-agent:session-two", "release_id": null, "pending_check": null, "ttl_seconds": -2, "decision": {"memory_id": "release-approver", "source_id": "REL-241", "answer": "The Platform QA lead signs off.", "memory_key": "replay-b083fd3ddb13:decision:release-agent:release-approver", "distance": 0.505403220654}, "embedding_ms": 20.10287000007338, "lookup_ms": 0.47260199994525465}
PASS: worker handoff, filtered recall, in-place replacement, and thread expiry
```

The handoff expires 15 seconds after the replay saves it. The full run also includes loading the sample rules and running the checks. A successful run ends with `PASS: worker handoff, filtered recall, in-place replacement, and thread expiry`.

## Clean up resources

If you want to explore performance, skip cleanup and complete the [optional benchmark](/learning-paths/servers-and-cloud-computing/redis-agent-memory/6-benchmark/). The benchmark measures how long Ollama takes to create embeddings and how quickly Redis searches them on your Arm server.

When you're finished with the Learning Path, leave the Python virtual environment and stop Ollama.

```bash
deactivate
sudo systemctl stop ollama
```

If you installed the packaged Redis service, stop it with `systemctl`.

```bash
sudo systemctl stop redis-server
```

If you built Redis from source on a system with 64 KB pages, save the database and stop the standalone server.

```bash
~/redis-build/redis-8.12.2/src/redis-cli shutdown save
```

The installed packages, downloaded `all-minilm:22m` model, and Python scripts stay on disk. You can reuse them if you want to restart the services and repeat any step later. If you created a cloud virtual machine for the Learning Path, stop or delete it when finished to avoid ongoing charges.

## What you've accomplished and what's next

You've replaced an approval rule in place without leaving stale records behind. You've confirmed that it remains searchable after the `session-one` handoff expires. You've also verified the entire multi-process lifecycle end to end with `replay.py`.

You can extend the Learning Path to add persistent state and searchable memory to AI agents for your use cases on Arm.