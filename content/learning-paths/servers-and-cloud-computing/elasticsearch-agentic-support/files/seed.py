"""Create a deterministic support dataset in Elasticsearch."""

from elasticsearch import Elasticsearch, helpers
from ollama import embed

ELASTIC_URL = "http://127.0.0.1:9200"
EMBED_MODEL = "all-minilm:22m"
VECTOR_DIMS = 384

CASES = [
    {
        "case_id": "CASE-101",
        "title": "PAY-504 after PayFlow 3.2 upgrade",
        "content": "Checkout requests time out with PAY-504 after upgrading PayFlow from 3.1 to 3.2. Increasing client retries does not help.",
        "product": "PayFlow",
        "version": "3.2",
        "status": "resolved",
        "resolution": "Set payment_gateway_timeout_ms to 10000 in the server configuration and restart the PayFlow API service. Version 3.2 lowered the migrated value to 3000 ms.",
    },
    {
        "case_id": "CASE-102",
        "title": "PAY-401 after rotating checkout credentials",
        "content": "PayFlow checkout returns PAY-401 after an API credential rotation.",
        "product": "PayFlow",
        "version": "3.2",
        "status": "resolved",
        "resolution": "Update the payment credential secret and restart the API service to clear its cached credential.",
    },
    {
        "case_id": "CASE-103",
        "title": "Slow checkout caused by retry storm",
        "content": "PayFlow 3.1 checkout latency rises when the client retry count exceeds five.",
        "product": "PayFlow",
        "version": "3.1",
        "status": "resolved",
        "resolution": "Reduce client retries to three and apply exponential backoff.",
    },
    {
        "case_id": "CASE-104",
        "title": "Catalog search omits newly added products",
        "content": "CatalogPro search results do not show products added during the last hour.",
        "product": "CatalogPro",
        "version": "2.4",
        "status": "resolved",
        "resolution": "Resume the catalog indexing worker and replay the pending update queue.",
    },
    {
        "case_id": "CASE-105",
        "title": "Catalog API returns CAT-429",
        "content": "CatalogPro clients receive CAT-429 during a large bulk import.",
        "product": "CatalogPro",
        "version": "2.4",
        "status": "resolved",
        "resolution": "Lower the import batch size to 500 and keep no more than four concurrent requests.",
    },
    {
        "case_id": "CASE-106",
        "title": "ShipTrack position updates arrive late",
        "content": "Vehicle positions are delayed when ShipTrack receives more than 1000 updates per second.",
        "product": "ShipTrack",
        "version": "4.8",
        "status": "resolved",
        "resolution": "Increase the ingestion worker count from two to four and drain the queued updates.",
    },
    {
        "case_id": "CASE-107",
        "title": "ShipTrack map is blank after token expiry",
        "content": "The ShipTrack map panel is blank and reports MAP-403 after the map provider token expires.",
        "product": "ShipTrack",
        "version": "4.8",
        "status": "resolved",
        "resolution": "Replace the expired map provider token and reload the web service configuration.",
    },
    {
        "case_id": "CASE-108",
        "title": "PayFlow webhook signature mismatch",
        "content": "PayFlow rejects valid checkout webhooks with signature mismatch after a secret rotation.",
        "product": "PayFlow",
        "version": "3.2",
        "status": "resolved",
        "resolution": "Update the webhook signing secret on every API node and restart the webhook consumers.",
    },
]

ARTICLES = [
    {
        "article_id": "KB-201",
        "title": "Resolve PAY-504 checkout timeouts in PayFlow 3.2",
        "content": "PAY-504 indicates that the PayFlow API stopped waiting for the payment gateway. During a 3.1 to 3.2 migration, payment_gateway_timeout_ms can be set to 3000. Set it to 10000, restart the PayFlow API service, and submit one test checkout. Changing client retry counts does not correct the server timeout.",
        "product": "PayFlow",
        "versions": ["3.2"],
        "category": "checkout",
    },
    {
        "article_id": "KB-202",
        "title": "Rotate PayFlow API credentials",
        "content": "Replace the stored credential, restart the PayFlow API service, and verify one authenticated checkout request.",
        "product": "PayFlow",
        "versions": ["3.1", "3.2"],
        "category": "authentication",
    },
    {
        "article_id": "KB-203",
        "title": "Recover the CatalogPro indexing worker",
        "content": "Check the indexing worker status, resume the worker, and replay pending catalog updates before validating search results.",
        "product": "CatalogPro",
        "versions": ["2.4"],
        "category": "search",
    },
    {
        "article_id": "KB-204",
        "title": "Tune CatalogPro bulk imports",
        "content": "Use batches of 500 documents and no more than four concurrent requests when CAT-429 appears during an import.",
        "product": "CatalogPro",
        "versions": ["2.4"],
        "category": "ingestion",
    },
    {
        "article_id": "KB-205",
        "title": "Replace a ShipTrack map provider token",
        "content": "Replace the expired provider token when the map reports MAP-403, then reload the ShipTrack web service configuration.",
        "product": "ShipTrack",
        "versions": ["4.8"],
        "category": "maps",
    },
]


def make_vectors(documents: list[dict], text_fields: tuple[str, ...]) -> list[list[float]]:
    """Embed the selected fields for each document."""
    texts = ["\n".join(str(doc[field]) for field in text_fields) for doc in documents]
    response = embed(model=EMBED_MODEL, input=texts)
    vectors = response.embeddings
    if any(len(vector) != VECTOR_DIMS for vector in vectors):
        raise RuntimeError(f"{EMBED_MODEL} returned an unexpected vector size")
    return vectors


def create_indices(es: Elasticsearch) -> None:
    """Replace the two demonstration indices with known mappings."""
    es.indices.delete(index="support-cases,knowledge-base", ignore_unavailable=True)

    common_vector = {
        "type": "dense_vector",
        "dims": VECTOR_DIMS,
        "index": True,
        "similarity": "cosine",
    }
    es.indices.create(
        index="support-cases",
        mappings={
            "properties": {
                "case_id": {"type": "keyword"},
                "title": {"type": "text"},
                "content": {"type": "text"},
                "product": {"type": "keyword"},
                "version": {"type": "keyword"},
                "status": {"type": "keyword"},
                "resolution": {"type": "text"},
                "content_embedding": common_vector,
            }
        },
    )
    es.indices.create(
        index="knowledge-base",
        mappings={
            "properties": {
                "article_id": {"type": "keyword"},
                "title": {"type": "text"},
                "content": {"type": "text"},
                "product": {"type": "keyword"},
                "versions": {"type": "keyword"},
                "category": {"type": "keyword"},
                "content_embedding": common_vector,
            }
        },
    )


def load_documents(
    es: Elasticsearch,
    index: str,
    documents: list[dict],
    id_field: str,
    text_fields: tuple[str, ...],
) -> None:
    """Embed and bulk-index a list of documents."""
    vectors = make_vectors(documents, text_fields)
    actions = []
    for document, vector in zip(documents, vectors, strict=True):
        source = {**document, "content_embedding": vector}
        actions.append({"_index": index, "_id": document[id_field], "_source": source})
    indexed, _ = helpers.bulk(es, actions, refresh="wait_for")
    print(f"Indexed {indexed} documents into {index}")


def main() -> None:
    """Connect, create the mappings, and load the sample data."""
    es = Elasticsearch(ELASTIC_URL)
    info = es.info()
    print(f"Connected to Elasticsearch {info['version']['number']}")
    print(f"Embedding {len(CASES)} resolved cases and {len(ARTICLES)} knowledge articles")
    create_indices(es)
    load_documents(
        es,
        "support-cases",
        CASES,
        "case_id",
        ("title", "content", "resolution"),
    )
    load_documents(
        es,
        "knowledge-base",
        ARTICLES,
        "article_id",
        ("title", "content"),
    )
    print("Dataset ready")


if __name__ == "__main__":
    main()
