# health-performance-rag

This is the only specification. It describes the system as it
currently is, and it changes whenever the system does.

`README.md` describes what exists, for someone who has just arrived,
and is not a specification. `docs/` holds write-ups - the evaluation,
concepts, the pipeline, an article - and is not a specification
either. Result figures live only in `docs/evaluation.md`; this
document points there rather than quoting them.

## §1 Scope and definition of done

### What it is

A retrieval-augmented generation app that answers health,
performance and nutrition questions in natural language, grounded in
podcast transcripts. Every answer cites the episode and timestamp it
came from, so the user can verify it or listen to the context.

It exists because the knowledge is good but buried in hundreds of
hours of audio. Search makes a specific question answerable in
seconds, and the citation makes the answer checkable.

It is the final project for DataTalks.Club's LLM Zoomcamp, and is
scored against the rubric in `docs/project-guidelines.md`.

### Knowledge base

Podcast transcripts only:

- Huberman Lab (YouTube) - neuroscience, sleep, hormones, nutrition
- Andy Galpin, *Perform* (YouTube) - exercise physiology, recovery,
  performance

### Non-goals

These are binding. Work that contradicts them is filed as a v2 issue
and dropped from the current one, not argued about.

- Recipe or nutrition-database data (RecipeNLG, USDA FoodData
  Central). The `"recipe"` values in `schema.py`'s Literals are
  leftovers from before this was scoped out.
- An orchestrator (Airflow, Prefect, Mage or similar). Ingestion is a
  one-time build, not a recurring job.
- Synthetic feedback. The monitoring dashboard shows real usage or
  nothing.

### Definition of done

The rubric in `docs/project-guidelines.md`. Status:

| Criterion | Status |
|---|---|
| Problem description | ✅ README |
| Retrieval flow | ✅ knowledge base + LLM |
| Retrieval evaluation | ✅ keyword vs vector vs hybrid vs hybrid+rerank |
| LLM evaluation | ✅ basic vs agentic, LLM-as-judge |
| Interface | ✅ Streamlit |
| Ingestion pipeline | ✅ three resumable Python scripts |
| Monitoring | ✅ thumbs up/down + 7-chart dashboard |
| Containerization | ✅ docker-compose: app + Postgres/pgvector |
| Reproducibility | ✅ instructions, `uv.lock`, scripts that rebuild the knowledge base |
| Hybrid search (bonus) | ✅ RRF, the default |
| Document re-ranking (bonus) | ✅ cross-encoder, the default |
| Query rewriting (bonus) | ✅ implemented and evaluated, off by default |
| Cloud deployment (bonus) | open - M3 |

## §2 Data and ingestion

### Sources

Channel URLs and per-source settings - minimum duration, date
filters, chapter skip patterns, filler text patterns - live in
`ingestion/sources.yaml`.

| Source | Episodes cataloged | Transcripts fetched |
|---|---|---|
| `huberman` | 318 | 308 |
| `galpin` | 29 | 29 |

The 10 missing Huberman transcripts are recorded in
`data/fetch_failures_huberman.json` as `NoTranscriptFound`; those
videos have none.

### Pipeline

Three scripts, run in order, each resumable, each feeding the next:

1. `ingestion/list_all_episodes.py --source <source>` - catalog
   videos with metadata and chapters into
   `data/all_<source>_episodes.json`
2. `ingestion/fetch_transcripts.py --source <source>` - pull
   transcripts into `data/raw_transcripts/<source>/`, with retries
   and backoff for YouTube rate limiting
3. `ingestion/build_documents.py` - normalize and chunk into
   `data/documents.jsonl`

Nothing in `data/` is committed. The transcripts belong to the
podcasts' creators, so each clone builds `data/documents.jsonl` with
these scripts before the app, the evals or the Docker image can run.

### Normalization

`ingestion/normalize.py` strips filler and sponsor reads from kept
chapters by matching patterns against a sliding window of caption
segments. It does not split on sentences: auto-captions carry no
punctuation, so a `.!?` split treats a whole chapter as one sentence.

### Chunking

`ingestion/chunk_by_chapters.py`:

- Chapters are the semantic unit. Sponsor and outro chapters are
  skipped by title pattern.
- Each chapter is sub-chunked into overlapping windows of at most
  `MAX_CHUNK_TOKENS` (350, counted with `tiktoken` cl100k) with
  `CHUNK_OVERLAP` (0.15). Every chunk fits the embedder's and the
  cross-encoder's 512-token input with headroom, so ingestion never
  imports the retrieval model's tokenizer.
- Episodes with no chapters fall back to `chunk_by_tokens`, which
  shares `_window_segments` with the chapter path, so both chunk
  identically.
- Every chunk keeps its chapter title, its own start and end
  timestamps, and `parent_chunk_id`, the chapter it came from.
  `parent_chunk_id` is provenance and the key for chapter-level
  evaluation matching.

### Unified document schema

Defined in `schema.py`:

```python
{
  "id": str,                          # "<source>_<video_id>_<chapter_index>_<sub_index>"
  "source": "huberman" | "galpin" | "recipe",
  "content_type": "transcript" | "recipe",
  "title": str,
  "url": str,
  "text": str,
  "metadata": {
    "video_id": str,
    "start_timestamp": float,         # seconds into the episode
    "end_timestamp": float,           # seconds into the episode
    "upload_date": str,               # YYYY-MM-DD
    "chapter_title": str,             # chapter name, if chapter-based chunking used
    "parent_chunk_id": str,           # "<source>_<video_id>_<chapter_index>"
    "chapter_index": int,             # position among surviving chapters
    "sub_index": int,                 # window position within the chapter
  }
}
```

## §3 Retrieval and generation

### Backends

- Keyword - `minsearch`, built in memory on each run
  (`rag/search.py`).
- Vector - local `multi-qa-MiniLM-L6-cos-v1` embeddings, 384-dim,
  L2-normalized (`rag/embeddings.py`). Query and passage prefixes
  are declared per model in `_PREFIXES`; this model takes none.
  - Locally: a `sqlitesearch` HNSW index in
    `data/vector_index_<model>.db` (`rag/vector_search.py`). Index
    files are scoped by model name, so switching models never
    overwrites another model's index.
  - When `PGVECTOR_URL` is set: Postgres with pgvector
    (`rag/pgvector_search.py`). This is the only switch; without it
    nothing needs infrastructure.

### The retrieval path

`rag/retrieve.py`, `retrieve()`. The default is hybrid search with
re-ranking:

1. Optional query rewriting by the LLM (`rag/query_rewrite.py`). Off
   by default.
2. Keyword and vector search, each to a depth of `candidates` (20).
3. Reciprocal rank fusion, each document scoring
   `sum(1 / (RRF_K + rank))` with `RRF_K` = 60.
4. Cross-encoder re-ranking of the fused pool with
   `cross-encoder/ms-marco-MiniLM-L-6-v2` (`rag/rerank.py`).
5. The top `num_results`.

`method` (`keyword`, `vector`, `hybrid`), `rerank` and `rewrite`
select any other configuration, and `source` restricts results to one
podcast. The CLI exposes `--retriever`, `--no-rerank` and `--source`;
rewriting is reached only through `retrieve()` and the eval's
`+rewrite` approaches.

### Generation

`rag/rag.py`. OpenAI `gpt-4o-mini` by default (`OPENAI_MODEL`
overrides it).

- `rag()` - retrieve, build a prompt, answer. The default.
- `agentic_rag()` - function calling: the model decides when and
  what to search. Available with `--agentic` and in the app.

## §4 Evaluation

### Ground truth

750 question-answer pairs in `eval/ground_truth.jsonl`, generated by
an LLM from sampled chunks (`eval/generate_ground_truth.py`) and
phrased not to quote the transcript, so keyword search cannot win on
lexical overlap.

### Retrieval

`eval/evaluate_retrieval.py`, metrics in `eval/metrics.py`:

- Exact matching: a hit requires the one chunk id the question was
  written from. A neighbouring passage from the same chapter is a
  miss.
- Chapter matching: any sub-chunk of the right chapter counts. The
  gap between the two is the cost of choosing among sibling windows,
  not a retrieval failure.
- Hit rate at 1, 3, 5, 10 and MRR, for every approach.
- Results are written to `eval/results/<name>.{json,md}` and
  committed.

### Generation

`eval/evaluate_llm.py`: `gpt-4o-mini` as judge grades each answer
against the reference passage as relevant, partly relevant or not,
for basic and agentic RAG. It costs money and runs only when asked.

### The baseline

`eval/results/retrieval.json` is the baseline. Any change to
retrieval, ingestion or evaluation is measured against it, with
keyword as a control that must not move, and a drop in the default
path's MRR fails the change unless the change is an experiment. The
full rule is "The oracle" in `_docs/process.md`.

## §5 Interface and monitoring

- `app/app.py` - a Streamlit chat. Answers show their sources with
  episode links at the cited timestamp. The sidebar selects the
  retriever, re-ranking, basic or agentic generation, and a source.
- `app/feedback.py` - every interaction is logged to
  `data/feedback.db`: question, answer, sources, configuration,
  latency, and a thumbs up or down vote.
- `app/pages/1_Dashboard.py` - seven charts over that log.

## §6 Deployment

`docker compose up --build` starts the app and Postgres with
pgvector. On start, the app container populates the pgvector index
idempotently (`entrypoint.sh`), so only the first start pays for
embedding the corpus; the data lives in a named volume.

The cloud target is not decided. It is chosen while grooming the M3
issue, and is a cost decision for the human.

## §7 Milestones

### Done - LLM Zoomcamp modules

| Module | What it built here |
|---|---|
| 1 Agentic RAG | keyword index, `rag()`, `agentic_rag()` |
| 2 Vector search | local embeddings, `sqlitesearch` HNSW, backend dispatch |
| 3 Orchestration | skipped - see `_docs/decisions.md`, 2026-07-23 |
| 4 Evaluation | ground truth, hit rate and MRR, LLM-as-judge |
| 5 Monitoring | interaction logging, feedback, the dashboard |
| 6 Best practices | sub-chunking, hybrid RRF, re-ranking, query rewriting |
| 7 End-to-end | the Streamlit app, docker-compose, pgvector |

### Current

- M1 - Test foundation. Unit tests for the pure logic every later QA
  round depends on.
- M2 - Retrieval quality. Experiments measured against the baseline.
- M3 - Cloud deployment. The app running in the cloud.
- v2 - Backlog. Not scheduled.

The issues are the tasks. This section does not list them.
