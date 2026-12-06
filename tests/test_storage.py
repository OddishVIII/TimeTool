import json
import tempfile
import unittest
from pathlib import Path

from timetool.storage import JsonStore


class JsonStoreTests(unittest.TestCase):
    def test_prefilled_example_file_loads(self):
        path = Path(__file__).resolve().parents[1] / "example_time_data.json"
        store = JsonStore(path)
        self.assertEqual(len(store.data["records"]), 26)
        self.assertEqual(store.data["overtime_period"], "week")
        self.assertEqual(store.data["month_overrides"]["2026-11"]["final_minutes"], 0)
        self.assertEqual(store.data["month_overrides"]["2026-12"]["calculated_minutes"], 2970)

    def test_settings_and_day_records_persist(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "time_data.json"
            store = JsonStore(path)
            store.data["weekly_hours"]["0"] = 6.5
            store.data["records"]["2026-12-07"] = {
                "start": "08:00",
                "end": "15:00",
                "lunch_minutes": 30,
            }
            store.save()

            loaded = JsonStore(path)
            self.assertEqual(loaded.data["weekly_hours"]["0"], 6.5)
            self.assertEqual(loaded.data["records"]["2026-12-07"]["lunch_minutes"], 30)

    def test_version_one_files_migrate_with_overtime_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "old.json"
            path.write_text(json.dumps({
                "version": 1,
                "weekly_hours": {"0": 7.5},
                "default_lunch_minutes": 45,
                "overtime_factor": 1.5,
                "records": {},
            }), encoding="utf-8")

            loaded = JsonStore(path)
            self.assertEqual(loaded.data["version"], 2)
            self.assertEqual(loaded.data["overtime_period"], "week")
            self.assertEqual(loaded.data["weekly_hours"]["0"], 7.5)
            self.assertEqual(loaded.data["language"], "en")
            self.assertEqual(loaded.data["standard_day_hours"], 8.0)
            self.assertEqual(loaded.data["negative_overtime_factor"], 1.0)
            self.assertFalse(loaded.data["use_negative_overtime_factor"])

    def test_language_setting_persists(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "german.json"
            store = JsonStore(path)
            store.data["language"] = "de"
            store.data["standard_day_hours"] = 7.5
            store.data["negative_overtime_factor"] = 1.5
            store.data["use_negative_overtime_factor"] = True
            store.data["records"]["2026-12-08"] = {"day_status": "vacation"}
            store.save()
            loaded = JsonStore(path)
            self.assertEqual(loaded.data["language"], "de")
            self.assertEqual(loaded.data["standard_day_hours"], 7.5)
            self.assertEqual(loaded.data["negative_overtime_factor"], 1.5)
            self.assertTrue(loaded.data["use_negative_overtime_factor"])
            self.assertEqual(loaded.data["records"]["2026-12-08"]["day_status"], "vacation")

    def test_partial_time_entry_can_be_saved_for_inline_editing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "partial.json"
            store = JsonStore(path)
            store.data["records"]["2026-12-07"] = {"start": "08:00"}
            store.save()
            self.assertEqual(JsonStore(path).data["records"]["2026-12-07"]["start"], "08:00")


if __name__ == "__main__":
    unittest.main()
