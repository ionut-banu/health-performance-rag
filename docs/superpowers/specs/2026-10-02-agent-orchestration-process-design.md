# Agent orchestration process — design

Date: 2026-10-02
Status: approved in conversation, awaiting written-spec review

## Goal

Adopt the multi-agent development process used in
`../historian` — an orchestrator session dispatching PM, engineer, QA
and reviewer subagents over GitHub issues — adapted to a RAG project
whose correctness is measured by an eval harness rather than by an
oracle database.

The process exists to run real ongoing work: a test foundation,
retrieval-quality experiments, and cloud deployment, in that order.

## Decisions taken while designing

- Purpose: real ongoing work, not a showcase (backlog is seeded).
- In-flight embedding experiment (BGE/E5) is committed to `main` as
  the last pre-process commit. `MRR_Improvement_Plan.md` becomes
  backlog issues, `MRR_Improvement_Findings.md` becomes a
  `decisions.md` entry, and both files are deleted.
- Oracle: two gates — tests (count never goes down) and the
  retrieval baseline (see "Oracle").
- Milestone order: M1 Test foundation, M2 Retrieval quality, M3 Cloud
  deployment.
- Structure: a faithful port of historian's layout. Not merged into
  `docs/`; no `.claude/agents/` role copies.

## 1. File layout

`docs/` stays as is — it is user-facing (evaluation write-up,
concepts, pipeline, article, rubric). `_docs/` is the working
agreement.

| File | Content |
|---|---|
| `CLAUDE.md` | exactly `@AGENTS.md` |
| `AGENTS.md` | one-line description; Commands; Layout; Rules; Documents; "anyone working a role reads its role file first" |
| `_docs/spec.md` | the only specification, always current |
| `_docs/decisions.md` | dated, append-only, newest last |
| `_docs/process.md` | orchestrator lifecycle and rules |
| `_docs/task-template.md` | groomed issue format |
| `_docs/team/pm.md` | PM role |
| `_docs/team/software-engineer.md` | engineer role |
| `_docs/team/qa-engineer.md` | QA role |
| `_docs/team/reviewer.md` | milestone reviewer role |

### AGENTS.md

- Commands: `uv sync`, `uv run pytest`, the three ingestion steps,
  the index rebuild, `eval/evaluate_retrieval.py`,
  `eval/evaluate_llm.py`, the Streamlit app, `docker compose up`,
  `scripts/worktree.sh`.
- Layout: `ingestion/`, `rag/`, `eval/`, `app/`, `tests/`,
  `scripts/`, `schema.py`, `data/` (what is committed vs ignored).
- Rules carried over from today's CLAUDE.md:
  - `uv` only, never `requirements.txt`; commit `uv.lock`
  - no new dependency without asking
  - result figures live only in `docs/evaluation.md`
  - never seed synthetic feedback rows
  - quote YAML date values
  - filter/skip patterns live in `ingestion/sources.yaml`, not scripts
  - functions over classes for pipeline code
  - new env vars go in `.env.example`
  - after any change to `data/documents.jsonl`, rebuild both indexes
    and re-run the retrieval eval
  - `youtube-transcript-api` >= 1.2 API gotcha

### _docs/spec.md

- §1 Scope and definition of done — problem statement; non-goals:
  recipe data, an orchestrator (Airflow etc.), synthetic feedback.
- §2 Data and ingestion — sources, unified document schema,
  chapter sub-chunking, normalization.
- §3 Retrieval and generation — keyword, vector (sqlitesearch locally,
  pgvector when `PGVECTOR_URL` is set), hybrid RRF, cross-encoder
  rerank, query rewriting (off), basic vs agentic generation.
- §4 Evaluation — ground truth, exact-id matching, chapter match,
  the baseline rule.
- §5 Interface and monitoring — Streamlit app, feedback logging,
  dashboard.
- §6 Deployment — docker-compose; cloud target to be decided in M3.
- §7 Milestones — Zoomcamp modules 1-7 as done history; M1-M3 and v2
  as current. Rubric pointer to `docs/project-guidelines.md`.

### _docs/decisions.md — backfilled entries

- 2026-07-22 recipe data scoped out
- 2026-07-23 no orchestrator
- sub-chunking over whole-chapter chunks
- hybrid+rerank as the default retrieval path
- query rewriting off (measured harmful)
- basic RAG over agentic (better and cheaper)
- pgvector in Docker, sqlitesearch as infra-free default
- MiniLM kept over BGE-base/E5-base
- rerank candidate pool stays at 20 (from the MRR findings file)
- 2026-10-02 adopting this process

Dates are taken from git history where an entry has no recorded date.

## 2. Process adaptations

Carried over unchanged in substance from historian:

- The main session is the orchestrator. It does not groom,
  implement, test or fix.
- Lifecycle: pick issue, PM grooms, engineer implements on a branch
  in its own worktree, QA verifies, FAIL loops back, PASS: the
  orchestrator pushes and opens a PR with `Closes #N`, then stops.
  A human merges.
- Three-round ceiling on the QA loop, then decide (criterion wrong,
  task too large, spec wrong, or real limitation).
- Progress lives in issues; no checklist or plan files.
- Reviewer runs once per milestone; findings become issues.
- GitHub text is never hard-wrapped; `_docs/` is wrapped at ~70.
- The spec is binding; any other document describing what the
  system should do is stale. README describes what exists.
- A model is named on every dispatch.

### Oracle

Gate 1 — tests. `uv run pytest` passes and the test count never goes
down.

Gate 2 — retrieval baseline. For any issue labelled
`area: retrieval`, `area: ingestion` or `area: eval`:

- run `uv run eval/evaluate_retrieval.py` on the full 750 pairs,
  against the MiniLM sqlitesearch index
- report `hybrid+rerank` MRR and HR@1 before and after
- keyword is the control: it must be identical to four decimals
- a drop is FAIL, except on `kind: experiment` issues
- an experiment's deliverable is the measured result, a
  `docs/evaluation.md` update, and a `decisions.md` entry; "it lost"
  is a valid PASS

`eval/evaluate_llm.py` costs money and runs only when an issue's
acceptance criteria name it.

QA verdict lines replace historian's Differential/Fuzzer lines:

    Tests: uv run pytest, 31 passed, 0 failed (count 27 -> 31)
    Retrieval: hybrid+rerank MRR 0.4286 -> 0.4291, HR@1 0.3307 -> 0.3320; keyword control unchanged

or `Retrieval: n/a, no retrieval-path change`.

"Break it and watch it fail" carries over unchanged.

### Worktrees

`scripts/worktree.sh <N> <slug>`:

- `git worktree add ../health-performance-rag-issue-<N> -b issue-<N>-<slug>`
- symlinks into it: `.env`, `data/vector_index_*.db`,
  `data/all_*_episodes.json`, `data/raw_transcripts/`
- does not link `data/feedback.db`; a test run gets a fresh one
- prints the path

An issue that rebuilds an index replaces the symlink with a real
copy first and never writes through it. Every command in a worktree
uses `uv run`, never bare `python`.

### Labels and milestones

- `kind:` feature, bug, chore, process, experiment
- `area:` ingestion, retrieval, eval, app, infra, tests, docs
- `from:` review, qa
- `blocked`
- stock GitHub labels deleted; open issue #1 (peer review) untouched
- milestones: M1 — Test foundation, M2 — Retrieval quality,
  M3 — Cloud deployment, v2 — Backlog

### Models

PM and QA: Sonnet. Engineer: Sonnet by default, Opus for design-heavy
work. Reviewer: Opus. Escalation: one tier up.

### Role-specific content

PM edge cases:

- does this change what the eval measures?
- does it need an index rebuild?
- no results, empty or degenerate query
- `PGVECTOR_URL` unset, `OPENAI_API_KEY` unset
- keyword search, CLI and eval stay runnable without infrastructure

Reviewer's required structure:

- ingestion, retrieval and eval stay separate modules
- `PGVECTOR_URL` is the only switch for the vector backend
- eval harness and CLI run without Docker
- patterns live in `sources.yaml`
- result figures live only in `docs/evaluation.md`

## 3. Bootstrap

Done directly by the orchestrator session, once, outside the loop.

1. Commit the embedding experiment: the 7 modified files and
   `eval/results/retrieval_{bge,bge_noprefix,e5,chapter}.*`.
   `docs/article/` is left untracked.
2. Write the documents from §1 and §2. Record the candidate-pool
   finding in `decisions.md`; delete `MRR_Improvement_*.md`; delete
   the stale `defer-retrieval-config-yaml` memory.
3. `uv add --dev pytest`; move `eval/test_metrics.py` to
   `tests/test_metrics.py`; `uv run pytest` green; record the count.
4. Add `scripts/worktree.sh`; verify by creating a throwaway worktree,
   running `uv run pytest` and one retrieval query in it, removing it.
5. GitHub: create labels and milestones; delete stock labels.
6. Seed the backlog as ungroomed issues:
   - M1: tests for RRF fusion, chunk windowing, normalize filler
     stripping, embedding prefixes, feedback logging
   - M2 (`kind: experiment`): RRF_K sweep; alternative
     cross-encoders; the 31% chapter-recall gap (larger hybrid
     candidate pool before rerank, chapter-title boosting);
     source-specific tuning
   - M3: cloud deployment (target chosen by the user while grooming)
   - v2: README screenshots, `kind: chore`, done by a human
7. Commit in logical commits. Remove this design file in the last
   commit, since `_docs/` supersedes it and git history keeps it.
   Stop: no push, no loop start until asked.

## Verification

- `uv run pytest` green, count recorded
- worktree script round-trips (create, test, query, remove)
- `gh label list` and milestones match §2
- every path referenced in `AGENTS.md` and `_docs/` exists
- issues exist under the right milestones and labels

## Out of scope

- Running the loop on any issue
- Pushing to the remote
- Changes to `docs/` content other than what the embedding commit
  already contains
