Decisions made while building. Newest last, one short entry each.

If a decision contradicts `_docs/spec.md`, edit the spec in the same
commit that records the decision here.

Entries before 2026-10-02 were backfilled from the project's earlier
CLAUDE.md and git history when this file was created; their dates
are the commits that made them.

---

2026-07-20 - Basic RAG is the default generator, not agentic

Judged by an LLM against the reference passage, basic `rag()`
answered better than `agentic_rag()` and costs one model call
instead of several. Agentic stays available behind `--agentic` and
in the app, because it is the more interesting design and the rubric
asks for multiple approaches evaluated, not for the fancier one.

2026-07-21 - Chapters are sub-chunked, not retrieved whole

Whole chapters had a median of roughly 1,300 embedding tokens
against the model's 512-token window, so nearly all were truncated.
Truncation looked like the cause, but keyword search - which is
never truncated - lost just as much accuracy on the same chunks. The
cause was size: one representation cannot localize a specific moment
in a fifteen-minute chapter. Sub-chunking into ~350-token windows
fixed both, and made cross-encoder re-ranking possible, since every
chunk now fits its input too.

2026-07-21 - Hybrid search with cross-encoder re-ranking is the default

It is the measured winner on the ground truth, and re-ranking is the
largest single gain of anything tried. `retrieve()`'s defaults track
whichever configuration currently wins; the evaluation pins every
flag explicitly so a changed default cannot silently change what an
approach measures.

2026-07-21 - Query rewriting ships off

Implemented and evaluated, and it measurably hurt. The rewrites are
fluent but more generic: they discard the specifics that pin one
passage. The eval questions are already well-formed, which is the
case where rewriting has nothing to add. It might earn its keep on
vague or conversational input, which the eval does not contain. It
stays in the code, opt-in, because the rubric awards it and the
result is reproducible.

2026-07-22 - Recipe data is out of scope

RecipeNLG and USDA FoodData Central were in the original plan. They
were dropped to keep the project about retrieval over one kind of
document done well. The `"recipe"` Literals in `schema.py` are
harmless leftovers and were not worth a migration.

2026-07-22 - pgvector in Docker, sqlitesearch everywhere else

The container stack uses Postgres with pgvector, which the rubric's
containerization criterion rewards. Locally, `sqlitesearch` needs no
running service, so the CLI, the eval and the tests run on a laptop
with nothing started. `PGVECTOR_URL` is the only switch. The
migration was checked against the same ground truth with keyword as
a control: keyword never touches the vector store, so it had to come
out identical, and it did.

2026-07-23 - No orchestrator

The rubric gives full ingestion marks to "an automated Python script
or a special tool", and the three resumable scripts already earn
them, so Airflow would add nothing to the score. The project is
about RAG, not data engineering. Ingestion is a one-time build that
is done and committed, so there is no recurring job to schedule. A
scheduler, a metadata database and a webserver would bloat
docker-compose and work against "clone and run" for a pipeline
reviewers are told not to run.

2026-07-27 - The re-rank candidate pool stays at 20

A larger pool gives the cross-encoder more to choose from, so it was
tried at 30. On a 100-pair subsample it scored slightly lower than
20, not higher. The subsample is small, so this is "no evidence a
larger pool helps", not proof that 20 is optimal. The other ideas
from that round - sweeping the RRF constant, larger cross-encoders,
per-source tuning - became M2 issues.

2026-08-31 - MiniLM stays the embedding model

BGE-base and E5-base, both twice MiniLM's size and dimension, were
tested on the full ground truth. Neither changed the dominant
failure: the default path misses the right chapter entirely on a
large share of questions, and chapter-level recall for the vector
arm did not improve with either. A small gain on the default path
was not worth carrying a second model and doubling the index. BGE's
documented query prefix measured worse than no prefix, which is why
the prefixes are declared per model in `rag/embeddings.py` rather
than assumed. Figures are in `docs/evaluation.md`.

2026-10-02 - Development process adopted from historian

The remaining work - a test suite, retrieval experiments, cloud
deployment - is real ongoing work, not a one-off, and benefits from
the same loop that runs historian: an orchestrator that does not
write code, groomed issues, an engineer per issue in its own
worktree, blind QA, a reviewer per milestone, and a human merge.

historian's oracle is SQLite. This project has no reference
implementation to diff against, so correctness is two gates instead:
the test count never goes down, and changes on the retrieval path
are measured against the committed eval baseline with keyword as a
control. Experiments are a kind of issue of their own, because "it
lost" is the expected outcome of most of them and has to be a PASS.

The earlier CLAUDE.md was split by lifecycle: commands and rules
into AGENTS.md, what the system is into `_docs/spec.md`, and why
into this file. The design and plan used to set this up were deleted
once `_docs/` existed; they are in git history.

2026-12-26 - The transcripts are no longer committed

`data/documents.jsonl` held the text of 337 podcast episodes, which
belongs to their creators, so it was removed from the repo. The cost
is that a fresh clone has to run ingestion before anything else
works, and a corpus built later will not match the evaluated one
exactly. This replaces the "done and committed" reasoning in
"No orchestrator" above. That decision still stands: ingestion is a
one-time build with no recurring job to schedule.
