A RAG app that answers health, performance and nutrition questions
from Huberman Lab and Andy Galpin podcast transcripts - the final
project for DataTalks.Club's LLM Zoomcamp. See `_docs/spec.md` for
what it is and `_docs/decisions.md` for why. Tasks live as GitHub
issues; see `_docs/process.md` for the per-task workflow.

Commands

- `uv sync` - install dependencies
- `uv run pytest` - the test suite (gate 1, see `_docs/process.md`)
- `uv run pytest tests/test_metrics.py` - one test file
- `uv run rag/cli.py "<question>"` - ask from the terminal; hybrid +
  rerank by default, `--retriever keyword|vector|hybrid`,
  `--no-rerank`, `--agentic` reproduce the other configurations
- `uv run streamlit run app/app.py` - the web app, with feedback and
  the monitoring dashboard
- `docker compose up --build` - app + Postgres/pgvector, one command
- `uv run rag/build_vector_index.py` - embed the knowledge base into
  `data/vector_index_<model>.db` for the current `EMBEDDING_MODEL`
- `uv run eval/evaluate_retrieval.py --out NAME [--limit N]` - the
  retrieval eval (gate 2, see `_docs/process.md`). Without `--out`
  it overwrites the baseline, `eval/results/retrieval.json`
- `uv run eval/evaluate_llm.py --sample-size 60` - LLM-as-judge,
  basic vs agentic. Costs money; run only when an issue asks for it
- `scripts/worktree.sh <N> <slug>` - a worktree for issue N, with
  the gitignored data linked or copied in

Ingestion builds `data/documents.jsonl`, which is not committed: the
transcripts belong to the podcasts' creators. Never commit it. The
scripts run in this order:

- `uv run ingestion/list_all_episodes.py --source huberman|galpin`
- `uv run ingestion/fetch_transcripts.py --source huberman|galpin`
- `uv run ingestion/build_documents.py`

Layout

- `ingestion/` - catalog, transcripts, normalize, chunk. Every
  per-source setting and pattern lives in `ingestion/sources.yaml`
- `rag/` - keyword (`search.py`), vector (`vector_search.py`,
  `pgvector_search.py`, `embeddings.py`), hybrid fusion and the
  retrieval entry point (`retrieve.py`), re-ranking (`rerank.py`),
  query rewriting (`query_rewrite.py`), generation (`rag.py`), the
  CLI (`cli.py`)
- `eval/` - ground truth, metrics, the retrieval and LLM evals.
  `eval/results/` is committed
- `app/` - the Streamlit app, interaction logging (`feedback.py`),
  the dashboard (`pages/1_Dashboard.py`)
- `tests/` - pytest, one file per module under test. `pyproject.toml`
  puts `eval/`, `rag/`, `ingestion/`, `app/` and the root on the
  path, so tests import modules by bare name the way the scripts do
- `scripts/` - development tooling, not part of the app
- `schema.py` - the unified document schema
- `data/` - nothing is committed. `documents.jsonl`, vector indexes,
  episode catalogs, raw transcripts and `feedback.db` are local
- `docs/` - user-facing write-ups: the evaluation, concepts, the
  pipeline, the article, the course rubric. Not specifications

Rules

- `uv` only. Dependencies go in `pyproject.toml`, never a
  `requirements.txt`, and `uv.lock` is committed. Do not add a
  dependency without asking.
- Result figures live only in `docs/evaluation.md`. They change
  whenever the corpus or the ground truth is regenerated, and a
  stale number anywhere else is worse than none.
- Never seed synthetic rows into `data/feedback.db`. The dashboard
  is evidence of real usage.
- Per-source settings and every filter or skip pattern live in
  `ingestion/sources.yaml`, not in scripts. Quote date values there:
  an unquoted ISO date parses as `datetime.date` and raises a
  `TypeError` at runtime.
- Ingestion, chunking, retrieval and evaluation stay separate
  modules. Functions over classes until a hierarchy is genuinely
  justified.
- `PGVECTOR_URL` is the only switch to pgvector. Without it the CLI,
  the eval and the tests run with no infrastructure at all.
- After any change to `data/documents.jsonl` or to chunking, rebuild
  the local index (`rm data/vector_index_<model>.db && uv run
  rag/build_vector_index.py`), restart the container for pgvector,
  and re-run `eval/evaluate_retrieval.py`.
- If `MAX_CHUNK_TOKENS` changes, re-verify that chunks still fit the
  embedder's 512-token window.
- Any new environment variable goes in `.env.example`. No secrets
  are committed.
- `youtube-transcript-api` >= 1.2 has no static `get_transcript()`.
  Use `YouTubeTranscriptApi().fetch(video_id).to_raw_data()`.
- Inside a worktree, every ad hoc run uses `uv run`, never a bare
  `python`. See `_docs/process.md`.

Documents

- `_docs/spec.md` - the only specification, always current
- `_docs/decisions.md` - why things were decided, dated, append-only
- `_docs/process.md` - how work is organized
- `_docs/task-template.md` - the format a groomed issue body must
  be in
- `_docs/team/pm.md` - the PM role: grooms a task before anyone
  implements it
- `_docs/team/software-engineer.md` - the engineer role: implements
  one groomed task at a time
- `_docs/team/qa-engineer.md` - the QA role: checks finished work
  against the issue that specified it
- `_docs/team/reviewer.md` - the reviewer role: reads a milestone
  of code and says what is wrong with it
- `docs/project-guidelines.md` - the course rubric the project is
  scored against

Anyone working one of the four roles above - PM, engineer, QA,
reviewer - reads its own role file before doing anything else.
