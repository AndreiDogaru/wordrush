# 6. Build a milestone as a stack of branches

Date: 2026-12-18. Status: accepted.

## Context

A milestone touches tables, domain, application, infrastructure, API, tests and docs. Reviewed as one uncommitted change, it's hard to take in. Andrei wants to see big changes as a series of small steps.

## Decision

- **Each part of a milestone gets its own branch, stacked on the previous one.** Branch names are `<milestone>/<n>-<part>`, for example `rooms/1-tables`, `rooms/2-domain-tests`, `rooms/3-domain`. Failing tests and the code that passes them are separate branches.
- **Each branch is reviewed before it's committed.** Then the next branch starts on top of it.
- **Only the top branch is pushed.** Its pull request into `main` shows each branch's commit in order, and it's squash-merged as before. Branches in the middle may fail pytest, but never Ruff or Pyright.
- **`rebase.updateRefs` is on in the repo's Git config.** A fix committed to a lower branch reaches the ones above it with a plain `git rebase` from the top branch, which moves every branch in the stack.

## Consequences

- `main` still gets one commit per milestone. The steps are visible in the pull request, not in `main`'s history.
- The local branches are deleted once the pull request is merged.
- A fresh clone needs `git config rebase.updateRefs true` once.
