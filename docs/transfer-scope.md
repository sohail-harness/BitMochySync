# Transfer scope and feasibility

## Priority agreed for the project

1. **First:** transfer useful listening statistics between BitChord and Mochy.
2. **Also pursue:** having those statistics appear in each app's own Stats screen, if supported integration is feasible.
3. A shared statistics view is an acceptable first deliverable. Last.fm-only syncing is not sufficient.

## BitChord data model

BitChord's source code describes Replay as aggregates rather than a raw event log. It records totals as playback happens, then stores one JSON bucket per calendar month. A bucket includes:
- per-track totals: milliseconds listened, play count, last-listened timestamp, and optional per-day track summaries;
- artist and album aggregates;
- total milliseconds by hour and by day;
- optional per-day summaries for tracks, artists, and albums.

The supplied export has four monthly buckets. Earlier track entries may have empty per-track day maps, so those periods cannot be expanded into exact play events.

BitChord's official backup reader imports the monthly buckets through its own `ListeningStats.importAll` method. This is an app-native restore operation, not a generic third-party import API.

## Mochy data model

Mochy's supplied transfer archive contains a Room database:
- `event` rows store `songId`, timestamp, and play duration;
- `song` stores per-track metadata and accumulated play time;
- `playCount` stores per-song/year/month counts.

Mochy's source also contains an internal phone-link route that accepts play rows, de-duplicates by song ID and timestamp, inserts events, and updates accumulated play time. This demonstrates an app-owned integration path, but it is not a documented public import API for arbitrary third-party apps.

## Consequences

- Exact play-by-play conversion from BitChord is impossible for months where only aggregates are available.
- Do not fabricate timestamps or repeat events to force totals to match.
- The first converter should preserve BitChord's aggregate values in a neutral archive and make a clear report of which statistics are exact, partial, or unavailable.
- For native Mochy Stats integration, the safest route is to add an explicit import interface in Mochy itself or work with its maintainers. Directly editing a live Mochy database from an unrelated app is not the supported design.
- For BitChord native Stats, an app-side import feature or an officially supported restore workflow is needed; its current restore method replaces all monthly buckets, so the user must never be asked to overwrite existing history without a backup and clear confirmation.

## Next engineering milestone

Build and test a read-only BitChord backup parser plus a neutral statistics archive. Then add a Mochy adapter proposal based on the app's actual event and aggregate schema. Do not write to either app until the import semantics and merge/replace behavior are settled.
