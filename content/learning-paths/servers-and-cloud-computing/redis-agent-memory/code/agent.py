"""Run a release assistant command in a short-lived worker process."""

import argparse
import json
import os
from pathlib import Path
from time import perf_counter

from redis.exceptions import RedisError

from memory import connect, create_index, embed, identifier, search, vector_bytes

FIXTURES = json.loads(Path(__file__).with_name("fixtures.json").read_text())
DEFAULT_NAMESPACE = "redis-memory-lab"


def run(args):
    namespace = identifier(os.getenv("LAB_NAMESPACE", DEFAULT_NAMESPACE))
    client = connect()
    repo = FIXTURES["profiles"][args.profile]
    index = f"{namespace}:decisions"
    decision_prefix = f"{namespace}:decision:"
    trace = {"action": args.action, "repo": repo, "worker_pid": os.getpid()}

    if args.action == "init":
        try:
            create_index(client, index, decision_prefix)
        except RedisError as error:
            if str(error) != "Index already exists":
                raise
        return {**trace, "index": index}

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

    started = perf_counter()
    query_vector = embed(args.query)
    embedding_ms = (perf_counter() - started) * 1000
    hits, lookup_ms = search(
        client, index, repo, vector_bytes(query_vector),
        fields=("$.memory_id", "$.source_id", "$.answer"),
    )
    decision = None
    if hits:
        hit = hits[0]
        decision = {name: hit[f"$.{name}"] for name in ("memory_id", "source_id", "answer")}
        decision.update(memory_key=hit["key"], distance=hit["distance"])
    return {**trace, "decision": decision, "embedding_ms": embedding_ms, "lookup_ms": lookup_ms}


def positive_integer(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=FIXTURES["profiles"], default="primary")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("init")
    for action in ("save", "replace"):
        commands.add_parser(action).add_argument("decision", choices=FIXTURES["decisions"])
    handoff = commands.add_parser("handoff")
    handoff.add_argument("thread", type=identifier)
    handoff.add_argument("release_id", type=identifier)
    handoff.add_argument("check", type=identifier)
    handoff.add_argument("--ttl", type=positive_integer, default=300)
    commands.add_parser("resume").add_argument("thread", type=identifier)
    recall = commands.add_parser("recall")
    recall.add_argument("thread", type=identifier)
    recall.add_argument("query")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args)))
    except (OSError, ValueError, RedisError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
