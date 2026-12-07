---
title: Understand agent state and memory with Redis
description: Understand why short-lived AI agents need separate temporary state and repository-scoped memory, and how Redis and Ollama support both on an Arm server.
weight: 2
layout: learningpathall
---

## Why AI agents need external memory

When you use an AI agent in a single interactive session, the conversation stays in memory. Handling state for such sessions is easier. Building an agent for engineering workflows is different. Production agents often run as short-lived command-line tools, background workers, or container jobs that handle one step and exit.

When a process exits, anything kept only in Python variables disappears. Without external storage, the next engineer or automated job starts blind with no record of the pending task.

Adding a database alone doesn't solve the problem. Not every piece of agent state should live for the same amount of time. A pending check for one build belongs to that conversation. It should expire automatically so that old tasks don't clutter future work. Team policies are different because they need to stay available across conversations long after the original task ends.

Separating state by lifetime handles storage, but retrieving the right record is a different problem. Developers rarely phrase a question the same way that a rule was originally written, so exact keyword lookup misses valid answers. Vector search matches meaning across different wording. However, similarity isn't enough when two repositories have nearly identical policies with different owners. Filter the search by repository so that the assistant considers only the rules of that team. When the approver changes, replace the saved rule so that future lookups use the current decision.

## Two kinds of agent memory

To handle both kinds of memory on one Arm Linux server, you can pair Redis with a local embedding model that's served by Ollama.

The assistant stores temporary handoff state in a Redis hash and uses the conversation ID to retrieve it. The hash has a time to live (TTL). When the TTL runs out, Redis deletes the handoff. Reopening the original conversation no longer brings back the old task.

Shared team rules fit better as JSON documents that are indexed by Redis Search. When you save a rule, Ollama converts its text into a numeric vector by using the `all-minilm:22m` model running on the CPU. Redis stores that vector alongside fields such as the repository name and decision ID. When you ask a reworded question in a later run, Ollama embeds the query. Redis finds the closest vector within that repository tag.

The two memory patterns compare as follows:

| Memory type | Stored in Redis as | Lifetime | Lookup method |
|---|---|---|---|
| Temporary handoff | Key-value fields (Redis hash) | Expires automatically (TTL) | Exact conversation ID |
| Team approval rule | JSON document with vector | Kept until replaced | Meaning match within the project repository |

The `handoff` and `resume` commands show which conversation the assistant saved or reopened. The `recall` command shows which approval rule it found and the decision ID behind the answer.

## The example scenario

You'll run a Python release assistant on an Ubuntu 24.04 Arm server and test it across independent process runs. First, you'll save a pending pre-release test for `build-240` in one conversation. You'll reopen it from a fresh process and confirm that the handoff survived.

Next, you'll start a new conversation by using different phrasing than the saved rule. You'll confirm that Redis returns the rule for your target repository even when another repository holds a closer phrase match. 

Finally, you'll replace the approval rule in place and let the original handoff expire. You'll verify that the updated rule remains searchable. 

## What you've learned and what's next

You've learned why short-lived AI agents separate expiring task state from repository-scoped rules. You also learned how Redis and Ollama support two memory patterns on one Arm server.

Next, you'll install and verify Redis, Ollama, and the Python environment on your Ubuntu 24.04 Arm server.
