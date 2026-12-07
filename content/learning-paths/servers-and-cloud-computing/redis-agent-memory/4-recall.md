---
title: Find an approval rule in the right repository
description: Index team approval rules in Redis with Ollama embeddings, ask a reworded question in a new conversation, and verify repository filtering.
weight: 5
layout: learningpathall
---

## Why meaning and scope both matter

Earlier, you stored a temporary handoff in a Redis hash and looked it up by exact conversation ID. Team approval rules work differently because they live across conversations. Engineers rarely ask for them by using the exact words that were originally saved.

Consider the two retrieval problems that were introduced earlier. First, the saved approval rule for `release-agent` is as follows:

```text
Release Engineering approves the AArch64 pre-release test before publication
```

The teammate checking the release asks the following question:

```text
"Who signs off on the Arm pre-release test?" 
``` 
 
Both phrases mention the pre-release test. The question includes the phrase "signs off," while the saved rule says "approves." Vector search helps Redis rank the rule by how closely it matches the meaning of the question.

When you save a rule, the Ollama `all-minilm:22m` model turns the rule text into a list of 384 numbers called an embedding. When you ask a question, the assistant uses the same model to create another embedding. Redis compares the two to rank rules by how closely they match the question.

Vector similarity alone isn't enough, though. Another repository in the same Redis index might have a nearly identical rule with a different owner. If Redis searched every vector in the index, a closer wording match from another repository would override the policy for your team. Pairing vector search with a strict repository tag filter solves both problems at once. Ollama handles different phrasing, and Redis restricts the search to the target repository.

## Understand how the assistant indexes and searches rules

You already downloaded `memory.py`, and it's in your directory. 

These two functions create the Redis Search index and run repository-filtered vector queries:

```output
def create_index(client, index, prefix, algorithm="FLAT"):
    client.execute_command(
        "FT.CREATE", index, "ON", "JSON", "PREFIX", 1, prefix, "SCHEMA",
        "$.repo", "AS", "repo", "TAG",
        "$.embedding", "AS", "embedding", "VECTOR", algorithm, 6,
        "TYPE", "FLOAT32", "DIM", DIMENSIONS, "DISTANCE_METRIC", "COSINE",
    )


def search(client, index, repo, vector, k=1, fields=()):
    # Escape hyphens for the TAG query parser after validating the identifier.
    tag = identifier(repo).replace("-", r"\-")
    query = f"(@repo:{{{tag}}})=>[KNN {k} @embedding $vector AS distance]"
    started = perf_counter()
    result = client.execute_command(
        "FT.SEARCH", index, query, "PARAMS", 2, "vector", vector,
        "SORTBY", "distance", "RETURN", 1 + len(fields), "distance", *fields,
        "LIMIT", 0, k, "DIALECT", 2,
    )
```

By default, the index covers JSON documents whose keys start with `redis-memory-lab:decision:`. Redis uses `repo` to limit the search to the selected repository, and `embedding` to rank the rules that match.

The `search` function builds a k-nearest neighbor (KNN) query. `(@repo:{...})` limits eligible matches to the selected repository. `KNN 1` asks Redis for the single closest match to the question embedding. A smaller cosine distance means that the two embeddings are more similar.

## Initialize the index and populate test data

Before testing rule lookup, create the Redis Search index and populate Redis with sample decisions from `fixtures.json`.

The `init` command creates the `redis-memory-lab:decisions` index so that Redis indexes new decision documents automatically. 

The three `save` commands then populate the test data. 

Saving `original` stores the target approval rule (`REL-237`) for `release-agent`. Saving `unrelated` adds a second `release-agent` rule (`REL-232`) about archive retention. This gives Redis two topics to distinguish within the same repository. Saving `collision` with `--profile collision` adds a competing rule (`TOOLS-119`) in `release-tools`. The text of the rule matches your upcoming question word for word.

The following table summarizes the three test rules that are stored in `fixtures.json`:

| Command | Repository | Decision ID | Stored topic |
|---|---|---|---|
| `save original` | `release-agent` | `REL-237` | Release Engineering approves the AArch64 pre-release test before publication. |
| `save unrelated` | `release-agent` | `REL-232` | Store release archives in object storage for thirty days. |
| `--profile collision save collision` | `release-tools` | `TOOLS-119` | Who signs off on the Arm pre-release test? |

Make sure that you're in `~/redis-agent-memory` with `.venv` active, then create the index and load the test rules:

```bash
python agent.py init
python agent.py save original
python agent.py save unrelated
python agent.py --profile collision save collision
```

The output is similar to:

```output
{"action": "init", "repo": "release-agent", "worker_pid": 3117, "index": "redis-memory-lab:decisions"}
{"action": "save", "repo": "release-agent", "worker_pid": 3119, "memory_id": "release-approver", "source_id": "REL-237", "topic": "Release Engineering approves the AArch64 pre-release test before publication.", "answer": "Release Engineering signs off.", "memory_key": "redis-memory-lab:decision:release-agent:release-approver"}
{"action": "save", "repo": "release-agent", "worker_pid": 3141, "memory_id": "artifact-retention", "source_id": "REL-232", "topic": "Store release archives in object storage for thirty days.", "answer": "Keep release archives for thirty days.", "memory_key": "redis-memory-lab:decision:release-agent:artifact-retention"}
{"action": "save", "repo": "release-tools", "worker_pid": 3142, "memory_id": "release-approver", "source_id": "TOOLS-119", "topic": "Who signs off on the Arm pre-release test?", "answer": "The Tools team lead signs off.", "memory_key": "redis-memory-lab:decision:release-tools:release-approver"}
```

The `init` line shows the index that Redis created. Each `save` line shows the stored rule and its `memory_key`. The two `release-approver` rules have different keys because the repository name is part of the key. `release-agent` and `release-tools` therefore never overwrite each other.

Each `save` command calls Ollama to embed the rule topic text. The command stores the full JSON document in Redis with no TTL, using the key pattern `<namespace>:decision:<repo>:<memory_id>`.

{{% notice Note %}}
`agent.py save` uses Redis `NX`, which refuses to overwrite an existing decision key. To repeat the Learning Path on the same Redis server, run `export LAB_NAMESPACE="release-lab-$(date +%s)"` to give the lab a fresh set of keys. In the same terminal, rerun the `handoff` command from [Save and resume a release handoff](/learning-paths/servers-and-cloud-computing/redis-agent-memory/3-handoff/). Then, run `init` and the three `save` commands. This keeps the handoff and approval rules in the same namespace.
{{% /notice %}}

## Ask who signs off in a new conversation

Before opening a new conversation, reopen `session-one` to check that the original handoff is still in Redis:

```bash
python agent.py resume session-one
```

The output is similar to:

```output
{"action": "resume", "repo": "release-agent", "worker_pid": 3148, "thread": "session-one", "thread_key": "redis-memory-lab:thread:release-agent:session-one", "release_id": "build-240", "pending_check": "arm64-release-test", "ttl_seconds": 1553, "fixture_status": "passed"}
```

Confirm that `pending_check` is `arm64-release-test`. If `ttl_seconds` is `-2`, rerun the `handoff` command from [Save and resume a release handoff](/learning-paths/servers-and-cloud-computing/redis-agent-memory/3-handoff/). Then, check `session-one` again.

After confirming, simulate the teammate opening a new conversation (`session-two`) and asking who signs off on the pre-release test for `release-agent`:

```bash
QUESTION='Who signs off on the Arm pre-release test?'
python agent.py recall session-two "$QUESTION"
```

The output is similar to:

```output
{"action": "recall", "repo": "release-agent", "worker_pid": 3149, "thread": "session-two", "thread_key": "redis-memory-lab:thread:release-agent:session-two", "release_id": null, "pending_check": null, "ttl_seconds": -2, "decision": {"memory_id": "release-approver", "source_id": "REL-237", "answer": "Release Engineering signs off.", "memory_key": "redis-memory-lab:decision:release-agent:release-approver", "distance": 0.445266366005}, "embedding_ms": 81.68510099994819, "lookup_ms": 1.2554550000913878}
```

In the `decision` object, check for `memory_id: "release-approver"`, `source_id: "REL-237"`, and `answer: "Release Engineering signs off."` Redis returns `REL-237` as the closest match in `release-agent`. The question uses different wording from the saved rule, and the archive retention rule (`REL-232`) ranks lower.

Notice that `session-two` has `pending_check: null` and `ttl_seconds: -2`. It accessed the shared approval rule for `release-agent` without inheriting any state from `session-one`. The temporary handoff and the searchable rule are independent by design. That separation is what was described as the two kinds of agent memory.

`memory_id` identifies the saved rule within the repository. `source_id` tells you which team decision the answer comes from. Here, `release-approver` is the rule, and `REL-237` is the decision behind it.

## Verify repository filtering and local CPU inference

The assistant gets the repository name from the profile in `fixtures.json`. The default profile selects `release-agent`, and `--profile collision` selects `release-tools`. Both commands use the same question so that you can see how changing the repository changes the answer.

Ask the same question by using the `collision` profile:

```bash
python agent.py --profile collision recall session-two "$QUESTION"
```

The output is similar to:

```output
{"action": "recall", "repo": "release-tools", "worker_pid": 3160, "thread": "session-two", "thread_key": "redis-memory-lab:thread:release-tools:session-two", "release_id": null, "pending_check": null, "ttl_seconds": -2, "decision": {"memory_id": "release-approver", "source_id": "TOOLS-119", "answer": "The Tools team lead signs off.", "memory_key": "redis-memory-lab:decision:release-tools:release-approver", "distance": 0.0}, "embedding_ms": 75.22681000000375, "lookup_ms": 1.1244469999383}
```

Compare the `decision` block from `release-tools` with the earlier `release-agent` result. This time, Redis returns `TOOLS-119` ("The Tools team lead signs off.") with a much smaller `distance`, close to `0`. This is because its stored topic matches `$QUESTION` word for word.

That smaller distance proves the value of combining embeddings with structured filtering. Without `(@repo:{release\-agent})` in the Redis query, `TOOLS-119` would've won on raw semantic similarity and given the engineer the wrong approver.

Look at `embedding_ms` and `lookup_ms` across both calls. The embedding cost is similar because the same question goes to Ollama each time. The lookup cost reflects only the Redis Search round trip within the filtered repository.

Check which processor Ollama uses to run the embedding model:

```bash
ollama ps
```

The output is similar to:

```output
NAME              ID              SIZE     PROCESSOR    CONTEXT    RUNNER      UNTIL
all-minilm:22m    1b226e2802db    49 MB    100% CPU     256        llamacpp    29 minutes from now
```

In the `ollama ps` output, confirm that `all-minilm:22m` appears. On a CPU-only server, confirm that the `PROCESSOR` column shows `100% CPU`. Ollama generates the embedding, and Redis performs the vector search on the same Arm server.

## What you've accomplished and what's next

You've created a Redis Search vector index and stored approval rules across two repositories using local Ollama embeddings. You confirmed that a reworded question in `session-two` recovers `REL-237` without inheriting the `session-one` handoff. You also confirmed that repository filtering blocks a closer match from `release-tools`.

Next, you'll replace the approval rule in place when team ownership changes. You'll watch the `session-one` handoff expire while the updated rule survives, and run an automated replay of the entire workflow.
