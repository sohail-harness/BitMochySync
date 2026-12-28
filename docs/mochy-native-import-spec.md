# Mochy native statistics import: implementation specification

**Status: design proposal — not a drop-in patch and not yet built or tested inside Mochy.**

## Goal

Import aggregate listening statistics from BitChord into Mochy's own Stats experience without inventing individual listening events.

## Verified findings from the supplied exports

The supplied files were inspected on 2026-12-28:

### BitChord backup

- Export identifies itself as BitChord version 1.11.1.
- It contains monthly buckets for 2026-09 through 2026-12.
- There are 1,042 monthly track rows and 852 distinct track IDs across those buckets.
- Summed track play counts are 731; summed track listening duration is 155,897,117 ms.
- Daily per-track aggregates are incomplete for September and October. September represents 0 of 81 monthly plays; October represents 47 of 213. November and December daily aggregates each match their monthly track play totals (314 and 123).
- Therefore, daily charts must only use source days actually present; missing days must not be reconstructed.

### Mochy export

- The ZIP manifest identifies `mochy-transfer` version 1, Mochy app version 10.5.0 build#1327 and database version 51.
- The manifest reports 178 songs, 9 playlists, and 207 plays.
- `database/library.db` contains the actual `event` table with 207 rows, covering November and December 2026; those rows reference 202 distinct song IDs.
- The same database has 452 song rows and an empty `playCount` table (0 rows). The 207 event records are the concrete existing Mochy listening history and must be preserved.
- Of the 207 Mochy event rows, 172 reference IDs also present in the BitChord monthly track export (167 distinct shared IDs). Shared IDs identify the same track, not necessarily the same listening occurrence. They are not sufficient evidence for deduplicating plays.

## Verified Mochy 10.5.0 source findings

The public Mochy source branch `build-10.5.0` was inspected at commit `fcfba8ae91b5f0ed194391ed100e9e1af5719e29`, which matches the export's app version and database version.

- `MusicDatabaseVersion` is 51, and the registered handwritten migration chain ends at `MIGRATION_50_51`. A schema change on this exact source branch therefore needs a new registered 51-to-52 migration.
- `Event` stores one `songId`, timestamp, and `playTime` per event.
- The native Stats implementation in `RecapData.kt` calls `recapEvents(from, to)` and calculates its metrics from those event rows: total listening time, play count, per-song ranking, artist/album counts, weekday/hour buckets, and day/month buckets.
- The existing `playCount` table is a separate monthly per-song count table, but the native Stats recap aggregation does not read it. Merely inserting rows into `playCount` will not transfer the requested native Stats screen.
- The source has a destructive migration fallback if Room cannot find a migration path. The new migration must be registered correctly and must never use destructive recreation.

These findings make the implementation target clearer, but a source-level patch still needs a build and tests against the exact branch.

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

### Preferred first release: separate imported-statistics section inside native Stats

Add an "Imported statistics" section to the native Stats screen. It can show imported monthly totals, track rankings, and matched/unmatched coverage without changing existing event-based calculations. For days where BitChord has complete track-day aggregates, those can be displayed as imported daily data. September and October must be labelled as incomplete for per-track daily history.

### Later option: combined overview

Only combine imported aggregates with event-based Stats after maintainers decide how to prevent double counting. The exports contain shared track IDs, but no reliable cross-app occurrence identifier. A simple sum may overcount, while subtracting by track ID would incorrectly discard legitimate plays. The UI must explain merge semantics.

## Matching

Matching should proceed conservatively:
1. Exact shared video/recording ID, when IDs are known to represent the same recording.
2. Exact normalized title + artist + album/duration as supporting evidence.
3. Fuzzy matches only as suggestions requiring user confirmation.

Do not auto-merge ambiguous tracks. Keep unmatched source rows in the imported archive.

## Database migration

For the inspected `build-10.5.0` source branch, the current Room version is 51 and `AllMigrations` ends at 50-to-51. A schema addition must introduce and register `MIGRATION_51_52` in `AllMigrations`, update `MusicDatabaseVersion` to 52, and update any other database construction paths if the source branch has them. Verify the migration on a copy of the supplied version-51 database. Never use destructive migration as a shortcut.

## Transaction and rollback

- Validate all rows before opening the write transaction.
- Insert the import batch and its rows atomically.
- Reject an import ID already present, or treat it as a no-op after verifying the same fingerprint.
- Rollback deletes only rows owned by that import ID.
- Do not update existing song totals or event rows in the first release.

## Required tests

- Empty archive and malformed rows.
- Negative or overflowing counts/durations.
- Month boundaries and timezone handling.
- Duplicate import and interrupted import.
- Unmatched tracks retained.
- Ambiguous matching does not auto-apply.
- Rollback affects only one import batch.
- Existing Mochy event rows and native Stats event-based results remain unchanged after importing aggregate-only data.
- UI labels imported aggregates and never presents them as individual play events.
- Partial/missing daily data remains missing rather than being fabricated.
- Migration 51-to-52 preserves every existing row and works against the supplied version-51 export database.

## Upstream process

This feature changes Mochy's database and Stats UI. It must be implemented against the pinned source branch, built and tested with the project's Android toolchain, then submitted as a draft pull request for Mochy maintainers. BitMochySync cannot safely change the upstream app's private database from outside the app.

**Current implementation boundary:** the supplied Mochy ZIP is an app data export, not source code. However, the matching public `build-10.5.0` source branch is available and has now been inspected. The remaining work is to prepare the actual source patch, obtain a writable fork/branch for an upstream PR, and verify the Android build and migration.
