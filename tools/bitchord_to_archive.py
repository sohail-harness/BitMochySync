#!/usr/bin/env python3
"""Convert a BitChord JSON backup into a loss-preserving BitMochySync archive.

This is a read-only converter: it never modifies the source backup or either app.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

FORMAT = "bitmochysync-stats"
ARCHIVE_VERSION = 1
BITCHORD_APP = "bitchord"
SUPPORTED_BACKUP_VERSION = 1


def _require_int(value: Any, field: str, *, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{field} must be an integer >= {minimum}")
    return value


def convert_backup(data: dict[str, Any]) -> dict[str, Any]:
    """Return a neutral archive while preserving all listening aggregates."""
    if not isinstance(data, dict):
        raise ValueError("Backup root must be a JSON object")
    if data.get("app") != BITCHORD_APP:
        raise ValueError("This is not a BitChord backup")
    version = _require_int(data.get("version"), "version", minimum=1)
    if version > SUPPORTED_BACKUP_VERSION:
        raise ValueError(f"Unsupported BitChord backup version: {version}")

    raw_months = data.get("listening")
    if not isinstance(raw_months, list):
        raise ValueError("Backup listening field must be a list")

    months: list[dict[str, Any]] = []
    seen_months: set[str] = set()
    for index, bucket in enumerate(raw_months):
        if not isinstance(bucket, dict):
            raise ValueError(f"listening[{index}] must be an object")
        month = bucket.get("month")
        if not isinstance(month, str) or len(month) != 7 or month[4] != "-":
            raise ValueError(f"listening[{index}].month must use YYYY-MM")
        if month in seen_months:
            raise ValueError(f"Duplicate month bucket: {month}")
        seen_months.add(month)

        tracks = bucket.get("tracks", [])
        if not isinstance(tracks, list):
            raise ValueError(f"{month}.tracks must be a list")
        clean_tracks = []
        for track_index, track in enumerate(tracks):
            if not isinstance(track, dict):
                raise ValueError(f"{month}.tracks[{track_index}] must be an object")
            track_id = track.get("id")
            if not isinstance(track_id, str) or not track_id:
                raise ValueError(f"{month}.tracks[{track_index}].id is missing")
            raw_days = track.get("days")
            if raw_days is not None and not isinstance(raw_days, dict):
                raise ValueError(f"{month}.{track_id}.days must be an object when present")
            clean_tracks.append({
                "id": track_id,
                "title": track.get("title") or "",
                "artist": track.get("artist") or "",
                "album": track.get("album"),
                "albumId": track.get("albumId"),
                "artistId": track.get("artistId"),
                "art": track.get("art"),
                "ms": _require_int(track.get("ms", 0), f"{month}.{track_id}.ms"),
                "plays": _require_int(track.get("plays", 0), f"{month}.{track_id}.plays"),
                "last": _require_int(track.get("last", 0), f"{month}.{track_id}.last"),
                "days": raw_days or {},
                "podcast": bool(track.get("podcast", False)),
            })

        monthly_plays = sum(track["plays"] for track in clean_tracks)
        daily_track_plays = sum(
            _require_int(day.get("plays", 0), f"{month}.{track['id']}.days.plays")
            for track in clean_tracks
            for day in track["days"].values()
            if isinstance(day, dict)
        )
        if daily_track_plays == monthly_plays:
            day_coverage = "complete"
        elif daily_track_plays == 0 and monthly_plays > 0:
            day_coverage = "not-included"
        elif daily_track_plays < monthly_plays:
            day_coverage = "partial"
        else:
            day_coverage = "inconsistent"

        # Keep the app's precomputed artist/album/hour/day summaries as-is.
        # They are valuable data and cannot always be recreated from track rows.
        months.append({
            "month": month,
            "tracks": clean_tracks,
            "artists": bucket.get("artists", []),
            "albums": bucket.get("albums", []),
            "hours": bucket.get("hours", []),
            "days": bucket.get("days", {}),
            "trackDays": bucket.get("trackDays"),
            "artistDays": bucket.get("artistDays"),
            "albumDays": bucket.get("albumDays"),
            "trackDayCoverage": day_coverage,
            "reportedMonthlyPlays": monthly_plays,
            "reportedDailyTrackPlays": daily_track_plays,
        })

    months.sort(key=lambda item: item["month"])
    return {
        "format": FORMAT,
        "version": ARCHIVE_VERSION,
        "source": {
            "app": BITCHORD_APP,
            "backupVersion": version,
            "versionName": data.get("versionName", ""),
            "exportedAt": data.get("exportedAt", ""),
        },
        "months": months,
        "summary": {
            "monthCount": len(months),
            "trackRows": sum(len(m["tracks"]) for m in months),
            "listenedMs": sum(t["ms"] for m in months for t in m["tracks"]),
            "reportedPlays": sum(t["plays"] for m in months for t in m["tracks"]),
            "monthsWithoutPerTrackDayBreakdown": [
                m["month"] for m in months if m["trackDayCoverage"] == "not-included"
            ],
            "monthsWithPartialPerTrackDayBreakdown": [
                m["month"] for m in months if m["trackDayCoverage"] == "partial"
            ],
            "monthsWithInconsistentPerTrackDayBreakdown": [
                m["month"] for m in months if m["trackDayCoverage"] == "inconsistent"
            ],
        },
        "notes": [
            "This archive preserves source aggregates; it does not invent individual play events.",
            "Reported play counts and listened milliseconds are separate source values.",
            "Missing or partial per-track day details remain missing or partial.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="BitChord backup JSON")
    parser.add_argument("output", type=Path, help="BitMochySync archive JSON")
    args = parser.parse_args()

    with args.input.open("r", encoding="utf-8") as stream:
        source = json.load(stream)
    archive = convert_backup(source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as stream:
        json.dump(archive, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(
        f"Converted {archive['summary']['monthCount']} months, "
        f"{archive['summary']['trackRows']} track rows. "
        f"Output: {args.output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
