"""Isolate retrieval from generation for offline comparisons."""


def evidence(query, retriever, require_attribution=False):
    """Return the exact context to pass on, with at most one search."""
    if retriever is None:
        return []
    chunks = [c for c in retriever.retrieve(query) if (c.text or "").strip()]
    if require_attribution:
        chunks = [c for c in chunks if (c.source_id or "").strip()]
    return chunks
