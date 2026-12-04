---
name: rag-evaluation
description: "Evaluate retrieval quality, source structure, relevance, groundedness and ACL correctness for a RAG knowledge base."
---
# RAG evaluation
1. Inspect corpus type, owner/source, permissions, timestamp/version, languages, chunking, retrieval backend and update cadence.
2. Define gold queries with expected chunks and counterexamples: irrelevant neighbors, false citations, negation, dated facts, Bulgarian/English, cross-tenant records.
3. Test keyword/vector/hybrid retrieval and ACL filtering. Measure recall, precision, citation validity, freshness and retrieval latency.
4. Compare embedding/chunk/reranking settings within a budget; don't promise quality from similarity score alone.
5. Propose ingestion improvements and safe invalidation/deletion, always honoring document-level authorization.
6. Return reproducible evidence, settings, negative examples and untested assumptions; do not automatically swap vector databases.
