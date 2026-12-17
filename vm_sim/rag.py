"""Minimal local retrieval over policy text; no external service or network."""

def retrieve_policy(query: str, policy_dir):
    terms = {term.lower() for term in query.split()}
    documents = []
    for path in sorted(policy_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        score = sum(text.lower().count(term) for term in terms)
        documents.append((score, path.name, text))
    if not documents:
        return {"source": None, "text": "No local policy found."}
    score, name, text = max(documents, key=lambda item: item[0])
    return {"source": name, "score": score, "text": text}
