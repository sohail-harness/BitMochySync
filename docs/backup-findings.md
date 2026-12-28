## What the supplied backups show (2026-12-28)

Both user-provided files were inspected directly.

### BitChord backup

- JSON identifies the app as BitChord version 1.11.1.
- Listening data is grouped into four monthly buckets: 2026-09 through 2026-12.
- The supplied backup contains 1,042 monthly track rows and 852 distinct track IDs.
- Summed track play counts are 731; summed track listening duration is 155,897,117 ms.
- Track records include IDs, title, artist, album metadata, accumulated milliseconds (`ms`), a `plays` count, a last-listened timestamp (`last`), and sometimes per-day aggregates.
- Per-track daily play counts are not equally complete across months:
  - September: no per-track day breakdown (0 daily plays represented vs 81 monthly plays).
  - October: partial breakdown (47 daily plays represented vs 213 monthly plays).
  - November: daily breakdown totals 314, matching 314 monthly plays.
  - December: daily breakdown totals 123, matching 123 monthly plays.
- Month groups also contain aggregate daily/hourly listening summaries. Missing per-track days must not be reconstructed.

### Mochy export

- The ZIP manifest identifies format `mochy-transfer`, version 1, app version 10.5.0 build#1327, and database version 51.
- The manifest reports 178 songs, 9 playlists, and 207 plays.
- `database/library.db` contains the actual `event` table with 207 rows, covering November and December 2026. These rows reference 202 distinct song IDs.
- The same database has 452 song rows and an empty `playCount` table (0 rows). The event rows are the concrete existing Mochy listening history and must be preserved.
- Of the 207 Mochy event rows, 172 reference IDs also present in the BitChord monthly track export (167 distinct shared IDs). Shared track IDs do not prove that the two apps recorded the same listening occurrence.

## What this means

The two backups store listening data differently:
- Mochy has individual play-event rows.
- BitChord primarily exports monthly track aggregates and some daily aggregates, not a complete individual event for every play.

An exact event-for-event conversion is not supported by the BitChord export alone. We must not invent exact play timestamps or present reconstructed events as genuine. Track-ID overlap alone is also insufficient to deduplicate listening occurrences.

## First practical target

Implement a statistics transfer that preserves the aggregate information BitChord actually provides (track totals, listening time, available daily/monthly/hourly summaries) and writes only data that Mochy's supported import path can accept. The initial Mochy display should keep imported aggregate statistics separate from native event-based history until safe merge semantics are established.

The supplied Mochy ZIP is an app data export, not the Android source project. It provides the real database and event rows, but not the Kotlin/Room entities, migration registry, or Stats UI implementation needed to make and verify a Mochy code change.