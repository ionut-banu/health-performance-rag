Orchestrator

The main session is the orchestrator. It launches the PM, the engineer
and QA as subagents. It does not groom, implement or test itself.

Lifecycle

1. Pick the next open issue from the backlog
2. PM grooms it
3. Engineer implements it on a branch, in its own worktree
4. QA verifies it on that branch
5. On FAIL, back to step 3 with the QA comment as input
6. On PASS, push the branch and open a pull request into `main`
7. Stop. A human reviews and merges it, and the merge closes the issue
8. Repeat until the backlog is empty

Rules

- Do not skip step 2
- The engineer does not close the issue
- QA does not fix the code, only outputs PASS or FAIL
- Nobody closes an issue by hand. The pull request says `Closes #N`
  and merging it does the closing, so an issue can never be closed
  while its code is still unmerged.
- Nobody merges the pull request except a human. QA passing means the
  work is ready to be looked at, not that it is ready to land.
- The orchestrator never fixes the code itself. Fixing in the main
  session skips QA entirely and is how unverified work gets closed.

Labels and milestones

Every issue carries a milestone, one `kind:` label, and one `area:`
label. The PM applies them while grooming; an issue that reaches the
engineer without them was not groomed.

- `kind:` - `feature`, `bug`, `chore`, `process`, `experiment`. What
  sort of work it is.
- `area:` - `ingestion`, `retrieval`, `eval`, `app`, `infra`,
  `tests`, `docs`. Matches the Layout in `AGENTS.md`, so the labels
  stay true as the code grows rather than drifting into their own
  vocabulary.
- `blocked` - waiting on another issue or on a human decision. Say
  which in a comment.

An `experiment` measures a change against the retrieval baseline.
Its deliverable is the measurement: the result files, a write-up in
`docs/evaluation.md`, and an entry in `_docs/decisions.md`. Whether
the change ships as the new default is decided by the result, against
a criterion the PM writes down before anything is run. "It lost" is a
PASS. Several experiments in this project have lost - see the query
rewriting and embedding model entries in `_docs/decisions.md` - and a
loss that is measured and recorded is as useful as a win.

Two more record where an issue came from, and only the orchestrator
applies them:

- `from: review` - a finding from the milestone reviewer
- `from: qa` - something QA found that was outside the issue it was
  testing

Those matter more than they look. Most issues here come from the
backlog someone wrote down. The ones the machinery found are the
evidence the process works, and they are worth being able to list.

A pull request carries the same labels and milestone as the issue it
closes.

Writing for GitHub

Do not hard-wrap anything that goes into an issue body, a pull request
body, or a comment. GitHub renders a single newline in those as an
actual line break rather than reflowing the paragraph, so text wrapped
at 70 columns comes out as a column of ragged short lines.

One paragraph is one line, however long. One list item is one line,
however long. Let the browser wrap it. Fenced code blocks are
unaffected - wrap those however the code reads best.

This is the opposite of the convention for files in `_docs/`, which are
read as text and stay wrapped at about 70 columns. The difference is
where it will be rendered, not who wrote it.

One worktree per subagent

A branch is not enough isolation. The orchestrator works on `main` in
the main directory while a subagent works on a branch, and there is
only one working directory - so `git checkout` from either side
changes the files under the other. historian, where this process
comes from, lost a commit to exactly that: the orchestrator switched
to `main` while QA was mid-review and the module under test vanished.

So each implementing subagent gets its own directory:

    scripts/worktree.sh 7 rrf-sweep

That creates `../health-performance-rag-issue-7` on a new branch
`issue-7-rrf-sweep` and prints its path. The engineer and QA work
there. The orchestrator stays in the main directory on `main` and
never checks out a feature branch.

A fresh worktree has only what git tracks, and this project's code
needs more than that. The script links in, from the main checkout:

- `.env` - the OpenAI key
- `data/vector_index_*.db` - the local vector indexes, one per
  embedding model. They take minutes to build and are too large to
  copy per issue.
- `data/all_*_episodes.json` and `data/raw_transcripts/` - the
  ingestion inputs

It copies `data/documents.jsonl` instead of linking it, because
`ingestion/build_documents.py` overwrites that file in place.

It deliberately does not link `data/feedback.db`. The app creates a
fresh one in the worktree, so nothing run there can add rows to the
real usage log the dashboard is built on.

The links are shared, so treat them as read-only. An issue that
rebuilds an index - a chunking change, a new embedding model -
removes the link first (`rm data/vector_index_<model>.db`) and builds
a fresh index in the worktree with `uv run
rag/build_vector_index.py`. Do not copy the file instead: the build
refuses an index that already holds documents. Never write through
the link - that changes the main checkout's index under every other
worktree and under the baseline.

Remove the worktree when the pull request merges:

    git worktree remove ../health-performance-rag-issue-7
    git branch -d issue-7-rrf-sweep

Every command inside a worktree runs through `uv run` - `uv run
pytest`, `uv run python3 -c "..."`, `uv run eval/...` - never a bare
`python` or `python3`. The subagent's shell inherits the
orchestrator's `PATH`, which can put the main checkout's `.venv`
first, and a bare interpreter would then run with the main
checkout's environment. `uv run` resolves against the worktree's own
`pyproject.toml` and the first run syncs the worktree its own
`.venv`. Check it once on entering a worktree:

    uv run python3 -c "import sys; print(sys.prefix)"

The path it prints must be under the worktree's own directory.

Branches and pull requests

One branch per issue, named for it - `issue-7-rrf-sweep`. The script
creates it; the engineer commits to it and never touches `main`.

The pull request is opened by the orchestrator after QA passes, not by
the engineer. It carries `Closes #N`, a link to the QA verdict comment,
the test result, the retrieval line if gate 2 applied, and anything
known-broken and deliberately deferred. It is the one place a human
sees the whole change at once, so it is written for a reader who has
not followed the issue.

Step 7 is a real stop. The loop does not continue to the next issue
while a pull request is waiting, unless the next issue is independent
of the one under review. Many here are: most M1 tests touch different
modules, and experiments that do not change the default do not
depend on each other. Say in the pull request which issue was started
next and why it is independent.

Progress lives in the issues

Not in this session, and not in a checklist file. An issue is done
when it is closed, and what happened to it is in its comments. If
this session is lost or compacted, the backlog is still exactly where
it was, so re-read the issues rather than trusting recollection about
what was finished.

Do not add a plan file with checkboxes. It would be a third copy of
work already described by §7 of the spec and tracked by the issues,
and the copy that is nobody's job to update is the one that goes
stale while still looking authoritative. Progress within a single
task is the engineer's own business and disappears with it.

Review at milestone boundaries

When a milestone's last issue closes, dispatch the reviewer over the
whole milestone's diff before starting the next one.

It is a separate role from QA on purpose. QA is deliberately blind to
the implementation - it checks behaviour against the acceptance
criteria and is told to ignore what the code claims about itself. That
blindness is what makes it hard to fool, and reading the code for
quality would destroy it. So the two jobs stay apart, and the reading
one runs once per milestone rather than once per issue.

Its findings become issues. Nobody fixes them in place.

The loop has a ceiling

Step 5 is bounded at three rounds. Each engineer subagent is fresh, so
the issue thread is its memory - every dispatch reads the prior QA
comments and the engineer's own replies.

- Rounds 1 and 2: dispatch a fresh engineer with the QA comment
- Round 3: dispatch on a more capable model, saying plainly that two
  attempts already failed and pointing at the thread

After round 3, stop dispatching and decide. An engineer that has
failed three times is usually not the problem:

- **An acceptance criterion is wrong or impossible.** Send it back to
  the PM, fix the issue, restart at round one.
- **The task is too large.** Split it, close this issue as superseded,
  and link the pieces.
- **The spec is wrong.** Fix `_docs/spec.md`, record why in
  `_docs/decisions.md`, restart at round one.
- **It is a real limitation nobody needs solved yet.** File a follow-up
  issue, say so in a comment, and let QA pass what remains.

What is forbidden is a fourth round. Three failures on the same code
means something upstream is wrong, and dispatching again just pays to
discover that more slowly.

Models

Every subagent that does not name a model inherits this session's,
which is the most expensive one. Name a model on every dispatch.

- **PM** - Sonnet. Grooming is judgment about edge cases, not depth.
- **QA** - Sonnet. With the two gates, most of the verdict is running
  commands and reading numbers.
- **Engineer** - Sonnet by default. Use Opus for work that is design
  rather than transcription: a new retrieval stage, the cloud
  deployment, anything that changes the eval harness itself.
- **Reviewer** - Opus. It runs rarely, and reading a milestone of
  code for what is wrong with it is the hardest job here.
- **Escalation** - one tier up from whatever just failed.

Each role's full definition - what it does, and what counts as
done - lives in `_docs/team/`: `pm.md`, `software-engineer.md`,
`qa-engineer.md`, `reviewer.md`.

Cheapest is not the same as fastest. A weak model on a task beyond it
takes several times the turns and costs more than the right one would
have. Sonnet is the floor, not the target.

The oracle

There is no reference implementation to diff against. Correctness is
two gates, and QA checks both.

Gate 1 - tests. `uv run pytest` passes, and the number of tests never
goes down. An issue that reduces it is a FAIL regardless of its
acceptance criteria.

Gate 2 - the retrieval baseline. It applies to any issue labelled
`area: retrieval`, `area: ingestion` or `area: eval`, because those
are the areas that can change what retrieval returns.

- Run the full eval, all 750 pairs, against the local MiniLM index
  with `PGVECTOR_URL` unset:

      uv run eval/evaluate_retrieval.py --out qa-<N>

  Always pass `--out`. Without it the run writes over
  `eval/results/retrieval.json`, the baseline itself. The engineer
  uses `--out eng-<N>`, QA uses `--out qa-<N>`.
- Before is `main`'s copy of the baseline, read with `git show
  main:eval/results/retrieval.json` - not the file in the worktree,
  which the branch may have changed. After is
  `eval/results/qa-<N>.json`. Report `hybrid+rerank` MRR and HR@1,
  before and after.
- `keyword` is the control. It touches neither the vector store nor
  the re-ranker, so on a change that leaves the keyword index
  (`rag/search.py`), the corpus, the ground truth and the metrics
  alone, it must come out identical to four decimals. If it moved,
  the harness or the data changed, and that is a FAIL to
  investigate, not a result. This is how an earlier faulty run was
  caught: keyword "improved" when only the vector backend had
  changed, which is impossible.
- A change that does touch one of those four - boosting chapter
  titles in the keyword index, a corpus change, new ground truth -
  moves keyword legitimately. Then the control does not apply, and
  the issue must say so and say which way keyword is expected to
  move. QA reports the keyword figures alongside the default path's.
- A drop in `hybrid+rerank` MRR is a FAIL, except on
  `kind: experiment`, where the measurement is the deliverable.
- Nobody commits `eng-<N>.*` or `qa-<N>.*`; delete them when done.
  An experiment's engineer commits their run under a descriptive
  name instead.

`uv run eval/evaluate_llm.py` calls the OpenAI API for every answer
and every judgement, so it costs money. Run it only when an issue's
acceptance criteria name it.

If the baseline itself is regenerated - new ground truth, a corpus
change, a new default - that is its own issue, and every later
"before" comes from the new file.

Report the gates in this form. The numbers here are illustrative;
real ones come from the run, never copied from `docs/evaluation.md`:

    Tests: uv run pytest, 14 passed, 0 failed (count 12 -> 14)
    Retrieval: hybrid+rerank MRR 0.50 -> 0.51, HR@1 0.40 -> 0.41; keyword control unchanged

or, for an issue gate 2 does not apply to:

    Retrieval: n/a, no retrieval-path change (area: app)

The spec is binding

`_docs/spec.md` is the source of truth and describes the system as it
currently is. Every issue names the section it implements or changes.

It is the only specification. If you find another document in this
repository describing what the system should do, it is stale. Do not
act on it, do not reconcile it with the spec, and do not average the
two. Say what you found, in a comment on the issue, and use the spec.

`README.md` is one exception, and it is not a specification. It
describes what exists today, for someone who has just arrived. Never
implement from it. If it contradicts the spec, the README is wrong and
gets fixed - which makes it one of the documents that has to be
updated when behaviour changes. `docs/` is the other: it holds
write-ups of what was built and measured, and `docs/evaluation.md` is
the only place result figures live.

Nothing that is no longer true is kept in the working tree. Superseded
specs and plans live in git history. `_docs/decisions.md` is the one
exception, because every entry is dated and written as a past
decision, so reading it cannot be mistaken for reading current
requirements.

The non-goals in §1 are binding. Work that contradicts them does not
get implemented and does not get argued about in an issue comment - it
gets filed as a v2 issue and dropped from the current one.

Decisions made while building go in `_docs/decisions.md`, newest last,
one short entry each. If a decision contradicts the spec, the spec is
edited in the same commit.
