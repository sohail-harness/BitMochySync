# Mochy native statistics import: implementation specification

**Status: design proposal — not a drop-in patch and not yet tested inside Mochy.**

## Goal

Import aggregate listening statistics from BitChord into Mochy's own Stats experience without inventing individual listening events.

## Non-negotiable data rules

1. Imported aggregates are stored separately from Mochy's `event` table.
2. Never create synthetic `Event` rows from monthly totals.
3. Never overwrite existing Mochy history.
4. Every import has a stable source fingerprint and an import ID.
5. Re-importing the same archive must be idempotent.
6. Imported values must be visibly labelled as imported aggregates where the UI combines or displays them.
7. Provide a preview, backup recommendation, and rollback before applying an import.

## Proposed storage

A Room entity may store one row per import, source track, and calendar month:

- `importId`: stable identifier for one import batch.
- `sourceFingerprint`: hash of the normalized source archive.
- `sourceApp`: e.g. `bitchord`.
- `sourceTrackId`: source-side identifier (not assumed equal to Mochy song ID).
- `mochySongId`: nullable matched Mochy song ID.
- `year`, `month`: source calendar bucket.
- `playCount`, `listenedMs`: source aggregates.
- `matchMethod`, `matchConfidence`: transparent match metadata.

Keep unmatched source tracks too; do not drop their totals just because the local library match is unresolved.

## Stats integration options

### Preferred first release: separate imported-statistics section

Add an "Imported statistics" section to Stats. It can show imported totals and matched/unmatched coverage without changing existing native event-based charts. This is accurate and does not silently mix unlike data.

### Later option: combined overview

Only combine imported aggregates with event-based Stats after the maintainers decide how to prevent double counting. For example, if a user already has some of the same plays in Mochy, a simple sum is wrong. The UI must explain the merge semantics.

## Matching

Matching should proceed conservatively:
1. Stable shared recording identifier, if both apps expose one.
2. Exact normalized title + artist + album/duration as supporting evidence.
3. Fuzzy matches only as suggestions requiring user confirmation.

Do not auto-merge ambiguous tracks. Keep unmatched rows in the imported archive.

## Database migration

Do not assume a specific current Room database version. The implementation must inspect Mochy's current version and migration registry at the exact commit being targeted, then add the next migration and register it in the existing migration chain. Never use destructive migration as a shortcut.

## Transaction and rollback

- Validate all rows before opening the write transaction.
- Insert the import batch and its rows atomically.
- Reject an import ID already present, or treat it as a no-op after verifying the same fingerprint.
- Rollback deletes only rows owned by that import ID.
- Do not update existing song totals or event rows in the first release.

## Required tests

- Empty archive and malformed rows.
- Negative or overflowing counts/durations.
- Month boundaries and timestamp/timezone handling.
- Duplicate import and interrupted import.
- Unmatched tracks retained.
- Ambiguous matching does not auto-apply.
- Rollback affects only one import batch.
- Existing Mochy Stats remain unchanged after importing aggregate-only data.
- UI labels imported aggregates and never presents them as individual play events.

## Upstream process

This feature changes Mochy's database and Stats UI. It must be implemented against a pinned Mochy commit, built and tested with the project's own Android toolchain, then submitted as a draft pull request for Mochy maintainers. BitMochySync cannot safely change the upstream app's private database from outside the app.
