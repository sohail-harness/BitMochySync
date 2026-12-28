import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.mochy_archive_inspect import inspect_archive


class MochyArchiveInspectorTests(unittest.TestCase):
    def make_archive(self, path: Path, *, format_name="mochy-transfer"):
        connection = sqlite3.connect(":memory:")
        connection.executescript("""
            CREATE TABLE song (id TEXT PRIMARY KEY, totalPlayTime INTEGER);
            CREATE TABLE event (
                id INTEGER PRIMARY KEY,
                songId TEXT,
                timestamp TEXT,
                playTime INTEGER
            );
            CREATE TABLE playCount (
                song TEXT,
                year INTEGER,
                month INTEGER,
                count INTEGER
            );
            INSERT INTO song VALUES ('song-1', 180000);
            INSERT INTO event VALUES (1, 'song-1', '2026-12-01T10:00:00', 60000);
            INSERT INTO event VALUES (2, 'song-1', '2026-12-02T10:00:00', 120000);
            INSERT INTO playCount VALUES ('song-1', 2026, 12, 2);
        """)
        db_bytes = connection.serialize()
        connection.close()
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("manifest.json", json.dumps({
                "format": format_name, "version": 1, "appVersion": "test"
            }))
            archive.writestr("database/library.db", db_bytes)

    def test_reports_event_and_aggregate_totals(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mochy.zip"
            self.make_archive(path)
            report = inspect_archive(path)
        self.assertEqual(report["listening"]["events"]["rows"], 2)
        self.assertEqual(report["listening"]["events"]["listenedMs"], 180000)
        self.assertEqual(report["listening"]["songs"], 1)
        self.assertEqual(report["listening"]["monthlyReportedPlays"], 2)

    def test_rejects_non_mochy_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "other.zip"
            self.make_archive(path, format_name="other")
            with self.assertRaises(ValueError):
                inspect_archive(path)

    def test_rejects_missing_database(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("manifest.json", json.dumps({
                    "format": "mochy-transfer", "version": 1
                }))
            with self.assertRaises(ValueError):
                inspect_archive(path)


if __name__ == "__main__":
    unittest.main()
