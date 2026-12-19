# S-005: Git workflow

| Type | Status | Date | Decided by |
|---|---|---|---|
| Software | Accepted | 2026-12-19 | Project owner |

## Context

A single researcher works with AI agents on a private repository.

## Decision

- Commit directly on `main`.
- Agents commit work once the owner has approved it, and never push unless asked.
- Commit messages name the milestone or task, for example `M1: SEG-Y reader with header scalars`.
- STATUS.md changes go in the same commit as the work they describe.

## Alternatives considered

Feature branches and pull requests. Not needed for a single researcher at this stage. They can be
adopted later with a new record.

## Evidence

Owner decision, 2026-12-19.

## Consequences

The history on `main` is the project log. Evidence links in STATUS.md cite commits on `main`.
