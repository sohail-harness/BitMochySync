import unittest

from tools.bitchord_to_archive import convert_backup


class BitChordConverterTests(unittest.TestCase):
    def sample(self):
        return {
            "app": "bitchord",
            "version": 1,
            "versionName": "1.8.1",
            "exportedAt": "2026-12-22T00:00:00Z",
            "listening": [{
                "version": 1,
                "month": "2026-12",
                "tracks": [{
                    "id": "track-1",
                    "title": "Example",
                    "artist": "Artist",
                    "album": "Album",
                    "ms": 120000,
                    "plays": 2,
                    "last": 1790000000000,
                    "days": {"2026-12-01": {"ms": 120000, "plays": 2}},
                }],
                "artists": [],
                "albums": [],
                "hours": [0] * 24,
                "days": {"1": 120000},
                "trackDays": None,
                "artistDays": None,
                "albumDays": None,
            }],
        }

    def test_preserves_track_aggregates_and_daily_data(self):
        result = convert_backup(self.sample())
        self.assertEqual(result["format"], "bitmochysync-stats")
        self.assertEqual(result["summary"]["trackRows"], 1)
        self.assertEqual(result["summary"]["listenedMs"], 120000)
        self.assertEqual(result["summary"]["reportedPlays"], 2)
        self.assertEqual(result["months"][0]["tracks"][0]["days"]["2026-12-01"]["plays"], 2)
        self.assertEqual(result["months"][0]["trackDayCoverage"], "complete")

    def test_marks_missing_daily_breakdown_instead_of_inventing_it(self):
        data = self.sample()
        data["listening"][0]["tracks"][0]["days"] = {}
        result = convert_backup(data)
        self.assertEqual(result["months"][0]["trackDayCoverage"], "not-included")
        self.assertEqual(result["summary"]["monthsWithoutPerTrackDayBreakdown"], ["2026-12"])

    def test_marks_partial_daily_breakdown(self):
        data = self.sample()
        data["listening"][0]["tracks"][0]["days"]["2026-12-01"]["plays"] = 1
        result = convert_backup(data)
        self.assertEqual(result["months"][0]["trackDayCoverage"], "partial")
        self.assertEqual(result["months"][0]["reportedDailyTrackPlays"], 1)
        self.assertEqual(result["summary"]["monthsWithPartialPerTrackDayBreakdown"], ["2026-12"])

    def test_rejects_non_bitchord_file(self):
        data = self.sample()
        data["app"] = "other"
        with self.assertRaises(ValueError):
            convert_backup(data)

    def test_rejects_duplicate_months(self):
        data = self.sample()
        data["listening"].append(dict(data["listening"][0]))
        with self.assertRaises(ValueError):
            convert_backup(data)


if __name__ == "__main__":
    unittest.main()
