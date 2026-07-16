# Architecture Document

## System Summary
The project implements a RAG architecture that combines:
- Multi-source ingestion (Oracle, DynamoDB, PostgreSQL)
- Embedding generation (Amazon Titan embeddings via Bedrock)
- Vector indexing and retrieval (Redis vector store)
- LLM answer orchestration (Claude via Bedrock)

The second script extends the design with conceptual multimodal retrieval and advanced RAG strategies.

## High-Level Flow

```mermaid
flowchart LR
    A[Oracle] --> D[Unified Document Builder]
    B[DynamoDB] --> D
    C[PostgreSQL] --> D

    D --> E[Semantic Chunking]
    E --> F[Embeddings: Titan]
    F --> G[Redis Vector Index]

    H[User Query] --> I[Retriever]
    G --> I
    I --> J[Prompt Assembly]
    J --> K[Bedrock Chat Model]
    K --> L[Answer]
```

## Component Details

### 1. Data Source Connectors
- Oracle connector reads text payloads from `library_table`.
- DynamoDB connector scans items from `Books` table.
- PostgreSQL connector reads content from `books_table`.
- All rows are converted into LangChain `Document` objects with source metadata.

### 2. Unified Document Layer
- Normalizes fetched records into a common in-memory document representation.
- Supports source attribution through metadata (for traceability).

### 3. Semantic Chunking
- `SemanticChunker` splits long documents based on semantic boundaries.
- Goal: retain coherent meaning in chunks and improve retrieval relevance.

### 4. Embeddings and Vector Index
- Embeddings are created using Bedrock Titan text embedding model.
- Chunks are indexed in Redis under a named index.
- Redis acts as the semantic retrieval backend.

### 5. Retrieval + Generation
- A retriever pulls relevant chunks by query similarity.
- A prompt template injects retrieved context into the LLM prompt.
- `RetrievalQA` orchestrates final answer generation.

## Multimodal and Advanced RAG Concepts
`Multimodaldatafetch.py` explores:

1. Vision-style filtering
- Restrict retrieval to items with `type=image` metadata for image-centered queries.

2. Fusion-style retrieval
- Expand a query into sub-queries, retrieve multiple candidate sets, and merge results (conceptual RRF approach).

3. Speculative pipeline
- Use a smaller drafting model first, then verify/refine with a stronger model.

## Architectural Strengths
- Clear separation of ingestion, indexing, retrieval, and generation stages.
- Extensible connector-based pattern for adding new data sources.
- Supports experimentation with advanced retrieval paradigms.

## Architectural Risks / Gaps
- Hard-coded credentials and endpoints.
- Missing connection cleanup/error handling and DynamoDB pagination loop.
- Multimodal script has dependency/import gaps and uses simulated payload text.
- No CI, test harness, or runtime configuration management.

## Recommended Evolution Path
1. Externalize configuration and secrets.
2. Add connector-level fault tolerance and observability.
3. Implement strict schema contracts for ingested records.
4. Add integration tests for end-to-end retrieval quality.
5. Add media preprocessing and embedding pipelines for true multimodal workloads.
