## What the supplied backups show (2026-12-28)

Initial inspection of the user's supplied backup copies found:

### BitChord backup
- JSON root includes `app`, `version`, `versionName`, `exportedAt`, `settings`, and `listening`.
- Listening data is grouped by month.
- The supplied backup contains four monthly groups (2026-09 through 2026-12), with 1,042 track records total.
- Track records include IDs, title, artist, album metadata, accumulated milliseconds (`ms`), a `plays` count, a last-listened timestamp (`last`), and sometimes per-day aggregates.
- Month groups also contain aggregate daily and hourly listening-time arrays/maps.
- Some earlier records have empty per-track `days`; this means the export does not provide a complete per-play event timeline for every period.

### Mochy export
- The ZIP manifest identifies format `mochy-transfer`, version 1, app version 10.5.0 build#1327, and reports 207 plays.
- `database/library.db` contains an `event` table with `songId`, `timestamp`, and `playTime`, plus `song.totalPlayTime`.
- The inspected event table contains 207 rows in this backup.
- The same database has song, artist, album, and mapping tables.

## What this means

The two backups store listening data differently:
- Mochy has individual play-event rows.
- BitChord primarily exports monthly track aggregates and some daily aggregates, not a complete individual event for every play.

Therefore, an exact historical event-for-event conversion is not currently supported by the supplied BitChord export alone. We should not invent exact play timestamps or pretend reconstructed events are genuine.

## First practical target

Implement a **statistics transfer** that preserves the aggregate information BitChord actually provides (track totals, listening time, available daily/monthly/hourly summaries) and writes only data that Mochy's supported import path can accept. We still need to verify Mochy's import behavior and its native Stats calculations before claiming that its Stats screen will reflect imported aggregates.

For missing historical detail, retain the original aggregate data in the interchange archive rather than fabricating event timestamps.
