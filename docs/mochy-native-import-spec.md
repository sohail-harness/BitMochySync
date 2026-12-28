# Mochy native statistics import: implementation specification

**Status: design proposal — not a drop-in patch and not yet tested inside Mochy.**

## Goal

Import aggregate listening statistics from BitChord into Mochy's own Stats experience without inventing individual listening events.

## Verified findings from the supplied exports

The supplied files were inspected on 2026-12-28:

### BitChord backup

- Export identifies itself as BitChord version 1.11.1.
- It contains monthly buckets for 2026-09 through 2026-12.
- There are 1,042 monthly track rows and 852 distinct track IDs across those buckets.
- Summed track play counts are 731; summed track listening duration is 155,897,117 ms.
- Daily per-track aggregates are incomplete for September and October. September has no `trackDays` entries; October's `trackDays` sum to 47 plays against 213 monthly track plays. November and December daily aggregates each sum to their respective monthly track play totals (314 and 123).
- Therefore, monthly totals are the dependable baseline. Daily charts must only use source days actually present; missing days must not be reconstructed.

### Mochy export

- The ZIP manifest identifies `mochy-transfer` version 1, Mochy app version 10.5.0 build#1327, and database version 51.
- The manifest reports 178 songs, 9 playlists, and 207 plays.
- `database/library.db` contains the actual `event` table with 207 rows, covering November and December 2026; those rows reference 202 distinct song IDs.
- The same database has 452 song rows and an empty `playCount` table (0 rows). The 207 event records are the concrete existing Mochy listening history and must be preserved.
- Of the 207 Mochy event rows, 172 reference IDs also present in the BitChord monthly track export (167 distinct shared IDs). Shared IDs identify the same track, not necessarily the same listening occurrence. They are not sufficient evidence for deduplicating plays.

These are facts about the supplied exports, not a substitute for inspecting Mochy's source code at the exact target commit.

## Non-negotiable data rules

1. Imported aggregates are stored separately from Mochy's `event` table.
2. Never create synthetic `Event` rows from monthly totals or incomplete daily aggregates.
3. Never overwrite existing Mochy history.
4. Every import has a stable source fingerprint and an import ID.
5. Re-importing the same archive must be idempotent.
6. Imported values must be visibly labelled as imported aggregates where the UI combines or displays them.
7. Provide a preview, backup recommendation, and rollback before applying an import.
8. Track-ID overlap must not be treated as play-event overlap; track identity is not occurrence identity.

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

Only combine imported aggregates with event-based Stats after the maintainers decide how to prevent double counting. The exports contain shared track IDs, but no reliable cross-app occurrence identifier. A simple sum may therefore overcount, while subtracting by track ID would incorrectly discard legitimate plays. The UI must explain the merge semantics.

## Matching

Matching should proceed conservatively:
1. Stable shared recording identifier, if both apps expose one.
2. Exact normalized title + artist + album/duration as supporting evidence.
3. Fuzzy matches only as suggestions requiring user confirmation.

Do not auto-merge ambiguous tracks. Keep unmatched rows in the imported archive.

## Database migration

The supplied export reports database version 51, but this alone does not identify the correct next migration or migration registration in source. The implementation must inspect Mochy's current version and migration registry at the exact commit being targeted, then add the next migration and register it in the existing migration chain. Never use destructive migration as a shortcut.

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
- Existing Mochy event rows and native Stats remain unchanged after importing aggregate-only data.
- UI labels imported aggregates and never presents them as individual play events.
- Partial/missing daily data remains missing rather than being fabricated.

## Upstream process

This feature changes Mochy's database and Stats UI. It must be implemented against a pinned Mochy source commit, built and tested with the project's own Android toolchain, then submitted as a draft pull request for Mochy maintainers. BitMochySync cannot safely change the upstream app's private database from outside the app.

**Current blocker:** the supplied Mochy ZIP is an app data export, not the Android source project. It gives us the real database schema and existing events, but not the Kotlin/Room entities, migration registry, or Stats UI implementation needed to make a verified Mochy code change.
