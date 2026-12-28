# Mochy integration research

## Confirmed archive format

The Mochy transfer ZIP uses:
- `manifest.json`
- `database/library.db`
- `database/media.db`
- settings and selected app files

The app's source defines the transfer format as `mochy-transfer`, version 1. The library database is an app-owned Room/SQLite database.

## Listening records observed in source

Mochy's `event` table stores:
- `songId`
- `timestamp`
- `playTime` (milliseconds)

The song table stores track metadata and `totalPlayTime`. A `playCount` table stores counts grouped by song, year, and month.

Mochy playback creates event rows as tracks are played. Its paired-device library sync also inserts accepted play rows and updates each song's accumulated play time inside a database transaction.

## Important limitation

The paired-device sync code is an internal app feature, not a public third-party import API. A transfer ZIP is a full app backup, not a documented partial-history import format. Replacing a user's current library database with a modified backup would risk losing changes made since the backup.

Therefore BitMochySync will not modify Mochy's live database or silently rebuild a transfer ZIP as a shortcut.

## Current implementation

`tools/mochy_archive_inspect.py` safely reads a transfer ZIP, validates its manifest and SQLite integrity, and reports event counts and listening milliseconds. It uses an in-memory SQLite connection in query-only mode and does not extract or modify the archive.

## Path to native Stats

The safest route is an explicit import feature in Mochy, or an upstream-approved interface. We can prepare a small, reviewable proposal once the canonical mapping is validated. Until then, the tool will report exactly what is present in the export and keep BitChord aggregates separate from Mochy event rows.
