import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock

from timetool.app import TimeTrackerApp


class ContextMenuTests(unittest.TestCase):
    def test_context_menu_remains_available_after_popup(self):
        app = object.__new__(TimeTrackerApp)
        app.table = Mock()
        app.table.identify_row.return_value = "day-row"
        app.table.selection.return_value = ()
        app.day_context_menu = Mock()
        app._on_select = Mock()

        result = app._on_context_menu(SimpleNamespace(y=12, x_root=30, y_root=40))

        self.assertEqual(result, "break")
        app.table.selection_set.assert_called_once_with("day-row")
        app.day_context_menu.tk_popup.assert_called_once_with(30, 40)
        app.day_context_menu.destroy.assert_not_called()


class YearCalendarTests(unittest.TestCase):
    def setUp(self):
        self.app = object.__new__(TimeTrackerApp)
        self.app.language = "en"
        self.app.store = SimpleNamespace(data={
            "weekly_hours": {str(day): 8 if day < 5 else 0 for day in range(7)},
            "standard_day_hours": 8,
            "negative_overtime_factor": 1,
            "use_negative_overtime_factor": False,
            "overtime_factor": 1,
            "default_lunch_minutes": 30,
            "overtime_period": "week",
            "records": {},
        })

    def test_calendar_colors_reflect_entry_day_status_and_date_type(self):
        self.assertEqual(
            self.app._year_day_color(date(2026, 1, 2), {"start": "08:00"}, False),
            "#cce8d5",
        )
        self.assertEqual(
            self.app._year_day_color(date(2026, 1, 2), {"day_status": "vacation"}, False),
            "#d1e8f5",
        )
        self.assertEqual(
            self.app._year_day_color(date(2026, 1, 1), {}, True),
            "#f5dfb8",
        )
        self.assertEqual(
            self.app._year_day_color(date(2026, 1, 3), {}, False),
            "#eceff2",
        )
        self.assertEqual(
            self.app._year_day_color(date(2026, 1, 2), {"day_status": "excluded"}, False),
            "#d9dde1",
        )

    def test_calendar_summary_counts_vacation_as_standard_day(self):
        vacation_day = date(2026, 12, 8)
        self.app.store.data["records"][vacation_day.isoformat()] = {"day_status": "vacation"}

        summary = self.app._daily_summaries_for_range(vacation_day, vacation_day)[vacation_day]

        self.assertEqual(summary.worked_minutes, 8 * 60)
        self.assertEqual(summary.target_minutes, 8 * 60)
        self.assertEqual(summary.difference_minutes, 0)


if __name__ == "__main__":
    unittest.main()
