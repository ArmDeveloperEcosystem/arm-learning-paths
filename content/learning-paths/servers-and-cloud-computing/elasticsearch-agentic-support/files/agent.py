"""Triage a support ticket with Ollama tools backed by Elasticsearch."""

import argparse
import json
from typing import Any

from elasticsearch import Elasticsearch
from ollama import chat, embed

ELASTIC_URL = "http://127.0.0.1:9200"
EMBED_MODEL = "all-minilm:22m"
CHAT_MODEL = "qwen3:4b"
MAX_STEPS = 8

SCENARIOS = {
    "resolve": (
        "Product: PayFlow; Version: 3.2; Checkout requests fail with PAY-504 "
        "after the upgrade. Increasing the client retry count did not help."
    ),
    "escalate": (
        "Product: ShipTrack; Version: 5.0; Vehicle markers drift several kilometers "
        "east after enabling the new GPS normalization option. No error code appears."
    ),
}

SYSTEM_PROMPT = """You are a support triage agent. Use only the supplied Elasticsearch evidence.

You must call search_similar_cases and search_knowledge_base before deciding. Extract the product
and version from the ticket and pass them unchanged to both tools.
Pass only query, product, and version. The search_ms field is returned by the tools.

Return RESOLVE only when at least one resolved case and one knowledge-base article apply to the same
product and version and support the same action. Otherwise return ESCALATE. Never invent an ID,
diagnostic result, or action that is absent from the tool results. Do not claim to change a system.

Use one of these exact formats:

Decision: RESOLVE
Evidence: <case IDs and article IDs>
Likely cause: <cause supported by both sources>
Recommended action: <supported steps>
Customer response: <short draft response>

Decision: ESCALATE
Evidence searched: <case IDs and article IDs, or none>
Missing information: <diagnostics needed>
Escalation summary: <concise handoff>
"""

es = Elasticsearch(ELASTIC_URL)


def embed_text(text: str) -> list[float]:
    """Create one query vector with the local embedding model."""
    return embed(model=EMBED_MODEL, input=text).embeddings[0]


def hybrid_search(
    index: str,
    query_text: str,
    filters: list[dict[str, Any]],
    fields: list[str],
) -> dict[str, Any]:
    """Combine a full-text query and filtered kNN search."""
    response = es.search(
        index=index,
        query={
            "bool": {
                "must": {"multi_match": {"query": query_text, "fields": fields}},
                "filter": filters,
            }
        },
        knn={
            "field": "content_embedding",
            "query_vector": embed_text(query_text),
            "k": 5,
            "num_candidates": 50,
            "filter": {"bool": {"filter": filters}},
        },
        size=3,
        source_excludes=["content_embedding"],
    )
    return {
        "search_ms": response["took"],
        "results": [
            {"score": hit["_score"], **hit["_source"]}
            for hit in response["hits"]["hits"]
        ],
    }


def search_similar_cases(query: str, product: str, version: str) -> str:
    """Search resolved support cases for one product version.

    Args:
        query: Error code and symptoms from the new ticket.
        product: Exact product name from the ticket.
        version: Exact product version from the ticket.

    Returns:
        JSON containing matching resolved cases and Elasticsearch search time.
    """
    result = hybrid_search(
        "support-cases",
        query,
        [
            {"term": {"product": product}},
            {"term": {"version": version}},
            {"term": {"status": "resolved"}},
        ],
        ["title^3", "content", "resolution^2"],
    )
    return json.dumps(result)


def search_knowledge_base(query: str, product: str, version: str) -> str:
    """Search approved knowledge articles for one product version.

    Args:
        query: Error code, symptoms, and likely configuration topic.
        product: Exact product name from the ticket.
        version: Exact product version from the ticket.

    Returns:
        JSON containing matching articles and Elasticsearch search time.
    """
    result = hybrid_search(
        "knowledge-base",
        query,
        [
            {"term": {"product": product}},
            {"term": {"versions": version}},
        ],
        ["title^3", "content"],
    )
    return json.dumps(result)


TOOLS = {
    "search_similar_cases": search_similar_cases,
    "search_knowledge_base": search_knowledge_base,
}
SEARCH_ARGUMENTS = ("query", "product", "version")


def run_search_only(ticket: str) -> None:
    """Run both retrieval tools without language-model generation."""
    product, version = extract_ticket_metadata(ticket)
    output = {
        "ticket": ticket,
        "similar_cases": json.loads(search_similar_cases(ticket, product, version)),
        "knowledge_articles": json.loads(
            search_knowledge_base(ticket, product, version)
        ),
    }
    print(json.dumps(output, indent=2))


def extract_ticket_metadata(ticket: str) -> tuple[str, str]:
    """Read the labeled product and version used by search-only mode."""
    values = {}
    for part in ticket.split(";")[:2]:
        key, separator, value = part.partition(":")
        if separator:
            values[key.strip().lower()] = value.strip()
    if not values.get("product") or not values.get("version"):
        raise ValueError("Ticket must begin with 'Product: ...; Version: ...;'")
    return values["product"], values["version"]


def format_call(name: str, arguments: dict[str, Any]) -> str:
    """Return a readable tool-call trace."""
    rendered = ", ".join(f"{key}={value!r}" for key, value in arguments.items())
    return f"[tool] {name}({rendered})"


def run_agent(ticket: str) -> None:
    """Run a guarded multi-step Ollama tool-calling loop."""
    messages: list[Any] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": ticket},
    ]
    called_tools: set[str] = set()
    required_tools = set(TOOLS)

    print(f"Ticket: {ticket}\n")
    for _ in range(MAX_STEPS):
        response = chat(
            model=CHAT_MODEL,
            messages=messages,
            tools=list(TOOLS.values()),
            think=False,
        )
        messages.append(response.message)
        calls = response.message.tool_calls or []

        if calls:
            for call in calls:
                name = call.function.name
                if name not in TOOLS:
                    raise RuntimeError(f"Model requested unknown tool: {name}")
                arguments = {
                    key: call.function.arguments.get(key) for key in SEARCH_ARGUMENTS
                }
                if all(
                    isinstance(value, str) and value.strip()
                    for value in arguments.values()
                ):
                    print(format_call(name, arguments))
                    result = TOOLS[name](**arguments)
                    called_tools.add(name)
                else:
                    result = json.dumps(
                        {"error": "Retry with non-empty query, product, and version."}
                    )
                messages.append(
                    {"role": "tool", "tool_name": name, "content": result}
                )
            continue

        if not required_tools.issubset(called_tools):
            missing = ", ".join(sorted(required_tools - called_tools))
            messages.append(
                {
                    "role": "user",
                    "content": f"Gather the required evidence before deciding. Call: {missing}",
                }
            )
            continue

        print(f"\n{response.message.content.strip()}")
        return

    raise RuntimeError("Agent did not finish within the tool-call limit")


def parse_args() -> argparse.Namespace:
    """Parse the scenario, custom ticket, and search-only options."""
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--scenario", choices=SCENARIOS, default="resolve")
    source.add_argument("--ticket", help="Ticket beginning with Product and Version labels")
    parser.add_argument(
        "--search-only",
        action="store_true",
        help="Run both Elasticsearch tools without the chat model",
    )
    return parser.parse_args()


def main() -> None:
    """Select a ticket and run retrieval or the full agent."""
    args = parse_args()
    ticket = args.ticket if args.ticket else SCENARIOS[args.scenario]
    if args.search_only:
        run_search_only(ticket)
    else:
        run_agent(ticket)


if __name__ == "__main__":
    main()
