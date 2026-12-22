"""Measure single-client Redis KNN and Ollama embedding latency separately."""

import argparse
import json
import os
import platform
from time import monotonic, perf_counter, sleep
from uuid import uuid4

import numpy as np

from agent import positive_integer
from memory import DIMENSIONS, MODEL, connect, create_index, embed, info_fields, search

REPOSITORIES = 10
DEFAULT_QUERY_COUNT = 500
BATCH_SIZE = 250


def normalized(rows):
    return rows / np.linalg.norm(rows, axis=1, keepdims=True)


def summary(samples):
    p50, p95 = np.percentile(samples, [50, 95])
    return {"samples": len(samples), "p50_ms": round(float(p50), 3), "p95_ms": round(float(p95), 3)}


def embedding_benchmark(count):
    variations = (
        "Who signs off on the Arm pre-release test for {release}?",
        "Whose approval do we need for the {release} AArch64 pre-release test?",
        "Which team clears the ARM pre-release tests before we ship {release}?",
        "For {release}, who authorizes publication after the pre-release checks?",
        "Who approves the 64-bit Arm pre-release results on build {release}?",
    )
    embed(variations[0].format(release="build-240"))
    timings = []
    for i in range(count):
        query = variations[i % len(variations)].format(release=f"build-{240 + i}")
        started = perf_counter()
        embed(query)
        timings.append((perf_counter() - started) * 1000)
    return summary(timings)


def load(client, index, prefix, corpus):
    with client.pipeline(transaction=False) as pipe:
        for offset, vector in enumerate(corpus):
            pipe.json().set(
                f"{prefix}{offset}", "$",
                {"repo": f"repo-{offset % REPOSITORIES}", "embedding": vector.tolist()},
            )
            if (offset + 1) % BATCH_SIZE == 0:
                pipe.execute()
        pipe.execute()

    deadline = monotonic() + 120
    while True:
        info = info_fields(client.execute_command("FT.INFO", index))
        if int(info[b"num_docs"]) == len(corpus) and not int(info[b"indexing"]):
            return
        if monotonic() >= deadline:
            raise RuntimeError(f"{index} indexed {info[b'num_docs']} of {len(corpus)} records")
        sleep(0.2)


def run_queries(client, index, queries, k, minimum_seconds):
    for repo, vector in queries[:50]:
        search(client, index, repo, vector, k)
    print(f"Measuring {index}", flush=True)
    results, timings = [], []
    started = perf_counter()
    while True:
        for repo, vector in queries:
            hits, latency = search(client, index, repo, vector, k)
            if len(hits) != k:
                raise RuntimeError(f"Expected {k} hits for {repo}, got {len(hits)}")
            timings.append(latency)
            if not minimum_seconds:
                results.append({hit["key"].rsplit(":", 1)[1] for hit in hits})
        elapsed = perf_counter() - started
        if elapsed >= minimum_seconds:
            break
    return results, {**summary(timings), "queries_per_second": round(len(timings) / elapsed, 1)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vectors", type=positive_integer, default=10_000)
    parser.add_argument("--queries", type=positive_integer, default=DEFAULT_QUERY_COUNT)
    parser.add_argument("--embedding-queries", type=positive_integer, default=50)
    parser.add_argument("--top-k", type=positive_integer, default=10)
    parser.add_argument("--skip-embedding", action="store_true")
    parser.add_argument("--flat-only", action="store_true")
    parser.add_argument("--seconds", type=positive_integer, help="Minimum timed duration in FLAT-only mode")
    args = parser.parse_args()
    if args.seconds and not args.flat_only:
        parser.error("--seconds requires --flat-only")
    if args.vectors < args.top_k * REPOSITORIES:
        parser.error("--vectors must provide at least --top-k vectors per repository")

    client = connect()
    server = client.info("server")
    print(json.dumps({
        "client_arch": platform.machine(), "client_os": platform.system(),
        "client_logical_cpus": os.cpu_count(), "redis_version": server["redis_version"],
        "redis_os": server["os"], "redis_process_id": server["process_id"],
        "model": None if args.skip_embedding else MODEL,
        "vectors_per_index": args.vectors, "dimensions": DIMENSIONS,
        "repos": REPOSITORIES, "query_count": args.queries, "top_k": args.top_k,
        "concurrency": 1, "seed": 240,
    }), flush=True)
    if not args.skip_embedding:
        print(json.dumps({"ollama_embedding": embedding_benchmark(args.embedding_queries)}), flush=True)

    rng = np.random.default_rng(240)
    corpus = normalized(rng.standard_normal((args.vectors, DIMENSIONS), dtype=np.float32))
    anchors = rng.integers(args.vectors, size=args.queries)
    query_vectors = normalized(
        corpus[anchors] + 0.06 * rng.standard_normal((args.queries, DIMENSIONS), dtype=np.float32)
    )
    queries = [
        (f"repo-{anchor % REPOSITORIES}", vector.astype("<f4", copy=False).tobytes())
        for anchor, vector in zip(anchors, query_vectors, strict=True)
    ]
    namespace = f"bench-{uuid4().hex[:12]}"
    baseline = client.info("memory")["used_memory"]
    print(json.dumps({"namespace": namespace, "redis_baseline_used_memory_bytes": baseline}), flush=True)
    exact = []
    for algorithm in (("FLAT",) if args.flat_only else ("FLAT", "HNSW")):
        index = f"{namespace}:{algorithm.lower()}"
        prefix = f"{index}:doc:"
        before = client.info("memory")["used_memory"]
        create_index(client, index, prefix, algorithm)
        try:
            load(client, index, prefix, corpus)
            loaded = client.info("memory")["used_memory"]
            results, metrics = run_queries(client, index, queries, args.top_k, args.seconds or 0)
            report = {
                "index": algorithm, **metrics, "redis_used_memory_bytes": loaded,
                "redis_used_memory_delta_bytes": loaded - before,
            }
            if algorithm == "FLAT":
                exact = results
            else:
                report["mean_top_k_agreement"] = sum(
                    len(expected & actual) / len(expected)
                    for expected, actual in zip(exact, results, strict=True)
                ) / len(exact)
            print(json.dumps(report), flush=True)
        finally:
            # Delete documents synchronously before measuring the next index.
            client.execute_command("FT.DROPINDEX", index)
            for start in range(0, len(corpus), BATCH_SIZE):
                end = min(start + BATCH_SIZE, len(corpus))
                client.delete(*(f"{prefix}{offset}" for offset in range(start, end)))


if __name__ == "__main__":
    main()
