"""Shared Redis Search and Ollama primitives for the prototype."""

import json
import os
import re
import struct
from time import perf_counter
from urllib.request import Request, urlopen

import redis

DIMENSIONS = 384
MODEL = "all-minilm:22m"


def connect():
    return redis.Redis.from_url(
        os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0"),
        protocol=2,
        socket_timeout=30,
    )


def identifier(value):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", value):
        raise ValueError(f"Expected a lowercase letters/digits/hyphens identifier: {value!r}")
    return value


def embed(message):
    endpoint = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    request = Request(
        f"{endpoint}/api/embed",
        data=json.dumps({"model": MODEL, "input": message, "keep_alive": "30m"}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=120) as response:
        vector, = json.load(response)["embeddings"]
    if len(vector) != DIMENSIONS:
        raise ValueError(f"Expected {DIMENSIONS} dimensions from {MODEL}, got {len(vector)}")
    return vector


def vector_bytes(vector):
    return struct.pack(f"<{DIMENSIONS}f", *vector)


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
    elapsed_ms = (perf_counter() - started) * 1000
    hits = []
    for key, values in zip(result[1::2], result[2::2], strict=True):
        hit = {name.decode(): value.decode() for name, value in zip(values[::2], values[1::2], strict=True)}
        hit["distance"] = float(hit["distance"])
        hit["key"] = key.decode()
        hits.append(hit)
    return hits, elapsed_ms


def info_fields(response):
    return dict(zip(response[::2], response[1::2], strict=True))
