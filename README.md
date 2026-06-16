# DocSense

**Production-grade RAG system for natural language querying over documents.**

Upload a PDF, markdown, or image file and ask questions in plain English. DocSense retrieves the most relevant content, reranks it with a cross-encoder, and generates a grounded answer with source citations — locally or via Gemini.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         INGESTION                               │
│                                                                 │
│  Document → pdfplumber → short_line_ratio > 0.25?              │
│                               │                                 │
│                    ┌──────────┴──────────┐                      │
│                    │ YES                 │ NO                   │
│                    ▼                     ▼                       │
│             minicpm-v vision       pdfplumber text              │
│             (pdf2image 200dpi)     extraction                   │
│                    │                     │                       │
│                    └──────────┬──────────┘                      │
│                               ▼                                 │
│                    SemanticChunker (percentile=85)              │
│                    + whitespace normalisation                    │
│                    + empty chunk filter                         │
│                               ▼                                 │
│                    nomic-embed-text (Ollama)                    │
│                               ▼                                 │
│                    ChromaDB (session-scoped collection)         │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                         RETRIEVAL                               │
│                                                                 │
│  Query                                                          │
│    │                                                            │
│    ├──► ChromaDB dense search (nomic-embed-text)               │
│    │         top-20 by cosine similarity                        │
│    │                                                            │
│    └──► BM25 sparse search (rank-bm25)                         │
│              exact keyword matching                             │
│                                                                 │
│    Both rankings fused with Reciprocal Rank Fusion             │
│    RRF = α×(1/k+dense_rank) + (1-α)×(1/k+sparse_rank)        │
│    α=0.5, k=60                                                  │
│                                                                 │
│    ▼                                                            │
│    ms-marco-MultiBERT-L-12 cross-encoder reranker              │
│    (FlashRank) — top-4 by relevance score                      │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                        GENERATION                               │
│                                                                 │
│  Reranked chunks → RAG prompt → LLM                            │
│                                                                 │
│  Providers (selectable per query):                             │
│  ├── Mistral 7B (local, Ollama, GPU-accelerated)               │
│  └── Gemini 2.5 Flash (Google AI Studio API)                   │
│                                                                 │
│  Answer + source citations → React frontend                     │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                         MLOPS                                   │
│                                                                 │
│  Every query → MLflow run                                       │
│  ├── params: model, chunk_size, top_k, top_n                   │
│  ├── metrics: latency_ms, rerank_scores                        │
│  └── tags: question, answer_preview, top_source                │
│                                                                 │
│  RAGAS evaluation (Gemini judge):                               │
│  ├── faithfulness:       0.29                                   │
│  ├── answer_relevancy:   0.96                                   │
│  ├── context_precision:  0.53                                   │
│  └── context_recall:     0.65                                   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI, Python 3.11, SQLAlchemy async |
| Frontend | React, Vite, nginx |
| Vector store | ChromaDB (persistent, session-scoped) |
| Embeddings | nomic-embed-text via Ollama |
| Sparse retrieval | BM25 (rank-bm25) |
| Reranker | ms-marco-MultiBERT-L-12 via FlashRank |
| LLM (local) | Mistral 7B via Ollama |
| LLM (cloud) | Gemini 2.5 Flash via Google AI Studio |
| Vision extraction | minicpm-v via Ollama + pdf2image |
| Chunking | SemanticChunker (langchain-experimental) |
| Experiment tracking | MLflow 2.13 |
| Evaluation | RAGAS 0.2.15 |
| Dependency management | uv |
| Containerisation | Docker + docker-compose |

---

## Key Engineering Decisions

### Why hybrid retrieval?

Pure dense retrieval (ChromaDB) embeds queries and documents independently and compares vectors. This misses exact keyword matches — a query for "DocSense project" doesn't score highly against a chunk titled "DocSense - RAG System for Document Queries" because the embedding model doesn't strongly connect those terms.

BM25 scores documents by exact term frequency and inverse document frequency — the classical IR approach. It catches what dense search misses. Combining both with RRF means a chunk needs to rank poorly in *both* methods to be filtered out.

### Why semantic chunking?

Character splitting cuts at arbitrary boundaries regardless of meaning — a company name might be separated from its date range, or a project title from its description. SemanticChunker embeds each sentence and only splits where the embedding similarity between adjacent sentences drops below the 85th percentile. Semantically related content stays together.

### Why cross-encoder reranking?

Bi-encoders (ChromaDB) embed query and document separately — fast but less accurate. Cross-encoders (FlashRank) see query and document together in a single forward pass, modelling their interaction directly. This gives significantly better relevance scores at the cost of speed, which is acceptable for a top-20 → top-4 reranking step.

### Why session-scoped ChromaDB collections?

Each browser session generates a UUID used as the ChromaDB collection name. Sessions are completely isolated — documents uploaded in one session are invisible to another. No login required, no cross-contamination between users.

### Why Ollama for local inference?

Ollama manages model downloads, GPU scheduling, and serving on Apple Silicon (Metal) and NVIDIA GPUs. Mistral 7B runs at full GPU speed locally with no API costs. The same abstraction supports Gemini for cloud inference via `get_llm(provider)`.

---

## Prerequisites

- [Ollama](https://ollama.com) installed and running
- Required models pulled:

```bash
ollama pull mistral
ollama pull nomic-embed-text
ollama pull minicpm-v
```

- Docker and docker-compose (for containerised mode)
- Google AI Studio API key (optional, for Gemini)

---

## Quickstart

### Local development

```bash
git clone https://github.com/astitvapandey/docsense.git
cd docsense
cp .env.example .env        # add GOOGLE_API_KEY if using Gemini
./start.sh                  # starts Ollama, MLflow, backend, frontend
```

Open `http://localhost:5173`

### Docker

```bash
cp .env.example .env        # add GOOGLE_API_KEY if using Gemini
./start.sh docker           # starts Ollama on host + Docker containers
```

Open `http://localhost:3000`

Services:
- Frontend: `http://localhost:3000` (Docker) / `http://localhost:5173` (local)
- Backend API: `http://localhost:8000/docs`
- MLflow UI: `http://localhost:5001`

---

## Project Structure

```
docsense/
├── backend/
│   ├── core/
│   │   ├── ingestion/
│   │   │   ├── loader.py        # pdfplumber + vision fallback
│   │   │   ├── chunker.py       # semantic chunking
│   │   │   ├── pipeline.py      # ingestion orchestration
│   │   │   └── vision.py        # minicpm-v extraction
│   │   ├── retrieval/
│   │   │   ├── vector_store.py  # ChromaDB + hybrid search
│   │   │   ├── embedder.py      # nomic-embed-text
│   │   │   └── reranker.py      # FlashRank cross-encoder
│   │   └── generation/
│   │       ├── llm.py           # Mistral / Gemini provider
│   │       ├── prompts.py       # RAG prompt template
│   │       └── chain.py         # full RAG pipeline
│   ├── api/
│   │   └── routes/              # ingest, query, metrics
│   ├── mlops/
│   │   ├── tracking.py          # MLflow query logging
│   │   └── evaluation.py        # RAGAS evaluation
│   └── main.py                  # FastAPI app
├── frontend/
│   └── src/
│       ├── pages/               # Chat, Monitoring
│       └── components/          # Sidebar, MessageBubble, SourceCard, FileUpload
├── evaluation/
│   └── testsets/
│       └── qa_testset.json      # 5 Q&A pairs for RAGAS evaluation
├── Dockerfile                   # backend image
├── mlflow.Dockerfile            # MLflow image
├── docker-compose.yml
├── start.sh                     # dev and Docker launcher
└── pyproject.toml
```

---

## Running Evaluation

```bash
source .venv/bin/activate
python -c "
from backend.mlops.evaluation import run_evaluation, EvalConfig
config = EvalConfig(
    llm_model='gemini-2.5-flash',
    run_name='my-eval-run'
)
results = run_evaluation(config)
print(results)
"
```

Results are logged to MLflow at `http://localhost:5001` under the `docsense-rag-eval` experiment.

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `LLM_MODEL` | `mistral` | Default local model |
| `EMBEDDING_MODEL` | `nomic-embed-text` | Embedding model |
| `CHUNK_SIZE` | `512` | Character chunk size (fallback) |
| `RETRIEVAL_TOP_K` | `20` | Candidates before reranking |
| `RERANK_TOP_N` | `4` | Chunks passed to LLM |
| `MLFLOW_TRACKING_URI` | `http://localhost:5001` | MLflow server |
| `GOOGLE_API_KEY` | `` | Google AI Studio key (Gemini) |

---

## Author

Astitva Narayan Pandey — [LinkedIn](https://linkedin.com/in/astitvapandey) · [GitHub](https://github.com/astitvapandey)
