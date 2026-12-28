#!/usr/bin/env python3
"""Read-only inspector for a Mochy transfer ZIP archive.

The tool validates the archive and reports listening totals. It never edits the
ZIP, extracts files to disk, or opens a live Mochy database.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import zipfile
from pathlib import Path
from typing import Any

FORMAT = "mochy-transfer"
SUPPORTED_VERSION = 1
MANIFEST_PATH = "manifest.json"
LIBRARY_PATH = "database/library.db"


def _table_names(connection: sqlite3.Connection) -> set[str]:
    return {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }


def _columns(connection: sqlite3.Connection, table: str) -> set[str]:
    # Table names come only from sqlite_master, not user input.
    return {row[1] for row in connection.execute(f'PRAGMA table_info("{table}")')}


def inspect_archive(path: Path) -> dict[str, Any]:
    if not zipfile.is_zipfile(path):
        raise ValueError("Input is not a valid ZIP archive")

    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        if MANIFEST_PATH not in names or LIBRARY_PATH not in names:
            raise ValueError("ZIP is missing manifest.json or database/library.db")

        try:
            manifest = json.loads(archive.read(MANIFEST_PATH))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Mochy manifest is not valid JSON") from exc

        if not isinstance(manifest, dict) or manifest.get("format") != FORMAT:
            raise ValueError("This is not a Mochy transfer archive")
        version = manifest.get("version")
        if version != SUPPORTED_VERSION:
            raise ValueError(f"Unsupported Mochy transfer format version: {version}")

        db_bytes = archive.read(LIBRARY_PATH)

    # deserialize() keeps the database in memory and avoids writing an extracted
    # database file. The resulting connection is query-only.
    connection = sqlite3.connect(":memory:")
    try:
        connection.deserialize(db_bytes)
        connection.execute("PRAGMA query_only = ON")
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise ValueError(f"Library database integrity check failed: {integrity}")

        tables = _table_names(connection)
        result: dict[str, Any] = {
            "format": "bitmochysync-mochy-inspection",
            "archive": {
                "format": manifest.get("format"),
                "version": version,
                "appVersion": manifest.get("appVersion"),
                "entryCount": len(names),
            },
            "database": {"integrity": integrity, "tables": sorted(tables)},
            "listening": {},
            "notes": [
                "Read-only inspection; no archive or app data was changed.",
                "Event totals describe rows present in this backup, not necessarily all-time Stats if the app stores additional aggregates.",
            ],
        }

        if "event" in tables:
            event_columns = _columns(connection, "event")
            required = {"songId", "timestamp", "playTime"}
            if required.issubset(event_columns):
                count, total_ms, first_time, last_time = connection.execute(
                    'SELECT COUNT(*), COALESCE(SUM("playTime"), 0), '
                    'MIN("timestamp"), MAX("timestamp") FROM "event"'
                ).fetchone()
                result["listening"]["events"] = {
                    "rows": count,
                    "listenedMs": total_ms,
                    "firstTimestamp": first_time,
                    "lastTimestamp": last_time,
                }
            else:
                result["listening"]["events"] = {
                    "available": False,
                    "reason": "event table has an unrecognised column layout",
                    "columns": sorted(event_columns),
                }
        else:
            result["listening"]["events"] = {
                "available": False,
                "reason": "event table not found",
            }

        if "song" in tables:
            song_columns = _columns(connection, "song")
            if "id" in song_columns:
                result["listening"]["songs"] = connection.execute(
                    'SELECT COUNT(*) FROM "song"'
                ).fetchone()[0]
            if "totalPlayTime" in song_columns:
                result["listening"]["songTotalPlayTimeMs"] = connection.execute(
                    'SELECT COALESCE(SUM("totalPlayTime"), 0) FROM "song"'
                ).fetchone()[0]

        if "playCount" in tables:
            count_columns = _columns(connection, "playCount")
            if {"count", "year", "month"}.issubset(count_columns):
                rows, total = connection.execute(
                    'SELECT COUNT(*), COALESCE(SUM("count"), 0) FROM "playCount"'
                ).fetchone()
                result["listening"]["monthlyPlayCountRows"] = rows
                result["listening"]["monthlyReportedPlays"] = total

        return result
    finally:
        connection.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Mochy transfer ZIP")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()

    report = inspect_archive(args.archive)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
