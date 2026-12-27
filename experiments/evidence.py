"""Isolate retrieval from generation for offline comparisons."""


def evidence(query, retriever, require_attribution=False):
    """Return the exact context to pass on, with at most one search."""
    if retriever is None:
        return []
    chunks = []
    for hit in retriever.retrieve(query) or ():
        text = getattr(hit, "text", None)
        if not isinstance(text, str) or not text.strip():
            continue
        source = getattr(hit, "source_id", None)
        if require_attribution and not (isinstance(source, str) and source.strip()):
            continue
        chunks.append(hit)
    return chunks
