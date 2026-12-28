# Canonical listening-history data model (draft)

This is a proposed interchange format for research and tests. It is **not yet confirmed** to match either app's export or database schema.

## Draft event

```json
{
  "schema_version": 1,
  "event_id": "source-specific-stable-id",
  "source": "bitchord",
  "track": {
    "title": "Example track",
    "artist": "Example artist",
    "album": "Example album",
    "duration_ms": 210000
  },
  "played_at": "2026-01-01T12:00:00Z",
  "play_duration_ms": 205000
}
```

## Field rules

- `schema_version`: required integer; allows future format changes.
- `event_id`: optional until we learn whether a source provides a stable identifier. Never invent an ID and treat it as globally unique.
- `source`: app/export that supplied the record.
- `track.title`: required when available; preserve original text.
- `artist`, `album`, `duration_ms`: optional metadata.
- `played_at`: timestamp with timezone; preserve the original value if parsing is uncertain.
- `play_duration_ms`: optional listened duration, not necessarily the full track length.

## Open questions

- Do either exports include stable play IDs?
- Are timestamps stored in UTC, local time, or epoch units?
- Does a record mean a play, a scrobble, or a completed track?
- How does each app count partial plays and repeated plays?

Do not use this draft to write to either app until the actual formats and semantics have been verified.
