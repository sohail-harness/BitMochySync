# Architecture and discovery plan

## Target outcome

A play recorded in either app should eventually be reflected in the other app's own listening history, so that each app's native Stats screen can calculate the same totals.

A third-party statistics page or Last.fm scrobbling alone does not meet this requirement.

## Proposed components

- **BitChord adapter:** reads a BitChord backup/export and, if the app supports it, imports synchronized records.
- **Canonical history model:** represents a play independently of either app's internal schema.
- **Matching and deduplication:** identifies the same play across exports without silently merging uncertain matches.
- **Mochy adapter:** uses a documented import/API or a change accepted by the Mochy project.
- **Transfer report:** shows added, skipped, unmatched, and potentially duplicate records.

These are design targets, not implemented components.

## Critical feasibility check

Before writing a database adapter, verify:

1. Whether BitChord has a documented import route or supported database interface.
2. Whether Mochy exposes a documented listening-history import/API.
3. Whether a Mochy module is permitted to write listening history, or whether this requires a Mochy core change.
4. Whether either app changes its storage format between versions.

Do not write directly to a live app database unless the app explicitly documents that as supported. Prefer official import/export interfaces. Preserve an untouched backup and test against copies.

## Sync strategy

The first implementation should be **one-way import from a user-selected export**, not background bidirectional sync. This is easier to audit and safer to test.

After both adapters are proven, consider bidirectional sync with stable event IDs, conflict handling, and an explicit preview before applying changes.

## Duplicate handling

A play event may not have a shared ID between apps. Candidate matching can use track identity plus timestamps and duration, but a match is not guaranteed. Ambiguous events should be reported for review instead of silently discarded.

## Milestones

- [ ] M0: inspect formats and supported integration points.
- [ ] M1: finalize canonical event schema and sample fixtures.
- [ ] M2: implement parser and validation tests.
- [ ] M3: implement a safe dry-run import/report.
- [ ] M4: implement supported BitChord integration.
- [ ] M5: implement supported Mochy integration (or prepare an upstream core contribution).
- [ ] M6: test round trips and verify native Stats totals.
