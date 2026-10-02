Do not hard-wrap this. GitHub turns a single newline in an issue body
into a line break, so wrapped prose renders as ragged short lines. One
paragraph per line, one list item per line, however long. See "Writing
for GitHub" in `_docs/process.md`.

## Goal

One or two sentences on what should be true when this is done.

## Spec

The section of `_docs/spec.md` this implements or changes, and anything in it that this task deliberately does not cover yet.

## Acceptance criteria

- [ ] A statement you can check by running something
- [ ] One line per case, including the awkward ones
- [ ] What happens with no results, or an empty query
- [ ] What happens when `PGVECTOR_URL` or `OPENAI_API_KEY` is unset

## Gates

- Tests this adds, and the expected test count after
- Whether gate 2 applies (`area: retrieval`, `ingestion` or `eval`), and whether keyword is a control - it is not when the change touches the keyword index, the corpus, the ground truth or the metrics
- For an experiment: the hypothesis, and the result that would ship it as the new default

## Out of scope

- Something that does not belong in this task, moved to #TASK-NUMBER

## Constraints

- Files this should stay inside
- Libraries to use
- Guidelines to follow
- Whether an index must be rebuilt, and so built fresh in the worktree rather than linked
